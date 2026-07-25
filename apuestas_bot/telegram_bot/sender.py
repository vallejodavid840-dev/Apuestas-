from telegram import Bot

import config

_TELEGRAM_MAX_LENGTH = 4096


async def send_messages(messages: list[str], chat_id: str | None = None) -> None:
    bot = Bot(token=config.TELEGRAM_BOT_TOKEN)
    target = chat_id or config.TELEGRAM_CHAT_ID
    if not target:
        raise ValueError("Falta TELEGRAM_CHAT_ID (o pásalo explícitamente).")

    for message in messages:
        for chunk_start in range(0, len(message), _TELEGRAM_MAX_LENGTH):
            chunk = message[chunk_start : chunk_start + _TELEGRAM_MAX_LENGTH]
            await bot.send_message(chat_id=target, text=chunk)
