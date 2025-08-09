import os
import sys
from typing import Optional

import requests


MAX_MESSAGE_LENGTH = 3900  # Telegram limit is ~4096 chars. Keep a safety margin.


def _truncate_message(text: str) -> str:
    if not text:
        return ""
    if len(text) <= MAX_MESSAGE_LENGTH:
        return text
    return text[:MAX_MESSAGE_LENGTH] + "\n… (truncated)"


def send_telegram_message(text: str) -> bool:
    token: Optional[str] = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id: Optional[str] = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        print("[telegram] missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID", file=sys.stderr)
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": _truncate_message(text),
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }

    try:
        resp = requests.post(url, json=payload, timeout=15)
        if not resp.ok:
            print(f"[telegram] send failed status={resp.status_code} body={resp.text}", file=sys.stderr)
        return resp.ok
    except Exception as e:
        print(f"[telegram] exception: {e}", file=sys.stderr)
        return False
