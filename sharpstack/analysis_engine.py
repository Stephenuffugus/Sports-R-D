"""
SharpStack Analysis Engine
Scores every game across multiple dimensions to produce confidence ratings
and identify the safest parlay legs + best upset candidates.

Scoring dimensions (0-10 each, weighted):
  1. Line Value          (20%) — Is the line in the sweet spot? Vig-adjusted edge?
  2. Form & Momentum     (15%) — Last 5/10, win streak, margin trends
  3. Injury Impact       (15%) — Production lost, key player status
  4. Home/Venue Edge     (10%) — Home court, neutral site, travel fatigue
  5. Rest & Fatigue      (10%) — B2B, rest days, end of road trip
  6. Historical/H2H      (10%) — Season series, historical matchup patterns
  7. Psychological Edge   (10%) — Tournament pressure, elimination, motivation
  8. Matchup Quality     (10%) — Pace, style, off/def ratings
"""
from models import Leg, AnalysisReport


DIMENSION_WEIGHTS = {
    "line_value": 0.20,
    "form_momentum": 0.15,
    "injury_impact": 0.15,
    "home_venue": 0.10,
    "rest_fatigue": 0.10,
    "historical_h2h": 0.10,
    "psychological": 0.10,
    "matchup_quality": 0.10,
}


def score_line_value(odds: int) -> tuple:
    """Score the line value. Sweet spot is -300 to -700."""
    if odds > -200:
        return 2.0, "Below -200 threshold — coin flip territory"
    elif -200 >= odds > -300:
        return 5.0, f"Moderate favorite ({odds}), borderline sweet spot"
    elif -300 >= odds > -700:
        return 9.0, f"Sweet spot ({odds}) — optimal juice-to-risk ratio"
    elif -700 >= odds > -1000:
        return 6.0, f"Heavy favorite ({odds}) — less juice per unit of risk"
    elif -1000 >= odds > -2000:
        return 3.0, f"Very heavy ({odds}) — approaching dead weight"
    else:
        return 1.0, f"Dead weight ({odds}) — adds ~$1-2 per parlay, not worth risk"


def score_form_momentum(last_5: str, streak: str, avg_margin: float) -> tuple:
    """Score based on recent form."""
    score = 5.0
    notes = []

    if last_5:
        try:
            parts = last_5.split("-")
            wins = int(parts[0])
            if wins >= 4:
                score += 2.5
                notes.append(f"Hot form: {last_5} last 5")
            elif wins >= 3:
                score += 1.0
                notes.append(f"Solid form: {last_5} last 5")
            elif wins <= 1:
                score -= 2.5
                notes.append(f"Cold form: {last_5} last 5")
            else:
                score -= 1.0
                notes.append(f"Mixed form: {last_5} last 5")
        except (ValueError, IndexError):
            pass

    if streak:
        try:
            direction = streak[0]
            count = int(streak[1:])
            if direction == "W" and count >= 3:
                score += 1.5
                notes.append(f"On a {streak} streak")
            elif direction == "L" and count >= 2:
                score -= 2.0
                notes.append(f"On a {streak} streak — momentum concern")
        except (ValueError, IndexError):
            pass

    if avg_margin > 10:
        score += 1.0
        notes.append(f"Winning big (avg margin {avg_margin:+.1f})")
    elif avg_margin < -5:
        score -= 1.5
        notes.append(f"Losing margin concerning ({avg_margin:+.1f})")

    return max(0, min(10, score)), "; ".join(notes) if notes else "Neutral form"


def score_injury_impact(production_lost_pct: float, key_players_out: list) -> tuple:
    """Score injury impact. >15% production lost = auto-exclude."""
    if production_lost_pct >= 0.15:
        return 0.0, f"EXCLUDE: {production_lost_pct:.0%} production lost — {', '.join(key_players_out)}"

    score = 10.0
    notes = []

    if production_lost_pct > 0.10:
        score = 3.0
        notes.append(f"Significant: {production_lost_pct:.0%} production out")
    elif production_lost_pct > 0.05:
        score = 6.0
        notes.append(f"Moderate: {production_lost_pct:.0%} production out")
    elif production_lost_pct > 0:
        score = 8.0
        notes.append(f"Minor: {production_lost_pct:.0%} production out")
    else:
        notes.append("Fully healthy")

    if key_players_out:
        notes.append(f"Key out: {', '.join(key_players_out)}")

    return score, "; ".join(notes)


def score_home_venue(is_home: bool, is_neutral: bool, sport: str) -> tuple:
    """Score home court/ice/field advantage."""
    # Home advantage varies by sport
    home_advantage = {
        "nba": 2.5,
        "ncaab": 3.5,    # College home court is HUGE
        "nhl": 1.5,
        "epl": 2.0,
        "ligue1": 2.0,
        "laliga": 2.0,
        "seriea": 2.5,
        "bundesliga": 2.0,
        "euroleague": 2.0,
    }

    if is_neutral:
        return 5.0, "Neutral site — no home advantage"
    elif is_home:
        boost = home_advantage.get(sport, 2.0)
        return 5.0 + boost, f"Home {'court' if 'basket' in sport or sport in ('nba', 'ncaab', 'euroleague') else 'ice' if sport == 'nhl' else 'field'} advantage (+{boost})"
    else:
        penalty = home_advantage.get(sport, 2.0)
        return 5.0 - penalty, f"On the road (-{penalty})"


def score_rest_fatigue(rest_days: int, is_b2b: bool, is_end_road_trip: bool) -> tuple:
    """Score rest and fatigue factors."""
    score = 7.0
    notes = []

    if is_b2b:
        score -= 3.0
        notes.append("BACK-TO-BACK — significant fatigue factor")
    elif rest_days == 0:
        score -= 2.0
        notes.append("Playing on short rest")
    elif rest_days >= 3:
        score += 2.0
        notes.append(f"Well rested ({rest_days} days off)")
    elif rest_days >= 2:
        score += 1.0
        notes.append(f"Good rest ({rest_days} days off)")

    if is_end_road_trip:
        score -= 1.5
        notes.append("End of road trip — travel fatigue")

    return max(0, min(10, score)), "; ".join(notes) if notes else "Normal rest"


def score_historical_h2h(h2h_record: str, season_series: str = "") -> tuple:
    """Score historical and head-to-head factors."""
    score = 5.0
    notes = []

    if h2h_record:
        try:
            parts = h2h_record.split("-")
            wins = int(parts[0])
            losses = int(parts[1])
            if wins > losses:
                score += 2.0
                notes.append(f"Owns H2H {h2h_record}")
            elif losses > wins:
                score -= 2.0
                notes.append(f"Losing H2H {h2h_record}")
        except (ValueError, IndexError):
            pass

    return max(0, min(10, score)), "; ".join(notes) if notes else "No H2H data"


def score_psychological(sport: str, is_elimination: bool = False,
                        is_tournament: bool = False, seed: int = 0,
                        opponent_seed: int = 0, streak: str = "") -> tuple:
    """Score psychological and motivational edges."""
    score = 5.0
    notes = []

    if is_tournament:
        score += 1.0
        notes.append("Tournament intensity — higher focus")

        if is_elimination:
            score += 0.5
            notes.append("Elimination game — desperation factor for both sides")

        if seed > 0 and opponent_seed > 0:
            seed_diff = opponent_seed - seed  # positive = we're higher seed
            if seed_diff >= 4:
                score += 1.5
                notes.append(f"Major seed advantage (#{seed} vs #{opponent_seed})")
            elif seed_diff >= 2:
                score += 0.5
                notes.append(f"Seed advantage (#{seed} vs #{opponent_seed})")
            elif seed_diff <= -4:
                score -= 2.0
                notes.append(f"Seed disadvantage (#{seed} vs #{opponent_seed}) — Cinderella factor")
            elif seed_diff <= -2:
                score -= 1.0
                notes.append(f"Lower seed (#{seed} vs #{opponent_seed})")

    return max(0, min(10, score)), "; ".join(notes) if notes else "Neutral psychology"


def score_matchup_quality(off_rating: float, def_rating: float,
                          opp_off_rating: float, opp_def_rating: float,
                          pace: str = "") -> tuple:
    """Score matchup quality based on offensive/defensive ratings."""
    score = 5.0
    notes = []

    if off_rating and opp_def_rating:
        off_edge = off_rating - opp_def_rating
        if off_edge > 5:
            score += 2.0
            notes.append(f"Strong offensive edge (+{off_edge:.1f})")
        elif off_edge < -5:
            score -= 1.5
            notes.append(f"Offensive mismatch ({off_edge:.1f})")

    if def_rating and opp_off_rating:
        def_edge = opp_off_rating - def_rating
        if def_edge < -5:
            score += 1.5
            notes.append("Strong defensive advantage")
        elif def_edge > 5:
            score -= 1.5
            notes.append("Defensive concern")

    return max(0, min(10, score)), "; ".join(notes) if notes else "Neutral matchup"


def check_upset_criteria(game_data: dict) -> tuple:
    """Check the 6 upset criteria. Returns (count_met, details)."""
    criteria = []
    count = 0

    underdog = game_data.get("underdog", {})
    favorite = game_data.get("favorite", {})

    # 1. Underdog just won an upset (tournament momentum)
    if underdog.get("tournament_upset_last_round"):
        count += 1
        criteria.append("Tournament momentum — won upset last round")

    # 2. Underdog won regular season series
    h2h = underdog.get("h2h_record", "")
    if h2h:
        try:
            w, l = map(int, h2h.split("-"))
            if w > l:
                count += 1
                criteria.append(f"Won season series {h2h}")
        except (ValueError, IndexError):
            pass

    # 3. Favorite has key injuries
    if favorite.get("production_lost_pct", 0) > 0.05:
        count += 1
        criteria.append(f"Favorite missing {favorite.get('production_lost_pct', 0):.0%} production")

    # 4. Spread is 7 points or less
    spread = abs(game_data.get("spread", 0))
    if 0 < spread <= 7:
        count += 1
        criteria.append(f"Spread only {spread} points — close game expected")

    # 5. Underdog on 3+ win streak
    streak = underdog.get("streak", "")
    if streak.startswith("W"):
        try:
            if int(streak[1:]) >= 3:
                count += 1
                criteria.append(f"Underdog on {streak} streak")
        except (ValueError, IndexError):
            pass

    # 6. Favorite on B2B or end of road trip
    if favorite.get("is_b2b") or favorite.get("is_end_road_trip"):
        count += 1
        reason = []
        if favorite.get("is_b2b"):
            reason.append("back-to-back")
        if favorite.get("is_end_road_trip"):
            reason.append("end of road trip")
        criteria.append(f"Favorite on {' + '.join(reason)}")

    return count, criteria


def analyze_game(game: dict, sport: str, injuries: dict = None,
                 odds_data: dict = None) -> dict:
    """Full analysis of a single game. Returns comprehensive report."""
    home = game.get("home_team", {})
    away = game.get("away_team", {})

    # Determine favorite/underdog from odds or default
    home_odds = game.get("moneyline_home", 0)
    away_odds = game.get("moneyline_away", 0)

    # Try to get odds from odds_data if available
    if odds_data:
        game_key = f"{away.get('name', '')} @ {home.get('name', '')}"
        if game_key in odds_data:
            home_odds = odds_data[game_key].get("home_odds", home_odds) or home_odds
            away_odds = odds_data[game_key].get("away_odds", away_odds) or away_odds

    if home_odds and away_odds:
        if home_odds < away_odds:
            fav, dog = home, away
            fav_odds, dog_odds = home_odds, away_odds
            fav_is_home = True
        else:
            fav, dog = away, home
            fav_odds, dog_odds = away_odds, home_odds
            fav_is_home = False
    else:
        return {"recommendation": "SKIP", "reason": "No odds available"}

    # Get injury info
    fav_injuries = (injuries or {}).get(fav.get("name", ""), [])
    dog_injuries = (injuries or {}).get(dog.get("name", ""), [])

    # Score all dimensions for the FAVORITE
    scores = {}
    notes = {}

    s, n = score_line_value(fav_odds)
    scores["line_value"], notes["line_value"] = s, n

    s, n = score_form_momentum(
        fav.get("last_5", ""), fav.get("streak", ""), fav.get("avg_margin", 0)
    )
    scores["form_momentum"], notes["form_momentum"] = s, n

    fav_prod_lost = fav.get("production_lost_pct", 0)
    fav_key_out = fav.get("key_players_out", [])
    s, n = score_injury_impact(fav_prod_lost, fav_key_out)
    scores["injury_impact"], notes["injury_impact"] = s, n

    s, n = score_home_venue(fav_is_home, game.get("is_neutral", False), sport)
    scores["home_venue"], notes["home_venue"] = s, n

    s, n = score_rest_fatigue(
        fav.get("rest_days", 1), fav.get("is_b2b", False),
        fav.get("is_end_road_trip", False)
    )
    scores["rest_fatigue"], notes["rest_fatigue"] = s, n

    s, n = score_historical_h2h(fav.get("h2h_record", ""))
    scores["historical_h2h"], notes["historical_h2h"] = s, n

    is_tourney = sport == "ncaab" or game.get("is_tournament", False)
    s, n = score_psychological(
        sport, is_elimination=game.get("is_elimination", False),
        is_tournament=is_tourney,
        seed=fav.get("seed", 0), opponent_seed=dog.get("seed", 0)
    )
    scores["psychological"], notes["psychological"] = s, n

    s, n = score_matchup_quality(
        fav.get("off_rating", 0), fav.get("def_rating", 0),
        dog.get("off_rating", 0), dog.get("def_rating", 0)
    )
    scores["matchup_quality"], notes["matchup_quality"] = s, n

    # Composite weighted score (0-100)
    composite = sum(
        scores[dim] * DIMENSION_WEIGHTS[dim] * 10
        for dim in DIMENSION_WEIGHTS
    )

    # Determine recommendation
    if "EXCLUDE" in notes.get("injury_impact", ""):
        recommendation = "EXCLUDE"
        tier = "excluded"
    elif fav_odds > -200:
        recommendation = "EXCLUDE"
        tier = "excluded"
    elif fav_odds < -2000:
        recommendation = "EXCLUDE"
        tier = "dead_weight"
    elif composite >= 70:
        recommendation = "INCLUDE"
        tier = "anchor" if fav_odds <= -400 else "juice"
    elif composite >= 55:
        recommendation = "INCLUDE"
        tier = "juice" if fav_odds <= -300 else "moderate"
    elif composite >= 40:
        recommendation = "BORDERLINE"
        tier = "tier2"
    else:
        recommendation = "EXCLUDE"
        tier = "flagged"

    # Check upset criteria for the underdog
    upset_data = {
        "underdog": dog,
        "favorite": {**fav, "production_lost_pct": fav_prod_lost, "is_b2b": fav.get("is_b2b")},
        "spread": game.get("spread", 0),
    }
    upset_count, upset_details = check_upset_criteria(upset_data)

    return {
        "game": game.get("name", f"{away.get('name', '?')} @ {home.get('name', '?')}"),
        "sport": sport,
        "favorite": fav.get("name", ""),
        "favorite_odds": fav_odds,
        "underdog": dog.get("name", ""),
        "underdog_odds": dog_odds,
        "favorite_is_home": fav_is_home,
        "composite_score": round(composite, 1),
        "recommendation": recommendation,
        "suggested_tier": tier,
        "dimension_scores": scores,
        "dimension_notes": notes,
        "upset_criteria_met": upset_count,
        "upset_criteria_details": upset_details,
        "venue": game.get("venue", ""),
        "start_time": game.get("date", ""),
    }


def analyze_all_games(all_data: dict) -> dict:
    """Run analysis on every game across all sports.
    Returns categorized results."""
    results = {
        "juice_pool": [],       # recommended legs for parlays
        "upset_pool": [],       # upset candidates (2+ criteria)
        "excluded": [],         # excluded games with reasons
        "borderline": [],       # could go either way
        "all_analyses": [],     # every game analyzed
    }

    for sport, sport_data in all_data.items():
        for game in sport_data.get("games", []):
            analysis = analyze_game(
                game, sport,
                injuries=sport_data.get("injuries", {}),
                odds_data=sport_data.get("odds", {})
            )

            if analysis.get("recommendation") == "SKIP":
                continue

            results["all_analyses"].append(analysis)

            if analysis["recommendation"] == "INCLUDE":
                results["juice_pool"].append(analysis)
            elif analysis["recommendation"] == "EXCLUDE":
                results["excluded"].append(analysis)
            elif analysis["recommendation"] == "BORDERLINE":
                results["borderline"].append(analysis)

            if analysis["upset_criteria_met"] >= 2:
                results["upset_pool"].append(analysis)

    # Sort juice pool by composite score (best first)
    results["juice_pool"].sort(key=lambda x: x["composite_score"], reverse=True)
    results["upset_pool"].sort(key=lambda x: x["upset_criteria_met"], reverse=True)

    return results
