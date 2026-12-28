"""Google Meet のミーティングを作って、参加リンクを表示するプログラム（OAuth 認証）。

準備:
    1. Google Cloud のプロジェクトで「Google Meet REST API」を有効にする
    2. client_secret.json をこのフォルダに置く（ドライブの課題と同じもの）

使い方:
    .venv/bin/python create_meet.py
    初回だけブラウザが開くので、自分のアカウントでログインして「許可」を押す。
    2回目からは token_meet.json を使うので、ブラウザは開かない。
"""

import sys
from pathlib import Path

from google.auth.exceptions import TransportError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ログインの部分は upload_to_drive.py で作ったものを借りる
from upload_to_drive import CLIENT_SECRET_FILE, explain_login_error, login

BASE_DIR = Path(__file__).parent

# Meet 用の通行証（ドライブ用の token.json とは別に保存する。GitHub に上げない）
TOKEN_FILE = BASE_DIR / "token_meet.json"

# このプログラムに許可する操作の範囲：
# 「このアプリが作ったミーティングだけ」を作ったり見たりできる
SCOPES = ["https://www.googleapis.com/auth/meetings.space.created"]


def create_meeting(service):
    """新しいミーティング（Meet では「スペース」と呼ぶ）を作り、その情報を返す。"""
    return service.spaces().create(body={}).execute()


def explain_http_error(error):
    """Google から返ってきたエラーの種類に合わせて、原因と直し方を表示する。"""
    status = error.resp.status
    message = str(error)

    print(f"⚠ Google Meet からエラーが返されました（エラー番号 {status}）。")
    if status == 403 and ("has not been used" in message or "SERVICE_DISABLED" in message
                          or "accessNotConfigured" in message):
        print("  【原因】このプロジェクトで Google Meet REST API が有効になっていません。")
        print("  【直し方】Google Cloud の「API とサービス」→「ライブラリ」で")
        print("  「Google Meet REST API」を検索して「有効にする」を押してください。")
        print("  （有効にしてから使えるようになるまで、数分かかることがあります）")
    elif status in (401, 403):
        print("  【原因】ミーティングを作る許可がありません。")
        print("  【直し方】token_meet.json を削除して、もう一度実行し、ログイン画面で「許可」を押してください。")
    elif status == 429:
        print("  【原因】短い時間にたくさん送りすぎました。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    else:
        print("  【原因】Google 側で問題が起きた可能性があります。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    print(f"  （くわしい内容: {error.reason}）")


def main():
    if not CLIENT_SECRET_FILE.exists() and not TOKEN_FILE.exists():
        print(f"⚠ 鍵ファイルが見つかりません: {CLIENT_SECRET_FILE}")
        print("  【直し方】OAuth クライアント ID の JSON を client_secret.json という名前で置いてください。")
        sys.exit(1)

    try:
        credentials = login(scopes=SCOPES, token_file=TOKEN_FILE)
    except TransportError:
        print("⚠ Google に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)
    except Exception as error:  # ログイン中のいろいろな失敗をまとめて受け止める
        explain_login_error(error)
        sys.exit(1)

    try:
        service = build("meet", "v2", credentials=credentials, cache_discovery=False)
        print("Google Meet のミーティングを作ります…")
        space = create_meeting(service)
    except TransportError:
        print("⚠ Google に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)
    except HttpError as error:
        explain_http_error(error)
        sys.exit(1)

    print("✅ ミーティングを作りました！")
    print(f"  会議コード  : {space['meetingCode']}")
    print(f"  参加リンク  : {space['meetingUri']}")


if __name__ == "__main__":
    main()
