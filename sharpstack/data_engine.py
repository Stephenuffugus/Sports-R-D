"""
SharpStack Data Engine
Pulls live data from ESPN (free) and The Odds API.
Formats everything for the analysis and filter engines.
"""
import json
import urllib.request
import urllib.error
from datetime import datetime, timezone
from config import ESPN_ENDPOINTS, ODDS_API_BASE, ODDS_API_KEY, ODDS_API_SPORTS


def fetch_json(url: str, timeout: int = 15) -> dict:
    """Fetch JSON from a URL."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SharpStack/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        print(f"  [ERROR] Failed to fetch {url}: {e}")
        return {}


def fetch_espn_scoreboard(sport: str) -> dict:
    """Fetch today's scoreboard from ESPN for a given sport."""
    endpoint = ESPN_ENDPOINTS.get(sport)
    if not endpoint:
        return {}
    url = f"{endpoint}/scoreboard"
    print(f"  Fetching ESPN {sport} scoreboard...")
    return fetch_json(url)


def fetch_espn_team_info(sport: str, team_id: str) -> dict:
    """Fetch detailed team info from ESPN."""
    endpoint = ESPN_ENDPOINTS.get(sport)
    if not endpoint:
        return {}
    url = f"{endpoint}/teams/{team_id}"
    return fetch_json(url)


def fetch_espn_injuries(sport: str) -> dict:
    """Fetch injury report from ESPN. Only works for some sports."""
    sport_map = {
        "nba": "basketball/nba",
        "nhl": "hockey/nhl",
        "ncaab": "basketball/mens-college-basketball",
    }
    path = sport_map.get(sport)
    if not path:
        return {}
    url = f"https://site.api.espn.com/apis/site/v2/sports/{path}/injuries"
    print(f"  Fetching ESPN {sport} injuries...")
    return fetch_json(url)


def fetch_odds_api(sport: str, markets: str = "h2h", regions: str = "us") -> dict:
    """Fetch live odds from The Odds API."""
    if not ODDS_API_KEY:
        print(f"  [SKIP] No Odds API key — skipping {sport} odds fetch")
        return {}
    sport_key = ODDS_API_SPORTS.get(sport)
    if not sport_key:
        return {}
    url = (
        f"{ODDS_API_BASE}/{sport_key}/odds/"
        f"?apiKey={ODDS_API_KEY}&regions={regions}&markets={markets}"
        f"&oddsFormat=american"
    )
    print(f"  Fetching Odds API {sport} odds...")
    return fetch_json(url)


def parse_espn_games(sport: str, data: dict) -> list:
    """Parse ESPN scoreboard into structured game data."""
    games = []
    events = data.get("events", [])

    for event in events:
        game = {
            "sport": sport,
            "id": event.get("id"),
            "name": event.get("name", ""),
            "date": event.get("date", ""),
            "venue": "",
            "is_neutral": False,
            "status": "",
            "home_team": {},
            "away_team": {},
        }

        # Venue
        comps = event.get("competitions", [{}])
        if comps:
            comp = comps[0]
            venue_info = comp.get("venue", {})
            game["venue"] = venue_info.get("fullName", "")
            game["is_neutral"] = comp.get("neutralSite", False)
            game["status"] = comp.get("status", {}).get("type", {}).get("name", "")

            # Teams
            for team_data in comp.get("competitors", []):
                team_info = {
                    "id": team_data.get("id"),
                    "name": team_data.get("team", {}).get("displayName", ""),
                    "abbreviation": team_data.get("team", {}).get("abbreviation", ""),
                    "record": "",
                    "is_home": team_data.get("homeAway") == "home",
                    "score": team_data.get("score", ""),
                    "rank": 0,
                    "seed": 0,
                }

                # Records
                records = team_data.get("records", [])
                for rec in records:
                    if rec.get("name") == "overall" or rec.get("type") == "total":
                        team_info["record"] = rec.get("summary", "")

                # Ranking/seed
                if team_data.get("curatedRank", {}).get("current"):
                    team_info["rank"] = team_data["curatedRank"]["current"]

                # Leaders/stats
                leaders = team_data.get("leaders", [])
                team_info["leaders"] = []
                for leader in leaders:
                    for entry in leader.get("leaders", [{}])[:1]:
                        team_info["leaders"].append({
                            "category": leader.get("displayName", ""),
                            "player": entry.get("athlete", {}).get("displayName", ""),
                            "value": entry.get("displayValue", ""),
                        })

                if team_info["is_home"]:
                    game["home_team"] = team_info
                else:
                    game["away_team"] = team_info

        games.append(game)

    return games


def parse_espn_injuries(sport: str, data: dict) -> dict:
    """Parse ESPN injuries into {team_name: [injuries]}."""
    injuries_by_team = {}

    # ESPN injury data can be in different formats
    items = data.get("injuries", data.get("items", []))
    if isinstance(items, list):
        for team_entry in items:
            team_name = team_entry.get("team", {}).get("displayName", "Unknown")
            team_injuries = []
            for player in team_entry.get("injuries", []):
                team_injuries.append({
                    "name": player.get("athlete", {}).get("displayName", ""),
                    "status": player.get("status", ""),
                    "type": player.get("type", {}).get("description", ""),
                    "detail": player.get("details", {}).get("detail", ""),
                })
            if team_injuries:
                injuries_by_team[team_name] = team_injuries

    return injuries_by_team


def parse_odds_api(data: list) -> dict:
    """Parse Odds API response into {game_key: {home_odds, away_odds, ...}}."""
    odds_by_game = {}

    if not isinstance(data, list):
        return odds_by_game

    for game in data:
        home = game.get("home_team", "")
        away = game.get("away_team", "")
        key = f"{away} @ {home}"

        best_home = None
        best_away = None

        for book in game.get("bookmakers", []):
            for market in book.get("markets", []):
                if market.get("key") == "h2h":
                    for outcome in market.get("outcomes", []):
                        price = outcome.get("price", 0)
                        if outcome.get("name") == home:
                            if best_home is None or abs(price) < abs(best_home):
                                best_home = price
                        elif outcome.get("name") == away:
                            if best_away is None or abs(price) < abs(best_away):
                                best_away = price

        odds_by_game[key] = {
            "home_team": home,
            "away_team": away,
            "home_odds": best_home,
            "away_odds": best_away,
        }

    return odds_by_game


def pull_all_today(sports: list = None) -> dict:
    """Master function: pull all data for today across all sports.
    Returns structured dict by sport."""
    if sports is None:
        sports = ["nba", "ncaab", "nhl", "epl", "ligue1", "laliga",
                  "seriea", "bundesliga", "euroleague"]

    all_data = {}

    for sport in sports:
        print(f"\n{'='*50}")
        print(f"Pulling {sport.upper()} data...")
        print(f"{'='*50}")

        sport_data = {"games": [], "injuries": {}, "odds": {}}

        # ESPN scoreboard
        scoreboard = fetch_espn_scoreboard(sport)
        if scoreboard:
            sport_data["games"] = parse_espn_games(sport, scoreboard)
            print(f"  Found {len(sport_data['games'])} games")

        # ESPN injuries (NBA, NHL, NCAAB only)
        if sport in ("nba", "nhl", "ncaab"):
            injury_data = fetch_espn_injuries(sport)
            if injury_data:
                sport_data["injuries"] = parse_espn_injuries(sport, injury_data)
                total_injured = sum(len(v) for v in sport_data["injuries"].values())
                print(f"  Found {total_injured} injury entries across {len(sport_data['injuries'])} teams")

        # Odds API
        odds_data = fetch_odds_api(sport)
        if odds_data:
            sport_data["odds"] = parse_odds_api(odds_data if isinstance(odds_data, list) else [])
            print(f"  Found odds for {len(sport_data['odds'])} games")

        all_data[sport] = sport_data

    return all_data


if __name__ == "__main__":
    data = pull_all_today()
    print("\n\n" + "=" * 70)
    print("DATA PULL COMPLETE")
    print("=" * 70)
    for sport, sdata in data.items():
        print(f"  {sport}: {len(sdata['games'])} games, "
              f"{len(sdata['injuries'])} injury reports, "
              f"{len(sdata['odds'])} odds entries")
