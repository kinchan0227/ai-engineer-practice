"""課題2：CSVファイルから参加者ごとのスコア（平均・最高点・最低点）を集計して表示する。

使い方:
    python3 score_summary.py              # 同じフォルダの 課題2.csv を読み込む
    python3 score_summary.py 別のファイル.csv
"""

import csv
import sys
import unicodedata
from pathlib import Path


def display_width(text: str) -> int:
    """全角文字を2、半角文字を1として表示幅を数える。"""
    return sum(2 if unicodedata.east_asian_width(ch) in "FWA" else 1 for ch in text)


def pad(text, width: int, align: str = "left") -> str:
    """全角文字を考慮して、指定した表示幅になるよう空白で埋める。"""
    text = str(text)
    space = " " * max(width - display_width(text), 0)
    return text + space if align == "left" else space + text


def load_scores(csv_path: Path) -> dict:
    """CSVを読み込み、{名前: [(科目, 日付, スコア), ...]} の形にまとめる。"""
    records = {}
    with csv_path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        for line_no, row in enumerate(reader, start=2):
            try:
                name = row["名前"].strip()
                score = int(row["スコア"])
            except (KeyError, TypeError, ValueError):
                print(f"※ {line_no}行目を読み飛ばしました: {row}", file=sys.stderr)
                continue
            records.setdefault(name, []).append((row["科目"].strip(), row["日付"].strip(), score))
    return records


def summarize(records: dict) -> list:
    """参加者ごとに平均・最高点・最低点を計算する。"""
    results = []
    for name, items in records.items():
        scores = [score for _, _, score in items]
        best = max(items, key=lambda item: item[2])
        worst = min(items, key=lambda item: item[2])
        results.append({
            "name": name,
            "count": len(scores),
            "average": sum(scores) / len(scores),
            "max": best[2],
            "max_subject": best[0],
            "min": worst[2],
            "min_subject": worst[0],
        })
    # 平均点の高い順に並べる
    results.sort(key=lambda r: r["average"], reverse=True)
    return results


def print_table(results: list) -> None:
    columns = [  # (見出し, 表示幅, 寄せ)
        ("順位", 4, "right"),
        ("名前", 10, "left"),
        ("件数", 4, "right"),
        ("平均", 6, "right"),
        ("最高点（科目）", 14, "right"),
        ("最低点（科目）", 14, "right"),
    ]
    line_width = sum(w for _, w, _ in columns) + 2 * (len(columns) - 1)

    print("=" * line_width)
    print(pad("参加者ごとのスコア集計（平均点の高い順）", line_width))
    print("=" * line_width)
    print("  ".join(pad(title, w, a) for title, w, a in columns))
    print("-" * line_width)

    for rank, r in enumerate(results, start=1):
        cells = [
            rank,
            r["name"],
            r["count"],
            f"{r['average']:.1f}",
            f"{r['max']}（{r['max_subject']}）",
            f"{r['min']}（{r['min_subject']}）",
        ]
        print("  ".join(pad(c, w, a) for c, (_, w, a) in zip(cells, columns)))

    print("-" * line_width)
    all_avg = sum(r["average"] * r["count"] for r in results) / sum(r["count"] for r in results)
    print(f"参加者数: {len(results)}人 / 全体平均: {all_avg:.1f}点")


def main() -> None:
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("課題2.csv")
    if not csv_path.exists():
        sys.exit(f"CSVファイルが見つかりません: {csv_path}")

    records = load_scores(csv_path)
    if not records:
        sys.exit("集計できるデータがありませんでした。")
    print_table(summarize(records))


if __name__ == "__main__":
    main()
