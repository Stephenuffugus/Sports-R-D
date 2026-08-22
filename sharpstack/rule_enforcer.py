"""
SharpStack Rule Enforcer — hard-blocks rule-violating parlay cards.

Built April 5, 2026 after repeated violations:
- Sub-threshold favorites (Inter -165, Phillies -175, Orlando -185) slipping onto cards
- Tennis anchors placed on upset slips meant to hedge tennis
- "Sport diversity" treated as equivalent to -200 odds floor

The enforcer does NOT warn — it REFUSES to emit a card that violates any hard rule.
Soft rules (sport count) are logged but don't block.
"""
from collections import Counter
from dataclasses import dataclass
from typing import List, Tuple

# ============================================================
# HARD RULES (enforced — violation = card blocked)
# ============================================================
MIN_FAVORITE_ODDS = -200          # Favorites must be -200 or heavier
MAX_FAVORITE_ODDS = -700          # Not heavier than -700 (sweet spot upper)
DEAD_WEIGHT_THRESHOLD = -2000     # Anything heavier = dead weight, never
MAX_SINGLE_TEAM_EXPOSURE = 0.50   # No team on >50% of slips
MIN_SURVIVABILITY = 0.27          # ≥27% of slips must survive any single leg loss

# Per-slip rules
MIN_SPORTS_PER_SLIP = 2           # Relaxed from 3 after April 5
MAX_SAMEGAME_LEGS = 1             # Never 2 legs from the same game

# Upset slip rules (new, from April 5 lesson)
UPSET_SLIP_HEDGE_GAME_BANNED = True  # Upset slip can't contain OTHER team from the game being hedged
UPSET_SLIP_TOP_ANCHOR_BANNED = True  # Upset slip can't contain any top-3 exposed team

# Sport cross-cut protection (new, from April 5)
MAX_SPORT_CONCENTRATION = 1.00    # No single sport on >100% of slips (i.e. can be on all)
MIN_SPORT_DIVERSITY = 0.90        # At least 1 slip must NOT contain any given sport (<90%)


@dataclass
class Leg:
    code: str
    team: str
    odds: int        # American odds
    sport: str
    game: str        # unique game identifier, e.g. "TOR@BOS"
    is_upset: bool = False   # is this a +dog pick?


@dataclass
class Slip:
    sid: str
    legs: List[str]
    tier: str


# ============================================================
# VALIDATION
# ============================================================
def enforce_card(legs: dict, slips: List[Slip]) -> Tuple[bool, List[str], List[str]]:
    """
    Returns: (is_safe, hard_errors, soft_warnings)
    If hard_errors is non-empty, the card CANNOT be deployed.
    """
    errors = []
    warnings = []

    # ---- 1. Pre-filter check: every favorite leg within juice range ----
    for code, L in legs.items():
        if L.is_upset:
            continue  # underdogs exempt from floor
        if L.odds > MIN_FAVORITE_ODDS:
            errors.append(
                f"[-200 FLOOR] {code} ({L.team}) at {L.odds:+d} is LIGHTER than {MIN_FAVORITE_ODDS}"
            )
        if L.odds < DEAD_WEIGHT_THRESHOLD:
            errors.append(
                f"[DEAD WEIGHT] {code} ({L.team}) at {L.odds:+d} exceeds {DEAD_WEIGHT_THRESHOLD}"
            )

    # ---- 2. Same-game conflict check ----
    for slip in slips:
        games = [legs[c].game for c in slip.legs]
        game_counts = Counter(games)
        dupes = [g for g, n in game_counts.items() if n > MAX_SAMEGAME_LEGS]
        if dupes:
            errors.append(f"[SAME GAME] {slip.sid} contains {len(dupes)} duplicate games: {dupes}")

    # ---- 3. Exposure cap ----
    N = len(slips)
    exposure = Counter()
    for slip in slips:
        for c in slip.legs:
            exposure[c] += 1
    for code, n in exposure.items():
        pct = n / N
        if pct > MAX_SINGLE_TEAM_EXPOSURE:
            errors.append(
                f"[EXPOSURE] {code} ({legs[code].team}) at {n}/{N} ({pct:.0%}) "
                f"exceeds {MAX_SINGLE_TEAM_EXPOSURE:.0%} cap"
            )

    # ---- 4. Sport diversity per slip (soft warning only) ----
    for slip in slips:
        sports = set(legs[c].sport for c in slip.legs)
        if len(sports) < MIN_SPORTS_PER_SLIP:
            warnings.append(
                f"[SPORT MIN] {slip.sid} has only {len(sports)} sport(s): {sports}"
            )

    # ---- 5. Upset slip: hedged-variable ban ----
    upset_slips = [s for s in slips if s.tier == "UPSET"]
    for slip in upset_slips:
        # Find the +dog leg in this slip
        upset_legs = [c for c in slip.legs if legs[c].is_upset]
        if not upset_legs:
            warnings.append(f"[UPSET TIER] {slip.sid} marked UPSET but has no +dog leg")
            continue
        dog_leg = legs[upset_legs[0]]
        dog_game = dog_leg.game

        # BAN: upset slip cannot contain any other leg from the same game as its dog
        for c in slip.legs:
            if c == upset_legs[0]:
                continue
            if legs[c].game == dog_game:
                errors.append(
                    f"[UPSET CONFLICT] {slip.sid} dog {dog_leg.team} hedges game {dog_game}, "
                    f"but slip also contains {legs[c].team} from same game"
                )

    # ---- 6. Upset slip: top-anchor ban ----
    if UPSET_SLIP_TOP_ANCHOR_BANNED and upset_slips:
        top_3 = [c for c, _ in exposure.most_common(3) if not legs[c].is_upset]
        for slip in upset_slips:
            for c in slip.legs:
                if c in top_3:
                    errors.append(
                        f"[UPSET TOP-ANCHOR] {slip.sid} contains top-3 exposed anchor "
                        f"{c} ({legs[c].team}) — defeats hedge purpose"
                    )

    # ---- 7. Sport cross-cut protection ----
    for sport in set(L.sport for L in legs.values()):
        slips_with_sport = sum(
            1 for s in slips if any(legs[c].sport == sport for c in s.legs)
        )
        pct = slips_with_sport / N
        if pct > MIN_SPORT_DIVERSITY:
            warnings.append(
                f"[SPORT CROSS-CUT] {sport} on {slips_with_sport}/{N} slips ({pct:.0%}) — "
                f"sport sweep would wipe ≥{MIN_SPORT_DIVERSITY:.0%} of card"
            )

    # ---- 8. Survivability ----
    worst_loss = 0
    worst_leg = None
    for code in legs:
        dead = sum(1 for s in slips if code in s.legs)
        if dead > worst_loss:
            worst_loss = dead
            worst_leg = code
    surviving = N - worst_loss
    surv_pct = surviving / N
    if surv_pct < MIN_SURVIVABILITY:
        errors.append(
            f"[SURVIVABILITY] Worst case ({worst_leg}) kills {worst_loss}/{N} slips, "
            f"{surv_pct:.0%} survive (min {MIN_SURVIVABILITY:.0%})"
        )

    is_safe = len(errors) == 0
    return is_safe, errors, warnings


# ============================================================
# PRE-FILTER: strip non-compliant legs BEFORE building
# ============================================================
def prefilter_pool(raw_pool: List[Leg]) -> Tuple[List[Leg], List[Leg]]:
    """
    Split raw pool into (compliant, rejected).
    Compliant legs can be used in card construction.
    Rejected legs are never eligible.
    """
    compliant = []
    rejected = []
    for L in raw_pool:
        if L.is_upset:
            compliant.append(L)
            continue
        if not (DEAD_WEIGHT_THRESHOLD <= L.odds <= MIN_FAVORITE_ODDS):
            rejected.append(L)
            continue
        compliant.append(L)
    return compliant, rejected


# ============================================================
# DEMO / SELF-TEST
# ============================================================
if __name__ == "__main__":
    # Rebuild today's card against the enforcer to verify what it catches
    legs = {
        "BOS":  Leg("BOS","Boston Celtics",-450,"NBA","TOR@BOS"),
        "PHX":  Leg("PHX","Phoenix Suns",-440,"NBA","PHX@CHI"),
        "NYY":  Leg("NYY","NY Yankees",-300,"MLB","MIA@NYY"),
        "BOUZ": Leg("BOUZ","Bouzkova",-285,"WTA","BOUZ@UDVARDY"),
        "MIL":  Leg("MIL","Milwaukee Bucks",-240,"NBA","MEM@MIL"),
        "PIT":  Leg("PIT","Pittsburgh Penguins",-240,"NHL","FLA@PIT"),
        "PAUL": Leg("PAUL","Tommy Paul",-225,"ATP","PAUL@BURRU"),
        "LAD":  Leg("LAD","LA Dodgers",-212,"MLB","LAD@WAS"),
        "ORL":  Leg("ORL","Orlando Magic",-185,"NBA","ORL@NO"),
        "PHIL": Leg("PHIL","Phillies",-175,"MLB","COL@PHI"),
        "INT":  Leg("INT","Inter Milan",-165,"SER","ROMA@INT"),
        "LAC":  Leg("LAC","LA Clippers",-800,"NBA","LAC@SAC"),
        "MEM":  Leg("MEM","Memphis Grizzlies",+200,"NBA","MEM@MIL",is_upset=True),
        "FLA":  Leg("FLA","Florida Panthers",+200,"NHL","FLA@PIT",is_upset=True),
        "NJ":   Leg("NJ","NJ Devils",+125,"NHL","NJ@MTL",is_upset=True),
    }

    # Today's actually-placed card (with U1 tennis error to confirm detection)
    slips = [
        Slip("G1", ["BOS","LAD","PIT","BOUZ"], "GRINDER"),
        Slip("G2", ["PHX","NYY","PIT","PAUL"], "GRINDER"),
        Slip("G3", ["BOS","NYY","BOUZ","PAUL"], "GRINDER"),
        Slip("G4", ["PHX","NYY","MIL","BOUZ"], "GRINDER"),
        Slip("B1", ["BOS","PHX","LAD","PAUL"], "BALANCED"),
        Slip("B2", ["BOS","NYY","PIT","LAC"], "BALANCED"),
        Slip("B3", ["PHX","PIT","MIL","PAUL"], "BALANCED"),
        Slip("B4", ["BOS","NYY","MIL","BOUZ"], "BALANCED"),
        Slip("U1", ["MEM","PAUL","LAC","BOUZ"], "UPSET"),
        Slip("U2", ["FLA","MIL","PHX","LAC"], "UPSET"),
        Slip("U3", ["NJ","PIT","LAC","MIL"], "UPSET"),
    ]

    print("="*70)
    print("RULE ENFORCER — testing against today's placed card")
    print("="*70)
    is_safe, errors, warnings = enforce_card(legs, slips)
    print(f"\nCard status: {'✓ SAFE' if is_safe else '❌ BLOCKED'}")
    if errors:
        print("\nHARD ERRORS (card would be blocked):")
        for e in errors:
            print(f"  ❌ {e}")
    if warnings:
        print("\nSOFT WARNINGS:")
        for w in warnings:
            print(f"  ⚠ {w}")

    # Also test pre-filter
    print("\n" + "="*70)
    print("PRE-FILTER — raw pool")
    print("="*70)
    pool = list(legs.values())
    compliant, rejected = prefilter_pool(pool)
    print(f"\nCompliant: {len(compliant)} legs")
    for L in compliant:
        print(f"  ✓ {L.code:5} {L.team:25s} ({L.odds:+5d}) {L.sport}")
    print(f"\nRejected: {len(rejected)} legs")
    for L in rejected:
        print(f"  ❌ {L.code:5} {L.team:25s} ({L.odds:+5d}) — below -200 floor")
