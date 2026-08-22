"""
SharpStack Configuration
API keys, thresholds, sport configs, and rules engine parameters.
"""
import os

# === API KEYS ===
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "")
# ESPN requires no key

# === API ENDPOINTS ===
ODDS_API_BASE = "https://api.the-odds-api.com/v4/sports"
ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports"

ESPN_ENDPOINTS = {
    "nba": f"{ESPN_BASE}/basketball/nba",
    "ncaab": f"{ESPN_BASE}/basketball/mens-college-basketball",
    "nhl": f"{ESPN_BASE}/hockey/nhl",
    "epl": f"{ESPN_BASE}/soccer/eng.1",
    "ligue1": f"{ESPN_BASE}/soccer/fra.1",
    "laliga": f"{ESPN_BASE}/soccer/esp.1",
    "seriea": f"{ESPN_BASE}/soccer/ita.1",
    "bundesliga": f"{ESPN_BASE}/soccer/ger.1",
    "euroleague": f"{ESPN_BASE}/basketball/eur.euroliga",
}

ODDS_API_SPORTS = {
    "nba": "basketball_nba",
    "ncaab": "basketball_ncaab",
    "nhl": "icehockey_nhl",
    "epl": "soccer_epl",
    "ligue1": "soccer_france_ligue_one",
    "laliga": "soccer_spain_la_liga",
    "seriea": "soccer_italy_serie_a",
    "bundesliga": "soccer_germany_bundesliga",
    "euroleague": "basketball_euroleague",
}

# === RULES ENGINE v2.0 THRESHOLDS ===
MIN_FAVORITE_ODDS = -200       # Only favorites -200 or better (more negative)
SWEET_SPOT_MIN = -700          # Sweet spot lower bound
SWEET_SPOT_MAX = -300          # Sweet spot upper bound
DEAD_WEIGHT_THRESHOLD = -2000  # Exclude legs heavier than this
MIN_LEGS = 4
MAX_LEGS = 6
OPTIMAL_LEGS = (4, 5)

# Exposure limits by tier — HARD CAP per team across ALL slips
# v2.1: Reduced from 80% after Portland incident (March 27) wiped 11/15 slips
MAX_SINGLE_TEAM_EXPOSURE = 0.50  # No team on more than 50% of total slips, period
MIN_SURVIVABILITY = 0.30  # If any single leg loses, at least 30% of parlays must survive

EXPOSURE_LIMITS = {
    "anchor": 0.50,    # -400 or better (was 0.80 — NEVER AGAIN)
    "juice": 0.50,     # -300 to -600 (was 0.80)
    "moderate": 0.40,  # -200 to -400 (was 0.60)
    "tier2": 0.30,     # identified risk (was 0.40)
    "flagged": 0.20,   # recent losses/concerns (was 0.30)
    "borderline": 0.20,# -200 to -250 (was 0.30)
    "upset": 0.30,     # upset picks
}

# Upset targeting: upset parlays MUST hedge against the most-exposed juice legs
UPSET_MUST_HEDGE_TOP_EXPOSURE = True

# Parlay tier distribution targets
TIER_TARGETS = {
    "GRINDER": 0.40,
    "BALANCED": 0.30,
    "AGGRESSIVE": 0.15,
    "UPSET": 0.175,  # 15-20% midpoint
}

# === INJURY THRESHOLD ===
PRODUCTION_LOSS_EXCLUDE = 0.15  # Exclude if 15%+ production missing

# === BANKROLL ===
CURRENT_BANKROLL = 300  # Play money available
STAKE_PER_PARLAY = 20   # Default stake

# === TEAM HARD EXCLUDES ===
HARD_EXCLUDES = {
    "GS Warriors": "Curry status — 11-22 without him",
}
