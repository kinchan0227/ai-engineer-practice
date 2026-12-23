import random

answer = random.randint(1, 100)
attempts = 0

print("1～100の数字を当ててください。")

while True:
    raw = input("数字を入力してください: ")
    try:
        guess = int(raw)
    except ValueError:
        print("1～100の整数を入力してください。")
        continue

    if not 1 <= guess <= 100:
        print("1～100の整数を入力してください。")
        continue

    attempts += 1

    if guess < answer:
        print("もっと大きい")
    elif guess > answer:
        print("もっと小さい")
    else:
        print(f"正解です。試行回数: {attempts}")
        break
