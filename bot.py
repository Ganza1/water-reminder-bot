import asyncio
import logging
import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from telegram import Update
from telegram.error import TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes


load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TIMEZONE_NAME = os.getenv("TIMEZONE", "Europe/Moscow")
START_HOUR = int(os.getenv("START_HOUR", "8"))
END_HOUR = int(os.getenv("END_HOUR", "22"))
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", "subscribers.db"))
REMINDER_TEXT = os.getenv(
    "REMINDER_TEXT",
    "💧 Время выпить стакан воды!",
)

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS subscribers "
        "(chat_id INTEGER PRIMARY KEY, created_at TEXT NOT NULL)"
    )
    return connection


def add_subscriber(chat_id: int) -> None:
    with connect() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO subscribers(chat_id, created_at) VALUES (?, ?)",
            (chat_id, datetime.now(tz=ZoneInfo(TIMEZONE_NAME)).isoformat()),
        )


def remove_subscriber(chat_id: int) -> None:
    with connect() as connection:
        connection.execute("DELETE FROM subscribers WHERE chat_id = ?", (chat_id,))


def get_subscribers() -> list[int]:
    with connect() as connection:
        rows = connection.execute("SELECT chat_id FROM subscribers").fetchall()
    return [row[0] for row in rows]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat is None or update.message is None:
        return
    add_subscriber(update.effective_chat.id)
    await update.message.reply_text(
        "💧 Готово! Буду напоминать пить воду каждый час "
        f"с {START_HOUR:02d}:00 до {END_HOUR:02d}:00 "
        f"по часовому поясу {TIMEZONE_NAME}.\n\n"
        "Команда /stop отключит напоминания."
    )


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat is None or update.message is None:
        return
    remove_subscriber(update.effective_chat.id)
    await update.message.reply_text("Напоминания отключены. Вернуть их можно командой /start.")


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat is None or update.message is None:
        return
    enabled = update.effective_chat.id in get_subscribers()
    text = "включены" if enabled else "выключены"
    await update.message.reply_text(f"Напоминания {text}.")


async def send_reminders(application: Application) -> None:
    for chat_id in get_subscribers():
        try:
            await application.bot.send_message(chat_id=chat_id, text=REMINDER_TEXT)
        except TelegramError as error:
            logger.warning("Не удалось отправить сообщение %s: %s", chat_id, error)


async def reminder_loop(application: Application) -> None:
    timezone = ZoneInfo(TIMEZONE_NAME)
    while True:
        now = datetime.now(timezone)
        next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        await asyncio.sleep(max(0, (next_hour - now).total_seconds()))

        current = datetime.now(timezone)
        if START_HOUR <= current.hour <= END_HOUR:
            logger.info("Отправка напоминаний за %s", current.strftime("%H:%M"))
            await send_reminders(application)


async def post_init(application: Application) -> None:
    application.bot_data["reminder_task"] = asyncio.create_task(reminder_loop(application))


async def post_shutdown(application: Application) -> None:
    task = application.bot_data.get("reminder_task")
    if task:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


def main() -> None:
    if not TOKEN:
        raise RuntimeError("Задайте TELEGRAM_BOT_TOKEN в файле .env")
    if not 0 <= START_HOUR <= END_HOUR <= 23:
        raise ValueError("Часы должны быть в диапазоне 0–23, START_HOUR <= END_HOUR")

    connect().close()
    application = (
        Application.builder()
        .token(TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stop", stop))
    application.add_handler(CommandHandler("status", status))
    logger.info("Бот запущен. Часовой пояс: %s", TIMEZONE_NAME)
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
