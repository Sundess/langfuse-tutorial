"""EXERCISE 02 - Run the agent as a multi-turn conversation (sessions).

Before this, complete exercises/tools.py and exercises/agent.py (Part A).

Run:  uv run python -m exercises.ex02_agent
Then:
  - open one trace and check the tree matches the diagram in agent.py
  - switch to the timeline view. Where does the time go?
  - find the WARNING on the Z9999 tool call by filtering on level
  - Tracing -> Sessions -> open your session and replay the chat
Solution: solutions/ex02_agent.py
"""

import uuid

from exercises.agent import run_agent
from exercises.config import langfuse

CONVERSATION = [
    "Hi! Where is my order A1002?",
    "Thanks. And can I return order A1001? How much would I get back?",
    "What about order Z9999?",
    "OK. Which payment methods do you accept?",
]


def main():
    session_id = f"ex-02-{uuid.uuid4().hex[:6]}"
    history = []  # same list every turn -> the model sees the whole conversation

    for turn, message in enumerate(CONVERSATION):
        # TODO 2.1  Wrap the call so each turn's trace gets session_id, user_id="customer-7",
        #           tags=["ex-02"], metadata={"turn": str(turn)}, trace_name="shopbot-chat".
        #           One trace per turn, grouped into one session.
        result = run_agent(message, history=history)

        print(f"\nCustomer: {message}\nShopBot:  {result['answer']}\n          (tools: {result['tools_called']})")

    # TODO 2.2  Don't forget to flush.
    print(f"\nSession: {session_id}")


if __name__ == "__main__":
    main()
