"""YouTube で動画を検索して、タイトルと URL を表示するプログラム（OAuth 認証）。

準備:
    1. Google Cloud のプロジェクトで「YouTube Data API v3」を有効にする
    2. client_secret.json をこのフォルダに置く（ドライブの課題と同じもの）

使い方:
    .venv/bin/python search_youtube.py                 # 「Python 入門」で検索
    .venv/bin/python search_youtube.py "AI エンジニア"   # 指定したキーワードで検索
    初回だけブラウザが開くので、自分のアカウントでログインして「許可」を押す。
"""

import html
import sys
from pathlib import Path

from google.auth.exceptions import TransportError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ログインの部分は upload_to_drive.py で作ったものを借りる
from upload_to_drive import CLIENT_SECRET_FILE, explain_login_error, login

BASE_DIR = Path(__file__).parent

# YouTube 用の通行証（ほかの token とは別に保存する。GitHub に上げない）
TOKEN_FILE = BASE_DIR / "token_youtube.json"

# このプログラムに許可する操作の範囲：YouTube を「見る」だけ（投稿や削除はできない）
SCOPES = ["https://www.googleapis.com/auth/youtube.readonly"]

DEFAULT_KEYWORD = "Python 入門"
MAX_RESULTS = 5  # 表示する動画の数


def search_videos(service, keyword):
    """キーワードで動画を検索し、(タイトル, URL) のリストを返す。"""
    response = service.search().list(
        q=keyword,                # 検索するキーワード
        part="snippet",           # タイトルなどの基本情報をもらう
        type="video",             # 動画だけ（チャンネルや再生リストは除く）
        maxResults=MAX_RESULTS,   # 何件もらうか
    ).execute()

    videos = []
    for item in response["items"]:
        # タイトルは「&amp;」のような記号の書き方で届くので、ふつうの文字に戻す
        title = html.unescape(item["snippet"]["title"])
        video_id = item["id"]["videoId"]  # 動画ごとの ID
        url = f"https://www.youtube.com/watch?v={video_id}"
        videos.append((title, url))
    return videos


def explain_http_error(error):
    """Google から返ってきたエラーの種類に合わせて、原因と直し方を表示する。"""
    status = error.resp.status
    message = str(error)

    print(f"⚠ YouTube からエラーが返されました（エラー番号 {status}）。")
    if status == 403 and ("has not been used" in message or "SERVICE_DISABLED" in message
                          or "accessNotConfigured" in message):
        print("  【原因】このプロジェクトで YouTube Data API v3 が有効になっていません。")
        print("  【直し方】Google Cloud の「API とサービス」→「ライブラリ」で")
        print("  「YouTube Data API v3」を検索して「有効にする」を押してください。")
        print("  （有効にしてから使えるようになるまで、数分かかることがあります）")
    elif status == 403 and "quota" in message.lower():
        print("  【原因】今日使える回数（クォータ）を使い切りました。")
        print("  【直し方】日本時間の夕方（17時ごろ）に回数がリセットされるので、それまで待ってください。")
    elif status in (401, 403):
        print("  【原因】YouTube を見る許可がありません。")
        print("  【直し方】token_youtube.json を削除して、もう一度実行し、ログイン画面で「許可」を押してください。")
    else:
        print("  【原因】Google 側で問題が起きた可能性があります。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    print(f"  （くわしい内容: {error.reason}）")


def main():
    if not CLIENT_SECRET_FILE.exists() and not TOKEN_FILE.exists():
        print(f"⚠ 鍵ファイルが見つかりません: {CLIENT_SECRET_FILE}")
        print("  【直し方】OAuth クライアント ID の JSON を client_secret.json という名前で置いてください。")
        sys.exit(1)

    # キーワードを決める（うしろに書いた言葉 → なければ「Python 入門」）
    keyword = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_KEYWORD

    try:
        credentials = login(scopes=SCOPES, token_file=TOKEN_FILE)
    except TransportError:
        print("⚠ Google に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)
    except Exception as error:  # ログイン中のいろいろな失敗をまとめて受け止める
        explain_login_error(error)
        sys.exit(1)

    try:
        service = build("youtube", "v3", credentials=credentials, cache_discovery=False)
        print(f"「{keyword}」で YouTube を検索します…\n")
        videos = search_videos(service, keyword)
    except TransportError:
        print("⚠ Google に接続できませんでした。インターネットの接続を確認してください。")
        sys.exit(1)
    except HttpError as error:
        explain_http_error(error)
        sys.exit(1)

    if not videos:
        print("動画が見つかりませんでした。別のキーワードで試してください。")
        return

    # enumerate で「1, 2, 3…」と番号を付けながら表示する
    for number, (title, url) in enumerate(videos, start=1):
        print(f"{number}. {title}")
        print(f"   {url}")
    print(f"\n✅ {len(videos)} 件の動画を表示しました。")


if __name__ == "__main__":
    main()
