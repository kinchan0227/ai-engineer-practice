"""Google ドライブにファイルをアップロードするプログラム（OAuth 認証）。

練習用のテキストファイルを作り、あなたの Google ドライブにアップロードして、
ファイル名とリンクを表示します。

OAuth は「あなた本人として」ログインする方式なので、あなたのドライブの容量に保存できます。

準備:
    1. Google Cloud のプロジェクトで「Google Drive API」を有効にする
    2. 「OAuth 同意画面」を設定し、テストユーザーに自分の Gmail を追加する
    3. 「OAuth クライアント ID（デスクトップ アプリ）」の JSON を
       client_secret.json という名前でこのフォルダに置く

使い方:
    .venv/bin/python upload_to_drive.py                         # 練習用のテキストファイルを作って送る
    .venv/bin/python upload_to_drive.py graphs/pie_chart.png    # 指定したファイルを送る
    初回だけブラウザが開くので、自分のアカウントでログインして「許可」を押す。
    2回目からは token.json を使うので、ブラウザは開かない。
"""

import mimetypes
import sys
from datetime import datetime
from pathlib import Path

from google.auth.exceptions import RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

BASE_DIR = Path(__file__).parent

# OAuth クライアントの鍵ファイル（秘密の情報なので GitHub に上げない）
CLIENT_SECRET_FILE = BASE_DIR / "client_secret.json"

# ログインに成功したときに保存される「通行証」（秘密の情報なので GitHub に上げない）
TOKEN_FILE = BASE_DIR / "token.json"

# このプログラムに許可する操作の範囲：
# 「このアプリが作ったファイルだけ」を扱える。ほかのファイルは見ることもできない
SCOPES = ["https://www.googleapis.com/auth/drive.file"]

# ログイン画面での操作を待つ最大秒数（5分）
LOGIN_TIMEOUT_SECONDS = 300

# 練習用に作るテキストファイル
PRACTICE_FILE = BASE_DIR / "drive_practice.txt"


def make_practice_file():
    """練習用のテキストファイルを作り、その場所を返す。"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    text = (
        "これは Google ドライブ API の練習用ファイルです。\n"
        f"作成日時: {now}\n"
        "upload_to_drive.py（OAuth 版）からアップロードしました。\n"
    )
    PRACTICE_FILE.write_text(text, encoding="utf-8")
    return PRACTICE_FILE


def login(scopes=SCOPES, token_file=TOKEN_FILE):
    """OAuth でログインして、認証情報（通行証）を返す。

    scopes（許可の範囲）と token_file（通行証の保存先）は、ほかのプログラムから変えられる。

    1. token.json があれば、それを使う（ブラウザは開かない）
    2. 期限切れなら、自動で更新する
    3. どちらもだめなら、ブラウザを開いてログインしてもらう
    """
    credentials = None

    if token_file.exists():
        credentials = Credentials.from_authorized_user_file(str(token_file), scopes)

    if credentials and credentials.valid:
        return credentials  # そのまま使える

    if credentials and credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())  # 期限切れの通行証を更新する
        except RefreshError:
            credentials = None  # 更新できなければ、ログインからやり直す

    if not credentials or not credentials.valid:
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_FILE), scopes)
        print("ブラウザでログイン画面を開きます。自分のアカウントでログインして「許可」を押してください。")
        credentials = flow.run_local_server(
            port=0,  # 空いている番号を自動で使う
            timeout_seconds=LOGIN_TIMEOUT_SECONDS,
            authorization_prompt_message="（ブラウザが開かないときは、次の URL を開いてください）\n{url}\n",
            success_message="ログインできました。このタブを閉じて、ターミナルに戻ってください。",
        )

    # 次回からログインしなくて済むように、通行証を保存する（自分だけが読める設定にする）
    token_file.write_text(credentials.to_json(), encoding="utf-8")
    token_file.chmod(0o600)
    return credentials


def upload(service, file_path):
    """ファイルをドライブにアップロードし、ドライブ上のファイル情報を返す。"""
    metadata = {"name": file_path.name}  # ドライブ上でのファイル名（元のファイル名と同じ）

    # ファイルの種類（MIME タイプ）を拡張子から調べる。わからなければ「ただのデータ」として送る
    mimetype, _ = mimetypes.guess_type(file_path.name)
    media = MediaFileUpload(str(file_path), mimetype=mimetype or "application/octet-stream")
    return service.files().create(
        body=metadata,
        media_body=media,
        fields="id, name, webViewLink",  # 返してほしい情報（ID・名前・リンク）
    ).execute()


def explain_login_error(error):
    """ログインに失敗したときの、原因と直し方を表示する。"""
    message = str(error)
    print("⚠ ログインできませんでした。")
    if "access_denied" in message:
        print("  【原因】ログイン画面で「キャンセル」が押されたか、テストユーザーに入っていません。")
        print("  【直し方】Google Cloud の「OAuth 同意画面」→「対象」（テストユーザー）に")
        print("  自分の Gmail を追加してから、もう一度実行して「許可」を押してください。")
    elif "timed out" in message.lower() or "timeout" in message.lower() or "NoneType" in message:
        print(f"  【原因】{LOGIN_TIMEOUT_SECONDS // 60}分以内にログインが終わりませんでした。")
        print("  【直し方】もう一度実行して、開いたブラウザでログインと「許可」をしてください。")
    else:
        print("  【原因】ログインの途中で問題が起きました。")
        print("  【直し方】もう一度実行してください。何度も失敗するときは、")
        print("  client_secret.json が「デスクトップ アプリ」用か確認してください。")
    print(f"  （くわしい内容: {error}）")


def explain_http_error(error):
    """Google から返ってきたエラーの種類に合わせて、原因と直し方を表示する。"""
    status = error.resp.status
    message = str(error)

    print(f"⚠ Google ドライブからエラーが返されました（エラー番号 {status}）。")
    if status == 403 and ("has not been used" in message or "SERVICE_DISABLED" in message
                          or "accessNotConfigured" in message):
        print("  【原因】このプロジェクトで Google Drive API が有効になっていません。")
        print("  【直し方】Google Cloud の「API とサービス」→「ライブラリ」で")
        print("  「Google Drive API」を検索して「有効にする」を押してください。")
    elif status == 403 and "storageQuotaExceeded" in message:
        print("  【原因】あなたの Google ドライブの容量がいっぱいです。")
        print("  【直し方】いらないファイルを削除して、容量を空けてください。")
    elif status in (401, 403):
        print("  【原因】ドライブにファイルを作る許可がありません。")
        print("  【直し方】token.json を削除して、もう一度実行し、ログイン画面で")
        print("  ドライブへのアクセスにチェックを入れて「許可」を押してください。")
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
        print("  【直し方】Google Cloud でダウンロードした「OAuth クライアント ID」の JSON を、")
        print("  client_secret.json という名前でこのフォルダに置いてください。")
        sys.exit(1)

    # 送るファイルを決める（指定されればそのファイル、なければ練習用ファイルを作る）
    if len(sys.argv) > 1:
        file_path = Path(sys.argv[1])
        if not file_path.is_file():
            print(f"⚠ ファイルが見つかりません: {file_path}")
            print("  【直し方】ファイル名と場所が正しいか確認してください。")
            sys.exit(1)
    else:
        file_path = make_practice_file()
        print(f"練習用ファイルを作りました: {file_path.name}")
    print(f"送るファイル: {file_path}")

    try:
        credentials = login()
    except TransportError:
        print("⚠ Google に接続できませんでした。")
        print("  【直し方】インターネットの接続を確認して、もう一度実行してください。")
        sys.exit(1)
    except Exception as error:  # ログイン中のいろいろな失敗をまとめて受け止める
        explain_login_error(error)
        sys.exit(1)

    print("Google ドライブにアップロードします…")

    try:
        service = build("drive", "v3", credentials=credentials, cache_discovery=False)
        uploaded = upload(service, file_path)
    except TransportError:
        print("⚠ Google に接続できませんでした。")
        print("  【直し方】インターネットの接続を確認して、もう一度実行してください。")
        sys.exit(1)
    except HttpError as error:
        explain_http_error(error)
        sys.exit(1)

    print("✅ アップロードしました！")
    print(f"  ファイル名: {uploaded['name']}")
    print(f"  リンク    : {uploaded['webViewLink']}")


if __name__ == "__main__":
    main()
