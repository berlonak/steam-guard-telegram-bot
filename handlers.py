# copyright by berlonak
# telegram: @Kilax123

"""
handlers.py — все обработчики Telegram-бота.
"""

import asyncio
import logging
from typing import Set

from telegram import Update
from telegram.ext import ContextTypes

from config import ADMIN_TELEGRAM_ID
from db import (
    get_user,
    create_user,
    set_user_accepted,
    get_pending_users,
    get_games,
    get_accounts_for_game,
    get_account_by_id,
)
from keyboards import (
    build_games_keyboard,
    build_accounts_keyboard,
    build_got_code_keyboard,
)
from mail_service import fetch_latest_steam_code

logger = logging.getLogger(__name__)

# Чаты, где сейчас идёт проверка почты
_chats_with_active_mail_check: Set[int] = set()
# Чаты, где пользователь нажал "Получил код"
_chats_requested_stop: Set[int] = set()

MAIL_CHECK_DURATION_SECONDS = 300  # 5 минут
MAIL_CHECK_INTERVAL_SECONDS = 10   # каждые 10 секунд проверяем почту


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /start."""
    user = update.effective_user
    telegram_id = user.id
    telegram_name = user.first_name or ""

    db_user = get_user(telegram_id)

    if db_user:
        if db_user["accepted"]:
            name = db_user["registered_name"] or telegram_name
            await update.message.reply_text(f"Добро пожаловать обратно, {name}!")
        else:
            await update.message.reply_text("Ваш аккаунт ещё не подтверждён администратором.")
    else:
        await update.message.reply_text(
            "Привет! Отправь, пожалуйста, своё имя или ник для регистрации."
        )
        # Помечаем, что следующее текстовое сообщение — это имя для регистрации
        context.user_data["awaiting_registration"] = True


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /help."""
    help_text = (
        "1. Зарегистрируйтесь в боте, после чего администратор одобрит ваш аккаунт.\n\n"
        "2. После выбора аккаунта бот некоторое время будет проверять почту и отправлять "
        "самые свежие коды Steam Guard. Иногда нужно подождать несколько кодов, "
        "чтобы появился именно ваш.\n\n"
        "3. Последовательность действий:\n"
        "   • /accounts — выбираете игру и аккаунт.\n"
        "   • Вводите логин и пароль в Steam.\n"
        "   • Получаете код от бота, вводите его в Steam.\n"
        "   • Как только код подошёл — нажимаете кнопку «Получил код», чтобы остановить проверку.\n"
        "   • Если берёте несколько аккаунтов подряд, для каждого используйте схему "
        "   /accounts → выбор аккаунта → ввод данных → код → «Получил код».\n"
    )
    await update.message.reply_text(help_text)


async def _handle_registration(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатываем текст как имя/ник для регистрации."""
    user = update.effective_user
    telegram_id = user.id
    telegram_name = user.first_name or ""
    registered_name = (update.message.text or "").strip()

    if not registered_name:
        await update.message.reply_text("Имя не может быть пустым. Отправь, пожалуйста, своё имя или ник.")
        return

    create_user(telegram_id, telegram_name, registered_name)
    context.user_data["awaiting_registration"] = False

    await update.message.reply_text(
        "Спасибо за регистрацию! Ожидайте подтверждения от администратора."
    )

    # Уведомляем админа
    if ADMIN_TELEGRAM_ID:
        msg = (
            f"Новый пользователь:\n"
            f"ID: {telegram_id}\n"
            f"Имя в Telegram: {telegram_name}\n"
            f"Указанное имя: {registered_name}\n\n"
            f"Чтобы принять: /accept {telegram_id}"
        )
        try:
            await context.bot.send_message(chat_id=ADMIN_TELEGRAM_ID, text=msg)
        except Exception:
            logger.exception("Не удалось отправить уведомление администратору")


async def accounts_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /accounts — выбор игры и аккаунта."""
    user = update.effective_user
    telegram_id = user.id
    db_user = get_user(telegram_id)

    if not db_user:
        await update.message.reply_text("Сначала нужно зарегистрироваться. Отправь своё имя или ник.")
        context.user_data["awaiting_registration"] = True
        return

    if not db_user["accepted"]:
        await update.message.reply_text("Ваш аккаунт ещё не подтверждён администратором.")
        return

    games = get_games()
    if not games:
        await update.message.reply_text("Пока нет доступных аккаунтов в базе.")
        return

    await update.message.reply_text(
        "Выберите игру:",
        reply_markup=build_games_keyboard(games),
    )


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка нажатий на inline-кнопки."""
    query = update.callback_query
    await query.answer()

    data = (query.data or "").strip()
    chat_id = query.message.chat_id

    if data.startswith("game:"):
        game_name = data.split(":", 1)[1]
        accounts_rows = get_accounts_for_game(game_name)

        if not accounts_rows:
            await query.message.reply_text("Для этой игры пока нет аккаунтов.")
            return

        # Преобразуем Row в обычные dict, чтобы keyboards.py с ними работал.
        accounts = [
            {"id": row["id"], "account_name": row["account_name"]}
            for row in accounts_rows
        ]

        await query.message.reply_text(
            f"Выбрана игра: {game_name}\nВыберите аккаунт:",
            reply_markup=build_accounts_keyboard(accounts),
        )

    elif data.startswith("acc:"):
        try:
            account_id = int(data.split(":", 1)[1])
        except ValueError:
            await query.message.reply_text("Не удалось распознать аккаунт.")
            return

        account = get_account_by_id(account_id)
        if not account:
            await query.message.reply_text("Аккаунт не найден в базе.")
            return

        login = account["login"]
        password = account["password"]
        game_name = account["game_name"]
        account_name = account["account_name"]

        await _send_login_password(context, chat_id, game_name, account_name, login, password)
        await _start_mail_check_if_needed(context, chat_id)

    else:
        await query.message.reply_text("Неизвестное действие, попробуйте ещё раз.")


async def _send_login_password(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    game_name: str,
    account_name: str,
    login: str,
    password: str,
) -> None:
    """Отправляем логин и пароль и удаляем сообщение через 5 минут."""
    text = (
        f"Игра: {game_name}\n"
        f"Аккаунт: {account_name}\n"
        f"Логин: {login}\n"
        f"Пароль: {password}"
    )
    message = await context.bot.send_message(chat_id=chat_id, text=text)
    # Планируем удаление сообщения через 5 минут
    context.application.create_task(_delete_message_after_delay(context, message.chat_id, message.message_id))


async def _delete_message_after_delay(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    message_id: int,
    delay: int = 300,
) -> None:
    await asyncio.sleep(delay)
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        logger.exception("Ошибка при удалении сообщения с логином/паролем")


async def _start_mail_check_if_needed(context: ContextTypes.DEFAULT_TYPE, chat_id: int) -> None:
    """Запускаем проверку почты, если в чате ещё не идёт проверка."""
    if chat_id in _chats_with_active_mail_check:
        await context.bot.send_message(
            chat_id=chat_id,
            text="Проверка почты уже запущена. Если код подошёл — нажмите кнопку «Получил код».",
        )
        return

    _chats_requested_stop.discard(chat_id)
    _chats_with_active_mail_check.add(chat_id)

    await context.bot.send_message(
        chat_id=chat_id,
        text="Начинаю проверять почту на новые коды Steam Guard в течение 5 минут.",
        reply_markup=build_got_code_keyboard(),
    )

    context.application.create_task(_mail_check_loop(context, chat_id))


async def _mail_check_loop(context: ContextTypes.DEFAULT_TYPE, chat_id: int) -> None:
    """Цикл проверки почты: каждые N секунд пытаемся вытащить новый код."""
    try:
        end_time = asyncio.get_event_loop().time() + MAIL_CHECK_DURATION_SECONDS

        while asyncio.get_event_loop().time() < end_time:
            if chat_id in _chats_requested_stop:
                _chats_requested_stop.discard(chat_id)
                await context.bot.send_message(chat_id=chat_id, text="Проверка почты остановлена.")
                break

            code = await fetch_latest_steam_code()
            if code:
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=f"Ваш код Steam Guard: {code}",
                    reply_markup=build_got_code_keyboard(),
                )

            await asyncio.sleep(MAIL_CHECK_INTERVAL_SECONDS)
        else:
            await context.bot.send_message(
                chat_id=chat_id,
                text="Проверка почты автоматически остановлена через 5 минут.",
            )

    except Exception:
        logger.exception("Ошибка в цикле проверки почты")
    finally:
        _chats_with_active_mail_check.discard(chat_id)
        _chats_requested_stop.discard(chat_id)


async def _handle_got_code(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка текста 'Получил код'."""
    chat_id = update.effective_chat.id

    if chat_id in _chats_with_active_mail_check:
        _chats_requested_stop.add(chat_id)
        await update.message.reply_text(
            "Вы подтвердили получение кода. Проверка почты скоро будет остановлена."
        )
    else:
        await update.message.reply_text("Сейчас проверка почты не запущена.")


async def check_pending_users(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /check — только для администратора. Показывает список ожидающих пользователей."""
    user_id = update.effective_user.id
    if user_id != ADMIN_TELEGRAM_ID:
        await update.message.reply_text("Эта команда доступна только администратору.")
        return

    pending = get_pending_users()
    if not pending:
        await update.message.reply_text("Нет пользователей, ожидающих подтверждения.")
        return

    lines = ["Пользователи, ожидающие подтверждения:"]
    for row in pending:
        lines.append(
            f"ID: {row['telegram_id']}, "
            f"Telegram: {row['telegram_name']}, "
            f"Имя: {row['registered_name']}"
        )

    lines.append("\nЧтобы принять пользователя: /accept <telegram_id>")
    await update.message.reply_text("\n".join(lines))


async def accept_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /accept <telegram_id> — только для администратора."""
    user_id = update.effective_user.id
    if user_id != ADMIN_TELEGRAM_ID:
        await update.message.reply_text("Эта команда доступна только администратору.")
        return

    if not context.args or len(context.args) != 1:
        await update.message.reply_text("Использование: /accept <telegram_id>")
        return

    try:
        target_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("telegram_id должен быть числом.")
        return

    if set_user_accepted(target_id, True):
        await update.message.reply_text(f"Пользователь {target_id} успешно подтверждён.")

        # Пытаемся уведомить самого пользователя, если он когда-то начинал диалог с ботом
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text="Ваш аккаунт подтверждён! Теперь вы можете использовать команду /accounts.",
            )
        except Exception:
            logger.exception("Не удалось отправить сообщение пользователю %s", target_id)
    else:
        await update.message.reply_text("Пользователь с таким ID не найден.")


async def text_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Обработчик всех текстовых сообщений (кроме команд).
    Здесь:
      • регистрируем пользователя (если нужно),
      • обрабатываем 'Получил код',
      • либо отвечаем, что команда не распознана.
    """
    text = (update.message.text or "").strip()

    # 1. Пользователь нажал кнопку 'Получил код'
    if text.lower() == "получил код":
        await _handle_got_code(update, context)
        return

    user = update.effective_user
    telegram_id = user.id

    db_user = get_user(telegram_id)
    awaiting_registration = context.user_data.get("awaiting_registration", False)

    # 2. Если пользователь ещё не в базе или мы явно ждём от него имя — считаем это регистрацией
    if awaiting_registration or not db_user:
        await _handle_registration(update, context)
        return

    # 3. Любой другой текст
    await update.message.reply_text("Команда не распознана. Используйте /accounts, /help или /start.")
