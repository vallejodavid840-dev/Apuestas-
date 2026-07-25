import os

from dotenv import load_dotenv

load_dotenv()


def _split_ids(value: str) -> list[int]:
    return [int(v) for v in value.split(",") if v.strip()]


TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

FOOTBALL_API_KEY = os.environ["FOOTBALL_API_KEY"]
FOOTBALL_API_HOST = os.getenv("FOOTBALL_API_HOST", "v3.football.api-sports.io")
FOOTBALL_LEAGUE_IDS = _split_ids(os.getenv("FOOTBALL_LEAGUE_IDS", ""))
FOOTBALL_SEASON = os.getenv("FOOTBALL_SEASON", "2025")

BASKETBALL_API_KEY = os.environ["BASKETBALL_API_KEY"]
BASKETBALL_API_HOST = os.getenv("BASKETBALL_API_HOST", "v1.basketball.api-sports.io")
BASKETBALL_LEAGUE_IDS = _split_ids(os.getenv("BASKETBALL_LEAGUE_IDS", ""))
BASKETBALL_SEASON = os.getenv("BASKETBALL_SEASON", "2025-2026")

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
