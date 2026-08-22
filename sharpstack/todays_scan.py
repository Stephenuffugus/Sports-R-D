#!/usr/bin/env python3
"""
SharpStack — March 27, 2026 LIVE SCAN
Complete analysis with real odds data from web research.
"""
import json
from math_engine import (
    american_to_decimal, american_to_implied_prob, calc_true_prob_with_vig_removal,
    calc_parlay_decimal, calc_parlay_american, calc_parlay_prob,
    calc_payout, calc_ev, score_leg_value,
    check_exposure, check_uniqueness, generate_parlay_combinations, rank_parlays
)
from config import EXPOSURE_LIMITS, STAKE_PER_PARLAY

# ============================================================
# TODAY'S COMPLETE ODDS — March 27, 2026
# Sources: FanDuel, DraftKings, FOX Sports, Covers.com
# ============================================================

TODAYS_GAMES = {
    # === NBA (10 games) ===
    "NBA": [
        {
            "home": "Indiana Pacers", "away": "LA Clippers",
            "home_odds": 315, "away_odds": -400,
            "spread": -9.5, "total": 238.5,
            "home_record": "16-57", "away_record": "37-36",
            "home_home_rec": "10-26", "away_road_rec": "16-21",
            "notes": ["Pacers worst record in NBA", "Clippers without Zubac (fracture)"],
            "fav": "LA Clippers", "fav_odds": -400, "dog": "Indiana Pacers", "dog_odds": 315,
            "fav_is_home": False,
            "fav_injuries": ["Ivica Zubac - Out (fracture)", "Tyrese Haliburton - Out (surgery)"],
            "dog_injuries": ["Obi Toppin - DTD", "Aaron Nesmith - DTD"],
            "fav_production_lost": 0.08,  # Zubac matters but Clippers deep
            "fav_last5": "3-2", "dog_last5": "1-4",
            "fav_streak": "W1", "dog_streak": "L3",
            "sport": "nba",
        },
        {
            "home": "Boston Celtics", "away": "Atlanta Hawks",
            "home_odds": -210, "away_odds": 176,
            "spread": -5, "total": 226.5,
            "home_record": "48-24", "away_record": "41-32",
            "notes": ["Celtics: Jaylen Brown DTD, Derrick White DTD", "Hawks solid road record 20-16"],
            "fav": "Boston Celtics", "fav_odds": -210, "dog": "Atlanta Hawks", "dog_odds": 176,
            "fav_is_home": True,
            "fav_injuries": ["Jaylen Brown - DTD (soreness)", "Derrick White - DTD (bruise)", "Nikola Vucevic - Out (surgery)"],
            "dog_injuries": [],
            "fav_production_lost": 0.12,  # Brown + White DTD is significant
            "fav_last5": "3-2", "dog_last5": "3-2",
            "fav_streak": "W1", "dog_streak": "W2",
            "sport": "nba",
        },
        {
            "home": "Cleveland Cavaliers", "away": "Miami Heat",
            "home_odds": -205, "away_odds": 172,
            "spread": -5.5, "total": 242.5,
            "home_record": "45-28", "away_record": "39-34",
            "notes": ["Cavs missing Jarrett Allen, Jaylon Tyson, Dean Wade", "Heat without VanVleet + Adams (surgery)"],
            "fav": "Cleveland Cavaliers", "fav_odds": -205, "dog": "Miami Heat", "dog_odds": 172,
            "fav_is_home": True,
            "fav_injuries": ["Jarrett Allen - Out (tendinitis)", "Jaylon Tyson - Out (bruise)", "Dean Wade - Out (sprain)"],
            "dog_injuries": ["Fred VanVleet - Out (surgery)", "Steven Adams - Out (surgery)"],
            "fav_production_lost": 0.14,  # Allen big loss
            "fav_last5": "3-2", "dog_last5": "2-3",
            "fav_streak": "W1", "dog_streak": "L1",
            "sport": "nba",
        },
        {
            "home": "Memphis Grizzlies", "away": "Houston Rockets",
            "home_odds": 590, "away_odds": -847,
            "spread": -12.5, "total": 226.5,
            "home_record": "24-48", "away_record": "43-29",
            "notes": ["Grizzlies decimated: Ja Morant Out, Zach Edey Out, Jaylen Wells Out",
                       "Rockets on the road but dominant", "HEAVY favorite -847 approaching dead weight"],
            "fav": "Houston Rockets", "fav_odds": -847, "dog": "Memphis Grizzlies", "dog_odds": 590,
            "fav_is_home": False,
            "fav_injuries": [],
            "dog_injuries": ["Ja Morant - Out (sprain)", "Zach Edey - Out (surgery)", "Jaylen Wells - Out (soreness)", "Ty Jerome - Out (sprain)"],
            "fav_production_lost": 0.0,
            "fav_last5": "4-1", "dog_last5": "1-4",
            "fav_streak": "W3", "dog_streak": "L4",
            "sport": "nba",
        },
        {
            "home": "Oklahoma City Thunder", "away": "Chicago Bulls",
            "home_odds": -2500, "away_odds": 1200,
            "spread": -19.5, "total": 239.5,
            "home_record": "57-16", "away_record": "29-43",
            "notes": ["DEAD WEIGHT -2500", "Thunder best record in NBA"],
            "fav": "Oklahoma City Thunder", "fav_odds": -2500, "dog": "Chicago Bulls", "dog_odds": 1200,
            "fav_is_home": True,
            "fav_injuries": [],
            "dog_injuries": [],
            "fav_production_lost": 0.0,
            "fav_last5": "5-0", "dog_last5": "1-4",
            "fav_streak": "W7", "dog_streak": "L3",
            "sport": "nba",
        },
        {
            "home": "Toronto Raptors", "away": "New Orleans Pelicans",
            "home_odds": -334, "away_odds": 270,
            "spread": -8.5, "total": 228.5,
            "home_record": "40-32", "away_record": "25-49",
            "notes": ["Raptors solid at home 19-16", "Pelicans worst road record 9-27"],
            "fav": "Toronto Raptors", "fav_odds": -334, "dog": "New Orleans Pelicans", "dog_odds": 270,
            "fav_is_home": True,
            "fav_injuries": [],
            "dog_injuries": [],
            "fav_production_lost": 0.0,
            "fav_last5": "3-2", "dog_last5": "1-4",
            "fav_streak": "W2", "dog_streak": "L3",
            "sport": "nba",
        },
        {
            "home": "Denver Nuggets", "away": "Utah Jazz",
            "home_odds": -2222, "away_odds": 1100,
            "spread": -18.5, "total": 248.5,
            "home_record": "46-28", "away_record": "21-52",
            "notes": ["DEAD WEIGHT -2222", "Nuggets missing MPJ but still dominant at home"],
            "fav": "Denver Nuggets", "fav_odds": -2222, "dog": "Utah Jazz", "dog_odds": 1100,
            "fav_is_home": True,
            "fav_injuries": ["Michael Porter Jr. - Out (strain)", "Danny Wolf - Out (sprain)"],
            "dog_injuries": [],
            "fav_production_lost": 0.10,
            "fav_last5": "4-1", "dog_last5": "0-5",
            "fav_streak": "W3", "dog_streak": "L8",
            "sport": "nba",
        },
        {
            "home": "Golden State Warriors", "away": "Washington Wizards",
            "home_odds": -952, "away_odds": 640,
            "spread": -14.5, "total": 232.5,
            "home_record": "35-38", "away_record": "17-55",
            "notes": ["DEAD WEIGHT -952 + CURRY OUT", "Warriors 6-15 without Curry",
                       "Stephen Curry Out (soreness) since Jan 30", "Al Horford Out",
                       "HARD EXCLUDE per rules: GSW without Curry"],
            "fav": "Golden State Warriors", "fav_odds": -952, "dog": "Washington Wizards", "dog_odds": 640,
            "fav_is_home": True,
            "fav_injuries": ["Stephen Curry - Out (soreness)", "Al Horford - Out (strain)", "Seth Curry - Out (strain)", "Moses Moody - Out (surgery)"],
            "dog_injuries": [],
            "fav_production_lost": 0.25,  # Curry is 25%+ of production
            "fav_last5": "2-3", "dog_last5": "1-4",
            "fav_streak": "L2", "dog_streak": "L4",
            "sport": "nba",
        },
        {
            "home": "Portland Trail Blazers", "away": "Dallas Mavericks",
            "home_odds": -461, "away_odds": 360,
            "spread": -10, "total": 239.5,
            "home_record": "37-37", "away_record": "23-50",
            "notes": ["Blazers at home, decent 20-16 home record",
                       "Mavs missing Kyrie Irving (surgery), Daniel Gafford (sprain), Caleb Martin (strain)",
                       "Mavs terrible road record 9-26"],
            "fav": "Portland Trail Blazers", "fav_odds": -461, "dog": "Dallas Mavericks", "dog_odds": 360,
            "fav_is_home": True,
            "fav_injuries": ["Anfernee Simons - Out (fracture)"],
            "dog_injuries": ["Kyrie Irving - Out (surgery)", "Daniel Gafford - Out (sprain)", "Caleb Martin - Out (strain)", "Dereck Lively II - Out (surgery)"],
            "fav_production_lost": 0.05,
            "fav_last5": "3-2", "dog_last5": "1-4",
            "fav_streak": "W1", "dog_streak": "L3",
            "sport": "nba",
        },
        {
            "home": "Los Angeles Lakers", "away": "Brooklyn Nets",
            "home_odds": -1786, "away_odds": 980,
            "spread": -16.5, "total": 222.5,
            "home_record": "47-26", "away_record": "17-56",
            "notes": ["DEAD WEIGHT -1786", "Lakers dominant, Nets worst in East"],
            "fav": "Los Angeles Lakers", "fav_odds": -1786, "dog": "Brooklyn Nets", "dog_odds": 980,
            "fav_is_home": True,
            "fav_injuries": ["Rui Hachimura - DTD", "Luka Doncic - DTD (soreness)"],
            "dog_injuries": [],
            "fav_production_lost": 0.03,
            "fav_last5": "4-1", "dog_last5": "0-5",
            "fav_streak": "W4", "dog_streak": "L7",
            "sport": "nba",
        },
    ],

    # === NCAAB SWEET 16 (4 games) ===
    "NCAAB": [
        {
            "home": "Duke Blue Devils", "away": "St. John's Red Storm",
            "home_odds": -285, "away_odds": 230,
            "spread": -6.5, "total": 140.5,
            "home_record": "34-2", "away_record": "30-6",
            "notes": ["#1 Duke vs #5 St. John's", "Neutral site: Capital One Arena",
                       "Cameron Boozer 22.4 PPG / 10.3 RPG / 4.2 APG",
                       "Rick Pitino 12-1 all-time in Sweet 16 games — UPSET FACTOR",
                       "Duke lost to St. John's in regular season"],
            "fav": "Duke Blue Devils", "fav_odds": -285, "dog": "St. John's Red Storm", "dog_odds": 230,
            "fav_is_home": False,  # Neutral site
            "is_neutral": True,
            "is_tournament": True,
            "fav_seed": 1, "dog_seed": 5,
            "fav_injuries": ["Liam McNeeley - DTD"],
            "dog_injuries": [],
            "fav_production_lost": 0.04,
            "fav_last5": "5-0", "dog_last5": "4-1",
            "fav_streak": "W12", "dog_streak": "W3",
            "dog_upset_last_round": True,  # St. John's has been on a run
            "dog_h2h": "1-0",  # Beat Duke in regular season
            "sport": "ncaab",
        },
        {
            "home": "Michigan Wolverines", "away": "Alabama Crimson Tide",
            "home_odds": -485, "away_odds": 370,
            "spread": -8.5, "total": 172.5,
            "home_record": "33-3", "away_record": "25-9",
            "notes": ["#1 Michigan vs #4 Alabama", "Neutral site: United Center",
                       "Michigan 33-3 best record in tournament",
                       "Yaxel Lendeborg 14.7 PPG, Elliot Cadeau 5.7 APG",
                       "Alabama high-volume 3pt = boom or bust",
                       "Largest spread in Sweet 16"],
            "fav": "Michigan Wolverines", "fav_odds": -485, "dog": "Alabama Crimson Tide", "dog_odds": 370,
            "fav_is_home": False,  # Neutral
            "is_neutral": True,
            "is_tournament": True,
            "fav_seed": 1, "dog_seed": 4,
            "fav_injuries": [],
            "dog_injuries": [],
            "fav_production_lost": 0.0,
            "fav_last5": "5-0", "dog_last5": "3-2",
            "fav_streak": "W8", "dog_streak": "W2",
            "sport": "ncaab",
        },
        {
            "home": "UConn Huskies", "away": "Michigan State Spartans",
            "home_odds": -125, "away_odds": 105,
            "spread": -1.5, "total": 135.5,
            "home_record": "31-5", "away_record": "27-7",
            "notes": ["#2 UConn vs #3 Michigan State", "Neutral site: Capital One Arena",
                       "COIN FLIP — only 1.5 point spread",
                       "UConn 11 straight tournament wins",
                       "MSU Jeremy Fears Jr 15.3 PPG / 9.4 APG",
                       "Both teams BELOW -200 threshold — EXCLUDE from juice pool",
                       "MSU upset candidate (+105)"],
            "fav": "UConn Huskies", "fav_odds": -125, "dog": "Michigan State Spartans", "dog_odds": 105,
            "fav_is_home": False,
            "is_neutral": True,
            "is_tournament": True,
            "fav_seed": 2, "dog_seed": 3,
            "fav_injuries": [],
            "dog_injuries": [],
            "fav_production_lost": 0.0,
            "fav_last5": "4-1", "dog_last5": "4-1",
            "fav_streak": "W4", "dog_streak": "W3",
            "dog_upset_last_round": False,
            "dog_h2h": "",
            "sport": "ncaab",
        },
        {
            "home": "Iowa State Cyclones", "away": "Tennessee Volunteers",
            "home_odds": -185, "away_odds": 154,
            "spread": -3.5, "total": 139.5,
            "home_record": "29-7", "away_record": "24-11",
            "notes": ["#2 Iowa State vs #6 Tennessee", "Neutral site: United Center",
                       "Iowa State -185 BELOW -200 threshold — EXCLUDE",
                       "Close game expected — 3.5 spread"],
            "fav": "Iowa State Cyclones", "fav_odds": -185, "dog": "Tennessee Volunteers", "dog_odds": 154,
            "fav_is_home": False,
            "is_neutral": True,
            "is_tournament": True,
            "fav_seed": 2, "dog_seed": 6,
            "fav_injuries": [],
            "dog_injuries": [],
            "fav_production_lost": 0.0,
            "fav_last5": "4-1", "dog_last5": "3-2",
            "fav_streak": "W3", "dog_streak": "W2",
            "sport": "ncaab",
        },
    ],
}


def analyze_game_full(game: dict) -> dict:
    """Full multi-dimensional analysis of a single game."""
    fav_odds = game["fav_odds"]
    dog_odds = game["dog_odds"]

    # === DIMENSION SCORES (0-10) ===
    scores = {}
    notes = {}

    # 1. LINE VALUE (20%)
    if fav_odds > -200:
        scores["line_value"] = 1.0
        notes["line_value"] = f"BELOW -200 threshold ({fav_odds}) — EXCLUDE"
    elif -200 >= fav_odds > -300:
        scores["line_value"] = 5.5
        notes["line_value"] = f"Moderate favorite ({fav_odds}) — borderline, less juice"
    elif -300 >= fav_odds > -500:
        scores["line_value"] = 9.0
        notes["line_value"] = f"SWEET SPOT ({fav_odds}) — optimal juice-to-risk"
    elif -500 >= fav_odds > -700:
        scores["line_value"] = 8.0
        notes["line_value"] = f"Strong favorite ({fav_odds}) — good juice leg"
    elif -700 >= fav_odds > -850:
        scores["line_value"] = 5.0
        notes["line_value"] = f"Heavy ({fav_odds}) — approaching dead weight boundary"
    elif -850 >= fav_odds > -2000:
        scores["line_value"] = 2.0
        notes["line_value"] = f"DEAD WEIGHT ZONE ({fav_odds}) — EXCLUDE"
    else:
        scores["line_value"] = 0.0
        notes["line_value"] = f"EXTREME DEAD WEIGHT ({fav_odds}) — hard EXCLUDE"

    # 2. FORM & MOMENTUM (15%)
    fav_l5 = game.get("fav_last5", "")
    fav_streak = game.get("fav_streak", "")
    score = 5.0
    form_notes = []
    if fav_l5:
        try:
            w = int(fav_l5.split("-")[0])
            if w >= 4: score += 2.5; form_notes.append(f"Hot: {fav_l5}")
            elif w >= 3: score += 1.0; form_notes.append(f"Solid: {fav_l5}")
            elif w <= 1: score -= 2.5; form_notes.append(f"Cold: {fav_l5}")
            else: score -= 0.5; form_notes.append(f"Mixed: {fav_l5}")
        except: pass
    if fav_streak:
        try:
            d, c = fav_streak[0], int(fav_streak[1:])
            if d == "W" and c >= 3: score += 2.0; form_notes.append(f"{fav_streak} streak")
            elif d == "W" and c >= 1: score += 0.5
            elif d == "L" and c >= 2: score -= 2.5; form_notes.append(f"{fav_streak} CONCERN")
        except: pass
    scores["form_momentum"] = max(0, min(10, score))
    notes["form_momentum"] = "; ".join(form_notes) if form_notes else "Neutral"

    # 3. INJURY IMPACT (15%)
    prod_lost = game.get("fav_production_lost", 0)
    inj_notes = []
    if prod_lost >= 0.15:
        scores["injury_impact"] = 0.0
        inj_notes.append(f"EXCLUDE: {prod_lost:.0%} production lost")
    elif prod_lost >= 0.10:
        scores["injury_impact"] = 4.0
        inj_notes.append(f"Significant: {prod_lost:.0%} out")
    elif prod_lost >= 0.05:
        scores["injury_impact"] = 7.0
        inj_notes.append(f"Moderate: {prod_lost:.0%} out")
    elif prod_lost > 0:
        scores["injury_impact"] = 8.5
        inj_notes.append(f"Minor: {prod_lost:.0%} out")
    else:
        scores["injury_impact"] = 10.0
        inj_notes.append("Fully healthy")
    if game.get("fav_injuries"):
        inj_notes.append(f"Out: {', '.join(game['fav_injuries'][:3])}")
    notes["injury_impact"] = "; ".join(inj_notes)

    # 4. HOME/VENUE (10%)
    if game.get("is_neutral"):
        scores["home_venue"] = 5.0
        notes["home_venue"] = "Neutral site — no advantage"
    elif game.get("fav_is_home"):
        scores["home_venue"] = 7.5
        notes["home_venue"] = "Home court advantage"
    else:
        scores["home_venue"] = 3.5
        notes["home_venue"] = "On the road"

    # 5. REST & FATIGUE (10%)
    scores["rest_fatigue"] = 6.0
    notes["rest_fatigue"] = "Standard rest"

    # 6. HISTORICAL H2H (10%)
    h2h = game.get("dog_h2h", "")
    if h2h and h2h.startswith("1"):
        scores["historical_h2h"] = 3.5
        notes["historical_h2h"] = f"Underdog owns H2H ({h2h})"
    else:
        scores["historical_h2h"] = 6.0
        notes["historical_h2h"] = "Standard"

    # 7. PSYCHOLOGICAL (10%)
    psych = 5.0
    psych_notes = []
    if game.get("is_tournament"):
        psych += 1.0
        psych_notes.append("Tournament intensity")
        fav_seed = game.get("fav_seed", 0)
        dog_seed = game.get("dog_seed", 0)
        if fav_seed and dog_seed:
            diff = dog_seed - fav_seed
            if diff >= 4:
                psych += 1.5
                psych_notes.append(f"Big seed edge #{fav_seed} vs #{dog_seed}")
            elif diff >= 2:
                psych += 0.5
                psych_notes.append(f"Seed edge #{fav_seed} vs #{dog_seed}")
    scores["psychological"] = min(10, psych)
    notes["psychological"] = "; ".join(psych_notes) if psych_notes else "Neutral"

    # 8. MATCHUP QUALITY (10%)
    scores["matchup_quality"] = 6.0
    notes["matchup_quality"] = "Standard"
    dog_l5 = game.get("dog_last5", "")
    if dog_l5:
        try:
            dw = int(dog_l5.split("-")[0])
            if dw <= 1:
                scores["matchup_quality"] = 8.0
                notes["matchup_quality"] = f"Opponent struggling ({dog_l5})"
        except: pass

    # === COMPOSITE SCORE ===
    weights = {
        "line_value": 0.20, "form_momentum": 0.15, "injury_impact": 0.15,
        "home_venue": 0.10, "rest_fatigue": 0.10, "historical_h2h": 0.10,
        "psychological": 0.10, "matchup_quality": 0.10,
    }
    composite = sum(scores[d] * weights[d] * 10 for d in weights)

    # === DETERMINE RECOMMENDATION ===
    if fav_odds > -200:
        rec = "EXCLUDE"
        tier = "below_threshold"
    elif fav_odds <= -850:
        rec = "EXCLUDE"
        tier = "dead_weight"
    elif prod_lost >= 0.15:
        rec = "EXCLUDE"
        tier = "injury_exclude"
    elif "HARD EXCLUDE" in str(game.get("notes", [])):
        rec = "EXCLUDE"
        tier = "hard_exclude"
    elif composite >= 65:
        rec = "INCLUDE"
        tier = "anchor" if fav_odds <= -400 else "juice"
    elif composite >= 50:
        rec = "INCLUDE"
        tier = "juice" if fav_odds <= -300 else "moderate"
    elif composite >= 40:
        rec = "BORDERLINE"
        tier = "tier2"
    else:
        rec = "EXCLUDE"
        tier = "low_confidence"

    # === UPSET CHECK (for the underdog) ===
    upset_criteria = 0
    upset_details = []
    if game.get("dog_upset_last_round"):
        upset_criteria += 1
        upset_details.append("Tournament momentum from last round")
    if game.get("dog_h2h", "").startswith("1"):
        upset_criteria += 1
        upset_details.append(f"Won season series {game['dog_h2h']}")
    if prod_lost > 0.05:
        upset_criteria += 1
        upset_details.append(f"Favorite missing {prod_lost:.0%} production")
    spread = abs(game.get("spread", 0))
    if 0 < spread <= 7:
        upset_criteria += 1
        upset_details.append(f"Spread only {spread} points")
    dog_streak = game.get("dog_streak", "")
    if dog_streak.startswith("W"):
        try:
            if int(dog_streak[1:]) >= 3:
                upset_criteria += 1
                upset_details.append(f"Underdog on {dog_streak}")
        except: pass

    # True probability (vig removed)
    true_prob = calc_true_prob_with_vig_removal(fav_odds, dog_odds)
    true_dog_prob = 1 - true_prob

    return {
        "game": f"{game['away']} @ {game['home']}",
        "sport": game["sport"],
        "fav": game["fav"],
        "fav_odds": fav_odds,
        "dog": game["dog"],
        "dog_odds": dog_odds,
        "fav_is_home": game.get("fav_is_home", False),
        "spread": game.get("spread", 0),
        "true_prob": round(true_prob, 4),
        "true_dog_prob": round(true_dog_prob, 4),
        "composite_score": round(composite, 1),
        "recommendation": rec,
        "tier": tier,
        "scores": scores,
        "notes_detail": notes,
        "game_notes": game.get("notes", []),
        "upset_criteria": upset_criteria,
        "upset_details": upset_details,
        "fav_record": game.get("home_record") if game.get("fav_is_home") else game.get("away_record"),
        "leg_value": score_leg_value(fav_odds),
    }


def run_full_analysis():
    """Run complete analysis on all today's games."""
    print("=" * 70)
    print("SHARPSTACK FULL ANALYSIS — March 27, 2026")
    print("=" * 70)

    all_results = []
    juice_pool = []
    upset_pool = []
    excluded = []
    borderline = []

    for league, games in TODAYS_GAMES.items():
        print(f"\n{'='*50}")
        print(f"  {league} — {len(games)} games")
        print(f"{'='*50}")

        for game in games:
            result = analyze_game_full(game)
            all_results.append(result)

            if result["recommendation"] == "INCLUDE":
                juice_pool.append(result)
            elif result["recommendation"] == "EXCLUDE":
                excluded.append(result)
            elif result["recommendation"] == "BORDERLINE":
                borderline.append(result)

            if result["upset_criteria"] >= 2:
                upset_pool.append(result)

            # Print analysis
            status = "✓" if result["recommendation"] == "INCLUDE" else "✗" if result["recommendation"] == "EXCLUDE" else "?"
            print(f"\n  {status} {result['fav']:30} {result['fav_odds']:+5d} | "
                  f"Score: {result['composite_score']:5.1f}/100 | "
                  f"True prob: {result['true_prob']:.1%} | "
                  f"Tier: {result['tier']}")
            print(f"    vs {result['dog']} ({result['dog_odds']:+d})")
            for dim, score in result["scores"].items():
                bar = "█" * int(score)
                detail = result["notes_detail"][dim]
                print(f"    {dim:18} {bar:10} {score:4.1f}/10 — {detail}")

            if result["game_notes"]:
                for note in result["game_notes"]:
                    print(f"    📌 {note}")

            if result["upset_criteria"] >= 2:
                print(f"    🎯 UPSET CANDIDATE: {result['upset_criteria']}/6 criteria met")
                for d in result["upset_details"]:
                    print(f"       ✓ {d}")

    # Sort
    juice_pool.sort(key=lambda x: x["composite_score"], reverse=True)

    # === SUMMARY ===
    print("\n" + "=" * 70)
    print("ANALYSIS SUMMARY")
    print("=" * 70)

    print(f"\n  Total games analyzed: {len(all_results)}")
    print(f"  JUICE POOL (recommended): {len(juice_pool)}")
    print(f"  UPSET CANDIDATES: {len(upset_pool)}")
    print(f"  BORDERLINE: {len(borderline)}")
    print(f"  EXCLUDED: {len(excluded)}")

    print("\n" + "-" * 50)
    print("JUICE POOL — Ranked by Confidence")
    print("-" * 50)
    for i, r in enumerate(juice_pool, 1):
        dec = american_to_decimal(r["fav_odds"])
        prob = american_to_implied_prob(r["fav_odds"])
        val = r["leg_value"]
        print(f"  {i}. {r['fav']:30} ({r['sport']:5}) {r['fav_odds']:+5d} | "
              f"Score: {r['composite_score']:5.1f} | True: {r['true_prob']:.1%} | "
              f"Mult: {dec:.3f}x | {'SWEET SPOT' if val['sweet_spot'] else 'Juice' if val['juice_efficient'] else 'Moderate'}")

    if upset_pool:
        print("\n" + "-" * 50)
        print("UPSET POOL — Candidates for Counter-Parlays")
        print("-" * 50)
        for r in upset_pool:
            print(f"  {r['dog']:30} ({r['sport']:5}) {r['dog_odds']:+5d} | "
                  f"Criteria: {r['upset_criteria']}/6 | True upset prob: {r['true_dog_prob']:.1%}")
            for d in r["upset_details"]:
                print(f"    ✓ {d}")

    print("\n" + "-" * 50)
    print("EXCLUDED — With Reasons")
    print("-" * 50)
    for r in excluded:
        print(f"  ✗ {r['fav']:30} {r['fav_odds']:+5d} | Reason: {r['tier']}")

    return {
        "juice_pool": juice_pool,
        "upset_pool": upset_pool,
        "excluded": excluded,
        "borderline": borderline,
        "all_results": all_results,
    }


def build_optimal_parlays(results: dict):
    """Build optimized parlay deployment from analysis results."""
    juice_pool = results["juice_pool"]
    upset_pool = results["upset_pool"]

    print("\n" + "=" * 70)
    print("PARLAY CONSTRUCTION")
    print("=" * 70)

    # Build legs
    juice_legs = []
    for r in juice_pool:
        juice_legs.append({
            "team": r["fav"],
            "opponent": r["dog"],
            "sport": r["sport"],
            "odds": r["fav_odds"],
            "tier": r["tier"],
            "confidence": r["composite_score"] / 100,
            "true_prob": r["true_prob"],
        })

    upset_legs = []
    for r in upset_pool:
        upset_legs.append({
            "team": r["dog"],
            "opponent": r["fav"],
            "sport": r["sport"],
            "odds": r["dog_odds"],
            "tier": "upset",
            "confidence": r["upset_criteria"] / 6,
            "true_prob": r["true_dog_prob"],
            "criteria_met": r["upset_criteria"],
        })

    print(f"\n  Available juice legs: {len(juice_legs)}")
    for l in juice_legs:
        print(f"    {l['team']:30} ({l['sport']:5}) {l['odds']:+5d} [{l['tier']:8}] conf: {l['confidence']:.2f}")

    print(f"\n  Available upset legs: {len(upset_legs)}")
    for l in upset_legs:
        print(f"    {l['team']:30} ({l['sport']:5}) {l['odds']:+5d} criteria: {l['criteria_met']}/6")

    if len(juice_legs) < 4:
        print("\n  ⚠ NOT ENOUGH JUICE LEGS — need 4 minimum, HOLD")
        return None

    # === GENERATE ALL VALID COMBOS ===
    # Separate safe (anchor/juice) from moderate/tier2
    safe_legs = [l for l in juice_legs if l["tier"] in ("anchor", "juice")]
    moderate_legs = [l for l in juice_legs if l["tier"] in ("moderate", "tier2")]

    all_parlays = []
    parlay_id = 0

    # --- GRINDER PARLAYS (40%) ---
    print("\n  Building GRINDER parlays (safe legs only)...")
    for size in (5, 4):
        for combo in generate_parlay_combinations(safe_legs, size, size):
            teams = [l["team"] for l in combo]
            if len(teams) != len(set(teams)):
                continue
            # Check for same-game conflicts (can't bet both sides)
            opponents = [l.get("opponent", "") for l in combo]
            if any(t in opponents for t in teams):
                continue

            sports = set(l["sport"] for l in combo)
            prob = calc_parlay_prob(combo)
            dec = calc_parlay_decimal(combo)
            amer = calc_parlay_american(combo)
            payout_cash = calc_payout(20, combo, is_bonus_bet=False)
            payout_bonus = calc_payout(20, combo, is_bonus_bet=True)
            ev_cash = calc_ev(20, combo, is_bonus_bet=False)
            ev_bonus = calc_ev(20, combo, is_bonus_bet=True)
            avg_conf = sum(l["confidence"] for l in combo) / len(combo)

            # True probability (multiply true probs)
            true_prob = 1.0
            for l in combo:
                true_prob *= l["true_prob"]

            all_parlays.append({
                "tier": "GRINDER",
                "legs": combo,
                "size": len(combo),
                "sports_count": len(sports),
                "sports": list(sports),
                "prob": prob,
                "true_prob": true_prob,
                "decimal": dec,
                "american": amer,
                "payout_cash": payout_cash,
                "payout_bonus": payout_bonus,
                "ev_cash": ev_cash,
                "ev_bonus": ev_bonus,
                "avg_confidence": avg_conf,
            })

    # --- BALANCED PARLAYS (30%) ---
    print("  Building BALANCED parlays (safe + moderate legs)...")
    for mod_leg in moderate_legs:
        for size in (3, 4):
            for safe_combo in generate_parlay_combinations(safe_legs, size, size):
                combo = list(safe_combo) + [mod_leg]
                teams = [l["team"] for l in combo]
                if len(teams) != len(set(teams)):
                    continue
                opponents = [l.get("opponent", "") for l in combo]
                if any(t in opponents for t in teams):
                    continue
                if len(combo) < 4 or len(combo) > 6:
                    continue

                sports = set(l["sport"] for l in combo)
                prob = calc_parlay_prob(combo)
                dec = calc_parlay_decimal(combo)
                amer = calc_parlay_american(combo)
                payout = calc_payout(20, combo, is_bonus_bet=True)
                ev = calc_ev(20, combo, is_bonus_bet=True)
                avg_conf = sum(l["confidence"] for l in combo) / len(combo)
                true_prob = 1.0
                for l in combo:
                    true_prob *= l["true_prob"]

                all_parlays.append({
                    "tier": "BALANCED",
                    "legs": combo,
                    "size": len(combo),
                    "sports_count": len(sports),
                    "sports": list(sports),
                    "prob": prob,
                    "true_prob": true_prob,
                    "decimal": dec,
                    "american": amer,
                    "payout_cash": calc_payout(20, combo, False),
                    "payout_bonus": payout,
                    "ev_cash": calc_ev(20, combo, False),
                    "ev_bonus": ev,
                    "avg_confidence": avg_conf,
                })

    # --- UPSET PARLAYS (20%) ---
    print("  Building UPSET parlays (safe legs + upset pick)...")
    for upset_leg in upset_legs:
        for size in (3, 4):
            for safe_combo in generate_parlay_combinations(safe_legs, size, size):
                combo = list(safe_combo) + [upset_leg]
                teams = [l["team"] for l in combo]
                if len(teams) != len(set(teams)):
                    continue
                opponents = [l.get("opponent", "") for l in combo]
                if any(t in opponents for t in teams):
                    continue
                if len(combo) < 4 or len(combo) > 5:
                    continue

                sports = set(l["sport"] for l in combo)
                prob = calc_parlay_prob(combo)
                dec = calc_parlay_decimal(combo)
                amer = calc_parlay_american(combo)
                payout = calc_payout(20, combo, is_bonus_bet=True)
                ev = calc_ev(20, combo, is_bonus_bet=True)
                avg_conf = sum(l["confidence"] for l in combo) / len(combo)
                true_prob = 1.0
                for l in combo:
                    true_prob *= l["true_prob"]

                all_parlays.append({
                    "tier": "UPSET",
                    "legs": combo,
                    "size": len(combo),
                    "sports_count": len(sports),
                    "sports": list(sports),
                    "prob": prob,
                    "true_prob": true_prob,
                    "decimal": dec,
                    "american": amer,
                    "payout_cash": calc_payout(20, combo, False),
                    "payout_bonus": payout,
                    "ev_cash": calc_ev(20, combo, False),
                    "ev_bonus": ev,
                    "avg_confidence": avg_conf,
                })

    # --- AGGRESSIVE PARLAYS (10%) ---
    print("  Building AGGRESSIVE parlays (5-6 legs)...")
    all_viable = safe_legs + moderate_legs
    for size in (6, 5):
        for combo in generate_parlay_combinations(all_viable[:8], size, size):
            teams = [l["team"] for l in combo]
            if len(teams) != len(set(teams)):
                continue
            opponents = [l.get("opponent", "") for l in combo]
            if any(t in opponents for t in teams):
                continue

            sports = set(l["sport"] for l in combo)
            prob = calc_parlay_prob(combo)
            dec = calc_parlay_decimal(combo)
            amer = calc_parlay_american(combo)
            payout = calc_payout(20, combo, is_bonus_bet=True)
            ev = calc_ev(20, combo, is_bonus_bet=True)
            avg_conf = sum(l["confidence"] for l in combo) / len(combo)
            true_prob = 1.0
            for l in combo:
                true_prob *= l["true_prob"]

            all_parlays.append({
                "tier": "AGGRESSIVE",
                "legs": combo,
                "size": len(combo),
                "sports_count": len(sports),
                "sports": list(sports),
                "prob": prob,
                "true_prob": true_prob,
                "decimal": dec,
                "american": amer,
                "payout_cash": calc_payout(20, combo, False),
                "payout_bonus": payout,
                "ev_cash": calc_ev(20, combo, False),
                "ev_bonus": ev,
                "avg_confidence": avg_conf,
            })

    print(f"\n  Total combinations generated: {len(all_parlays)}")

    # === RANK AND SELECT ===
    # Score each parlay: EV * confidence * cross-sport bonus * true_prob_ratio
    for p in all_parlays:
        sport_bonus = 1.0 + (p["sports_count"] - 1) * 0.15  # 15% bonus per additional sport
        true_edge = p["true_prob"] / max(p["prob"], 0.001)  # edge vs implied
        p["composite_score"] = (
            p["ev_bonus"] * p["avg_confidence"] * sport_bonus * min(true_edge, 1.5)
        )

    # Select best from each tier
    tier_counts = {"GRINDER": 6, "BALANCED": 4, "AGGRESSIVE": 2, "UPSET": 3}
    selected = []

    for tier, count in tier_counts.items():
        tier_parlays = [p for p in all_parlays if p["tier"] == tier]
        tier_parlays.sort(key=lambda x: x["composite_score"], reverse=True)

        seen_combos = set()
        tier_selected = 0
        for p in tier_parlays:
            if tier_selected >= count:
                break
            key = tuple(sorted(l["team"] for l in p["legs"]))
            if key in seen_combos:
                continue

            seen_combos.add(key)
            p["id"] = f"{tier[0]}{tier_selected + 1}"
            selected.append(p)
            tier_selected += 1

    return selected


def print_deployment_card(parlays: list):
    """Print final deployment card."""
    print("\n" + "=" * 70)
    print("SHARPSTACK DEPLOYMENT CARD — March 27, 2026")
    print("=" * 70)

    total_stake = len(parlays) * 20
    print(f"\n  Total parlays: {len(parlays)}")
    print(f"  Stake per parlay: $20")
    print(f"  Total stake: ${total_stake}")
    print(f"  Bankroll: $300")
    print(f"  Risk: {total_stake/300*100:.0f}% of bankroll")

    tier_dist = {}
    for p in parlays:
        tier_dist[p["tier"]] = tier_dist.get(p["tier"], 0) + 1
    print(f"\n  Tier distribution: {tier_dist}")
    for t, c in tier_dist.items():
        print(f"    {t}: {c}/{len(parlays)} = {c/len(parlays):.0%}")

    # Exposure check
    print("\n  --- EXPOSURE CHECK ---")
    leg_counts = {}
    for p in parlays:
        for l in p["legs"]:
            leg_counts[l["team"]] = leg_counts.get(l["team"], 0) + 1
    for team, count in sorted(leg_counts.items(), key=lambda x: -x[1]):
        pct = count / len(parlays)
        print(f"    {team:30} {count:2}/{len(parlays)} = {pct:5.1%}")

    # Uniqueness
    combos = set()
    dupes = False
    for p in parlays:
        key = tuple(sorted(l["team"] for l in p["legs"]))
        if key in combos:
            print(f"    DUPLICATE: {p['id']}")
            dupes = True
        combos.add(key)
    if not dupes:
        print("    All parlays unique ✓")

    # Print each parlay
    total_potential = 0
    total_ev = 0
    for p in parlays:
        is_bonus = p["tier"] != "GRINDER"
        bet_type = "BONUS" if is_bonus else "CASH"
        payout = p["payout_bonus"] if is_bonus else p["payout_cash"]
        ev = p["ev_bonus"] if is_bonus else p["ev_cash"]
        total_potential += payout
        total_ev += ev

        print(f"\n  {p['id']} ({p['tier']}) | {p['size']} legs | {p['sports_count']} sports | "
              f"{p['american']:+d} | Prob: {p['prob']:.1%} | True: {p['true_prob']:.1%}")
        print(f"    $20 {bet_type} -> ${payout:.2f} | EV: ${ev:.2f}")
        for l in p["legs"]:
            conf_bar = "█" * int(l["confidence"] * 10)
            print(f"    {l['team']:30} ({l['sport']:5}) {l['odds']:+5d} [{l['tier']:8}] {conf_bar}")

    print(f"\n  {'='*50}")
    print(f"  TOTALS:")
    print(f"    Total stake: ${total_stake}")
    print(f"    Total potential payout: ${total_potential:.2f}")
    print(f"    Total EV: ${total_ev:.2f}")
    print(f"    Potential ROI: {(total_potential/total_stake - 1)*100:.0f}%")

    # Save to JSON
    deploy = {
        "date": "2026-03-27",
        "generated_by": "SharpStack Scanner v2.0",
        "total_parlays": len(parlays),
        "total_stake": total_stake,
        "total_potential_payout": round(total_potential, 2),
        "total_ev": round(total_ev, 2),
        "tier_distribution": tier_dist,
        "parlays": [{
            "id": p["id"],
            "tier": p["tier"],
            "stake": 20,
            "is_bonus_bet": p["tier"] != "GRINDER",
            "legs": [{
                "team": l["team"],
                "opponent": l.get("opponent", ""),
                "sport": l["sport"],
                "odds": l["odds"],
                "tier": l["tier"],
                "confidence": round(l["confidence"], 3),
            } for l in p["legs"]],
            "decimal_odds": round(p["decimal"], 4),
            "american_odds": p["american"],
            "implied_prob": round(p["prob"], 4),
            "true_prob": round(p["true_prob"], 4),
            "payout": round(p["payout_bonus"] if p["tier"] != "GRINDER" else p["payout_cash"], 2),
            "ev": round(p["ev_bonus"] if p["tier"] != "GRINDER" else p["ev_cash"], 2),
        } for p in parlays],
    }

    with open("deploy_cards/scan_march27.json", "w") as f:
        json.dump(deploy, f, indent=2)
    print(f"\n  Saved to deploy_cards/scan_march27.json")

    return deploy


if __name__ == "__main__":
    results = run_full_analysis()
    parlays = build_optimal_parlays(results)
    if parlays:
        print_deployment_card(parlays)
