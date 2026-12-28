"""LINE 公式アカウントから、メッセージを送るプログラム（LINE Messaging API）。

準備:
    1. LINE 公式アカウントを作り、「Messaging API」を有効にする
    2. LINE Developers コンソールで、次の 2 つをコピーする
         ・チャネルアクセストークン（長期）…「Messaging API設定」タブのいちばん下
         ・あなたのユーザーID（U で始まる）…「チャネル基本設定」タブのいちばん下
    3. 自分の LINE で、その公式アカウントを「友だち追加」する
    4. .env に次の 2 行を書く
         LINE_CHANNEL_ACCESS_TOKEN=…
         LINE_USER_ID=U…

使い方:
    .venv/bin/python send_line.py                    # 練習用のメッセージを送る
    .venv/bin/python send_line.py "こんにちは！"       # 指定したメッセージを送る
"""

import os
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

# チャネルアクセストークン（秘密の情報なので .env に書き、GitHub に上げない）
ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
USER_ID = os.getenv("LINE_USER_ID")  # 送り先（あなた）のユーザーID

PUSH_URL = "https://api.line.me/v2/bot/message/push"  # 1人にメッセージを送る場所


def check_settings():
    """.env に 2 つの値が書いてあるかを確かめ、足りなければ直し方を表示して終わる。"""
    missing = [name for name, value in [
        ("LINE_CHANNEL_ACCESS_TOKEN", ACCESS_TOKEN),
        ("LINE_USER_ID", USER_ID),
    ] if not value]
    if missing:
        print("⚠ LINE の設定が .env に書かれていません: " + ", ".join(missing))
        print("  【直し方】LINE Developers コンソールで値をコピーして、.env に次のように書いてください:")
        for name in missing:
            print(f"    {name}=…")
        sys.exit(1)


def send_message(text):
    """USER_ID の人に、テキストのメッセージを送る。LINE からの返事を返す。"""
    body = {
        "to": USER_ID,                                 # 送り先
        "messages": [{"type": "text", "text": text}],  # 送るもの（type=text は「文字」）
    }
    return requests.post(
        PUSH_URL,
        headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},  # トークンで本人確認
        json=body,
        timeout=30,
    )


def explain_error(response):
    """LINE から返ってきたエラーの種類に合わせて、原因と直し方を表示する。"""
    status = response.status_code
    print(f"⚠ 送れませんでした（エラー番号 {status}）。")
    if status == 401:
        print("  【原因】チャネルアクセストークンがまちがっています。")
        print("  【直し方】「Messaging API設定」タブのいちばん下で、トークンをコピーし直して .env に貼ってください。")
    elif status == 400:
        print("  【原因】送り先のユーザーIDがまちがっています。")
        print("  【直し方】「チャネル基本設定」タブの「あなたのユーザーID」（U で始まる）を .env に貼ってください。")
    elif status == 429:
        print("  【原因】送れる回数の上限に達しました（無料プランは月200通まで）。")
        print("  【直し方】来月まで待つか、LINE 公式アカウントの管理画面で上限を確認してください。")
    else:
        print("  【原因】LINE 側で問題が起きた可能性があります。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    print(f"  （くわしい内容: {response.text}）")


def main():
    check_settings()

    # 送るメッセージを決める（うしろに書いた文 → なければ練習用の文）
    if len(sys.argv) > 1:
        text = sys.argv[1]
    else:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        text = f"Python から LINE Messaging API で送る練習をしました。（{now}）"

    print(f"LINE に送ります: {text}")
    try:
        response = send_message(text)
    except requests.exceptions.RequestException:
        print("⚠ LINE に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)

    if response.status_code != 200:  # 200 = 成功の合図
        explain_error(response)
        sys.exit(1)

    print("✅ 送りました！ スマホの LINE を見てください。")
    print("  （届かないときは、公式アカウントを友だち追加しているか確認してください）")


if __name__ == "__main__":
    main()
