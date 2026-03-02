# copyright by berlonak
# telegram: @Kilax123

"""
keyboards.py — функции для создания клавиатур Telegram.
"""

from typing import Iterable

from telegram import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
)


def build_games_keyboard(game_names: Iterable[str]) -> InlineKeyboardMarkup:
    """Инлайн-клавиатура со списком игр."""
    keyboard = [
        [InlineKeyboardButton(text=game_name, callback_data=f"game:{game_name}")]
        for game_name in game_names
    ]
    return InlineKeyboardMarkup(keyboard)


def build_accounts_keyboard(accounts: Iterable[dict]) -> InlineKeyboardMarkup:
    """
    Инлайн-клавиатура со списком аккаунтов.
    Ожидаем, что в каждом элементе есть поля 'id' и 'account_name'.
    """
    keyboard = [
        [
            InlineKeyboardButton(
                text=acc["account_name"],
                callback_data=f"acc:{acc['id']}",
            )
        ]
        for acc in accounts
    ]
    return InlineKeyboardMarkup(keyboard)


def build_got_code_keyboard() -> ReplyKeyboardMarkup:
    """Обычная клавиатура с кнопкой 'Получил код'."""
    keyboard = [[KeyboardButton("Получил код")]]
    return ReplyKeyboardMarkup(
        keyboard,
        one_time_keyboard=True,
        resize_keyboard=True,
    )
