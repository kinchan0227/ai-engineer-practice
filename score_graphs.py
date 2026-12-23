"""課題3：CSVファイルからデータを読み込み、3種類のグラフを作って画像として保存する。

作るグラフ:
    1. 円グラフ   … 所属ごとの参加者数と割合
    2. 棒グラフ   … 所属ごとの平均点・最高点・最低点
    3. ヒストグラム … 全参加者のスコアの分布

使い方:
    .venv/bin/python score_graphs.py
"""

import csv
from pathlib import Path

import matplotlib.pyplot as plt

# グラフの中で日本語を表示するためのフォント（macOS に入っている「ヒラギノ角ゴシック」）
plt.rcParams["font.family"] = "Hiragino Sans"

# ファイルの場所（このプログラムと同じフォルダを基準にする）
BASE_DIR = Path(__file__).parent
CSV_PATH = BASE_DIR / "課題3.csv"
OUTPUT_DIR = BASE_DIR / "graphs"


def load_data(csv_path):
    """CSVを読み込み、1人分を {"名前": ..., "所属": ..., "スコア": ...} の辞書にしたリストを返す。"""
    people = []
    with open(csv_path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            people.append({
                "名前": row["名前"],
                "所属": row["所属"],
                "スコア": int(row["スコア"]),
            })
    return people


def group_scores_by_department(people):
    """所属ごとにスコアをまとめる。例: {"営業": [85, 78, ...], "開発": [90, 88, ...]}"""
    groups = {}
    for person in people:
        department = person["所属"]
        if department not in groups:
            groups[department] = []
        groups[department].append(person["スコア"])
    return groups


def make_pie_chart(groups, save_path):
    """円グラフ：所属ごとの参加者数と割合。"""
    labels = list(groups.keys())
    counts = [len(scores) for scores in groups.values()]

    fig, ax = plt.subplots(figsize=(7, 7))
    ax.pie(
        counts,
        labels=[f"{label}（{count}人）" for label, count in zip(labels, counts)],
        autopct="%1.1f%%",   # 各セクションにパーセンテージを小数1桁で表示
        startangle=90,       # 12時の位置から描き始める
        counterclock=False,  # 時計回りに並べる
        wedgeprops={"edgecolor": "white", "linewidth": 2},  # セクションの境目を白線にする
        textprops={"fontsize": 13},
    )
    ax.set_title(f"所属ごとの参加者の割合（全{sum(counts)}人）", fontsize=16)

    fig.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def make_bar_chart(groups, save_path):
    """棒グラフ：所属ごとの平均点・最高点・最低点を並べて表示。"""
    labels = list(groups.keys())
    averages = [sum(scores) / len(scores) for scores in groups.values()]
    highs = [max(scores) for scores in groups.values()]
    lows = [min(scores) for scores in groups.values()]

    x = range(len(labels))  # 所属ごとの棒を置く位置 0, 1, 2, ...
    width = 0.25            # 棒1本の太さ

    fig, ax = plt.subplots(figsize=(9, 6))
    bars_low = ax.bar([i - width for i in x], lows, width, label="最低点", color="#8ecae6")
    bars_avg = ax.bar(list(x), averages, width, label="平均点", color="#219ebc")
    bars_high = ax.bar([i + width for i in x], highs, width, label="最高点", color="#023047")

    # 棒の上に数値を表示
    ax.bar_label(bars_low, fmt="%d", padding=3)
    ax.bar_label(bars_avg, fmt="%.1f", padding=3)
    ax.bar_label(bars_high, fmt="%d", padding=3)

    ax.set_title("所属ごとのスコア（平均点・最高点・最低点）", fontsize=16)
    ax.set_xlabel("所属", fontsize=13)
    ax.set_ylabel("スコア（点）", fontsize=13)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=12)
    ax.set_ylim(60, 105)  # 差が見やすいように60点から表示（上に凡例を置く余白を確保）
    ax.legend(loc="upper center", ncol=3)  # 凡例（グラフ上部に横並びで表示）
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    fig.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def make_histogram(people, save_path):
    """ヒストグラム：全参加者のスコアの分布。5点ごとに区切って数える。"""
    scores = [person["スコア"] for person in people]
    average = sum(scores) / len(scores)

    # ビン（区切り）: 70, 75, 80, 85, 90, 95, 100 → 5点刻みで6つの区間
    bins = list(range(70, 101, 5))

    fig, ax = plt.subplots(figsize=(9, 6))
    counts, edges, patches = ax.hist(
        scores, bins=bins, color="#219ebc", edgecolor="white", label="人数"
    )
    ax.bar_label(patches, fmt="%d人", padding=3)  # 各棒の上に人数を表示

    # 平均点の位置に縦線を引く
    ax.axvline(average, color="#fb8500", linestyle="--", linewidth=2,
               label=f"平均点（{average:.1f}点）")

    ax.set_title(f"スコアの分布（全{len(scores)}人・5点刻み）", fontsize=16)
    ax.set_xlabel("スコア（点）", fontsize=13)
    ax.set_ylabel("人数（人）", fontsize=13)
    ax.set_xticks(bins)
    ax.set_ylim(0, max(counts) + 2)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    fig.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    people = load_data(CSV_PATH)
    groups = group_scores_by_department(people)

    OUTPUT_DIR.mkdir(exist_ok=True)  # 保存用フォルダがなければ作る

    make_pie_chart(groups, OUTPUT_DIR / "pie_chart.png")
    make_bar_chart(groups, OUTPUT_DIR / "bar_chart.png")
    make_histogram(people, OUTPUT_DIR / "histogram.png")

    print(f"{len(people)}人分のデータからグラフを作成しました。")
    print(f"保存先: {OUTPUT_DIR}")
    for path in sorted(OUTPUT_DIR.glob("*.png")):
        print(f"  - {path.name}")


if __name__ == "__main__":
    main()
