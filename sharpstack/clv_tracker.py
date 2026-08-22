"""
SharpStack CLV Tracker
Paper-track picks against closing lines. CLV (closing line value) is the only
reliable test of whether an edge exists — profit over small samples is noise.

Workflow:
  1. When you WOULD place a bet, log it (no money):
       python3 clv_tracker.py add "Guardians ML" -125 --sport mlb --opp +105
  2. Just before the game starts, log the closing line:
       python3 clv_tracker.py close 3 -138 --opp +116
  3. After 100+ picks, read the verdict:
       python3 clv_tracker.py report

If --opp (the other side's odds) is given at both add and close, CLV is
computed on no-vig probabilities — the honest version. Without it, raw
implied probability is used, which slightly overstates CLV.
"""
import argparse
import json
import os
from datetime import datetime

from math_engine import american_to_implied_prob

LOG_PATH = os.path.join(os.path.dirname(__file__), "results", "clv_log.json")

MIN_SAMPLE_FOR_VERDICT = 100


def load_log() -> list:
    if not os.path.exists(LOG_PATH):
        return []
    with open(LOG_PATH) as f:
        return json.load(f)


def save_log(log: list):
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "w") as f:
        json.dump(log, f, indent=2)


def novig_prob(odds: int, opp_odds: int | None) -> float:
    p = american_to_implied_prob(odds)
    if opp_odds is None:
        return p
    q = american_to_implied_prob(opp_odds)
    return p / (p + q)


def cmd_add(args):
    log = load_log()
    pick = {
        "id": (log[-1]["id"] + 1) if log else 1,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "desc": args.desc,
        "sport": args.sport,
        "bet_odds": args.odds,
        "bet_opp": args.opp,
        "close_odds": None,
        "close_opp": None,
        "note": args.note,
    }
    log.append(pick)
    save_log(log)
    print(f"Logged pick #{pick['id']}: {pick['desc']} @ {pick['bet_odds']:+d} ({pick['sport']})")
    print("Remember to log the closing line before game start: "
          f"python3 clv_tracker.py close {pick['id']} <odds>")


def cmd_close(args):
    log = load_log()
    for pick in log:
        if pick["id"] == args.id:
            pick["close_odds"] = args.odds
            pick["close_opp"] = args.opp
            save_log(log)
            clv = pick_clv(pick)
            print(f"Closed pick #{pick['id']}: bet {pick['bet_odds']:+d} -> close {args.odds:+d} "
                  f"| CLV {clv:+.2%}")
            return
    print(f"No pick with id {args.id}")


def pick_clv(pick: dict) -> float:
    """CLV in probability points: close prob - bet prob. Positive = beat the close."""
    p_bet = novig_prob(pick["bet_odds"], pick["bet_opp"])
    p_close = novig_prob(pick["close_odds"], pick["close_opp"])
    return p_close - p_bet


def cmd_list(args):
    log = load_log()
    open_picks = [p for p in log if p["close_odds"] is None]
    if not open_picks:
        print("No open picks.")
    for p in open_picks:
        print(f"#{p['id']} [{p['date']}] {p['desc']} @ {p['bet_odds']:+d} ({p['sport']}) — needs close")


def cmd_report(args):
    log = load_log()
    closed = [p for p in log if p["close_odds"] is not None]
    if not closed:
        print("No closed picks yet. Log picks with `add`, close them with `close`.")
        return

    clvs = [pick_clv(p) for p in closed]
    n = len(clvs)
    mean = sum(clvs) / n
    beat = sum(1 for c in clvs if c > 0)
    sd = (sum((c - mean) ** 2 for c in clvs) / n) ** 0.5 if n > 1 else 0.0

    print(f"CLV report — {n} closed picks ({len(log) - n} still open)")
    print(f"  Mean CLV:        {mean:+.2%} probability points")
    print(f"  Beat the close:  {beat}/{n} ({beat/n:.0%})")
    print(f"  Std dev:         {sd:.2%}")
    print()
    if n < MIN_SAMPLE_FOR_VERDICT:
        print(f"  VERDICT: insufficient data ({n}/{MIN_SAMPLE_FOR_VERDICT}). Keep paper-tracking.")
        print("  No real-money staking until the sample is in. That's the deal.")
    elif mean > 0.01 and beat / n > 0.53:
        print("  VERDICT: possible real edge. Mean CLV >1pt over 100+ picks is meaningful.")
        print("  Next step: quarter-Kelly sizing per consistent-growth rules, singles only.")
    else:
        print("  VERDICT: no demonstrated edge. The market prices your picks as well as you do.")
        print("  Betting real money would pay vig for nothing. Promos and patience only.")


def main():
    ap = argparse.ArgumentParser(description="Paper-track picks vs closing lines.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="log a pick you would have bet")
    a.add_argument("desc", help='e.g. "Guardians ML vs SEA"')
    a.add_argument("odds", type=int, help="american odds at time of pick, e.g. -125")
    a.add_argument("--sport", default="?", help="mlb / soccer / tennis / ...")
    a.add_argument("--opp", type=int, default=None, help="other side's odds (enables no-vig CLV)")
    a.add_argument("--note", default="", help="why you liked it — honesty audit later")
    a.set_defaults(fn=cmd_add)

    c = sub.add_parser("close", help="record the closing line for a pick")
    c.add_argument("id", type=int)
    c.add_argument("odds", type=int, help="closing american odds")
    c.add_argument("--opp", type=int, default=None)
    c.set_defaults(fn=cmd_close)

    l = sub.add_parser("list", help="show picks awaiting a closing line")
    l.set_defaults(fn=cmd_list)

    r = sub.add_parser("report", help="aggregate CLV and the verdict")
    r.set_defaults(fn=cmd_report)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
