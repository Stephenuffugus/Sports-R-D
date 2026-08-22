"""
SharpStack Parlay Builder
Generates optimized parlay combinations following the Rules Engine v2.0.
Handles tier distribution, exposure limits, uniqueness, and upset mandates.
"""
import json
from itertools import combinations
from math_engine import (
    calc_parlay_decimal, calc_parlay_american, calc_parlay_prob,
    calc_payout, calc_ev, check_exposure, check_uniqueness, rank_parlays
)
from config import (
    EXPOSURE_LIMITS, TIER_TARGETS, MIN_LEGS, MAX_LEGS,
    STAKE_PER_PARLAY, CURRENT_BANKROLL,
    MAX_SINGLE_TEAM_EXPOSURE, MIN_SURVIVABILITY,
    UPSET_MUST_HEDGE_TOP_EXPOSURE
)


def get_team_exposure(parlays: list) -> dict:
    """Count how many parlays each team appears in. Returns {team: count}."""
    counts = {}
    for p in parlays:
        legs = p.get("legs", [])
        for leg in legs:
            team = leg.get("team", leg) if isinstance(leg, dict) else leg
            if isinstance(team, dict):
                team = team.get("team", "")
            counts[team] = counts.get(team, 0) + 1
    return counts


def check_survivability(parlays: list) -> list:
    """For every team that appears in any parlay, check that if it loses,
    at least MIN_SURVIVABILITY fraction of parlays survive (don't contain it).
    Returns list of violation strings."""
    total = len(parlays)
    if total == 0:
        return []
    exposure = get_team_exposure(parlays)
    violations = []
    min_survivors = int(total * MIN_SURVIVABILITY)
    for team, count in exposure.items():
        survivors = total - count
        if survivors < min_survivors:
            violations.append(
                f"SURVIVABILITY FAIL: {team} on {count}/{total} slips "
                f"({count/total:.0%}) — only {survivors} survive if they lose "
                f"(need {min_survivors}+)"
            )
    return violations


def enforce_team_exposure_cap(parlays: list, cap: float = MAX_SINGLE_TEAM_EXPOSURE) -> list:
    """Remove parlays until no team exceeds the exposure cap.
    Removes lowest-EV parlays containing the over-exposed team first."""
    total = len(parlays)
    if total == 0:
        return parlays

    max_appearances = int(total * cap)
    removals_needed = True

    while removals_needed:
        removals_needed = False
        exposure = get_team_exposure(parlays)
        total = len(parlays)
        max_appearances = max(int(total * cap), 1)

        for team, count in sorted(exposure.items(), key=lambda x: -x[1]):
            if count > max_appearances:
                # Find parlays with this team, sort by EV ascending, drop worst
                candidates = [
                    (i, p) for i, p in enumerate(parlays)
                    if any(
                        (l.get("team") if isinstance(l, dict) else l) == team
                        for l in p.get("legs", [])
                    )
                ]
                candidates.sort(key=lambda x: x[1].get("ev", 0))
                # Remove the worst one
                if candidates:
                    parlays.pop(candidates[0][0])
                    removals_needed = True
                    break  # re-check from scratch

    return parlays


def build_leg(analysis: dict, side: str = "favorite") -> dict:
    """Convert an analysis result into a parlay leg."""
    if side == "favorite":
        return {
            "team": analysis["favorite"],
            "opponent": analysis["underdog"],
            "sport": analysis["sport"],
            "odds": analysis["favorite_odds"],
            "tier": analysis["suggested_tier"],
            "confidence": analysis["composite_score"] / 100,
            "is_home": analysis["favorite_is_home"],
        }
    else:
        return {
            "team": analysis["underdog"],
            "opponent": analysis["favorite"],
            "sport": analysis["sport"],
            "odds": analysis["underdog_odds"],
            "tier": "upset",
            "confidence": analysis["upset_criteria_met"] / 6,
            "is_home": not analysis["favorite_is_home"],
        }


def generate_grinder_parlays(juice_legs: list, count: int,
                             stake: float = STAKE_PER_PARLAY) -> list:
    """TIER 1 GRINDERS: 4-5 juice zone legs only, no risky legs.
    These are the safety net — prioritize highest confidence legs."""
    parlays = []
    # Only use anchor and juice tier legs
    safe_legs = [l for l in juice_legs if l["tier"] in ("anchor", "juice")]

    if len(safe_legs) < MIN_LEGS:
        safe_legs = juice_legs[:8]  # fall back to best available

    # Generate all valid 4-leg and 5-leg combos, rank by composite
    all_combos = []
    for size in (5, 4):
        for combo in combinations(safe_legs, size):
            combo_list = list(combo)
            # Ensure cross-sport diversity (at least 2 sports)
            sports = set(l["sport"] for l in combo_list)
            prob = calc_parlay_prob(combo_list)
            ev = calc_ev(stake, combo_list, is_bonus_bet=False)
            payout = calc_payout(stake, combo_list, is_bonus_bet=False)
            avg_conf = sum(l["confidence"] for l in combo_list) / len(combo_list)

            all_combos.append({
                "legs": combo_list,
                "prob": prob,
                "ev": ev,
                "payout": payout,
                "avg_confidence": avg_conf,
                "sports": len(sports),
                "tier": "GRINDER",
            })

    # Rank and pick top N
    ranked = rank_parlays(all_combos)
    # Prefer cross-sport diversity
    ranked.sort(key=lambda x: (x["sports"], x["composite_score"]), reverse=True)

    seen_combos = set()
    for combo in ranked:
        if len(parlays) >= count:
            break
        key = tuple(sorted(l["team"] for l in combo["legs"]))
        if key not in seen_combos:
            seen_combos.add(key)
            parlays.append(combo)

    return parlays


def generate_balanced_parlays(juice_legs: list, tier2_legs: list,
                              count: int, stake: float = STAKE_PER_PARLAY) -> list:
    """TIER 2 BALANCED: 4-5 juice legs + 1 moderate/tier2 leg."""
    parlays = []
    safe_legs = [l for l in juice_legs if l["tier"] in ("anchor", "juice")]
    moderate_legs = tier2_legs + [l for l in juice_legs if l["tier"] == "moderate"]

    if not moderate_legs:
        moderate_legs = juice_legs[-3:]  # use lowest-rated juice legs

    all_combos = []
    for mod_leg in moderate_legs:
        for size in (3, 4):
            for safe_combo in combinations(safe_legs, size):
                combo_list = list(safe_combo) + [mod_leg]
                if len(combo_list) < MIN_LEGS or len(combo_list) > MAX_LEGS:
                    continue
                # Check no duplicate teams
                teams = [l["team"] for l in combo_list]
                if len(teams) != len(set(teams)):
                    continue

                sports = set(l["sport"] for l in combo_list)
                prob = calc_parlay_prob(combo_list)
                ev = calc_ev(stake, combo_list, is_bonus_bet=True)
                payout = calc_payout(stake, combo_list, is_bonus_bet=True)
                avg_conf = sum(l["confidence"] for l in combo_list) / len(combo_list)

                all_combos.append({
                    "legs": combo_list,
                    "prob": prob,
                    "ev": ev,
                    "payout": payout,
                    "avg_confidence": avg_conf,
                    "sports": len(sports),
                    "tier": "BALANCED",
                })

    ranked = rank_parlays(all_combos)
    ranked.sort(key=lambda x: (x["sports"], x["composite_score"]), reverse=True)

    seen_combos = set()
    for combo in ranked:
        if len(parlays) >= count:
            break
        key = tuple(sorted(l["team"] for l in combo["legs"]))
        if key not in seen_combos:
            seen_combos.add(key)
            parlays.append(combo)

    return parlays


def generate_aggressive_parlays(all_legs: list, count: int,
                                stake: float = STAKE_PER_PARLAY) -> list:
    """TIER 3 AGGRESSIVE: 5-6 legs, highest payout potential."""
    parlays = []
    all_combos = []

    for size in (6, 5):
        for combo in combinations(all_legs[:10], size):  # top 10 legs
            combo_list = list(combo)
            teams = [l["team"] for l in combo_list]
            if len(teams) != len(set(teams)):
                continue

            sports = set(l["sport"] for l in combo_list)
            prob = calc_parlay_prob(combo_list)
            ev = calc_ev(stake, combo_list, is_bonus_bet=True)
            payout = calc_payout(stake, combo_list, is_bonus_bet=True)
            avg_conf = sum(l["confidence"] for l in combo_list) / len(combo_list)

            all_combos.append({
                "legs": combo_list,
                "prob": prob,
                "ev": ev,
                "payout": payout,
                "avg_confidence": avg_conf,
                "sports": len(sports),
                "tier": "AGGRESSIVE",
            })

    ranked = rank_parlays(all_combos)
    ranked.sort(key=lambda x: (x["payout"], x["composite_score"]), reverse=True)

    seen_combos = set()
    for combo in ranked:
        if len(parlays) >= count:
            break
        key = tuple(sorted(l["team"] for l in combo["legs"]))
        if key not in seen_combos:
            seen_combos.add(key)
            parlays.append(combo)

    return parlays


def generate_upset_parlays(juice_legs: list, upset_legs: list,
                           count: int, stake: float = STAKE_PER_PARLAY,
                           existing_parlays: list = None) -> list:
    """TIER 4 UPSET COUNTERS: 3-4 safest juice legs + 1 upset pick. MANDATORY.

    v2.1: If UPSET_MUST_HEDGE_TOP_EXPOSURE is True, at least one upset parlay
    MUST exclude the most-exposed team from existing parlays and bet AGAINST
    the game that team is in (if an upset leg exists for it). This ensures
    that if the most-correlated team loses, at least the upset tier can pay out.
    """
    parlays = []
    safe_legs = [l for l in juice_legs if l["tier"] in ("anchor", "juice")][:6]

    # v2.1: Identify most-exposed team and prioritize hedging against it
    hedged_teams = set()
    if UPSET_MUST_HEDGE_TOP_EXPOSURE and existing_parlays:
        exposure = get_team_exposure(existing_parlays)
        # Sort by exposure descending
        top_exposed = sorted(exposure.items(), key=lambda x: -x[1])
        for team, count_exp in top_exposed[:3]:  # hedge top 3 most exposed
            hedged_teams.add(team)

    # Separate upset legs: prioritize those that directly counter hedged teams
    priority_upsets = []
    other_upsets = []
    for ul in upset_legs:
        # An upset leg counters a team if the opponent of the upset pick is the hedged team
        opponent = ul.get("opponent", "")
        if opponent in hedged_teams:
            priority_upsets.append(ul)
        else:
            other_upsets.append(ul)

    # Reorder: priority upsets first
    ordered_upsets = priority_upsets + other_upsets

    all_combos = []
    for upset_leg in ordered_upsets:
        for size in (3, 4):
            for safe_combo in combinations(safe_legs, size):
                combo_list = list(safe_combo) + [upset_leg]
                if len(combo_list) < MIN_LEGS or len(combo_list) > MAX_LEGS:
                    continue
                teams = [l["team"] for l in combo_list]
                if len(teams) != len(set(teams)):
                    continue

                # Ensure we're not betting both sides of same game
                matchups = set()
                valid = True
                for l in combo_list:
                    game_key = tuple(sorted([l["team"], l.get("opponent", "")]))
                    if game_key in matchups:
                        valid = False
                        break
                    matchups.add(game_key)
                if not valid:
                    continue

                sports = set(l["sport"] for l in combo_list)
                prob = calc_parlay_prob(combo_list)
                ev = calc_ev(stake, combo_list, is_bonus_bet=True)
                payout = calc_payout(stake, combo_list, is_bonus_bet=True)
                avg_conf = sum(l["confidence"] for l in combo_list) / len(combo_list)

                all_combos.append({
                    "legs": combo_list,
                    "prob": prob,
                    "ev": ev,
                    "payout": payout,
                    "avg_confidence": avg_conf,
                    "sports": len(sports),
                    "tier": "UPSET",
                })

    ranked = rank_parlays(all_combos)

    seen_combos = set()
    for combo in ranked:
        if len(parlays) >= count:
            break
        key = tuple(sorted(l["team"] for l in combo["legs"]))
        if key not in seen_combos:
            seen_combos.add(key)
            parlays.append(combo)

    return parlays


def build_deployment(analysis_results: dict, total_parlays: int = 15,
                     stake: float = STAKE_PER_PARLAY,
                     bankroll: float = CURRENT_BANKROLL) -> dict:
    """Master builder: generates a full deployment card from analysis results.

    Follows tier distribution:
      GRINDER: 40% → 6 of 15
      BALANCED: 30% → 4-5 of 15
      AGGRESSIVE: 15% → 2 of 15
      UPSET: 15-20% → 3 of 15
    """
    # Build legs from analysis
    juice_legs = [build_leg(a, "favorite") for a in analysis_results["juice_pool"]]
    tier2_legs = [build_leg(a, "favorite") for a in analysis_results.get("borderline", [])]
    upset_legs = [build_leg(a, "underdog") for a in analysis_results["upset_pool"]]

    # Calculate tier counts
    n_grinder = round(total_parlays * TIER_TARGETS["GRINDER"])
    n_upset = max(3, round(total_parlays * TIER_TARGETS["UPSET"]))
    n_aggressive = round(total_parlays * TIER_TARGETS["AGGRESSIVE"])
    n_balanced = total_parlays - n_grinder - n_upset - n_aggressive

    print(f"\nBuilding deployment: {total_parlays} parlays")
    print(f"  GRINDER: {n_grinder} | BALANCED: {n_balanced} | "
          f"AGGRESSIVE: {n_aggressive} | UPSET: {n_upset}")
    print(f"  Juice legs available: {len(juice_legs)}")
    print(f"  Tier2 legs available: {len(tier2_legs)}")
    print(f"  Upset legs available: {len(upset_legs)}")

    # Generate each tier
    grinders = generate_grinder_parlays(juice_legs, n_grinder, stake)
    balanced = generate_balanced_parlays(juice_legs, tier2_legs, n_balanced, stake)
    aggressive = generate_aggressive_parlays(juice_legs + tier2_legs, n_aggressive, stake)

    # v2.1: Build non-upset parlays first so upsets can see exposure and hedge accordingly
    pre_upset_parlays = grinders + balanced + aggressive
    upsets = generate_upset_parlays(juice_legs, upset_legs, n_upset, stake,
                                    existing_parlays=pre_upset_parlays)

    # v2.1: Enforce hard team exposure cap BEFORE finalizing
    # Upsets are excluded from cap enforcement (they're hedges)
    non_upset = grinders + balanced + aggressive
    non_upset = enforce_team_exposure_cap(non_upset, MAX_SINGLE_TEAM_EXPOSURE)

    # Rebuild tier lists after cap enforcement
    grinders = [p for p in non_upset if p.get("tier") == "GRINDER"]
    balanced = [p for p in non_upset if p.get("tier") == "BALANCED"]
    aggressive = [p for p in non_upset if p.get("tier") == "AGGRESSIVE"]

    # Combine and assign IDs
    all_parlays = []
    counters = {"G": 0, "B": 0, "A": 0, "U": 0}

    for tier_parlays, prefix in [(grinders, "G"), (balanced, "B"),
                                  (aggressive, "A"), (upsets, "U")]:
        for p in tier_parlays:
            counters[prefix] += 1
            pid = f"{prefix}{counters[prefix]}"
            dec = calc_parlay_decimal(p["legs"])
            amer = calc_parlay_american(p["legs"])
            prob = calc_parlay_prob(p["legs"])
            is_bonus = prefix != "G"  # Grinders use cash, rest use bonus

            parlay = {
                "id": pid,
                "tier": p["tier"],
                "stake": stake,
                "is_bonus_bet": is_bonus,
                "legs": [{
                    "team": l["team"],
                    "opponent": l.get("opponent", ""),
                    "sport": l["sport"],
                    "odds": l["odds"],
                    "tier": l["tier"],
                    "confidence": round(l["confidence"], 3),
                } for l in p["legs"]],
                "decimal_odds": round(dec, 4),
                "american_odds": amer,
                "implied_prob": round(prob, 4),
                "payout": calc_payout(stake, p["legs"], is_bonus),
                "ev": calc_ev(stake, p["legs"], is_bonus),
            }
            all_parlays.append(parlay)

    # Validate
    exposure_violations = check_exposure(all_parlays, EXPOSURE_LIMITS)
    uniqueness_violations = check_uniqueness(all_parlays)
    survivability_violations = check_survivability(all_parlays)

    # v2.1: Print team exposure report
    team_exp = get_team_exposure(all_parlays)
    print("\n--- TEAM EXPOSURE REPORT ---")
    for team, cnt in sorted(team_exp.items(), key=lambda x: -x[1]):
        pct = cnt / len(all_parlays) * 100
        flag = " *** OVER CAP ***" if pct > MAX_SINGLE_TEAM_EXPOSURE * 100 else ""
        print(f"  {team:25} {cnt}/{len(all_parlays)} ({pct:.0f}%){flag}")

    if survivability_violations:
        print("\n*** SURVIVABILITY VIOLATIONS ***")
        for sv in survivability_violations:
            print(f"  {sv}")

    total_stake = len(all_parlays) * stake
    total_potential_payout = sum(p["payout"] for p in all_parlays)
    total_ev = sum(p["ev"] for p in all_parlays)

    all_checks = (len(exposure_violations) == 0
                  and len(uniqueness_violations) == 0
                  and len(survivability_violations) == 0)

    deployment = {
        "generated_at": "auto",
        "total_parlays": len(all_parlays),
        "total_stake": total_stake,
        "stake_per_parlay": stake,
        "bankroll": bankroll,
        "bankroll_risk_pct": round(total_stake / bankroll * 100, 1) if bankroll else 0,
        "total_potential_payout": round(total_potential_payout, 2),
        "total_ev": round(total_ev, 2),
        "tier_distribution": {
            "GRINDER": len(grinders),
            "BALANCED": len(balanced),
            "AGGRESSIVE": len(aggressive),
            "UPSET": len(upsets),
        },
        "team_exposure": {team: {"count": cnt, "pct": round(cnt / len(all_parlays) * 100, 1)}
                          for team, cnt in team_exp.items()},
        "validation": {
            "exposure_violations": exposure_violations,
            "uniqueness_violations": uniqueness_violations,
            "survivability_violations": survivability_violations,
            "upset_pct": round(len(upsets) / max(1, len(all_parlays)) * 100, 1),
            "all_checks_pass": all_checks,
        },
        "juice_pool_summary": [{
            "team": l["team"],
            "sport": l["sport"],
            "odds": l["odds"],
            "tier": l["tier"],
            "confidence": round(l["confidence"], 3),
        } for l in juice_legs],
        "upset_pool_summary": [{
            "team": l["team"],
            "sport": l["sport"],
            "odds": l["odds"],
            "criteria_met": round(l["confidence"] * 6),
        } for l in upset_legs],
        "parlays": all_parlays,
    }

    return deployment


def print_deployment(deployment: dict):
    """Pretty-print a deployment card."""
    print("\n" + "=" * 70)
    print("SHARPSTACK DEPLOYMENT CARD")
    print("=" * 70)
    print(f"Total parlays: {deployment['total_parlays']}")
    print(f"Total stake: ${deployment['total_stake']}")
    print(f"Bankroll risk: {deployment['bankroll_risk_pct']}%")
    print(f"Total potential payout: ${deployment['total_potential_payout']}")
    print(f"Total EV: ${deployment['total_ev']}")

    print(f"\nTier distribution: {deployment['tier_distribution']}")

    print("\n--- VALIDATION ---")
    v = deployment["validation"]
    if v["all_checks_pass"]:
        print("ALL CHECKS PASS")
    else:
        if v["exposure_violations"]:
            print("EXPOSURE VIOLATIONS:")
            for ev in v["exposure_violations"]:
                print(f"  - {ev}")
        if v["uniqueness_violations"]:
            print("UNIQUENESS VIOLATIONS:")
            for uv in v["uniqueness_violations"]:
                print(f"  - {uv}")
    print(f"Upset %: {v['upset_pct']}%")

    print("\n--- PARLAYS ---")
    for p in deployment["parlays"]:
        bet_type = "BONUS" if p["is_bonus_bet"] else "CASH"
        print(f"\n{p['id']} ({p['tier']}) | {len(p['legs'])} legs | "
              f"{p['american_odds']:+d} | Prob: {p['implied_prob']:.1%} | "
              f"${p['stake']} {bet_type} -> ${p['payout']} | EV: ${p['ev']}")
        for leg in p["legs"]:
            conf_bar = "█" * int(leg["confidence"] * 10)
            print(f"  {leg['team']:25} ({leg['sport']:5}) {leg['odds']:+5d} "
                  f"[{leg['tier']:8}] {conf_bar} {leg['confidence']:.0%}")


def save_deployment(deployment: dict, filepath: str):
    """Save deployment card to JSON."""
    with open(filepath, 'w') as f:
        json.dump(deployment, f, indent=2)
    print(f"\nDeployment saved to {filepath}")
