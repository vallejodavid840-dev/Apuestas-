from datetime import date

import requests

import config
from data_sources.cache import cached

_BASE_URL = f"https://{config.FOOTBALL_API_HOST}"
_HEADERS = {
    "x-apisports-key": config.FOOTBALL_API_KEY,
}


def _get(endpoint: str, params: dict):
    response = requests.get(f"{_BASE_URL}/{endpoint}", headers=_HEADERS, params=params, timeout=15)
    response.raise_for_status()
    return response.json().get("response")


@cached(ttl_seconds=900)
def get_fixtures_today() -> list[dict]:
    today = date.today().isoformat()
    fixtures = []
    for league_id in config.FOOTBALL_LEAGUE_IDS:
        fixtures.extend(
            _get(
                "fixtures",
                {"date": today, "league": league_id, "season": config.FOOTBALL_SEASON},
            )
            or []
        )
    return fixtures


@cached(ttl_seconds=6 * 3600)
def get_team_statistics(team_id: int, league_id: int) -> dict:
    return (
        _get(
            "teams/statistics",
            {"team": team_id, "league": league_id, "season": config.FOOTBALL_SEASON},
        )
        or {}
    )


@cached(ttl_seconds=3600)
def get_injuries(fixture_id: int) -> list[dict]:
    return _get("injuries", {"fixture": fixture_id}) or []


@cached(ttl_seconds=6 * 3600)
def get_head_to_head(home_team_id: int, away_team_id: int, last: int = 5) -> list[dict]:
    return _get("fixtures/headtohead", {"h2h": f"{home_team_id}-{away_team_id}", "last": last}) or []


@cached(ttl_seconds=3600)
def get_odds(fixture_id: int) -> list[dict]:
    return _get("odds", {"fixture": fixture_id}) or []
