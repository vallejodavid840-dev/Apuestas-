"""Junta las fuentes de datos + el motor de predicción y arma los mensajes
listos para mandar por Telegram. Tanto el modo --once (cron) como el bot
interactivo (/partidos) usan estas mismas funciones para no duplicar lógica.
"""

from analysis.predictor import predict_basketball, predict_football
from data_sources import api_basketball, api_football, weather as weather_source


def _collect_football_event(fixture: dict) -> dict:
    home = fixture["teams"]["home"]
    away = fixture["teams"]["away"]
    league_id = fixture["league"]["id"]
    fixture_id = fixture["fixture"]["id"]
    city = fixture["fixture"].get("venue", {}).get("city")

    match = {
        "fixture": fixture,
        "home_team_id": home["id"],
        "away_team_id": away["id"],
        "home_stats": api_football.get_team_statistics(home["id"], league_id),
        "away_stats": api_football.get_team_statistics(away["id"], league_id),
        "injuries": api_football.get_injuries(fixture_id),
        "h2h": api_football.get_head_to_head(home["id"], away["id"]),
        "odds": api_football.get_odds(fixture_id),
        "weather": weather_source.get_weather(city),
    }
    match["prediction"] = predict_football(match)
    return match


def _collect_basketball_event(game: dict) -> dict:
    home = game["teams"]["home"]
    away = game["teams"]["away"]
    league_id = game["league"]["id"]
    game_id = game["id"]

    match = {
        "game": game,
        "home_team_id": home["id"],
        "away_team_id": away["id"],
        "home_stats": api_basketball.get_team_statistics(home["id"], league_id),
        "away_stats": api_basketball.get_team_statistics(away["id"], league_id),
        "h2h": api_basketball.get_head_to_head(home["id"], away["id"]),
        "odds": api_basketball.get_odds(game_id),
    }
    match["prediction"] = predict_basketball(match)
    return match


def _format_football(match: dict) -> str:
    fixture = match["fixture"]
    home = fixture["teams"]["home"]["name"]
    away = fixture["teams"]["away"]["name"]
    league = fixture["league"]["name"]
    kickoff = fixture["fixture"]["date"][11:16]
    venue = fixture["fixture"].get("venue", {}).get("name", "estadio no informado")
    pred = match["prediction"]

    lines = [
        f"⚽ {league} — {kickoff}",
        f"{home} vs {away}",
        f"📍 {venue}",
        "",
        f"🔮 Pronóstico: {pred['pick']} (confianza {pred['confidence']}%)",
        f"   Local {pred['home_pct']}% — Visitante {pred['away_pct']}%",
    ]
    if pred["reasoning"]:
        lines.append("")
        lines.append("Motivos:")
        lines.extend(f"• {r}" for r in pred["reasoning"])
    lines.append("")
    lines.append(f"⚠️ {pred['disclaimer']}")
    return "\n".join(lines)


def _format_basketball(match: dict) -> str:
    game = match["game"]
    home = game["teams"]["home"]["name"]
    away = game["teams"]["away"]["name"]
    league = game["league"]["name"]
    tip_off = game["date"][11:16]
    pred = match["prediction"]

    lines = [
        f"🏀 {league} — {tip_off}",
        f"{home} vs {away}",
        "",
        f"🔮 Pronóstico: {pred['pick']} (confianza {pred['confidence']}%)",
        f"   Local {pred['home_pct']}% — Visitante {pred['away_pct']}%",
    ]
    if pred["reasoning"]:
        lines.append("")
        lines.append("Motivos:")
        lines.extend(f"• {r}" for r in pred["reasoning"])
    lines.append("")
    lines.append(f"⚠️ {pred['disclaimer']}")
    return "\n".join(lines)


def build_daily_report() -> list[str]:
    """Devuelve una lista de mensajes ya formateados, uno por evento del día."""
    messages = []

    for fixture in api_football.get_fixtures_today():
        try:
            match = _collect_football_event(fixture)
            messages.append(_format_football(match))
        except Exception as exc:  # datos externos poco fiables: se salta el evento y se sigue
            messages.append(f"⚠️ No se pudo analizar un partido de fútbol ({exc}).")

    for game in api_basketball.get_games_today():
        try:
            match = _collect_basketball_event(game)
            messages.append(_format_basketball(match))
        except Exception as exc:
            messages.append(f"⚠️ No se pudo analizar un partido de básquet ({exc}).")

    if not messages:
        messages.append("No se encontraron eventos de fútbol o básquet para hoy en las ligas configuradas.")

    return messages
