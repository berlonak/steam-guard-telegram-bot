# Steam Guard Mail → Telegram Bot
# copyright by berlonak
# telegram: @Kilax123

Telegram-бот для приватного использования: помогает выдавать доступ к аккаунтам (по одобрению администратора) и автоматически пересылает последние коды Steam Guard, читая почту по IMAP.

> Важно: используйте только для аккаунтов и почты, к которым у вас есть законный доступ и разрешение.

## Возможности
- Регистрация пользователей и ручное одобрение администратором
- Выбор игры и аккаунта из SQLite-базы
- Отправка логина/пароля выбранного аккаунта (со временем автоудаления сообщения)
- Автоматическая проверка почты и пересылка свежих Steam Guard кодов в течение ограниченного времени

## Команды
- `/start` — старт и регистрация
- `/help` — подсказка по использованию
- `/accounts` — выбор игры и аккаунта
- `/check` — (админ) список ожидающих подтверждения
- `/accept <telegram_id>` — (админ) принять пользователя

## Установка
1. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   
# Database schema (SQLite)

## users
- telegram_id INTEGER PRIMARY KEY
- telegram_name TEXT
- registered_name TEXT
- accepted INTEGER DEFAULT 0

## accounts
- game_name TEXT
- account_name TEXT
- login TEXT
- password TEXT

## Лицензия

Copyright 2026 berlonak. Распространяется по лицензии [Apache License 2.0](LICENSE).
