# copyright by berlonak
# telegram: @Kilax123

"""
main.py — точка входа в приложение (Telegram-бот).
"""

import logging

import pytz
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

from config import TELEGRAM_BOT_TOKEN, TIMEZONE, validate_config
from db import init_db
from handlers import (
    start,
    help_command,
    accounts_command,
    button_callback,
    text_message_handler,
    check_pending_users,
    accept_user,
)


def main() -> None:
    # Настраиваем логирование
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )

    # Проверяем, что все нужные переменные окружения заданы
    validate_config()

    # Инициализируем базу (если таблицы ещё не созданы)
    init_db()

    application = (
        ApplicationBuilder()
        .token(TELEGRAM_BOT_TOKEN)
        .build()
    )

    # Таймзона для job_queue (если понадобится в будущем)
    try:
        application.job_queue.scheduler.configure(timezone=pytz.timezone(TIMEZONE))
    except Exception:
        logging.getLogger(__name__).exception("Не удалось настроить таймзону для job_queue")

    # Регистрируем хендлеры команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("accounts", accounts_command))
    application.add_handler(CommandHandler("check", check_pending_users))
    application.add_handler(CommandHandler("accept", accept_user))

    # Обработка inline-кнопок
    application.add_handler(CallbackQueryHandler(button_callback))

    # Обработка любого текста (кроме команд)
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, text_message_handler)
    )

    logging.getLogger(__name__).info("Бот запущен. Ожидание сообщений...")
    application.run_polling()


if __name__ == "__main__":
    main()
