"""
SharpStack Data Models
Core data structures for games, legs, parlays, and analysis.
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Player:
    name: str
    team: str
    status: str  # "healthy", "questionable", "out", "doubtful", "day-to-day"
    role: str  # "star", "starter", "rotation", "bench"
    ppg: float = 0.0
    rpg: float = 0.0
    apg: float = 0.0
    production_pct: float = 0.0  # % of team's total production


@dataclass
class TeamContext:
    name: str
    sport: str
    league: str
    record: str = ""
    last_5: str = ""                # e.g. "4-1"
    last_10: str = ""
    home_record: str = ""
    away_record: str = ""
    streak: str = ""                # e.g. "W3", "L2"
    ats_record: str = ""            # against the spread
    is_home: bool = False
    is_back_to_back: bool = False
    is_end_of_road_trip: bool = False
    conference_rank: int = 0
    seed: int = 0                   # tournament seed
    injuries: list = field(default_factory=list)  # list of Player
    production_lost_pct: float = 0.0
    key_players_out: list = field(default_factory=list)
    h2h_season_record: str = ""     # vs opponent this season
    tournament_path: str = ""       # tournament wins/performance
    coach_tournament_record: str = ""
    avg_margin_last_5: float = 0.0
    pace: str = ""                  # fast/medium/slow
    off_rating: float = 0.0
    def_rating: float = 0.0
    rest_days: int = 1


@dataclass
class Game:
    sport: str
    league: str
    home_team: TeamContext = None
    away_team: TeamContext = None
    start_time: str = ""
    moneyline_home: int = 0
    moneyline_away: int = 0
    spread: float = 0.0
    total: float = 0.0
    venue: str = ""
    is_neutral: bool = False  # tournament games
    notes: list = field(default_factory=list)


@dataclass
class Leg:
    team: str
    opponent: str
    sport: str
    league: str
    odds: int
    is_home: bool = False
    tier: str = "juice"             # anchor, juice, moderate, tier2, flagged, upset
    confidence: float = 0.0         # 0-1 composite confidence score
    edge_factors: list = field(default_factory=list)
    risk_factors: list = field(default_factory=list)
    notes: str = ""


@dataclass
class Parlay:
    id: str
    tier: str                       # GRINDER, BALANCED, AGGRESSIVE, UPSET
    legs: list = field(default_factory=list)  # list of Leg
    stake: float = 20.0
    is_bonus_bet: bool = True
    account: str = ""
    decimal_odds: float = 0.0
    american_odds: int = 0
    implied_prob: float = 0.0
    payout: float = 0.0
    ev: float = 0.0                 # expected value


@dataclass
class AnalysisReport:
    """Full analysis output for a single game."""
    game: Game = None
    favorite: str = ""
    favorite_odds: int = 0
    underdog: str = ""
    underdog_odds: int = 0
    recommendation: str = ""        # "INCLUDE", "EXCLUDE", "UPSET_CANDIDATE", "BORDERLINE"
    suggested_tier: str = ""
    confidence_score: float = 0.0   # 0-100
    psychological_edge: str = ""
    home_court_factor: str = ""
    injury_impact: str = ""
    historical_edge: str = ""
    momentum_factor: str = ""
    fatigue_factor: str = ""
    matchup_edge: str = ""
    summary: str = ""
    upset_criteria_met: int = 0
    upset_criteria_details: list = field(default_factory=list)
