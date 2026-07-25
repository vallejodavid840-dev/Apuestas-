"""Motor de análisis heurístico. No es IA ni magia: pondera datos objetivos
(forma, gol average, bajas, historial, clima, cuotas del mercado) para
sugerir un favorito con un nivel de confianza. El resultado real de un
partido nunca está garantizado.
"""

FORM_POINTS = {"W": 3, "D": 1, "L": 0}

DISCLAIMER = (
    "Esto es un análisis estadístico automatizado, no una certeza. "
    "El deporte es impredecible: juega con responsabilidad y solo lo que puedas permitirte perder."
)


def _form_score(form: str | None) -> float:
    if not form:
        return 0.5
    recent = form[-5:]
    max_points = len(recent) * 3
    points = sum(FORM_POINTS.get(letter, 0) for letter in recent)
    return points / max_points if max_points else 0.5


def _goal_diff_score(stats: dict) -> float:
    try:
        gf = float(stats["goals"]["for"]["average"]["total"])
        ga = float(stats["goals"]["against"]["average"]["total"])
    except (KeyError, TypeError, ValueError):
        return 0.5
    diff = gf - ga
    return max(0.0, min(1.0, 0.5 + diff / 4))


def _injury_penalty(injuries: list[dict], team_id: int) -> float:
    count = sum(1 for inj in injuries if inj.get("team", {}).get("id") == team_id)
    return max(0.0, 1 - count * 0.08)


def _h2h_score(h2h: list[dict], team_id: int) -> float:
    if not h2h:
        return 0.5
    wins = 0
    for match in h2h:
        home = match.get("teams", {}).get("home", {})
        away = match.get("teams", {}).get("away", {})
        if home.get("id") == team_id and home.get("winner"):
            wins += 1
        elif away.get("id") == team_id and away.get("winner"):
            wins += 1
    return wins / len(h2h)


def _odds_probabilities(odds: list[dict]) -> dict | None:
    if not odds:
        return None
    try:
        bets = odds[0]["bookmakers"][0]["bets"]
        winner_bet = next(b for b in bets if b["name"] in ("Match Winner", "Home/Away"))
        values = {v["value"]: float(v["odd"]) for v in winner_bet["values"]}
        implied = {k: 1 / v for k, v in values.items()}
        total = sum(implied.values())
        return {k: v / total for k, v in implied.items()}
    except (KeyError, IndexError, StopIteration, ValueError, ZeroDivisionError):
        return None


def predict_football(match: dict) -> dict:
    """`match` trae: home_team_id, away_team_id, home_stats, away_stats,
    injuries (lista del fixture), h2h (lista), odds (lista), weather (dict|None)."""
    home_id, away_id = match["home_team_id"], match["away_team_id"]

    home = (
        0.35 * _form_score(match["home_stats"].get("form"))
        + 0.20 * _goal_diff_score(match["home_stats"])
        + 0.15 * _injury_penalty(match["injuries"], home_id)
        + 0.10 * _h2h_score(match["h2h"], home_id)
        + 0.10  # localía
    )
    away = (
        0.35 * _form_score(match["away_stats"].get("form"))
        + 0.20 * _goal_diff_score(match["away_stats"])
        + 0.15 * _injury_penalty(match["injuries"], away_id)
        + 0.10 * _h2h_score(match["h2h"], away_id)
    )

    reasoning = []
    odds_probs = _odds_probabilities(match["odds"])
    if odds_probs:
        home += 0.10 * odds_probs.get("Home", 0.33)
        away += 0.10 * odds_probs.get("Away", 0.33)
        reasoning.append("Se incluyó la probabilidad implícita de las cuotas del mercado.")
    else:
        home *= 1.10
        away *= 1.10  # redistribuye el peso de cuotas si no hay datos

    weather = match.get("weather")
    confidence_penalty = 0
    if weather and (weather.get("rain") or weather.get("wind_kph", 0) > 30):
        confidence_penalty = 5
        reasoning.append(
            f"Clima adverso en el estadio ({weather['description']}, viento {weather['wind_kph']:.0f} km/h): "
            "podría ser un partido más cerrado o con menos goles."
        )

    total = home + away
    home_pct = round(100 * home / total) if total else 50
    away_pct = 100 - home_pct
    gap = abs(home_pct - away_pct)

    if gap < 8:
        pick, confidence = "Empate probable / partido parejo", max(0, 40 - confidence_penalty)
    elif home_pct > away_pct:
        pick, confidence = "Gana el local", max(0, home_pct - confidence_penalty)
    else:
        pick, confidence = "Gana el visitante", max(0, away_pct - confidence_penalty)

    n_home_injuries = sum(1 for i in match["injuries"] if i.get("team", {}).get("id") == home_id)
    n_away_injuries = sum(1 for i in match["injuries"] if i.get("team", {}).get("id") == away_id)
    if n_home_injuries:
        reasoning.append(f"Local con {n_home_injuries} baja(s) reportada(s).")
    if n_away_injuries:
        reasoning.append(f"Visitante con {n_away_injuries} baja(s) reportada(s).")

    return {
        "pick": pick,
        "confidence": confidence,
        "home_pct": home_pct,
        "away_pct": away_pct,
        "reasoning": reasoning,
        "disclaimer": DISCLAIMER,
    }


def predict_basketball(match: dict) -> dict:
    """`match` trae: home_team_id, away_team_id, home_stats, away_stats, h2h, odds."""
    home_id, away_id = match["home_team_id"], match["away_team_id"]

    home = 0.45 * _form_score(match["home_stats"].get("form")) + 0.30 * _points_diff_score(
        match["home_stats"]
    ) + 0.15 * _h2h_score(match["h2h"], home_id) + 0.10
    away = 0.45 * _form_score(match["away_stats"].get("form")) + 0.30 * _points_diff_score(
        match["away_stats"]
    ) + 0.15 * _h2h_score(match["h2h"], away_id)

    reasoning = []
    odds_probs = _odds_probabilities(match["odds"])
    if odds_probs:
        home += 0.10 * odds_probs.get("Home", 0.5)
        away += 0.10 * odds_probs.get("Away", 0.5)
        reasoning.append("Se incluyó la probabilidad implícita de las cuotas del mercado.")
    else:
        home *= 1.10
        away *= 1.10

    total = home + away
    home_pct = round(100 * home / total) if total else 50
    away_pct = 100 - home_pct

    pick = "Gana el local" if home_pct >= away_pct else "Gana el visitante"
    confidence = max(home_pct, away_pct)

    return {
        "pick": pick,
        "confidence": confidence,
        "home_pct": home_pct,
        "away_pct": away_pct,
        "reasoning": reasoning,
        "disclaimer": DISCLAIMER,
    }


def _points_diff_score(stats: dict) -> float:
    try:
        pf = float(stats["points"]["for"]["average"]["all"])
        pa = float(stats["points"]["against"]["average"]["all"])
    except (KeyError, TypeError, ValueError):
        return 0.5
    diff = pf - pa
    return max(0.0, min(1.0, 0.5 + diff / 20))
