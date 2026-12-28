"""Gmail でメールを送るプログラム（OAuth 認証）。

宛先は、.env の GMAIL_TO に書いたアドレス（または、実行するときにうしろに書いたアドレス）です。

準備:
    1. Google Cloud のプロジェクトで「Gmail API」を有効にする
    2. client_secret.json をこのフォルダに置く（ドライブの課題と同じもの）
    3. .env に送り先を書く
         GMAIL_TO=送り先のメールアドレス

使い方:
    .venv/bin/python send_gmail.py                        # .env の GMAIL_TO に送る
    .venv/bin/python send_gmail.py someone@example.com    # 指定したアドレスに送る
    初回だけブラウザが開くので、自分のアカウントでログインして「許可」を押す。
"""

import base64
import os
import sys
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv
from google.auth.exceptions import TransportError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ログインの部分は upload_to_drive.py で作ったものを借りる
from upload_to_drive import CLIENT_SECRET_FILE, explain_login_error, login

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

# Gmail 用の通行証（ほかの token とは別に保存する。GitHub に上げない）
TOKEN_FILE = BASE_DIR / "token_gmail.json"

# このプログラムに許可する操作の範囲：メールを「送る」だけ（受信箱は読めない）
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def make_message(to, subject, body):
    """メールを組み立てて、Gmail API に渡せる形（base64）にする。"""
    message = EmailMessage()
    message["To"] = to            # 宛先
    message["Subject"] = subject  # 件名
    message.set_content(body)     # 本文
    # メールを「英数字だけの文字列」に変換する（Gmail API の決まり）
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    return {"raw": raw}


def explain_http_error(error):
    """Google から返ってきたエラーの種類に合わせて、原因と直し方を表示する。"""
    status = error.resp.status
    message = str(error)

    print(f"⚠ Gmail からエラーが返されました（エラー番号 {status}）。")
    if status == 403 and ("has not been used" in message or "SERVICE_DISABLED" in message
                          or "accessNotConfigured" in message):
        print("  【原因】このプロジェクトで Gmail API が有効になっていません。")
        print("  【直し方】Google Cloud の「API とサービス」→「ライブラリ」で")
        print("  「Gmail API」を検索して「有効にする」を押してください。")
        print("  （有効にしてから使えるようになるまで、数分かかることがあります）")
    elif status == 400:
        print("  【原因】宛先のメールアドレスの書き方がまちがっています。")
        print("  【直し方】.env の GMAIL_TO（または指定したアドレス）を確認してください。")
    elif status in (401, 403):
        print("  【原因】メールを送る許可がありません。")
        print("  【直し方】token_gmail.json を削除して、もう一度実行し、ログイン画面で「許可」を押してください。")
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

    # 宛先を決める（うしろに書いたアドレス → なければ .env の GMAIL_TO）
    to = sys.argv[1] if len(sys.argv) > 1 else os.getenv("GMAIL_TO")
    if not to:
        print("⚠ 送り先のメールアドレスが決まっていません。")
        print("  【直し方】.env に次の1行を書いてください:")
        print("    GMAIL_TO=送り先のメールアドレス")
        sys.exit(1)

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    subject = "【練習】Gmail API からのテストメール"
    body = (
        "このメールは Python から Gmail API で送りました。\n"
        f"送信日時: {now}\n"
    )

    try:
        credentials = login(scopes=SCOPES, token_file=TOKEN_FILE)
    except TransportError:
        print("⚠ Google に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)
    except Exception as error:  # ログイン中のいろいろな失敗をまとめて受け止める
        explain_login_error(error)
        sys.exit(1)

    try:
        service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
        print(f"メールを送ります → {to}")
        # userId="me" は「ログインしている自分」から送るという意味
        sent = service.users().messages().send(userId="me", body=make_message(to, subject, body)).execute()
    except TransportError:
        print("⚠ Google に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)
    except HttpError as error:
        explain_http_error(error)
        sys.exit(1)

    print("✅ メールを送りました！")
    print(f"  宛先      : {to}")
    print(f"  件名      : {subject}")
    print(f"  メールID  : {sent['id']}")


if __name__ == "__main__":
    main()
