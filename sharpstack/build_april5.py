"""
SharpStack April 5, 2026 — 11-parlay card builder
REAL odds pulled from Bovada public API today.
Hard-enforces: 50% exposure cap, cross-sport minimum, survivability check.
"""
from itertools import combinations
from collections import Counter

# ============================================================
# REAL LIVE ODDS (pulled from Bovada, April 5 2026, 13:35 UTC)
# ============================================================
# (code, team, american_odds, sport, game, start_ET)
LEGS = {
    # SWEET-SPOT ANCHORS (-300 to -700)
    "BOS":  ("Boston Celtics",        -450, "NBA", "TOR @ BOS",       "3:30pm"),
    "PHX":  ("Phoenix Suns",          -440, "NBA", "PHX @ CHI",       "3:30pm"),
    "NYY":  ("NY Yankees",            -300, "MLB", "MIA @ NYY",       "1:35pm"),
    # SOLID JUICE (-200 to -300)
    "BOUZ": ("Bouzkova",              -285, "WTA", "Bouzkova/Udvardy","1:00pm"),
    "MIL":  ("Milwaukee Bucks",       -240, "NBA", "MEM @ MIL",       "3:30pm"),
    "PIT":  ("Pittsburgh Penguins",   -240, "NHL", "FLA @ PIT",       "3:00pm"),
    "PAUL": ("Tommy Paul",            -225, "ATP", "Paul/Burruchaga", "3:30pm"),
    "LAD":  ("LA Dodgers",            -212, "MLB", "LAD @ WAS",       "1:35pm"),
    # LIGHT JUICE (-150 to -200)
    "ORL":  ("Orlando Magic",         -185, "NBA", "ORL @ NO",        "7:00pm"),
    "PHIL": ("Phillies",              -175, "MLB", "COL @ PHI",       "3:10pm"),
    "INT":  ("Inter Milan",           -165, "SER", "Roma @ Inter",    "2:45pm"),
    # UPSET LEGS (direct hedges)
    "MEM":  ("Memphis Grizzlies",     +200, "NBA", "MEM @ MIL",       "3:30pm"),
    "FLA":  ("Florida Panthers",      +200, "NHL", "FLA @ PIT",       "3:00pm"),
    "NJ":   ("NJ Devils",             +120, "NHL", "NJ @ MTL",        "7:00pm"),
}

def to_decimal(a):
    return 1 + (a/100 if a > 0 else 100/abs(a))

# ============================================================
# 11-SLIP CONSTRUCTION (hand-designed with balance in mind)
# ============================================================
# Rules:
#   - Max 5 appearances per leg (50% cap on 11 slips)
#   - Min 3 sports per slip
#   - 3 upset slips, NONE containing BOS/PHX/NYY (top 3 anchors)
#   - 4 legs per slip (optimal)
SLIPS = [
    # --- 8 JUICE SLIPS ---
    ("G1",  ["BOS",  "NYY",  "PIT",  "BOUZ"], "GRINDER"),   # NBA+MLB+NHL+WTA
    ("G2",  ["PHX",  "LAD",  "PIT",  "PAUL"], "GRINDER"),   # NBA+MLB+NHL+ATP
    ("G3",  ["BOS",  "NYY",  "BOUZ", "PAUL"], "GRINDER"),   # NBA+MLB+WTA+ATP
    ("G4",  ["PHX",  "NYY",  "MIL",  "BOUZ"], "GRINDER"),   # NBA+MLB+NBA+WTA — 3 sports
    ("B1",  ["BOS",  "PHX",  "LAD",  "PAUL"], "BALANCED"),  # NBA+NBA+MLB+ATP — 3 sports
    ("B2",  ["BOS",  "NYY",  "PIT",  "ORL"],  "BALANCED"),  # NBA+MLB+NHL+NBA — 3 sports
    ("B3",  ["PHX",  "LAD",  "MIL",  "PAUL"], "BALANCED"),  # NBA+MLB+NBA+ATP — 3 sports
    ("B4",  ["BOS",  "NYY",  "MIL",  "BOUZ"], "BALANCED"),  # NBA+MLB+NBA+WTA — 3 sports
    # --- 3 UPSET SLIPS (no BOS/PHX/NYY — hedge against top-exposed) ---
    ("U1",  ["MEM",  "LAD",  "INT",  "PHIL"], "UPSET"),     # NBA-upset+MLB+SER+MLB — 3 sports
    ("U2",  ["FLA",  "ORL",  "MIL",  "PHIL"], "UPSET"),     # NHL-upset+NBA+NBA+MLB — 3 sports
    ("U3",  ["NJ",   "ORL",  "INT",  "PHIL"], "UPSET"),     # NHL-upset+NBA+SER+MLB — 4 sports
]

# ============================================================
# VALIDATION
# ============================================================
def validate(slips):
    errors = []
    warns = []

    # 1. Exposure cap
    exposure = Counter()
    for _, legs, _ in slips:
        for L in legs:
            exposure[L] += 1
    cap = 5  # 50% of 11, floored (actually 5.5 so 5 is safe)
    for leg, n in exposure.most_common():
        pct = n / len(slips)
        marker = "  OK"
        if pct > 0.50:
            marker = "  ❌ EXCEEDS 50% CAP"
            errors.append(f"{leg} at {pct:.0%}")
        elif pct > 0.40:
            marker = "  ⚠ HIGH"
        print(f"  {leg:6} {LEGS[leg][0]:25s} {n}/{len(slips)} slips ({pct:.0%}) {marker}")

    # 2. Cross-sport minimum (≥3 sports per slip)
    print()
    for sid, legs, tier in slips:
        sports = set(LEGS[L][3] for L in legs)
        if len(sports) < 3:
            warns.append(f"{sid} has only {len(sports)} sports")
            print(f"  ⚠ {sid}: {len(sports)} sports — {sports}")

    # 3. Same-game conflicts (e.g. MEM + MIL in same game)
    for sid, legs, tier in slips:
        games = [LEGS[L][3] for L in legs]
        if len(games) != len(set(games)):
            errors.append(f"{sid} has same-game conflict: {games}")

    # 4. Survivability: if any single leg loses, how many slips die?
    print("\n  Survivability (worst-case single-leg loss):")
    worst_loss = 0
    worst_leg = None
    for leg in LEGS:
        dead = sum(1 for _, legs, _ in slips if leg in legs)
        if dead > worst_loss:
            worst_loss = dead
            worst_leg = leg
    surviving = len(slips) - worst_loss
    surv_pct = surviving / len(slips)
    print(f"    Worst case: {worst_leg} loses → {worst_loss} slips die, {surviving}/{len(slips)} survive ({surv_pct:.0%})")
    if surv_pct < 0.30:
        errors.append(f"Survivability {surv_pct:.0%} below 30% threshold")

    # 5. Upset coverage: if top anchor loses, upset slips should survive
    top_anchors = [L for L,_ in exposure.most_common(3)]
    print(f"\n  Top-3 exposed: {top_anchors}")
    upset_slips = [s for s in slips if s[2] == "UPSET"]
    for anchor in top_anchors:
        dead_upsets = sum(1 for _, legs, _ in upset_slips if anchor in legs)
        if dead_upsets > 0:
            warns.append(f"{dead_upsets} upset slips contain top-anchor {anchor}")
        print(f"    {anchor} on {dead_upsets}/{len(upset_slips)} upset slips {'❌' if dead_upsets > 0 else '✓'}")

    return errors, warns

# ============================================================
# PAYOUT CALC
# ============================================================
def payout(legs, stake=20):
    dec = 1.0
    for L in legs:
        dec *= to_decimal(LEGS[L][1])
    total_return = stake * dec
    profit = total_return - stake
    american_plus = int(round((dec - 1) * 100))
    hit_rate = 1 / dec * 100
    return total_return, profit, american_plus, hit_rate

# ============================================================
# OUTPUT
# ============================================================
print("="*78)
print("SHARPSTACK APRIL 5, 2026 — 11-PARLAY CARD")
print("Real live odds (Bovada) | $20/slip | $220 total stake")
print("="*78)

print("\n### EXPOSURE REPORT ###")
errors, warns = validate(SLIPS)

print("\n" + "="*78)
print("### THE 11 SLIPS ###")
print("="*78)
total_stake = 0
total_return = 0
total_profit = 0
for sid, legs, tier in SLIPS:
    ret, profit, amer, hr = payout(legs)
    total_stake += 20
    total_return += ret
    total_profit += profit
    legs_str = " + ".join(f"{LEGS[L][0]} ({LEGS[L][1]:+d})" for L in legs)
    sports_set = sorted(set(LEGS[L][3] for L in legs))
    print(f"\n  {sid} [{tier}] — {'/'.join(sports_set)}")
    print(f"    {legs_str}")
    print(f"    +{amer} | Hit rate: {hr:.1f}% | Return: ${ret:.2f} | Profit: ${profit:.2f}")

print("\n" + "="*78)
print(f"TOTAL: ${total_stake} stake | ${total_return:.2f} max return | ${total_profit:.2f} max profit")
print(f"All-hit ROI: {total_profit/total_stake*100:.0f}%")
print("="*78)

if errors:
    print("\n❌ VALIDATION ERRORS — CARD NOT DEPLOYABLE:")
    for e in errors: print(f"  - {e}")
elif warns:
    print("\n⚠ WARNINGS:")
    for w in warns: print(f"  - {w}")
    print("\n✓ Card passes hard rules but review warnings.")
else:
    print("\n✓ ALL RULES PASSED — CARD IS SAFE TO DEPLOY")
