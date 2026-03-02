# copyright by berlonak
# telegram: @Kilax123

"""
db.py — работа с базой данных.

Схема БД остаётся прежней:
    users(
        telegram_id INTEGER PRIMARY KEY,
        telegram_name TEXT,
        registered_name TEXT,
        accepted INTEGER DEFAULT 0
    )

    accounts(
        game_name TEXT,
        account_name TEXT,
        login TEXT,
        password TEXT
    )
"""

import sqlite3
from typing import List, Optional

from config import DB_PATH

_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
_conn.row_factory = sqlite3.Row


def init_db() -> None:
    """Создаём таблицы, если их ещё нет (существующие данные не трогаем)."""
    cur = _conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            telegram_id INTEGER PRIMARY KEY,
            telegram_name TEXT,
            registered_name TEXT,
            accepted INTEGER DEFAULT 0
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            game_name TEXT,
            account_name TEXT,
            login TEXT,
            password TEXT
        )
        """
    )

    _conn.commit()


def get_user(telegram_id: int) -> Optional[sqlite3.Row]:
    cur = _conn.cursor()
    cur.execute(
        "SELECT telegram_id, telegram_name, registered_name, accepted "
        "FROM users WHERE telegram_id = ?",
        (telegram_id,),
    )
    return cur.fetchone()


def create_user(telegram_id: int, telegram_name: str, registered_name: str) -> None:
    """Добавляем пользователя с accepted = 0, если его ещё нет."""
    cur = _conn.cursor()
    cur.execute(
        """
        INSERT OR IGNORE INTO users (telegram_id, telegram_name, registered_name, accepted)
        VALUES (?, ?, ?, 0)
        """,
        (telegram_id, telegram_name, registered_name),
    )
    _conn.commit()


def set_user_accepted(telegram_id: int, accepted: bool = True) -> bool:
    """Помечаем пользователя как принятый / отклонённый. Возвращаем True, если что-то обновили."""
    cur = _conn.cursor()
    cur.execute(
        "UPDATE users SET accepted = ? WHERE telegram_id = ?",
        (1 if accepted else 0, telegram_id),
    )
    _conn.commit()
    return cur.rowcount > 0


def get_pending_users() -> List[sqlite3.Row]:
    """Список пользователей, которые ждут одобрения (accepted = 0)."""
    cur = _conn.cursor()
    cur.execute(
        "SELECT telegram_id, telegram_name, registered_name "
        "FROM users WHERE accepted = 0"
    )
    return cur.fetchall()


def get_games() -> List[str]:
    """Список названий игр из таблицы accounts."""
    cur = _conn.cursor()
    cur.execute(
        "SELECT DISTINCT game_name FROM accounts WHERE game_name IS NOT NULL "
        "ORDER BY game_name"
    )
    rows = cur.fetchall()
    return [row["game_name"] for row in rows]


def get_accounts_for_game(game_name: str) -> List[sqlite3.Row]:
    """Список аккаунтов для указанной игры. row['id'] — это rowid."""
    cur = _conn.cursor()
    cur.execute(
        """
        SELECT rowid AS id, game_name, account_name
        FROM accounts
        WHERE game_name = ?
        ORDER BY account_name
        """,
        (game_name,),
    )
    return cur.fetchall()


def get_account_by_id(account_id: int) -> Optional[sqlite3.Row]:
    """Получаем логин/пароль по rowid."""
    cur = _conn.cursor()
    cur.execute(
        """
        SELECT rowid AS id, game_name, account_name, login, password
        FROM accounts
        WHERE rowid = ?
        """,
        (account_id,),
    )
    return cur.fetchone()
