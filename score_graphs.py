# 課題3：グラフ作成と画像保存
# CSVファイル（課題3.csv）を読み込み、3つのグラフを作成して画像として保存します。
#  1. 円グラフ     ：所属ごとの参加者数の割合
#  2. 棒グラフ     ：所属ごとの平均スコア
#  3. ヒストグラム ：全参加者のスコアの分布

import os

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager

# ---- 日本語フォントの設定（文字化け防止）----
# 環境にある日本語フォントを順に探して設定します。
for font_name in ["Noto Sans CJK JP", "IPAexGothic", "Hiragino Sans",
                  "Yu Gothic", "Meiryo", "MS Gothic"]:
    if any(font_name in f.name for f in font_manager.fontManager.ttflist):
        matplotlib.rcParams["font.family"] = font_name
        break
matplotlib.rcParams["axes.unicode_minus"] = False

# ---- CSVファイルの読み込み ----
# このPythonファイルと同じフォルダにある「課題3.csv」を読み込みます。
base_dir = os.path.dirname(os.path.abspath(__file__))
csv_path = os.path.join(base_dir, "課題3.csv")
df = pd.read_csv(csv_path, encoding="utf-8-sig")

print("読み込んだデータ:")
print(df.head())
print(f"参加者数: {len(df)}人")

# ============================================================
# 1. 円グラフ：所属ごとの参加者数（割合）
# ============================================================
counts = df["所属"].value_counts()  # 所属ごとの人数

plt.figure(figsize=(7, 7))
plt.pie(
    counts,
    labels=[f"{name}（{n}人）" for name, n in counts.items()],
    autopct="%1.1f%%",          # パーセンテージを表示
    startangle=90,              # 12時の位置から開始
    counterclock=False,         # 時計回りに描く
    wedgeprops={"edgecolor": "white", "linewidth": 2},
)
plt.title("所属ごとの参加者数の割合")
plt.tight_layout()
plt.savefig(os.path.join(base_dir, "pie_chart.png"), dpi=150)
plt.close()
print("円グラフを pie_chart.png に保存しました")

# ============================================================
# 2. 棒グラフ：所属ごとの平均スコア
# ============================================================
# 所属ごとの平均・最高点・最低点を計算します。
summary = df.groupby("所属")["スコア"].agg(["mean", "max", "min"])
# 平均スコアの高い順に並べ替えます。
summary = summary.sort_values("mean", ascending=False)
print("\n所属ごとのスコア:")
print(summary.round(1))

plt.figure(figsize=(8, 5))
bars = plt.bar(summary.index, summary["mean"], color="steelblue",
               label="平均スコア")
# 棒の上に平均スコアの数値を表示します。
for bar, value in zip(bars, summary["mean"]):
    plt.text(bar.get_x() + bar.get_width() / 2, value + 0.5,
             f"{value:.1f}", ha="center", va="bottom")
plt.title("所属ごとの平均スコア")
plt.xlabel("所属")
plt.ylabel("平均スコア")
plt.ylim(0, 100)
plt.legend()
plt.grid(axis="y", linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig(os.path.join(base_dir, "bar_chart.png"), dpi=150)
plt.close()
print("棒グラフを bar_chart.png に保存しました")

# ============================================================
# 3. ヒストグラム：全参加者のスコアの分布
# ============================================================
plt.figure(figsize=(8, 5))
# スコアは70〜95点の範囲なので、5点刻み（ビン数6）で分けます。
bins = [70, 75, 80, 85, 90, 95, 100]
plt.hist(df["スコア"], bins=bins, color="seagreen",
         edgecolor="white", label="参加者数")
# 平均値の線を引いて、中心がどこか分かるようにします。
mean_score = df["スコア"].mean()
plt.axvline(mean_score, color="red", linestyle="--",
            label=f"平均スコア（{mean_score:.1f}点）")
plt.title("全参加者のスコアの分布")
plt.xlabel("スコア")
plt.ylabel("人数")
plt.xticks(bins)
plt.legend()
plt.grid(axis="y", linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig(os.path.join(base_dir, "histogram.png"), dpi=150)
plt.close()
print("ヒストグラムを histogram.png に保存しました")

print("\n3つのグラフの作成と保存が完了しました。")
