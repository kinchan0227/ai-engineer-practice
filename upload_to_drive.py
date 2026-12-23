"""Google ドライブにファイルをアップロードするプログラム（サービスアカウント認証）。

練習用のテキストファイルを作り、ドライブにアップロードして、ファイル名とリンクを表示します。

準備:
    1. Google Cloud のプロジェクトで「Google Drive API」を有効にする
    2. 鍵ファイル service_account.json を、このフォルダに置く（スプレッドシートと同じもの）
    3. （共有ドライブに入れる場合だけ）.env に次の1行を書く
         DRIVE_FOLDER_ID=共有ドライブ（またはその中のフォルダ）のID

使い方:
    .venv/bin/python upload_to_drive.py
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
from googleapiclient.http import MediaFileUpload

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

# サービスアカウントの鍵ファイル（秘密の情報なので GitHub に上げない）
SERVICE_ACCOUNT_FILE = BASE_DIR / "service_account.json"

# アップロード先のフォルダ（書かなければ、サービスアカウント自身のドライブ）
DRIVE_FOLDER_ID = os.getenv("DRIVE_FOLDER_ID")

# このプログラムに許可する操作の範囲：
# 「このアプリが作ったファイルだけ」を扱える。ほかのファイルは見ることもできない
SCOPES = ["https://www.googleapis.com/auth/drive.file"]

# 練習用に作るテキストファイル
PRACTICE_FILE = BASE_DIR / "drive_practice.txt"


def make_practice_file():
    """練習用のテキストファイルを作り、その場所を返す。"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    text = (
        "これは Google ドライブ API の練習用ファイルです。\n"
        f"作成日時: {now}\n"
        "upload_to_drive.py からアップロードしました。\n"
    )
    PRACTICE_FILE.write_text(text, encoding="utf-8")
    return PRACTICE_FILE


def connect_drive():
    """サービスアカウントで Google にログインし、ドライブを操作する窓口を作る。"""
    credentials = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    return build("drive", "v3", credentials=credentials, cache_discovery=False)


def upload(service, file_path):
    """ファイルをドライブにアップロードし、ドライブ上のファイル情報を返す。"""
    upload_name = f"AIエンジニア練習_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    metadata = {"name": upload_name}  # ドライブ上でのファイル名
    if DRIVE_FOLDER_ID:
        metadata["parents"] = [DRIVE_FOLDER_ID]  # 入れる先のフォルダ

    media = MediaFileUpload(str(file_path), mimetype="text/plain")  # 送るファイルの中身
    return service.files().create(
        body=metadata,
        media_body=media,
        fields="id, name, webViewLink",  # 返してほしい情報（ID・名前・リンク）
        supportsAllDrives=True,          # 共有ドライブにも入れられるようにする
    ).execute()


def explain_storage_quota_error():
    """サービスアカウントに保存容量がないときの、理由と対処法を表示する。"""
    print("⚠ アップロードできませんでした：サービスアカウントには保存容量がありません。")
    print()
    print("  【理由】")
    print("  サービスアカウントは「プログラム専用のアカウント」で、自分のドライブの容量（0GB）を")
    print("  持っていません。アップロードしたファイルの持ち主はサービスアカウントになるため、")
    print("  あなたのフォルダを共有しても、容量はサービスアカウント側で数えられて失敗します。")
    print()
    print("  【対処法 1】OAuth に切り替える（個人の Gmail アカウントならこちら）")
    print("  あなた自身の Google アカウントとしてログインして、あなたの容量を使う方法です。")
    print("    1. Google Cloud の「API とサービス」→「OAuth 同意画面」を設定する")
    print("       （ユーザーの種類は「外部」、テストユーザーに自分の Gmail を追加）")
    print("    2. 「認証情報」→「認証情報を作成」→「OAuth クライアント ID」")
    print("       →「デスクトップ アプリ」で作成し、JSON をダウンロードする")
    print("    3. pip install google-auth-oauthlib で、ログイン用の道具を入れる")
    print("    4. プログラムのログイン部分を、サービスアカウントから OAuth に書き換える")
    print("       （初回だけブラウザが開き、自分のアカウントでログインして許可する）")
    print()
    print("  【対処法 2】共有ドライブを使う（Google Workspace を使っている場合だけ）")
    print("  共有ドライブのファイルは組織の容量を使うので、サービスアカウントでも保存できます。")
    print("  共有ドライブにサービスアカウントを「コンテンツ管理者」で追加し、")
    print("  .env に DRIVE_FOLDER_ID=共有ドライブのID を書いてください。")


def explain_http_error(error):
    """Google から返ってきたエラーの種類に合わせて、原因と直し方を表示する。"""
    status = error.resp.status
    message = str(error)

    if status == 403 and "storageQuotaExceeded" in message:
        explain_storage_quota_error()
        return

    print(f"⚠ Google ドライブからエラーが返されました（エラー番号 {status}）。")
    if status == 403 and ("has not been used" in message or "SERVICE_DISABLED" in message
                          or "accessNotConfigured" in message):
        print("  【原因】このプロジェクトで Google Drive API が有効になっていません。")
        print("  【直し方】Google Cloud の「API とサービス」→「ライブラリ」で")
        print("  「Google Drive API」を検索して「有効にする」を押してください。")
        print("  （有効にしてから使えるようになるまで、数分かかることがあります）")
    elif status == 404:
        print("  【原因】アップロード先のフォルダが見つかりません。")
        print("  【直し方】.env の DRIVE_FOLDER_ID が正しいか、そのフォルダを")
        print("  サービスアカウントに共有しているかを確認してください。")
    elif status == 403:
        print("  【原因】そのフォルダにファイルを作る権限がありません。")
        print("  【直し方】フォルダ（共有ドライブ）を、サービスアカウントに")
        print("  「編集者」または「コンテンツ管理者」で共有してください。")
    elif status == 429:
        print("  【原因】短い時間にたくさん送りすぎました。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    else:
        print("  【原因】Google 側で問題が起きた可能性があります。")
        print("  【直し方】少し待ってから、もう一度実行してください。")
    print(f"  （くわしい内容: {error.reason}）")


def main():
    if not SERVICE_ACCOUNT_FILE.exists():
        print(f"⚠ 鍵ファイルが見つかりません: {SERVICE_ACCOUNT_FILE}")
        print("  【直し方】Google Cloud でダウンロードした JSON ファイルを、")
        print("  service_account.json という名前でこのフォルダに置いてください。")
        sys.exit(1)

    file_path = make_practice_file()
    print(f"練習用ファイルを作りました: {file_path.name}")
    print("Google ドライブにアップロードします…")

    try:
        service = connect_drive()
        uploaded = upload(service, file_path)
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

    print("✅ アップロードしました！")
    print(f"  ファイル名: {uploaded['name']}")
    print(f"  リンク    : {uploaded['webViewLink']}")


if __name__ == "__main__":
    main()
