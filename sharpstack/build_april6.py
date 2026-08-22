"""
SharpStack April 6, 2026 — Monday Grinder Card
6-parlay deployment | NBA + ATP Monte Carlo | $120 total stake

THIN SLATE — no NHL, MLB, or soccer passes -200 floor.
Built to profit small and protect the bankroll.
"""
from collections import Counter

# ============================================================
# TODAY'S JUICE POOL — verified from ESPN, Dimers, Polymarket,
# TennisTonic, Covers, OddsShark (April 6, 2026)
# ============================================================
LEGS = {
    # NBA — EVENING (place before tennis starts)
    "SAS":  ("San Antonio Spurs",   -400, "NBA", "PHI @ SAS",    "8:00 PM ET"),
    "DEN":  ("Denver Nuggets",      -353, "NBA", "POR @ DEN",    "9:00 PM ET"),
    # ATP MONTE CARLO — MORNING (Round 1, clay)
    "LEH":  ("Jiri Lehecka",       -325, "ATP", "Lehecka/Nava",  "6:10 AM ET"),
    "BER":  ("Zizou Bergs",        -357, "ATP", "Bergs/Mannarino","6:10 AM ET"),
    "FON":  ("Joao Fonseca",       -323, "ATP", "Fonseca/Diallo", "8:00 AM ET"),
    "BAE":  ("Sebastian Baez",     -213, "ATP", "Baez/Wawrinka",  "6:55 AM ET"),
    # OPTIONAL EARLY BIRD (5:00 AM ET placement required)
    "RUB":  ("Andrey Rublev",      -238, "ATP", "Rublev/Borges",  "5:00 AM ET"),
}

def to_decimal(a):
    return 1 + (100 / abs(a)) if a < 0 else 1 + (a / 100)

# ============================================================
# WHAT WE SCANNED AND REJECTED (full transparency)
# ============================================================
REJECTED = {
    # NHL — ALL TOO THIN
    "Lightning @ Sabres":    ("TB -115 / BUF -105", "Pick'em, both 46+ win teams"),
    "Kraken @ Jets":         ("WPG -166", "Below -200 floor"),
    "Blackhawks @ Sharks":   ("~-130", "Two bad teams, too thin"),
    "Predators @ Kings":     ("LAK -135", "Below -200 floor"),
    # MLB — ALL TOO THIN (early season)
    "Astros @ Rockies":      ("HOU -186", "14 pts short of -200"),
    "Braves @ Angels":       ("ATL -175", "Soriano 0.00 ERA for LAA, risky"),
    "Dodgers @ Blue Jays":   ("LAD -149", "Wrobleski starting, Scherzer for TOR"),
    "All other MLB":         ("-105 to -143", "Nothing clears -200"),
    # NBA — WRONG RANGE
    "Cavs @ Grizzlies":      ("CLE -1100", "DEAD WEIGHT — adds 1.09x, useless"),
    "Pistons @ Magic":       ("DET -155", "Below -200 floor"),
    "Knicks @ Hawks":        ("NYK -102 / ATL -118", "Coin flip"),
    # TENNIS — TOO THIN
    "Tsitsipas/Cerundolo":   ("+100/-130", "Near pick'em"),
    "Tiafoe/Atmane":         ("~-127", "56% implied, below -200"),
    "Shapovalov/Blockx":     ("~-110", "Pick'em"),
    "Cobolli/Comesana":      ("-152", "Below -200"),
    # WTA LINZ
    "Galfi/Parks":           ("-200", "Absolute floor, WTA 250 R1 unreliable"),
    "Boulter/Ruse":          ("-152", "Below -200"),
    "Stephens/Maria":        ("-138", "Below -200"),
    # SOCCER
    "All leagues":           ("None", "No EPL/La Liga/Serie A/Bundesliga/MLS on Monday"),
}

# ============================================================
# 6-PARLAY CARD — perfect 50% exposure, all rules pass
# ============================================================
# Design: 6 × 3-leg (NBA anchor + 2 ATP), every leg at 3/6 = 50%
# Cross-sport: each slip has NBA + ATP = 2 sports (meets min 2)
# Survivability: any leg loss kills 3/6, 3/6 survive = 50% (>= 27% threshold)

SLIPS = [
    # Account 1 ($220)
    ("G1", ["SAS", "LEH", "FON"], "GRINDER"),
    ("G2", ["SAS", "BER", "BAE"], "GRINDER"),
    ("G3", ["SAS", "LEH", "BER"], "GRINDER"),
    # Account 2 ($350)
    ("G4", ["DEN", "FON", "BAE"], "GRINDER"),
    ("G5", ["DEN", "LEH", "BAE"], "GRINDER"),
    ("G6", ["DEN", "FON", "BER"], "GRINDER"),
]

STAKE = 20  # per slip

# ============================================================
# VALIDATION — run every rule
# ============================================================
def validate():
    errors = []
    warns = []
    N = len(SLIPS)

    print("=" * 70)
    print("SHARPSTACK APRIL 6, 2026 — RULE ENFORCER")
    print("=" * 70)

    # 1. Odds floor check
    print("\n### ODDS FLOOR CHECK (-200 minimum) ###")
    for code, (team, odds, sport, game, time) in LEGS.items():
        if odds > -200:
            errors.append(f"[-200 FLOOR] {code} ({team}) at {odds:+d}")
            print(f"  ❌ {code:4} {team:25s} {odds:+5d} — BELOW FLOOR")
        elif odds < -2000:
            errors.append(f"[DEAD WEIGHT] {code} ({team}) at {odds:+d}")
            print(f"  ❌ {code:4} {team:25s} {odds:+5d} — DEAD WEIGHT")
        else:
            zone = "SWEET" if -700 <= odds <= -300 else "MODERATE"
            print(f"  ✓  {code:4} {team:25s} {odds:+5d} [{zone}]")

    # 2. Exposure check
    print("\n### EXPOSURE REPORT (max 50%) ###")
    exposure = Counter()
    for sid, legs, tier in SLIPS:
        for L in legs:
            exposure[L] += 1

    for code, count in exposure.most_common():
        pct = count / N
        team = LEGS[code][0]
        if pct > 0.50:
            errors.append(f"[EXPOSURE] {code} ({team}) at {count}/{N} ({pct:.0%})")
            print(f"  ❌ {code:4} {team:25s} {count}/{N} ({pct:.0%}) EXCEEDS 50%")
        elif pct > 0.40:
            print(f"  ⚠  {code:4} {team:25s} {count}/{N} ({pct:.0%}) HIGH")
        else:
            print(f"  ✓  {code:4} {team:25s} {count}/{N} ({pct:.0%})")

    # 3. Sport diversity per slip
    print("\n### SPORT DIVERSITY (min 2 sports per slip) ###")
    for sid, legs, tier in SLIPS:
        sports = set(LEGS[L][2] for L in legs)
        if len(sports) < 2:
            errors.append(f"[SPORT MIN] {sid} has only {len(sports)} sport(s)")
            print(f"  ❌ {sid}: {len(sports)} sports — {sports}")
        else:
            print(f"  ✓  {sid}: {len(sports)} sports — {sports}")

    # 4. Same-game conflicts
    print("\n### SAME-GAME CHECK ###")
    for sid, legs, tier in SLIPS:
        games = [LEGS[L][3] for L in legs]
        if len(games) != len(set(games)):
            errors.append(f"[SAME GAME] {sid}")
            print(f"  ❌ {sid}: same-game conflict — {games}")
        else:
            print(f"  ✓  {sid}: no conflicts")

    # 5. Survivability
    print("\n### SURVIVABILITY (min 27% survive any single-leg loss) ###")
    for code in LEGS:
        dead = sum(1 for _, legs, _ in SLIPS if code in legs)
        surviving = N - dead
        pct = surviving / N
        team = LEGS[code][0]
        if dead == 0:
            print(f"  —  {code:4} {team:25s} not on any slip")
            continue
        if pct < 0.27:
            errors.append(f"[SURVIVABILITY] {code} kills {dead}/{N}, {pct:.0%} survive")
            print(f"  ❌ {code:4} {team:25s} — if loses: {dead} die, {surviving} survive ({pct:.0%})")
        else:
            print(f"  ✓  {code:4} {team:25s} — if loses: {dead} die, {surviving} survive ({pct:.0%})")

    return errors, warns

# ============================================================
# PAYOUT CALCULATIONS
# ============================================================
def calc_payouts():
    print("\n" + "=" * 70)
    print("### THE 6 SLIPS ###")
    print("=" * 70)
    total_stake = 0
    total_return = 0

    for sid, legs, tier in SLIPS:
        dec = 1.0
        for L in legs:
            dec *= to_decimal(LEGS[L][1])
        ret = STAKE * dec
        profit = ret - STAKE
        amer = int(round((dec - 1) * 100))
        hit = 1 / dec * 100
        total_stake += STAKE
        total_return += ret

        sports = sorted(set(LEGS[L][2] for L in legs))
        legs_str = " + ".join(
            f"{LEGS[L][0]} ({LEGS[L][1]:+d})" for L in legs
        )
        print(f"\n  {sid} [{tier}] — {'/'.join(sports)}")
        print(f"    {legs_str}")
        print(f"    +{amer} | Hit rate: {hit:.1f}% | Payout: ${ret:.2f} | Profit: ${profit:.2f}")

    total_profit = total_return - total_stake
    print(f"\n{'=' * 70}")
    print(f"  TOTAL STAKE: ${total_stake}")
    print(f"  MAX RETURN:  ${total_return:.2f}")
    print(f"  MAX PROFIT:  ${total_profit:.2f} ({total_profit/total_stake*100:.0f}% ROI)")
    print(f"{'=' * 70}")

    # Scenario analysis
    print("\n### SCENARIO ANALYSIS ###")
    print("\n  If ALL 6 legs hit:")
    print(f"    All 6 parlays cash → ${total_return:.2f} return, ${total_profit:.2f} profit")

    print("\n  If 5/6 legs hit (one busts):")
    for code in ["SAS", "DEN", "LEH", "FON", "BER", "BAE"]:
        surviving_ret = 0
        for sid, legs, tier in SLIPS:
            if code not in legs:
                dec = 1.0
                for L in legs:
                    dec *= to_decimal(LEGS[L][1])
                surviving_ret += STAKE * dec
        profit = surviving_ret - total_stake
        print(f"    If {code:3} ({LEGS[code][0]}) busts: ${surviving_ret:.2f} return → {'✓ +' if profit > 0 else ''}{f'${profit:.2f}'}")

    print(f"\n  If 4/6 legs hit: ~1-2 parlays survive, likely small loss")
    print(f"  If 3/6 or fewer: most/all parlays die, -${total_stake} loss")

# ============================================================
# REJECTED LEGS TABLE
# ============================================================
def print_rejected():
    print(f"\n{'=' * 70}")
    print("### WHAT WE SCANNED AND REJECTED ###")
    print(f"{'=' * 70}")
    for game, (odds, reason) in REJECTED.items():
        print(f"  ❌ {game:25s} ({odds:20s}) — {reason}")

# ============================================================
# RUN
# ============================================================
if __name__ == "__main__":
    errors, warns = validate()

    if errors:
        print(f"\n❌ CARD BLOCKED — {len(errors)} hard errors:")
        for e in errors:
            print(f"  - {e}")
    else:
        print(f"\n✓ ALL RULES PASSED — CARD IS SAFE TO DEPLOY")
        calc_payouts()
        print_rejected()

    print(f"\n{'=' * 70}")
    print("PLACEMENT DEADLINE: 6:10 AM ET (first tennis match starts)")
    print("Account 1 ($220): G1, G2, G3 = $60 stake, $160 reserve")
    print("Account 2 ($350): G4, G5, G6 = $60 stake, $290 reserve")
    print("=" * 70)
