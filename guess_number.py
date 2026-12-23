"""数当てゲーム：コンピューターが選んだ1～100の数字を当てる。

使い方:
    python3 guess_number.py
"""

import random

MIN_NUMBER = 1
MAX_NUMBER = 100

# コンピューターが 1～100 の中からランダムに1つ選ぶ（これが正解）
answer = random.randint(MIN_NUMBER, MAX_NUMBER)
attempts = 0  # 試行回数（何回答えたか）

print("=" * 40)
print("  数当てゲーム")
print(f"  {MIN_NUMBER}～{MAX_NUMBER} の数字を当ててください！")
print("=" * 40)

# 正解するまで、何度でも繰り返す
while True:
    raw = input("数字を入力してください: ").strip()

    # 数字以外（「abc」など）が入力されたら、やり直してもらう
    try:
        guess = int(raw)
    except ValueError:
        print(f"⚠ {MIN_NUMBER}～{MAX_NUMBER} の整数を入力してください。\n")
        continue

    # 範囲外（0 や 101 など）が入力されたら、やり直してもらう
    if guess < MIN_NUMBER or guess > MAX_NUMBER:
        print(f"⚠ {MIN_NUMBER}～{MAX_NUMBER} の整数を入力してください。\n")
        continue

    attempts += 1  # 正しく入力できたときだけ回数を数える

    if guess < answer:
        print(f"{attempts}回目：{guess} より もっと大きい です\n")
    elif guess > answer:
        print(f"{attempts}回目：{guess} より もっと小さい です\n")
    else:
        print(f"🎉 正解です！ 答えは {answer} でした。")
        print(f"試行回数：{attempts}回")
        break  # 正解したので繰り返しを終わる
