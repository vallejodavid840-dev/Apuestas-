from datetime import date

import requests

import config
from data_sources.cache import cached

_BASE_URL = f"https://{config.BASKETBALL_API_HOST}"
_HEADERS = {
    "x-apisports-key": config.BASKETBALL_API_KEY,
}


def _get(endpoint: str, params: dict):
    response = requests.get(f"{_BASE_URL}/{endpoint}", headers=_HEADERS, params=params, timeout=15)
    response.raise_for_status()
    return response.json().get("response")


@cached(ttl_seconds=900)
def get_games_today() -> list[dict]:
    today = date.today().isoformat()
    games = []
    for league_id in config.BASKETBALL_LEAGUE_IDS:
        games.extend(
            _get(
                "games",
                {"date": today, "league": league_id, "season": config.BASKETBALL_SEASON},
            )
            or []
        )
    return games


@cached(ttl_seconds=6 * 3600)
def get_team_statistics(team_id: int, league_id: int) -> dict:
    return (
        _get(
            "statistics",
            {"team": team_id, "league": league_id, "season": config.BASKETBALL_SEASON},
        )
        or {}
    )


@cached(ttl_seconds=6 * 3600)
def get_standings(league_id: int) -> list[dict]:
    return _get("standings", {"league": league_id, "season": config.BASKETBALL_SEASON}) or []


@cached(ttl_seconds=6 * 3600)
def get_head_to_head(home_team_id: int, away_team_id: int) -> list[dict]:
    return _get("games/h2h", {"h2h": f"{home_team_id}-{away_team_id}"}) or []


@cached(ttl_seconds=3600)
def get_odds(game_id: int) -> list[dict]:
    return _get("odds", {"game": game_id}) or []
