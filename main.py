"""Chat with ShopBot in your terminal. Every turn is traced to Langfuse.

    uv run python main.py                                # YOUR shopbot/ code
    uv run python main.py --label staging                # another prompt label (lesson 04)
    SHOPBOT_IMPL=solutions uv run python main.py         # the solution app
    SHOPBOT_IMPL=solutions:agent uv run python main.py   # only the solution agent

Type 'quit' to exit, '+' or '-' to send thumbs up/down feedback for the last answer.
"""

import argparse
import os
import uuid

from langfuse import propagate_attributes

from shopbot.agent import run_agent
from shopbot.config import langfuse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", default="production", help="system prompt label")
    args = parser.parse_args()

    session_id = f"chat-{uuid.uuid4().hex[:8]}"
    history: list = []
    last_trace_id = None
    impl = os.getenv("SHOPBOT_IMPL") or "your code"
    print(f"ShopBot ({impl}, prompt label: {args.label}, session: {session_id})")
    print("Try: 'where is A1002?', 'can I return A1001?', 'do you take PayPal?'\n")

    try:
        while True:
            msg = input("you> ").strip()
            if not msg:
                continue
            if msg.lower() in {"quit", "exit"}:
                break
            if msg in {"+", "-"} and last_trace_id:
                langfuse.create_score(
                    trace_id=last_trace_id,
                    name="user_feedback",
                    value=1 if msg == "+" else 0,
                    data_type="BOOLEAN",
                )
                print("(feedback recorded)\n")
                continue

            with (
                propagate_attributes(
                    session_id=session_id, user_id="cli-user", tags=["cli"], trace_name="shopbot-chat"
                ),
                langfuse.start_as_current_observation(name="chat-turn") as span,
            ):
                result = run_agent(msg, history=history, prompt_label=args.label)
                span.update(input=msg, output=result["answer"])
                last_trace_id = langfuse.get_current_trace_id()
            print(f"bot> {result['answer']}\n")
    finally:
        langfuse.flush()
        if last_trace_id:
            print(f"\nLast trace: {langfuse.get_trace_url(trace_id=last_trace_id)}")


if __name__ == "__main__":
    main()
