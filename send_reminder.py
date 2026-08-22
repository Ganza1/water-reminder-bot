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
    shared_secret = os.environ.get("BOT_SHARED_SECRET")
    subscribers_url = os.environ.get(
        "SUBSCRIBERS_URL",
        "https://water-reminder-bot.vercel.app/api/subscribers",
    )
    if not token or not shared_secret:
        raise RuntimeError("TELEGRAM_BOT_TOKEN and BOT_SHARED_SECRET are required")

    now = datetime.now(MOSCOW)
    if now.hour not in ALLOWED_HOURS:
        print(f"Skip: {now:%H:%M} Europe/Moscow")
        return

    list_request = urllib.request.Request(
        subscribers_url,
        headers={"Authorization": f"Bearer {shared_secret}"},
    )
    with urllib.request.urlopen(list_request, timeout=20) as response:
        subscribers = json.load(response).get("subscribers", [])

    sent = 0
    for chat_id in subscribers:
        body = json.dumps({"chat_id": chat_id, "text": TEXT}).encode()
        request = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                if response.status == 200:
                    sent += 1
        except urllib.error.HTTPError as error:
            print(f"Telegram returned HTTP {error.code} for {chat_id}", file=sys.stderr)

    print(f"Sent {sent}/{len(subscribers)} reminders at {now:%H:%M} Europe/Moscow")


if __name__ == "__main__":
    main()
