"""Discord のチャンネルに、ウェブフックでメッセージを送るプログラム。

準備:
    1. Discord のチャンネルの ⚙ →「連携サービス」→「ウェブフック」→「新しいウェブフック」
    2. 「ウェブフック URL をコピー」を押す
    3. .env に次の1行を書く
         DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/…

使い方:
    .venv/bin/python post_discord.py                  # 練習用のメッセージを送る
    .venv/bin/python post_discord.py "こんにちは！"     # 指定したメッセージを送る
"""

import os
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

# ウェブフック URL（この URL を知っている人は誰でも投稿できるので、.env に書き、GitHub に上げない）
WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")


def main():
    if not WEBHOOK_URL:
        print("⚠ ウェブフック URL が .env に書かれていません。")
        print("  【直し方】.env に次の1行を書いてください:")
        print("    DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/…")
        sys.exit(1)

    # 送るメッセージを決める（うしろに書いた文 → なければ練習用の文）
    if len(sys.argv) > 1:
        text = sys.argv[1]
    else:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        text = f"Python から Discord に投稿する練習をしました。（{now}）"

    print(f"Discord に送ります: {text}")
    try:
        # content = 送るメッセージ。ウェブフックは URL そのものが鍵なので、ほかの認証はいらない
        response = requests.post(WEBHOOK_URL, json={"content": text}, timeout=30)
    except requests.exceptions.RequestException:
        print("⚠ Discord に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)

    # 204 = 「受け取りました（返す中身はなし）」という成功の合図
    if response.status_code == 204:
        print("✅ 送りました！ Discord のチャンネルを見てください。")
    elif response.status_code in (401, 404):
        print(f"⚠ 送れませんでした（エラー番号 {response.status_code}）。")
        print("  【原因】ウェブフックが削除されたか、URL がまちがっています。")
        print("  【直し方】Discord で「ウェブフック URL をコピー」し直して、.env に貼ってください。")
        sys.exit(1)
    elif response.status_code == 429:
        print("⚠ 短い時間にたくさん送りすぎました。少し待ってから、もう一度実行してください。")
        sys.exit(1)
    else:
        print(f"⚠ 送れませんでした（エラー番号 {response.status_code}）。")
        print(f"  （くわしい内容: {response.text}）")
        sys.exit(1)


if __name__ == "__main__":
    main()
