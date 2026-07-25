from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

import config
import engine

_TELEGRAM_MAX_LENGTH = 4096


async def _send_chunked(update: Update, text: str) -> None:
    for chunk_start in range(0, len(text), _TELEGRAM_MAX_LENGTH):
        await update.message.reply_text(text[chunk_start : chunk_start + _TELEGRAM_MAX_LENGTH])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "¡Hola! Soy tu bot de pronósticos. Escribe /partidos para ver los eventos "
        "de fútbol y básquet de hoy con su análisis."
    )


async def partidos(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("Analizando los eventos de hoy, dame un momento...")
    for message in engine.build_daily_report():
        await _send_chunked(update, message)


def run() -> None:
    app = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("partidos", partidos))
    app.run_polling()
