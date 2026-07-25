# Bot de análisis y pronósticos deportivos (fútbol + básquet)

Bot de Telegram que revisa los partidos de fútbol y básquet del día, analiza
forma reciente, estadísticas de goles/puntos, lesionados, historial entre
equipos, localía, clima del estadio (fútbol) y las cuotas del mercado, y
manda un resumen con un pronóstico y el porqué a un chat de Telegram.

> ⚠️ **Importante**: este bot NO se conecta ni inicia sesión en Stake ni en
> ninguna casa de apuestas. Automatizar el login o el scraping de una cuenta
> de apuestas suele violar los términos de servicio de esas plataformas (y te
> pueden banear la cuenta), además de ser un mal lugar para guardar
> credenciales en texto plano. En su lugar, el bot usa APIs públicas de datos
> deportivos y cuotas de mercado para hacer el mismo análisis sin tocar tu
> cuenta de Stake. Los pronósticos son estadística, no una certeza: juega
> siempre con responsabilidad.

## ¿Qué hace exactamente?

1. Busca los partidos/juegos de hoy en las ligas que configures (fútbol vía
   API-FOOTBALL, básquet vía API-BASKETBALL — mismo proveedor, api-sports.io).
2. Por cada evento junta: forma reciente de ambos equipos, promedio de
   goles/puntos a favor y en contra, lesionados (fútbol), historial
   head-to-head, clima en la ciudad del estadio (fútbol) y cuotas del
   mercado si están disponibles.
3. Un motor heurístico pondera todo eso y arma un pick ("gana el local",
   "gana el visitante" o "partido parejo") con un % de confianza y la lista
   de motivos.
4. Manda cada evento como un mensaje de Telegram.

## ¿Esto es gratis de verdad? (sí, para siempre)

Ninguna de las APIs que usa este bot pide tarjeta ni es una prueba que se
vence. Todas tienen un **plan gratis permanente**, solo que con una cuota que
se reinicia cada día — como un plan de datos del celular, no como una
demo que caduca:

| Servicio | Plan gratis | ¿Se acaba algún día? |
|---|---|---|
| Telegram Bot API | Prácticamente sin límite para uso normal | No, nunca |
| API-FOOTBALL (api-sports.io) | 100 requests/día | No, se resetea cada 24h |
| API-BASKETBALL (api-sports.io) | 100 requests/día | No, se resetea cada 24h |
| OpenWeatherMap | 1.000 requests/día | No, se resetea cada 24h |

Con las 2 ligas de fútbol y la NBA que vienen por defecto en
`.env.example`, un reporte diario usa bien poquitas requests de las 100
disponibles. El bot además guarda en caché (`data_sources/cache.py`) los
datos que cambian poco —estadísticas de equipo e historial h2h por 6
horas, lesionados/cuotas por 1 hora, clima por 30 min— así que si corrés
`/partidos` varias veces en el mismo día no vuelve a gastar cuota en lo
mismo. Si en algún momento agregás muchas ligas más y un día se te acaba
la cuota, el bot simplemente vuelve a funcionar al día siguiente cuando se
resetea — no hay que pagar nada ni crear cuenta nueva.

## Instalación

```bash
cd apuestas_bot
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Completa `.env` con:

- **TELEGRAM_BOT_TOKEN**: el token que te da @BotFather al crear el bot.
- **TELEGRAM_CHAT_ID**: el chat/canal donde quieres que lleguen los reportes
  en modo `--once`. Puedes conseguirlo hablándole al bot y consultando
  `https://api.telegram.org/bot<token>/getUpdates`.
- **FOOTBALL_API_KEY** / **BASKETBALL_API_KEY**: crea una cuenta gratuita en
  [api-sports.io](https://api-sports.io) (tiene plan free con límite diario
  de requests, suficiente para probar).
- **OPENWEATHER_API_KEY**: cuenta gratuita en
  [openweathermap.org](https://openweathermap.org/api).
- **FOOTBALL_LEAGUE_IDS** / **BASKETBALL_LEAGUE_IDS**: IDs de las ligas que
  quieras seguir (revisa la documentación de cada API para encontrarlos).

## Uso

Modo interactivo — el bot queda escuchando y respondes `/partidos` en
Telegram cuando quieras el reporte de hoy:

```bash
python main.py
```

Modo cron/systemd timer — manda el reporte una sola vez al chat configurado
y termina (ideal para programarlo, por ejemplo, todas las mañanas):

```bash
python main.py --once
```

Ejemplo de crontab para correrlo todos los días a las 9am:

```
0 9 * * * cd /ruta/al/proyecto/apuestas_bot && ./venv/bin/python main.py --once
```

## Estructura

```
apuestas_bot/
├── config.py              # carga variables de entorno
├── engine.py               # une datos + predicción y arma los mensajes
├── main.py                 # entrada CLI (interactivo o --once)
├── data_sources/
│   ├── api_football.py     # fixtures, stats, lesionados, h2h, cuotas
│   ├── api_basketball.py   # juegos, stats, standings, h2h, cuotas
│   └── weather.py          # clima del estadio (OpenWeatherMap)
├── analysis/
│   └── predictor.py         # motor heurístico de pronóstico
└── telegram_bot/
    ├── commands.py          # comando /partidos interactivo
    └── sender.py            # envío para el modo --once
```

## Límites y honestidad del modelo

El "motor de predicción" es un puntaje heurístico transparente (no un
modelo de machine learning entrenado), pensado para resumir en segundos
información que tomaría rato buscar a mano. No tiene en cuenta absolutamente
todo (por ejemplo, no lee redes sociales, ruedas de prensa o alineaciones
confirmadas minuto a minuto), así que trátalo como un resumen informativo,
no como una recomendación de apuesta.
