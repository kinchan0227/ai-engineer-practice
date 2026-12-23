"""Python から Google スプレッドシートにデータを送るプログラム（サービスアカウント認証）。

準備（くわしくは解説を参照）:
    1. Google Cloud でサービスアカウントを作り、鍵（JSONファイル）をダウンロードする
    2. その JSON ファイルを、このフォルダに service_account.json という名前で置く
    3. 送り先のスプレッドシートを、サービスアカウントのメールアドレスに「編集者」で共有する
    4. .env に次の1行を書く
         SPREADSHEET_ID=スプレッドシートのID

使い方:
    .venv/bin/python send_to_sheets.py              # サンプルデータを送る
    .venv/bin/python send_to_sheets.py データ.csv   # CSVファイルの中身を送る
"""

import csv
import os
import sys
from datetime import datetime
from pathlib import Path

import gspread
from dotenv import load_dotenv
from google.auth.exceptions import RefreshError
from gspread.exceptions import APIError, SpreadsheetNotFound, WorksheetNotFound

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

# サービスアカウントの鍵ファイル（秘密の情報なので GitHub に上げない）
SERVICE_ACCOUNT_FILE = BASE_DIR / "service_account.json"
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
SHEET_NAME = os.getenv("SHEET_NAME", "シート1")  # 送り先のシート（タブ）の名前

# このプログラムに許可する操作の範囲（スプレッドシートの読み書きだけ）
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def sample_rows():
    """送るデータの例。1行が1つのリストで、表の1行分になる。"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return [
        [now, "山田太郎", "数学", 80],
        [now, "鈴木花子", "英語", 92],
        [now, "佐藤次郎", "国語", 65],
    ]


def csv_rows(csv_path):
    """CSVファイルを読み込んで、見出し行を除いた行のリストを返す。"""
    with open(csv_path, encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        next(reader)  # 1行目（見出し）は飛ばす
        return [row for row in reader]


def connect_worksheet():
    """サービスアカウントで Google にログインし、送り先のシートを開く。"""
    client = gspread.service_account(filename=SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    spreadsheet = client.open_by_key(SPREADSHEET_ID)
    return spreadsheet.worksheet(SHEET_NAME)


def check_settings():
    """準備ができているかを確かめ、足りなければ理由を表示して終わる。"""
    if not SERVICE_ACCOUNT_FILE.exists():
        print(f"⚠ 鍵ファイルが見つかりません: {SERVICE_ACCOUNT_FILE}")
        print("  Google Cloud でダウンロードした JSON ファイルを、この名前でフォルダに置いてください。")
        sys.exit(1)
    if not SPREADSHEET_ID:
        print("⚠ スプレッドシートのIDが設定されていません。")
        print("  .env に次の1行を書いてください:  SPREADSHEET_ID=スプレッドシートのID")
        sys.exit(1)


def main():
    check_settings()

    # 送るデータを決める（CSVファイルが指定されればその中身、なければサンプル）
    if len(sys.argv) > 1:
        rows = csv_rows(sys.argv[1])
        print(f"CSVファイル「{sys.argv[1]}」の {len(rows)} 行を送ります。")
    else:
        rows = sample_rows()
        print(f"サンプルデータ {len(rows)} 行を送ります。")

    try:
        worksheet = connect_worksheet()
        # USER_ENTERED：手で入力したのと同じ扱いにする（"80" が数値、日付が日付として入る）
        worksheet.append_rows(rows, value_input_option="USER_ENTERED")
    except (RefreshError, ValueError, KeyError):
        print("⚠ サービスアカウントの鍵でログインできませんでした。")
        print("  service_account.json が、Google Cloud でダウンロードしたファイルそのままか確認してください。")
        print("  鍵を削除していた場合は、新しい鍵を作り直してください。")
        sys.exit(1)
    except SpreadsheetNotFound:
        print("⚠ スプレッドシートが見つかりません。次の2つを確認してください:")
        print("  ・.env の SPREADSHEET_ID が正しいか")
        print("  ・スプレッドシートを、サービスアカウントのメールアドレスに「編集者」で共有したか")
        sys.exit(1)
    except WorksheetNotFound:
        print(f"⚠ 「{SHEET_NAME}」という名前のシート（タブ）がありません。")
        print("  スプレッドシート下のタブ名を確認し、.env に SHEET_NAME=タブ名 と書いてください。")
        sys.exit(1)
    except APIError as error:
        print(f"⚠ Google からエラーが返されました: {error}")
        print("  Google Cloud で「Google Sheets API」を有効にしたか確認してください。")
        sys.exit(1)

    print("✅ 送信しました！")
    print(f"  https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}")


if __name__ == "__main__":
    main()
