"""Slack の指定したチャンネルに、メッセージを投稿するプログラム。

認証には Slack アプリの「Bot トークン（xoxb- で始まる文字列）」を使います。

準備:
    1. https://api.slack.com/apps で「Create New App」→「From scratch」でアプリを作る
    2. 「OAuth & Permissions」→「Bot Token Scopes」に chat:write（投稿する権限）を追加する
    3. 同じ画面の「Install to Workspace」を押し、「Bot User OAuth Token」をコピーする
    4. Slack で投稿したいチャンネルを開き、「/invite @アプリ名」でアプリを招待する
    5. .env に次の2行を書く
         SLACK_BOT_TOKEN=xoxb-…
         SLACK_CHANNEL=チャンネルID（例: C0123456789）

使い方:
    .venv/bin/python post_slack.py                     # 練習用のメッセージを投稿
    .venv/bin/python post_slack.py "こんにちは！"        # 指定したメッセージを投稿
"""

import os
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

# Slack の Bot トークン（秘密の情報なので .env に書き、GitHub に上げない）
BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
CHANNEL = os.getenv("SLACK_CHANNEL")

POST_URL = "https://slack.com/api/chat.postMessage"  # メッセージを投稿する場所

# Slack が返すエラーの名前と、その原因・直し方
ERROR_HELP = {
    "invalid_auth": ("トークンがまちがっています。",
                     ".env の SLACK_BOT_TOKEN を「Bot User OAuth Token」からコピーし直してください。"),
    "not_authed": ("トークンが送られていません。",
                   ".env に SLACK_BOT_TOKEN を書いてください。"),
    "token_revoked": ("トークンが無効になっています。",
                      "アプリを「Reinstall to Workspace」して、新しいトークンを .env に書いてください。"),
    "missing_scope": ("アプリに「投稿する権限（chat:write）」がありません。",
                      "「OAuth & Permissions」の「Bot Token Scopes」に chat:write を追加し、"
                      "「Reinstall to Workspace」を押してください。"),
    "channel_not_found": ("チャンネルが見つかりません。",
                          ".env の SLACK_CHANNEL を確認してください（チャンネル名を右クリック→"
                          "「チャンネル詳細を表示」のいちばん下に ID があります）。"),
    "not_in_channel": ("アプリがチャンネルに入っていません。",
                       "Slack でそのチャンネルを開き、「/invite @アプリ名」と送ってください。"),
    "ratelimited": ("短い時間にたくさん送りすぎました。",
                    "少し待ってから、もう一度実行してください。"),
}


def check_settings():
    """.env に 2 つの値が書いてあるかを確かめ、足りなければ直し方を表示して終わる。"""
    missing = [name for name, value in [
        ("SLACK_BOT_TOKEN", BOT_TOKEN),
        ("SLACK_CHANNEL", CHANNEL),
    ] if not value]
    if missing:
        print("⚠ Slack の設定が .env に書かれていません: " + ", ".join(missing))
        print("  【直し方】.env に次のように書いてください:")
        for name in missing:
            print(f"    {name}=…")
        sys.exit(1)


def post_message(text):
    """チャンネルにメッセージを投稿し、Slack からの返事を返す。"""
    response = requests.post(
        POST_URL,
        headers={"Authorization": f"Bearer {BOT_TOKEN}"},  # トークンを見せて本人確認
        json={"channel": CHANNEL, "text": text},          # どこに・何を投稿するか
        timeout=30,
    )
    return response.json()


def main():
    check_settings()

    # 投稿するメッセージを決める（うしろに書いた文 → なければ練習用の文）
    if len(sys.argv) > 1:
        text = sys.argv[1]
    else:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        text = f"Python から Slack API で投稿する練習をしました。（{now}）"

    print(f"Slack に投稿します: {text}")
    try:
        result = post_message(text)
    except requests.exceptions.RequestException:
        print("⚠ Slack に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)

    # Slack は成功すると "ok": True、失敗すると "ok": False と "error"（エラーの名前）を返す
    if not result.get("ok"):
        error = result.get("error", "unknown")
        reason, fix = ERROR_HELP.get(error, ("Slack 側で問題が起きた可能性があります。",
                                             "少し待ってから、もう一度実行してください。"))
        print(f"⚠ 投稿できませんでした（エラー: {error}）。")
        print(f"  【原因】{reason}")
        print(f"  【直し方】{fix}")
        sys.exit(1)

    print("✅ 投稿しました！")
    print(f"  チャンネル: {result['channel']}")
    print(f"  投稿時刻  : {result['ts']}（Slack が投稿ごとに付ける番号）")


if __name__ == "__main__":
    main()
