"""天気予報 API を叩いて、今の天気を表示するスクリプト。

使い方:
    python3 weather_api.py          # 見やすく整形して表示
    python3 weather_api.py --raw    # API から返ってきた生の JSON も表示
"""

import json  # JSON（データのやり取りでよく使う文字列形式）を扱う標準ライブラリ
import sys   # コマンドライン引数（--raw など）を読むために使う

import requests  # HTTP 通信（Web へのリクエスト）をするための外部ライブラリ

# --- 定数（プログラム中で変わらない値は大文字で書く） ---

# 使う API の URL（Open-Meteo：無料・API キー不要の天気予報サービス）
API_URL = "https://api.open-meteo.com/v1/forecast"

# 応答を待つ最大秒数。これを過ぎたら「タイムアウト」としてあきらめる
TIMEOUT_SECONDS = 10

# 都市名 → (緯度, 経度) の辞書。API は地名ではなく緯度経度で場所を指定する
CITIES = {
    "東京": (35.68, 139.76),
    "大阪": (34.69, 135.50),
    "名古屋": (35.18, 136.91),
    "札幌": (43.06, 141.35),
    "福岡": (33.59, 130.40),
    "那覇": (26.21, 127.68),
}

# 天気コード（WMO という国際規格の番号）→ 日本語の対応表
WEATHER_CODES = {
    0: "快晴",
    1: "晴れ", 2: "晴れ時々くもり", 3: "くもり",
    45: "霧", 48: "霧",
    51: "霧雨", 53: "霧雨", 55: "霧雨",
    61: "小雨", 63: "雨", 65: "大雨",
    71: "小雪", 73: "雪", 75: "大雪",
    80: "にわか雨", 81: "にわか雨", 82: "激しいにわか雨",
    95: "雷雨", 96: "雷雨（ひょう）", 99: "雷雨（ひょう）",
}


def ask_city():
    """都市名を入力してもらい、(都市名, 緯度, 経度) を返す。"""
    print("対応している都市:", "、".join(CITIES))
    # 正しい都市名が入力されるまで繰り返す
    while True:
        city = input("都市名を入力してください: ").strip()
        if city in CITIES:
            lat, lon = CITIES[city]
            return city, lat, lon
        print(f"⚠ 「{city}」には対応していません。一覧から選んでください。\n")


def fetch_weather(lat, lon):
    """API にリクエストを送り、結果を辞書で返す。失敗したら None を返す。"""
    # URL の「?」以降に付けるパラメータ（API への注文内容）
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "timezone": "Asia/Tokyo",
    }
    try:
        # GET リクエスト＝「データをください」というお願いを送る
        response = requests.get(API_URL, params=params, timeout=TIMEOUT_SECONDS)
        # ステータスコードが 400番台・500番台（エラー）なら、ここで例外を起こす
        response.raise_for_status()
    except requests.exceptions.Timeout:
        print(f"⚠ {TIMEOUT_SECONDS} 秒待っても応答がありませんでした。")
        return None
    except requests.exceptions.RequestException as error:
        # 接続できない・サーバーエラーなど、通信まわりの失敗をまとめて受け止める
        print(f"⚠ 通信に失敗しました: {error}")
        return None

    # 返ってきた JSON 文字列を Python の辞書に変換して返す
    return response.json()


def show_weather(city, data):
    """API の結果から必要な値を取り出して、見やすく表示する。"""
    current = data["current"]  # 「現在の天気」の部分だけ取り出す
    code = current["weather_code"]
    # .get(キー, 見つからない時の値) で、対応表にない番号でもエラーにしない
    weather = WEATHER_CODES.get(code, f"不明（コード {code}）")

    print("=" * 40)
    print(f"  {city} の現在の天気")
    print("=" * 40)
    print(f"  観測時刻: {current['time'].replace('T', ' ')}")
    print(f"  天気    : {weather}")
    print(f"  気温    : {current['temperature_2m']} ℃")
    print(f"  湿度    : {current['relative_humidity_2m']} %")
    print(f"  風速    : {current['wind_speed_10m']} km/h")
    print("=" * 40)


def main():
    """全体の流れ：入力 → API 呼び出し → 表示"""
    city, lat, lon = ask_city()
    data = fetch_weather(lat, lon)
    if data is None:
        return  # 取得に失敗したので、ここで終わる

    show_weather(city, data)

    # 「--raw」付きで実行されたら、生の JSON も表示する
    if "--raw" in sys.argv:
        print("\n--- API から返ってきた生のデータ ---")
        # indent=2 で字下げ、ensure_ascii=False で日本語などをそのまま表示
        print(json.dumps(data, indent=2, ensure_ascii=False))


# このファイルを直接実行したときだけ main() を動かす（お決まりの書き方）
if __name__ == "__main__":
    main()
