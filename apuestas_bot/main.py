"""Punto de entrada.

- `python main.py`         -> corre el bot de Telegram escuchando /partidos (modo interactivo).
- `python main.py --once`  -> arma el reporte del día y lo manda una sola vez a TELEGRAM_CHAT_ID
                              (útil para programarlo con cron / systemd timer).
"""

import argparse
import asyncio

import engine
from telegram_bot import commands, sender


def run_once() -> None:
    messages = engine.build_daily_report()
    asyncio.run(sender.send_messages(messages))


def main() -> None:
    parser = argparse.ArgumentParser(description="Bot de análisis y pronósticos deportivos")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Manda el reporte del día una sola vez y termina (para cron)",
    )
    args = parser.parse_args()

    if args.once:
        run_once()
    else:
        commands.run()


if __name__ == "__main__":
    main()
