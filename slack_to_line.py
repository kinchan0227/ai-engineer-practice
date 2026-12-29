"""Slack のメッセージを取得して、Gemini で要約し、LINE に送るツール。

流れ:
    ① Slack のチャンネルから、直近 24 時間のメッセージを取る
    ② Gemini（AI）で 3〜5 行に要約する
    ③ LINE に送る

準備（.env に書くもの）:
    SLACK_BOT_TOKEN / SLACK_CHANNEL        … Slack の課題と同じ
    LINE_CHANNEL_ACCESS_TOKEN / LINE_USER_ID … LINE の課題と同じ
    GEMINI_API_KEY                          … Google AI Studio で作った鍵

    Slack アプリには「channels:history」（メッセージを読む権限）が必要。

使い方:
    .venv/bin/python slack_to_line.py
"""

import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

# LINE に送る部分は send_line.py で作ったものを借りる
from send_line import check_settings as check_line_settings
from send_line import explain_error as explain_line_error
from send_line import send_message

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_CHANNEL = os.getenv("SLACK_CHANNEL")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

HOURS = 24  # 何時間前までのメッセージを取るか


# ---------- ① Slack からメッセージを取る ----------
def fetch_slack_messages():
    """チャンネルの直近 HOURS 時間のメッセージを、古い順のリストで返す。"""
    response = requests.get(
        "https://slack.com/api/conversations.history",  # メッセージ履歴を取る場所
        headers={"Authorization": f"Bearer {SLACK_BOT_TOKEN}"},
        params={
            "channel": SLACK_CHANNEL,
            "oldest": time.time() - HOURS * 60 * 60,  # この時刻より新しいものだけ
            "limit": 100,                             # 最大 100 件
        },
        timeout=30,
    ).json()

    if not response.get("ok"):
        error = response.get("error")
        print(f"⚠ Slack からメッセージを取れませんでした（エラー: {error}）。")
        if error == "missing_scope":
            print("  【直し方】https://api.slack.com/apps → アプリ →「OAuth & Permissions」の")
            print("  「Bot Token Scopes」に channels:history を追加し、「Reinstall to Workspace」を押してください。")
        elif error == "not_in_channel":
            print("  【直し方】Slack でそのチャンネルを開き、「/invite @アプリ名」と送ってください。")
        sys.exit(1)

    # Slack は新しい順で返すので、reversed で古い順にする。文字のあるものだけ取り出す
    return [m["text"] for m in reversed(response["messages"]) if m.get("text")]


# ---------- ② Gemini で要約する ----------
def summarize(messages):
    """メッセージのリストを、Gemini で短く要約した文にする。"""
    prompt = (
        "次の Slack のメッセージを、日本語で 3〜5 行の箇条書き（・で始める）に要約してください。"
        "大事な連絡や締め切りがあれば、必ず入れてください。\n\n"
        + "\n".join(f"- {m}" for m in messages)
    )
    response = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
        headers={"x-goog-api-key": GEMINI_API_KEY},       # 鍵を見せる
        json={"contents": [{"parts": [{"text": prompt}]}]},  # AI に渡す文
        timeout=60,
    )
    if response.status_code != 200:
        print(f"⚠ Gemini で要約できませんでした（エラー番号 {response.status_code}）。")
        if response.status_code in (400, 403):
            print("  【直し方】.env の GEMINI_API_KEY が正しいか確認してください。")
        elif response.status_code == 429:
            print("  【直し方】無料で使える回数を超えました。少し待ってから実行してください。")
        print(f"  （くわしい内容: {response.text[:300]}）")
        sys.exit(1)
    # AI の答えは candidates → content → parts → text の中に入っている
    return response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()


def main():
    # 準備ができているか確かめる
    missing = [n for n, v in [("SLACK_BOT_TOKEN", SLACK_BOT_TOKEN), ("SLACK_CHANNEL", SLACK_CHANNEL),
                              ("GEMINI_API_KEY", GEMINI_API_KEY)] if not v]
    if missing:
        print("⚠ .env に書かれていません: " + ", ".join(missing))
        sys.exit(1)
    check_line_settings()

    try:
        print(f"① Slack から直近 {HOURS} 時間のメッセージを取ります…")
        messages = fetch_slack_messages()
        print(f"   {len(messages)} 件ありました。")

        if messages:
            print("② Gemini で要約します…")
            summary = summarize(messages)
        else:
            summary = "・新しいメッセージはありませんでした。"

        text = f"📢 Slack の要約（直近 {HOURS} 時間・{len(messages)} 件）\n{summary}"
        print("③ LINE に送ります:\n" + text)
        response = send_message(text)
    except requests.exceptions.RequestException:
        print("⚠ インターネットに接続できませんでした。接続を確認してください。")
        sys.exit(1)

    if response.status_code != 200:
        explain_line_error(response)
        sys.exit(1)
    print("✅ 送りました！ スマホの LINE を見てください。")


if __name__ == "__main__":
    main()
