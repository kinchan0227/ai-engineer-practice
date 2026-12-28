"""Google ドキュメントを新しく作って、文章を書き込むプログラム（OAuth 認証）。

1. 新しいドキュメントを作る（このとき ID がもらえる）
2. その ID を使って、指定した文章を書き込む
3. ドキュメント名・ID・リンクを表示する

ログインは upload_to_drive.py と同じしくみ（token.json）を使います。

使い方:
    .venv/bin/python create_doc.py                       # 練習用の文章を書き込む
    .venv/bin/python create_doc.py "書きたい文章"         # 指定した文章を書き込む
"""

import sys
from datetime import datetime

from google.auth.exceptions import TransportError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ログインの部分は upload_to_drive.py で作ったものを、そのまま借りる
from upload_to_drive import CLIENT_SECRET_FILE, TOKEN_FILE, explain_login_error, login


def create_document(service, title):
    """新しいドキュメントを作り、その ID を返す。"""
    document = service.documents().create(body={"title": title}).execute()
    return document["documentId"]  # 作ったドキュメントの ID


def insert_text(service, document_id, text):
    """ドキュメントの先頭に文章を書き込む。"""
    requests = [
        {
            "insertText": {
                "location": {"index": 1},  # 1 = 本文のいちばん最初
                "text": text,
            }
        }
    ]
    service.documents().batchUpdate(documentId=document_id, body={"requests": requests}).execute()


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
    elif status in (401, 403):
        print("  【原因】ドキュメントを作る許可がありません。")
        print("  【直し方】token.json を削除して、もう一度実行し、ログイン画面で「許可」を押してください。")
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

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    title = f"API練習ドキュメント {now}"

    # 書き込む文章を決める（指定されればその文章、なければ練習用の文章）
    if len(sys.argv) > 1:
        text = sys.argv[1]
    else:
        text = "このドキュメントは Python から Google ドキュメント API で作りました。"

    try:
        credentials = login()
    except TransportError:
        print("⚠ Google に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)
    except Exception as error:  # ログイン中のいろいろな失敗をまとめて受け止める
        explain_login_error(error)
        sys.exit(1)

    try:
        service = build("docs", "v1", credentials=credentials, cache_discovery=False)
        print(f"新しいドキュメントを作ります: {title}")
        document_id = create_document(service, title)
        print(f"作れました。ID: {document_id}")
        print(f"文章を書き込みます: {text}")
        insert_text(service, document_id, text)
    except TransportError:
        print("⚠ Google に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)
    except HttpError as error:
        explain_http_error(error)
        sys.exit(1)

    print("✅ できました！")
    print(f"  ドキュメント名: {title}")
    print(f"  リンク        : https://docs.google.com/document/d/{document_id}/edit")


if __name__ == "__main__":
    main()
