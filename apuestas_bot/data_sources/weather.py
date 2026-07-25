import requests

import config
from data_sources.cache import cached

_BASE_URL = "https://api.openweathermap.org/data/2.5/weather"


@cached(ttl_seconds=1800)
def get_weather(city: str) -> dict | None:
    """Clima actual en la ciudad del estadio. Devuelve None si no hay API key o no se encuentra la ciudad."""
    if not config.OPENWEATHER_API_KEY or not city:
        return None

    response = requests.get(
        _BASE_URL,
        params={"q": city, "appid": config.OPENWEATHER_API_KEY, "units": "metric", "lang": "es"},
        timeout=10,
    )
    if response.status_code != 200:
        return None

    data = response.json()
    return {
        "description": data["weather"][0]["description"],
        "temp_c": data["main"]["temp"],
        "wind_kph": data["wind"]["speed"] * 3.6,
        "rain": "rain" in data,
    }
