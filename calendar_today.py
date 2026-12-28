"""Google Calendar API 追加機能: 今日の予定を表示する（OAuth 認証）。

使い方:
    .venv/bin/python calendar_today.py
    初回だけブラウザが開くので、自分のアカウントでログインして「許可」を押す。
"""

import datetime
import sys
from pathlib import Path

from google.auth.exceptions import TransportError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ログインの部分は upload_to_drive.py で作ったものを借りる
from upload_to_drive import explain_login_error, login

BASE_DIR = Path(__file__).parent

# カレンダー用の通行証（ドライブ用の token.json とは別に保存する。GitHub に上げない）
TOKEN_FILE = BASE_DIR / "token_calendar.json"

# このプログラムに許可する操作の範囲：カレンダーを「見る」だけ（予定の追加や削除はできない）
SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]

JST = datetime.timezone(datetime.timedelta(hours=9))  # 日本時間


def get_calendar_service():
    """ログインして、カレンダーを操作する窓口を作る。"""
    credentials = login(scopes=SCOPES, token_file=TOKEN_FILE)
    return build("calendar", "v3", credentials=credentials, cache_discovery=False)


def get_today_events(service):
    """今日の 0 時から明日の 0 時までの予定を、始まる時間の順に返す。"""
    now = datetime.datetime.now(JST)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)  # 今日の 0 時
    end = start + datetime.timedelta(days=1)                        # 明日の 0 時

    result = service.events().list(
        calendarId="primary",         # primary = 自分のメインのカレンダー
        timeMin=start.isoformat(),    # この時間から
        timeMax=end.isoformat(),      # この時間まで
        singleEvents=True,            # くり返しの予定も 1 回ずつに分けてもらう
        orderBy="startTime",          # 始まる時間の順に並べる
    ).execute()
    return now, result.get("items", [])


def format_time(event):
    """予定の開始時刻を「10:00」や「終日」の形にする。"""
    if "dateTime" in event["start"]:  # 時間が決まっている予定
        return datetime.datetime.fromisoformat(event["start"]["dateTime"]).astimezone(JST).strftime("%H:%M")
    return "終日"                       # 終日の予定は date だけが入っている


def main():
    try:
        service = get_calendar_service()
        now, events = get_today_events(service)
    except TransportError:
        print("⚠ Google に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)
    except HttpError as error:
        print(f"⚠ Google カレンダーからエラーが返されました（エラー番号 {error.resp.status}）。")
        if "has not been used" in str(error) or "SERVICE_DISABLED" in str(error):
            print("  【直し方】Google Cloud の「API とサービス」→「ライブラリ」で")
            print("  「Google Calendar API」を検索して「有効にする」を押してください。")
        else:
            print("  【直し方】token_calendar.json を削除して、もう一度実行し、「許可」を押してください。")
        sys.exit(1)
    except Exception as error:  # ログイン中のいろいろな失敗をまとめて受け止める
        explain_login_error(error)
        sys.exit(1)

    print(f"今日 {now:%Y-%m-%d} の予定は {len(events)} 件です。")
    for event in events:
        print(f"- {format_time(event)} {event.get('summary', '（タイトルなし）')}")


if __name__ == "__main__":
    main()
