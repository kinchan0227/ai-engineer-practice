"""EC サイトの商品データを取得・加工して、Google スプレッドシートに保存するツール。

取得先は、スクレイピングの練習用に公開されている本のお店「Books to Scrape」です。
（Amazon は利用規約で自動取得を禁止しているので使いません）

流れ:
    ① お店のページから、本 20 冊の「名前・価格・在庫数・評価」を取る
    ② 加工する（価格を数字に、評価を 1〜5 の数に、在庫が少ないものに印を付ける）
    ③ スプレッドシートの「商品データ」シートに、取得日時つきで書き足す
       （実行するたびに行が増えるので、価格や在庫の変化をあとで比べられる）

準備:
    send_to_sheets.py と同じ（service_account.json と .env の SPREADSHEET_ID）

使い方:
    .venv/bin/python ec_to_sheets.py
"""

import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import gspread
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from gspread.exceptions import APIError, SpreadsheetNotFound, WorksheetNotFound

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

SERVICE_ACCOUNT_FILE = BASE_DIR / "service_account.json"
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
SHEET_NAME = "商品データ"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

SHOP_URL = "https://books.toscrape.com/"
LOW_STOCK = 5  # 在庫がこの数以下なら「少ない」と印を付ける

# 評価は英語の単語で書かれているので、数字に直すための表
RATING = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

HEADER = ["取得日時", "商品名", "価格(£)", "在庫数", "在庫の状態", "評価(★)", "URL"]


# ---------- ① 取得する ----------
def get_page(url):
    """ページを取ってきて、HTML を読み解いた「スープ」を返す。"""
    response = requests.get(url, timeout=30)
    response.raise_for_status()  # エラーのページなら、ここで止める
    response.encoding = "utf-8"
    return BeautifulSoup(response.text, "html.parser")


def scrape_books():
    """トップページの本 20 冊の情報を、辞書のリストで返す。"""
    soup = get_page(SHOP_URL)
    books = []
    # <article class="product_pod"> が、本 1 冊分のかたまり
    for item in soup.select("article.product_pod"):
        link = item.h3.a
        url = urljoin(SHOP_URL, link["href"])  # 本の詳しいページの URL

        # 在庫の「数」は詳しいページにしか書いていないので、1 冊ずつ見に行く
        detail = get_page(url)
        stock_text = detail.select_one("p.availability").get_text(strip=True)  # 例: In stock (22 available)
        time.sleep(0.5)  # お店に負担をかけないよう、少し待つ

        books.append({
            "name": link["title"],
            "price_text": item.select_one("p.price_color").get_text(),  # 例: £51.77
            "stock_text": stock_text,
            "rating_text": item.select_one("p.star-rating")["class"][1],  # 例: Three
            "url": url,
        })
        print(f"   {len(books):2d}. {link['title'][:40]}")
    return books


# ---------- ② 加工する ----------
def process(book, now):
    """取ってきた文字を、表に入れやすい形（数字など）に直して 1 行にする。"""
    price = float(re.sub(r"[^0-9.]", "", book["price_text"]))   # 「£51.77」→ 51.77
    found = re.search(r"\((\d+) available\)", book["stock_text"])
    stock = int(found.group(1)) if found else 0                  # 「(22 available)」→ 22

    if stock == 0:
        status = "在庫なし"
    elif stock <= LOW_STOCK:
        status = "少ない"
    else:
        status = "あり"

    rating = RATING.get(book["rating_text"], 0)                  # 「Three」→ 3
    return [now, book["name"], price, stock, status, rating, book["url"]]


# ---------- ③ スプレッドシートに書く ----------
def open_sheet():
    """「商品データ」シートを開く。無ければ作って、見出しの行を入れる。"""
    client = gspread.service_account(filename=SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    spreadsheet = client.open_by_key(SPREADSHEET_ID)
    try:
        return spreadsheet.worksheet(SHEET_NAME)
    except WorksheetNotFound:
        sheet = spreadsheet.add_worksheet(title=SHEET_NAME, rows=1000, cols=len(HEADER))
        sheet.append_row(HEADER)
        return sheet


def main():
    if not SERVICE_ACCOUNT_FILE.exists() or not SPREADSHEET_ID:
        print("⚠ service_account.json か、.env の SPREADSHEET_ID がありません。")
        print("  【直し方】send_to_sheets.py と同じ準備をしてください。")
        sys.exit(1)

    try:
        print(f"① {SHOP_URL} から商品データを取ります…")
        books = scrape_books()
    except requests.exceptions.RequestException as error:
        print(f"⚠ お店のページを取れませんでした: {error}")
        sys.exit(1)

    print("② 加工します（価格・在庫数・評価を数字に）…")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = [process(book, now) for book in books]

    print(f"③ スプレッドシートの「{SHEET_NAME}」シートに書き足します…")
    try:
        sheet = open_sheet()
        sheet.append_rows(rows, value_input_option="USER_ENTERED")
    except SpreadsheetNotFound:
        print("⚠ スプレッドシートが見つかりません。.env の SPREADSHEET_ID と共有設定を確認してください。")
        sys.exit(1)
    except APIError as error:
        print(f"⚠ スプレッドシートに書けませんでした: {error}")
        sys.exit(1)

    low = [r for r in rows if r[4] != "あり"]
    print(f"✅ {len(rows)} 件を保存しました！（在庫が少ない・なし: {len(low)} 件）")
    print(f"  リンク: https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit")


if __name__ == "__main__":
    main()
