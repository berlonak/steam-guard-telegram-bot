# copyright by berlonak
# telegram: @Kilax123

"""
mail_service.py — работа с почтой и получение кода Steam Guard.
"""

import asyncio
import imaplib
import email
import logging
import re
from email.header import decode_header
from email.utils import parsedate_to_datetime
from typing import Optional

from config import EMAIL, EMAIL_PASSWORD, IMAP_SERVER, IMAP_PORT

logger = logging.getLogger(__name__)

_last_processed_datetime = None  # дата последнего обработанного письма (чтобы не слать один и тот же код)


def _connect_to_mail() -> imaplib.IMAP4_SSL:
    """Подключаемся к почтовому серверу и логинимся."""
    mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
    mail.login(EMAIL, EMAIL_PASSWORD)
    return mail


def _decode_subject(msg: email.message.Message) -> str:
    header = msg.get("Subject")
    if not header:
        return ""
    decoded, encoding = decode_header(header)[0]
    if isinstance(decoded, bytes):
        try:
            return decoded.decode(encoding or "utf-8", errors="ignore")
        except Exception:
            return decoded.decode("utf-8", errors="ignore")
    return str(decoded)


def _extract_body(msg: email.message.Message) -> str:
    """Достаём текст письма (plain или html)."""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() in ("text/plain", "text/html"):
                payload = part.get_payload(decode=True)
                if not payload:
                    continue
                charset = part.get_content_charset() or "utf-8"
                try:
                    return payload.decode(charset, errors="ignore")
                except Exception:
                    continue
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            try:
                return payload.decode(charset, errors="ignore")
            except Exception:
                pass
    return ""


def fetch_latest_steam_code_sync() -> Optional[str]:
    """
    Синхронно получаем самый свежий код Steam Guard из последних писем.

    Чтобы не спамить один и тот же код, запоминаем дату последнего
    обработанного письма и возвращаем только более новые.
    """
    global _last_processed_datetime

    try:
        mail = _connect_to_mail()
    except Exception:
        logger.exception("Не удалось подключиться к почтовому серверу")
        return None

    try:
        status, _ = mail.select("INBOX")
        if status != "OK":
            logger.warning("Не удалось выбрать папку INBOX: %s", status)
            return None

        # Ищем письма только от Steam.
        status, data = mail.search(None, '(FROM "noreply@steampowered.com")')
        if status != "OK":
            logger.warning("Ошибка поиска писем от Steam: %s", status)
            return None

        mail_ids = data[0].split()
        if not mail_ids:
            return None

        # Берём последние 10 писем, чтобы не крутить всю историю.
        mail_ids = mail_ids[-10:]

        latest_code: Optional[str] = None
        latest_time = _last_processed_datetime

        # Идём от самых новых к более старым.
        for email_id in reversed(mail_ids):
            status, msg_data = mail.fetch(email_id, "(RFC822)")
            if status != "OK":
                logger.warning("Ошибка получения письма %s", email_id)
                continue

            for response_part in msg_data:
                if not isinstance(response_part, tuple):
                    continue
                msg = email.message_from_bytes(response_part[1])

                subject = _decode_subject(msg)
                if "Steam" not in subject:
                    continue

                date_header = msg.get("Date")
                msg_datetime = None
                if date_header:
                    try:
                        msg_datetime = parsedate_to_datetime(date_header)
                    except Exception:
                        logger.debug("Не удалось распарсить дату письма: %s", date_header)

                # Если уже обрабатывали письма до этой даты — пропускаем.
                if _last_processed_datetime and msg_datetime and msg_datetime <= _last_processed_datetime:
                    continue

                body = _extract_body(msg)
                if not body:
                    continue

                # Регулярка для 5-значного кода (буквы/цифры).
                match = re.search(r"\b([A-Z0-9]{5})\b", body)
                if match:
                    code = match.group(1)
                    # Берём самый новый код.
                    if not latest_time or (msg_datetime and msg_datetime > latest_time):
                        latest_time = msg_datetime or latest_time
                        latest_code = code

        if latest_code and latest_time:
            _last_processed_datetime = latest_time

        return latest_code

    except Exception:
        logger.exception("Ошибка при проверке почты")
        return None
    finally:
        try:
            mail.close()
        except Exception:
            pass
        try:
            mail.logout()
        except Exception:
            pass


async def fetch_latest_steam_code() -> Optional[str]:
    """Асинхронная обёртка над fetch_latest_steam_code_sync, чтобы не блокировать event-loop."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, fetch_latest_steam_code_sync)
