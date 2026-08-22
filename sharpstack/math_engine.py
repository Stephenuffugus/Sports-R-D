"""
SharpStack Math Engine
All odds calculations, payout math, probability, EV, and exposure checks.
"""
from itertools import combinations


def american_to_decimal(odds: int) -> float:
    if odds < 0:
        return 1 + (100 / abs(odds))
    else:
        return 1 + (odds / 100)


def decimal_to_american(decimal: float) -> int:
    if decimal >= 2.0:
        return round((decimal - 1) * 100)
    else:
        return round(-100 / (decimal - 1))


def american_to_implied_prob(odds: int) -> float:
    if odds < 0:
        return abs(odds) / (abs(odds) + 100)
    else:
        return 100 / (odds + 100)


def implied_prob_to_american(prob: float) -> int:
    if prob >= 0.5:
        return round(-100 * prob / (1 - prob))
    else:
        return round(100 * (1 - prob) / prob)


def calc_parlay_decimal(legs: list) -> float:
    mult = 1.0
    for leg in legs:
        odds = leg['odds'] if isinstance(leg, dict) else leg.odds
        mult *= american_to_decimal(odds)
    return mult


def calc_parlay_american(legs: list) -> int:
    return decimal_to_american(calc_parlay_decimal(legs))


def calc_parlay_prob(legs: list) -> float:
    prob = 1.0
    for leg in legs:
        odds = leg['odds'] if isinstance(leg, dict) else leg.odds
        prob *= american_to_implied_prob(odds)
    return prob


def calc_payout(stake: float, legs: list, is_bonus_bet: bool = False) -> float:
    decimal = calc_parlay_decimal(legs)
    if is_bonus_bet:
        return round(stake * (decimal - 1), 2)
    else:
        return round(stake * decimal, 2)


def calc_ev(stake: float, legs: list, is_bonus_bet: bool = False) -> float:
    """Expected value = (prob * payout) - ((1 - prob) * stake_lost)
    For bonus bets, stake_lost = 0 (it's free money)."""
    prob = calc_parlay_prob(legs)
    payout = calc_payout(stake, legs, is_bonus_bet)
    if is_bonus_bet:
        return round(prob * payout, 2)
    else:
        return round(prob * payout - (1 - prob) * stake, 2)


def calc_true_prob_with_vig_removal(odds: int, opponent_odds: int) -> float:
    """Remove vig to get true probability.
    Both sides' implied probs sum to >100% due to vig.
    Normalize to get true prob."""
    imp_fav = american_to_implied_prob(odds)
    imp_dog = american_to_implied_prob(opponent_odds)
    total = imp_fav + imp_dog
    return imp_fav / total


def calc_kelly_fraction(true_prob: float, decimal_odds: float) -> float:
    """Kelly criterion for optimal bet sizing.
    f* = (bp - q) / b where b = decimal - 1, p = true prob, q = 1 - p."""
    b = decimal_odds - 1
    q = 1 - true_prob
    kelly = (b * true_prob - q) / b
    return max(0, kelly)


def check_exposure(parlays: list, exposure_limits: dict) -> list:
    """Check exposure of each leg across all parlays.
    Returns list of violation strings."""
    total = len(parlays)
    if total == 0:
        return []

    leg_counts = {}
    leg_tiers = {}
    for p in parlays:
        legs = p['legs'] if isinstance(p, dict) else p.legs
        for leg in legs:
            team = leg['team'] if isinstance(leg, dict) else leg.team
            tier = leg.get('tier', 'juice') if isinstance(leg, dict) else getattr(leg, 'tier', 'juice')
            leg_counts[team] = leg_counts.get(team, 0) + 1
            leg_tiers[team] = tier

    violations = []
    for team, count in leg_counts.items():
        pct = count / total
        tier = leg_tiers.get(team, 'juice')
        max_allowed = exposure_limits.get(tier, 0.80)
        if pct > max_allowed:
            violations.append(
                f"{team}: {pct:.0%} exposure ({count}/{total}) exceeds "
                f"{max_allowed:.0%} max for tier '{tier}'"
            )
    return violations


def check_uniqueness(parlays: list) -> list:
    """Return list of duplicate parlay pairs."""
    combos = []
    for p in parlays:
        pid = p['id'] if isinstance(p, dict) else p.id
        legs = p['legs'] if isinstance(p, dict) else p.legs
        teams = tuple(sorted(
            leg['team'] if isinstance(leg, dict) else leg.team
            for leg in legs
        ))
        combos.append((pid, teams))

    seen = {}
    dupes = []
    for pid, combo in combos:
        if combo in seen:
            dupes.append(f"{pid} duplicates {seen[combo]}")
        seen[combo] = pid
    return dupes


def score_leg_value(odds: int, is_bonus_bet: bool = False) -> dict:
    """Score how much value a leg adds to a parlay.
    Returns multiplier contribution and capital efficiency."""
    dec = american_to_decimal(odds)
    prob = american_to_implied_prob(odds)
    multiplier = dec  # what it multiplies your parlay by
    marginal_payout_per_20 = 20 * (dec - 1)  # extra $ on a $20 bet

    return {
        "odds": odds,
        "decimal": round(dec, 4),
        "implied_prob": round(prob, 4),
        "multiplier": round(multiplier, 4),
        "marginal_value_20": round(marginal_payout_per_20, 2),
        "sweet_spot": -700 <= odds <= -300,
        "juice_efficient": odds <= -300,
        "bonus_efficient": odds > -300,  # better for bonus bets
    }


def generate_parlay_combinations(legs: list, min_size: int = 4, max_size: int = 5) -> list:
    """Generate all valid leg combinations of given sizes."""
    all_combos = []
    for size in range(min_size, max_size + 1):
        for combo in combinations(legs, size):
            all_combos.append(list(combo))
    return all_combos


def rank_parlays(parlays_with_stats: list) -> list:
    """Rank parlays by composite score: EV * confidence * prob balance."""
    for p in parlays_with_stats:
        prob = p.get('prob', 0)
        ev = p.get('ev', 0)
        payout = p.get('payout', 0)
        confidence = p.get('avg_confidence', 0.5)

        # Reward higher EV, penalize very low probability
        prob_penalty = 1.0 if prob > 0.20 else (prob / 0.20)
        p['composite_score'] = ev * confidence * prob_penalty

    return sorted(parlays_with_stats, key=lambda x: x['composite_score'], reverse=True)
