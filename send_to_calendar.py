"""Google カレンダーに予定を入れるプログラム（サービスアカウント認証）。

明日の 10:00〜11:00 に「AIエンジニア勉強」という予定を入れる練習用です。

準備:
    1. Google Cloud のプロジェクトで「Google Calendar API」を有効にする
    2. 鍵ファイル service_account.json を、このフォルダに置く（スプレッドシートと同じもの）
    3. 予定を入れたいカレンダーを、サービスアカウントのメールアドレスに
       「予定の変更」の権限で共有する
    4. .env に次の1行を書く
         CALENDAR_ID=カレンダーID

使い方:
    .venv/bin/python send_to_calendar.py
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from google.auth.exceptions import RefreshError, TransportError
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

# サービスアカウントの鍵ファイル（秘密の情報なので GitHub に上げない）
SERVICE_ACCOUNT_FILE = BASE_DIR / "service_account.json"
CALENDAR_ID = os.getenv("CALENDAR_ID")

# このプログラムに許可する操作の範囲：カレンダーの予定の読み書きだけ
SCOPES = ["https://www.googleapis.com/auth/calendar.events"]

# 日本時間で予定を作る
TIMEZONE = "Asia/Tokyo"

# 入れる予定の内容
EVENT_TITLE = "AIエンジニア勉強"
START_HOUR = 10  # 開始：10時
END_HOUR = 11    # 終了：11時


def check_settings():
    """準備ができているかを確かめ、足りなければ理由と直し方を表示して終わる。"""
    if not SERVICE_ACCOUNT_FILE.exists():
        print(f"⚠ 鍵ファイルが見つかりません: {SERVICE_ACCOUNT_FILE}")
        print("  【直し方】Google Cloud でダウンロードした JSON ファイルを、")
        print("  service_account.json という名前でこのフォルダに置いてください。")
        sys.exit(1)
    if not CALENDAR_ID:
        print("⚠ カレンダーIDが設定されていません。")
        print("  【直し方】.env に次の1行を書いてください:")
        print("    CALENDAR_ID=カレンダーID")
        print("  カレンダーIDは、Google カレンダーの「設定と共有」→「カレンダーの統合」にあります。")
        sys.exit(1)


def make_event():
    """明日の10時〜11時の予定データを作る。"""
    tokyo = ZoneInfo(TIMEZONE)
    tomorrow = datetime.now(tokyo).date() + timedelta(days=1)

    start = datetime(tomorrow.year, tomorrow.month, tomorrow.day, START_HOUR, 0, tzinfo=tokyo)
    end = datetime(tomorrow.year, tomorrow.month, tomorrow.day, END_HOUR, 0, tzinfo=tokyo)

    # Google カレンダーが決めている「予定」の形（辞書）で作る
    return {
        "summary": EVENT_TITLE,  # 予定のタイトル
        "description": "Python から send_to_calendar.py で登録した練習用の予定です。",
        "start": {"dateTime": start.isoformat(), "timeZone": TIMEZONE},
        "end": {"dateTime": end.isoformat(), "timeZone": TIMEZONE},
    }


def connect_calendar():
    """サービスアカウントで Google にログインし、カレンダーを操作する窓口を作る。"""
    credentials = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    return build("calendar", "v3", credentials=credentials, cache_discovery=False)


def explain_http_error(error):
    """Google から返ってきたエラーの種類に合わせて、原因と直し方を表示する。"""
    status = error.resp.status
    message = str(error)

    print(f"⚠ Google カレンダーからエラーが返されました（エラー番号 {status}）。")

    if status == 404:
        print("  【原因】カレンダーが見つかりません。")
        print("  【直し方】次の2つを確認してください。")
        print("    ・.env の CALENDAR_ID が正しいか（前後に空白が入っていないか）")
        print("    ・カレンダーを、サービスアカウントのメールアドレスに共有したか")
    elif status == 403 and ("has not been used" in message or "SERVICE_DISABLED" in message
                            or "accessNotConfigured" in message):
        print("  【原因】このプロジェクトで Google Calendar API が有効になっていません。")
        print("  【直し方】Google Cloud の「API とサービス」→「ライブラリ」で")
        print("  「Google Calendar API」を検索して「有効にする」を押してください。")
        print("  （有効にしてから使えるようになるまで、数分かかることがあります）")
    elif status == 403:
        print("  【原因】カレンダーに予定を書き込む権限がありません。")
        print("  【直し方】Google カレンダーの「設定と共有」→「特定のユーザーとの共有」で、")
        print("  サービスアカウントの権限を「予定の変更」にしてください。")
        print("  （「予定の表示」だけだと、読むことはできても書き込めません）")
    elif status == 400:
        print("  【原因】送った予定のデータの形が正しくありません。")
        print("  【直し方】make_event() の中の日時やタイトルの書き方を確認してください。")
    elif status == 429:
        print("  【原因】短い時間にたくさん送りすぎました。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    else:
        print("  【原因】Google 側で問題が起きた可能性があります。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    print(f"  （くわしい内容: {error.reason}）")


def main():
    check_settings()
    event = make_event()

    print(f"予定「{event['summary']}」を登録します。")
    print(f"  日時: {event['start']['dateTime'][:16].replace('T', ' ')} 〜 "
          f"{event['end']['dateTime'][11:16]}")

    try:
        service = connect_calendar()
        created = service.events().insert(calendarId=CALENDAR_ID, body=event).execute()
    except (RefreshError, ValueError, KeyError):
        print("⚠ サービスアカウントの鍵でログインできませんでした。")
        print("  【原因】鍵ファイルが壊れているか、鍵が削除されています。")
        print("  【直し方】service_account.json が、Google Cloud でダウンロードしたファイル")
        print("  そのままか確認してください。鍵を削除した場合は、新しい鍵を作り直してください。")
        sys.exit(1)
    except TransportError:
        print("⚠ Google に接続できませんでした。")
        print("  【原因】インターネットにつながっていない可能性があります。")
        print("  【直し方】Wi-Fi などの接続を確認して、もう一度実行してください。")
        sys.exit(1)
    except HttpError as error:
        explain_http_error(error)
        sys.exit(1)

    print("✅ 予定を登録しました！")
    print(f"  予定のリンク: {created['htmlLink']}")


if __name__ == "__main__":
    main()
