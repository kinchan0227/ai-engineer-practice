"""LINE API 追加機能: 今日の予定を LINE に送る。

Google カレンダーから今日の予定を取り、文にまとめて、LINE 公式アカウントから自分に送ります。

使い方:
    .venv/bin/python line_today.py
"""

import sys

import requests
from google.auth.exceptions import TransportError
from googleapiclient.errors import HttpError

# カレンダーの部分は calendar_today.py、LINE の部分は send_line.py で作ったものを借りる
from calendar_today import format_time, get_calendar_service, get_today_events
from send_line import check_settings, explain_error, send_message


def today_events_text():
    """今日の予定を、LINE で送る文にまとめる。"""
    service = get_calendar_service()
    now, events = get_today_events(service)

    lines = [f"おはようございます☺️ 今日 {now:%m/%d} の予定です。"]
    if not events:
        lines.append("今日の予定はありません🌿")
    for event in events:
        lines.append(f"・{format_time(event)} {event.get('summary', '（タイトルなし）')}")
    return "\n".join(lines)  # 1行ずつ改行でつなげて、1つの文にする


def main():
    check_settings()  # .env に LINE のトークンとユーザーIDがあるか確かめる

    try:
        text = today_events_text()
    except (TransportError, HttpError) as error:
        print(f"⚠ カレンダーの予定を取れませんでした: {error}")
        print("  【直し方】先に .venv/bin/python calendar_today.py が動くか確かめてください。")
        sys.exit(1)

    print("LINE に送ります:")
    print(text)

    try:
        response = send_message(text)
    except requests.exceptions.RequestException:
        print("⚠ LINE に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)

    if response.status_code != 200:
        explain_error(response)
        sys.exit(1)
    print("✅ 送りました！ スマホの LINE を見てください。")


if __name__ == "__main__":
    main()
