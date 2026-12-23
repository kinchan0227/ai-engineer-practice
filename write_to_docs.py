"""Google ドキュメントに文章を書き足すプログラム（サービスアカウント認証）。

ドキュメントの最後に「今日の日付 + 練習の文」を1行足して、ドキュメントのリンクを表示します。

準備:
    1. Google Cloud のプロジェクトで「Google Docs API」を有効にする
    2. 鍵ファイル service_account.json を、このフォルダに置く（スプレッドシートと同じもの）
    3. 書き込むドキュメントを、サービスアカウントのメールアドレスに「編集者」で共有する
    4. .env に次の1行を書く
         DOCUMENT_ID=ドキュメントのID

使い方:
    .venv/bin/python write_to_docs.py
"""

import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from google.auth.exceptions import RefreshError, TransportError
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

# サービスアカウントの鍵ファイル（秘密の情報なので GitHub に上げない）
SERVICE_ACCOUNT_FILE = BASE_DIR / "service_account.json"
DOCUMENT_ID = os.getenv("DOCUMENT_ID")

# このプログラムに許可する操作の範囲：Google ドキュメントの読み書きだけ
SCOPES = ["https://www.googleapis.com/auth/documents"]

# 書き足す練習の文
PRACTICE_TEXT = "Python から Google ドキュメント API で書き込む練習をしました。"


def check_settings():
    """準備ができているかを確かめ、足りなければ理由と直し方を表示して終わる。"""
    if not SERVICE_ACCOUNT_FILE.exists():
        print(f"⚠ 鍵ファイルが見つかりません: {SERVICE_ACCOUNT_FILE}")
        print("  【直し方】Google Cloud でダウンロードした JSON ファイルを、")
        print("  service_account.json という名前でこのフォルダに置いてください。")
        sys.exit(1)
    if not DOCUMENT_ID:
        print("⚠ ドキュメントIDが設定されていません。")
        print("  【直し方】.env に次の1行を書いてください:")
        print("    DOCUMENT_ID=ドキュメントのID")
        print("  IDは、ドキュメントの URL の /d/ と /edit のあいだの部分です。")
        sys.exit(1)


def connect_docs():
    """サービスアカウントで Google にログインし、ドキュメントを操作する窓口を作る。"""
    credentials = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    return build("docs", "v1", credentials=credentials, cache_discovery=False)


def is_empty(document):
    """ドキュメントが空っぽ（改行1つだけ）かどうかを調べる。"""
    content = document["body"]["content"]
    # 空のドキュメントでも、最後に改行が1つだけ入っている（endIndex が 2 以下）
    return content[-1]["endIndex"] <= 2


def append_line(service, text):
    """ドキュメントの最後に1行書き足し、ドキュメントのタイトルを返す。"""
    document = service.documents().get(documentId=DOCUMENT_ID).execute()

    # すでに文章があるなら、改行してから書く（前の行とくっつかないように）
    if not is_empty(document):
        text = "\n" + text

    requests = [
        {
            "insertText": {
                "endOfSegmentLocation": {},  # 本文のいちばん最後
                "text": text,
            }
        }
    ]
    service.documents().batchUpdate(documentId=DOCUMENT_ID, body={"requests": requests}).execute()
    return document["title"]


def explain_http_error(error):
    """Google から返ってきたエラーの種類に合わせて、原因と直し方を表示する。"""
    status = error.resp.status
    message = str(error)

    print(f"⚠ Google ドキュメントからエラーが返されました（エラー番号 {status}）。")
    if status == 403 and ("has not been used" in message or "SERVICE_DISABLED" in message
                          or "accessNotConfigured" in message):
        print("  【原因】このプロジェクトで Google Docs API が有効になっていません。")
        print("  【直し方】Google Cloud の「API とサービス」→「ライブラリ」で")
        print("  「Google Docs API」を検索して「有効にする」を押してください。")
        print("  （有効にしてから使えるようになるまで、数分かかることがあります）")
    elif status == 404:
        print("  【原因】ドキュメントが見つかりません。")
        print("  【直し方】.env の DOCUMENT_ID が正しいか（前後に空白が入っていないか）を")
        print("  確認してください。")
    elif status == 403:
        print("  【原因】このドキュメントを見る・書く権限がありません。")
        print("  【直し方】ドキュメントの右上の「共有」から、サービスアカウントの")
        print("  メールアドレスを「編集者」で追加してください。")
        print("  （「閲覧者」や「閲覧者（コメント可）」では書き込めません）")
    elif status == 400:
        print("  【原因】送ったデータの形が正しくありません。")
        print("  【直し方】append_line() の中の requests の書き方を確認してください。")
    elif status == 429:
        print("  【原因】短い時間にたくさん送りすぎました。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    else:
        print("  【原因】Google 側で問題が起きた可能性があります。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    print(f"  （くわしい内容: {error.reason}）")


def main():
    check_settings()

    today = datetime.now().strftime("%Y-%m-%d")
    line = f"{today} {PRACTICE_TEXT}"
    print(f"ドキュメントの最後に次の1行を書き足します:\n  {line}")

    try:
        service = connect_docs()
        title = append_line(service, line)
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

    print("✅ 書き足しました！")
    print(f"  ドキュメント名: {title}")
    print(f"  リンク        : https://docs.google.com/document/d/{DOCUMENT_ID}/edit")


if __name__ == "__main__":
    main()
