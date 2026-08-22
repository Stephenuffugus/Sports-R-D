#!/usr/bin/env python3
"""
SharpStack Scanner — Master Entry Point
Pulls live data, runs analysis, generates optimized parlays.

Usage:
    python scanner.py              # Full scan + deployment
    python scanner.py --data-only  # Just pull and display data
    python scanner.py --analyze    # Pull data + analyze, no deployment
"""
import sys
import json
from datetime import datetime

from data_engine import pull_all_today
from analysis_engine import analyze_all_games
from parlay_builder import build_deployment, print_deployment, save_deployment


def run_scanner(mode: str = "full"):
    print("=" * 70)
    print(f"SHARPSTACK SCANNER — {datetime.now().strftime('%B %d, %Y %I:%M %p')}")
    print("=" * 70)

    # Step 1: Pull all live data
    print("\n[STEP 1] Pulling live data across all sports...")
    all_data = pull_all_today()

    # Summary
    print("\n" + "-" * 50)
    print("DATA PULL SUMMARY")
    print("-" * 50)
    total_games = 0
    for sport, sdata in all_data.items():
        n = len(sdata["games"])
        total_games += n
        if n > 0:
            print(f"  {sport:12} | {n:2} games | "
                  f"{len(sdata['injuries']):2} injury reports | "
                  f"{len(sdata['odds']):2} odds entries")
    print(f"  {'TOTAL':12} | {total_games:2} games")

    if mode == "data-only":
        # Print all games
        for sport, sdata in all_data.items():
            if sdata["games"]:
                print(f"\n{'='*50}")
                print(f"{sport.upper()} GAMES")
                print(f"{'='*50}")
                for g in sdata["games"]:
                    home = g.get("home_team", {})
                    away = g.get("away_team", {})
                    print(f"  {away.get('name', '?'):25} @ {home.get('name', '?'):25} "
                          f"| {home.get('record', '?')} vs {away.get('record', '?')}")
        return all_data

    # Step 2: Analyze all games
    print("\n[STEP 2] Running multi-dimensional analysis...")
    results = analyze_all_games(all_data)

    print(f"\n  Juice pool: {len(results['juice_pool'])} legs")
    print(f"  Upset candidates: {len(results['upset_pool'])} games")
    print(f"  Excluded: {len(results['excluded'])} games")
    print(f"  Borderline: {len(results['borderline'])} games")

    # Print detailed analysis
    print("\n" + "=" * 70)
    print("JUICE POOL — Recommended Legs (sorted by confidence)")
    print("=" * 70)
    for a in results["juice_pool"]:
        print(f"\n  {a['favorite']:25} ({a['sport']:5}) {a['favorite_odds']:+5d} "
              f"| Score: {a['composite_score']}/100 | Tier: {a['suggested_tier']}")
        print(f"    vs {a['underdog']}")
        for dim, note in a["dimension_notes"].items():
            score = a["dimension_scores"][dim]
            bar = "█" * int(score)
            print(f"    {dim:18} {bar:10} {score:.1f}/10 — {note}")

    if results["upset_pool"]:
        print("\n" + "=" * 70)
        print("UPSET CANDIDATES (2+ criteria met)")
        print("=" * 70)
        for a in results["upset_pool"]:
            print(f"\n  {a['underdog']:25} ({a['sport']:5}) {a['underdog_odds']:+5d} "
                  f"| Criteria: {a['upset_criteria_met']}/6")
            print(f"    vs {a['favorite']} ({a['favorite_odds']:+d})")
            for detail in a["upset_criteria_details"]:
                print(f"    ✓ {detail}")

    if results["excluded"]:
        print("\n" + "=" * 70)
        print("EXCLUDED GAMES")
        print("=" * 70)
        for a in results["excluded"]:
            print(f"  {a.get('favorite', a.get('game', '?')):25} {a.get('favorite_odds', '?'):>6} "
                  f"| Score: {a.get('composite_score', 'N/A')} | Reason: {a.get('suggested_tier', 'N/A')}")

    if mode == "analyze":
        return results

    # Step 3: Build deployment
    if len(results["juice_pool"]) < 4:
        print("\n⚠ NOT ENOUGH JUICE LEGS FOR DEPLOYMENT")
        print(f"  Need at least 4, found {len(results['juice_pool'])}")
        print("  Recommendation: HOLD — do not deploy today")
        return results

    print("\n[STEP 3] Building optimized parlay deployment...")
    deployment = build_deployment(results)
    print_deployment(deployment)

    # Save
    date_str = datetime.now().strftime("%Y%m%d_%H%M")
    filepath = f"deploy_cards/deployment_{date_str}.json"
    save_deployment(deployment, filepath)

    return deployment


if __name__ == "__main__":
    mode = "full"
    if "--data-only" in sys.argv:
        mode = "data-only"
    elif "--analyze" in sys.argv:
        mode = "analyze"

    run_scanner(mode)
