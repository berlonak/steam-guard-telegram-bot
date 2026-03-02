# copyright by berlonak
# telegram: @Kilax123

"""
config.py — настройки бота.

Все чувствительные данные лучше передавать через переменные окружения:
    TELEGRAM_BOT_TOKEN       — токен Telegram-бота
    ADMIN_TELEGRAM_ID        — числовой ID администратора
    STEAM_EMAIL              — почта, на которую приходят коды Steam Guard
    STEAM_EMAIL_PASSWORD     — пароль приложения/IMAP к этой почте
    IMAP_SERVER              — IMAP-сервер (по умолчанию imap.gmail.com)
    IMAP_PORT                — порт IMAP-сервера (по умолчанию 993)
    DB_PATH                  — путь к SQLite базе (по умолчанию accounts.db)
    BOT_TIMEZONE             — таймзона бота (по умолчанию Europe/Moscow)
"""

import os

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ADMIN_TELEGRAM_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "0"))

EMAIL = os.getenv("STEAM_EMAIL", "")
EMAIL_PASSWORD = os.getenv("STEAM_EMAIL_PASSWORD", "")

IMAP_SERVER = os.getenv("IMAP_SERVER", "imap.gmail.com")
IMAP_PORT = int(os.getenv("IMAP_PORT", "993"))

DB_PATH = os.getenv("DB_PATH", "accounts.db")
TIMEZONE = os.getenv("BOT_TIMEZONE", "Europe/Moscow")

def validate_config() -> None:
    missing = []
    if not TELEGRAM_BOT_TOKEN:
        missing.append("TELEGRAM_BOT_TOKEN")
    if not ADMIN_TELEGRAM_ID:
        missing.append("ADMIN_TELEGRAM_ID")
    if not EMAIL:
        missing.append("STEAM_EMAIL")
    if not EMAIL_PASSWORD:
        missing.append("STEAM_EMAIL_PASSWORD")
    if missing:
        raise RuntimeError("Missing env vars: " + ", ".join(missing))