"""Zoom の会議を作って、会議ID・パスワード・参加リンクを表示するプログラム。

認証には Zoom の「Server-to-Server OAuth」アプリを使います。

準備:
    1. https://marketplace.zoom.us/ で「Develop」→「Build App」→
       「Server-to-Server OAuth App」を作る
    2. 「Scopes」で meeting:write:meeting（会議を作る権限）を追加して、アプリを「Activate」する
    3. 「App Credentials」にある 3 つの値を .env に書く
         ZOOM_ACCOUNT_ID=…
         ZOOM_CLIENT_ID=…
         ZOOM_CLIENT_SECRET=…

使い方:
    .venv/bin/python create_zoom.py
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

# Zoom アプリの鍵（秘密の情報なので .env に書き、GitHub に上げない）
ACCOUNT_ID = os.getenv("ZOOM_ACCOUNT_ID")
CLIENT_ID = os.getenv("ZOOM_CLIENT_ID")
CLIENT_SECRET = os.getenv("ZOOM_CLIENT_SECRET")

TOKEN_URL = "https://zoom.us/oauth/token"                   # 通行証をもらう場所
MEETING_URL = "https://api.zoom.us/v2/users/me/meetings"   # 自分の会議を作る場所


def check_settings():
    """.env に 3 つの値が書いてあるかを確かめ、足りなければ直し方を表示して終わる。"""
    missing = [name for name, value in [
        ("ZOOM_ACCOUNT_ID", ACCOUNT_ID),
        ("ZOOM_CLIENT_ID", CLIENT_ID),
        ("ZOOM_CLIENT_SECRET", CLIENT_SECRET),
    ] if not value]
    if missing:
        print("⚠ Zoom の鍵が .env に書かれていません: " + ", ".join(missing))
        print("  【直し方】Zoom Marketplace で作った「Server-to-Server OAuth」アプリの")
        print("  「App Credentials」の値を、.env に次のように書いてください:")
        for name in missing:
            print(f"    {name}=…")
        sys.exit(1)


def get_access_token():
    """Zoom から通行証（アクセストークン）をもらう。1時間だけ使える。"""
    response = requests.post(
        TOKEN_URL,
        params={"grant_type": "account_credentials", "account_id": ACCOUNT_ID},
        auth=(CLIENT_ID, CLIENT_SECRET),  # クライアントIDとシークレットで本人確認
        timeout=30,
    )
    if response.status_code != 200:
        print(f"⚠ Zoom にログインできませんでした（エラー番号 {response.status_code}）。")
        print("  【原因】.env の ZOOM_ACCOUNT_ID / ZOOM_CLIENT_ID / ZOOM_CLIENT_SECRET が")
        print("  まちがっているか、アプリが「Activate」されていません。")
        print("  【直し方】Zoom Marketplace のアプリ画面で値をコピーし直し、")
        print("  「Activation」でアプリを有効にしてください。")
        print(f"  （くわしい内容: {response.text}）")
        sys.exit(1)
    return response.json()["access_token"]


def create_meeting(token):
    """明日の10時から1時間の会議を作り、Zoom から返ってきた会議の情報を返す。"""
    tomorrow_10 = (datetime.now() + timedelta(days=1)).replace(hour=10, minute=0, second=0)
    body = {
        "topic": "AIエンジニア勉強会",                       # 会議の名前
        "type": 2,                                         # 2 = 日時を決めた会議
        "start_time": tomorrow_10.strftime("%Y-%m-%dT%H:%M:%S"),
        "duration": 60,                                    # 長さ（分）
        "timezone": "Asia/Tokyo",
    }
    response = requests.post(
        MEETING_URL,
        headers={"Authorization": f"Bearer {token}"},      # 通行証を見せる
        json=body,
        timeout=30,
    )
    if response.status_code != 201:  # 201 = 「作りました」の合図
        explain_error(response)
        sys.exit(1)
    return response.json()


def explain_error(response):
    """Zoom から返ってきたエラーの種類に合わせて、原因と直し方を表示する。"""
    status = response.status_code
    print(f"⚠ Zoom からエラーが返されました（エラー番号 {status}）。")
    if status in (400, 401) and "scope" in response.text.lower():
        print("  【原因】アプリに「会議を作る権限」がありません。")
        print("  【直し方】Zoom Marketplace のアプリ画面の「Scopes」で")
        print("  meeting:write:meeting を追加してください。")
    elif status == 401:
        print("  【原因】通行証が使えません（期限切れなど）。")
        print("  【直し方】もう一度実行してください。")
    elif status == 429:
        print("  【原因】短い時間にたくさん送りすぎました。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    else:
        print("  【原因】Zoom 側で問題が起きた可能性があります。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    print(f"  （くわしい内容: {response.text}）")


def main():
    check_settings()
    try:
        token = get_access_token()
        print("Zoom の会議を作ります…")
        meeting = create_meeting(token)
    except requests.exceptions.RequestException:
        print("⚠ Zoom に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)

    print("✅ 会議を作りました！")
    print(f"  会議名      : {meeting['topic']}")
    print("  開始        : 明日の 10:00（日本時間）から 60 分")
    print(f"  会議ID      : {meeting['id']}")
    print(f"  パスワード  : {meeting.get('password', '（なし）')}")
    print(f"  参加リンク  : {meeting['join_url']}")


if __name__ == "__main__":
    main()
