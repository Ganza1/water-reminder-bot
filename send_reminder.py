import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo


MOSCOW = ZoneInfo("Europe/Moscow")
ALLOWED_HOURS = set(range(8, 23))
TEXT = "💧 Пора пить воду!"


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required")

    now = datetime.now(MOSCOW)
    if now.hour not in ALLOWED_HOURS:
        print(f"Skip: {now:%H:%M} Europe/Moscow")
        return

    body = json.dumps({"chat_id": chat_id, "text": TEXT}).encode()
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            if response.status != 200:
                raise RuntimeError(f"Telegram returned HTTP {response.status}")
    except urllib.error.HTTPError as error:
        print(f"Telegram returned HTTP {error.code}", file=sys.stderr)
        raise

    print(f"Reminder sent at {now:%H:%M} Europe/Moscow")


if __name__ == "__main__":
    main()
