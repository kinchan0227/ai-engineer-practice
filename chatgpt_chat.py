"""ChatGPT（OpenAI API）とターミナルで会話するプログラム。

準備:
    1. 同じフォルダに .env というファイルを作り、次の1行を書く
         OPENAI_API_KEY=あなたのAPIキー
    2. 必要な道具をインストール（済んでいれば不要）
         .venv/bin/python -m pip install openai python-dotenv

使い方:
    .venv/bin/python chatgpt_chat.py
    終わるときは「exit」と入力する
"""

import os
import sys

from dotenv import load_dotenv
from openai import OpenAI, AuthenticationError, NotFoundError, RateLimitError, APIConnectionError

# .env ファイルに書いた設定を読み込む（APIキーをコードに直接書かないため）
load_dotenv()

API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")  # 使うAIのモデル名（.env で変更できる）

# AIへの「役割」の指示。ここを変えると、AIの話し方や性格が変わる
SYSTEM_PROMPT = "あなたはPython初心者に優しく教える先生です。日本語で、短く分かりやすく答えてください。"


def ask_chatgpt(client, messages):
    """これまでの会話（messages）を ChatGPT に送り、返事の文章を受け取る。"""
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
    )
    return response.choices[0].message.content


def main():
    if not API_KEY:
        print("APIキーが見つかりません。")
        print("このフォルダに .env ファイルを作り、次の1行を書いてください:")
        print("  OPENAI_API_KEY=あなたのAPIキー")
        sys.exit(1)

    client = OpenAI(api_key=API_KEY)

    # 会話の記録。AIは前の会話を覚えていないので、毎回これまでの会話を全部送る
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    print("=" * 50)
    print(f"  ChatGPT とのチャット（モデル: {MODEL}）")
    print("  終わるときは exit と入力してください")
    print("=" * 50)

    while True:
        user_text = input("\nあなた: ").strip()

        if user_text == "":
            continue
        if user_text.lower() in ("exit", "quit", "終了"):
            print("チャットを終わります。")
            break

        messages.append({"role": "user", "content": user_text})

        try:
            reply = ask_chatgpt(client, messages)
        except AuthenticationError:
            print("⚠ APIキーが正しくありません。.env のキーを確認してください。")
            sys.exit(1)
        except NotFoundError:
            print(f"⚠ モデル「{MODEL}」が見つかりません。.env に OPENAI_MODEL=モデル名 を書いて変更してください。")
            sys.exit(1)
        except RateLimitError as error:
            if error.code in ("insufficient_quota", "credit_balance_exhausted"):
                print("⚠ APIの残高（クレジット）がありません。次のページでチャージしてください:")
                print("  https://platform.openai.com/settings/organization/billing")
                sys.exit(1)
            print("⚠ 短い時間に送りすぎました。少し待ってから、もう一度入力してください。")
            messages.pop()  # 送れなかった質問を記録から消す
            continue
        except APIConnectionError:
            print("⚠ インターネットに接続できませんでした。もう一度試してください。")
            messages.pop()  # 送れなかった質問を記録から消す
            continue

        print(f"\nChatGPT: {reply}")
        messages.append({"role": "assistant", "content": reply})


if __name__ == "__main__":
    main()
