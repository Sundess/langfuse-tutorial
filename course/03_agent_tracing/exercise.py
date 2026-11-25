"""Lesson 03 - Run the agent as a multi-turn conversation (sessions).

Before this, complete shopbot/tools.py and shopbot/agent.py (Part A).

Run:  uv run python -m course.03_agent_tracing.exercise
Then:
  - open one trace and check the tree matches the diagram in agent.py
  - switch to the timeline view. Where does the time go?
  - find the WARNING on the Z9999 tool call by filtering on level
  - Tracing -> Sessions -> open your session and replay the chat
Test:  uv run pytest tests/test_l03_agent_tracing.py
Solution: solutions/course/03_agent_tracing/exercise.py
"""

import uuid

from shopbot.agent import run_agent
from shopbot.config import langfuse

CONVERSATION = [
    "Hi! Where is my order A1002?",
    "Thanks. And can I return order A1001? How much would I get back?",
    "What about order Z9999?",
    "OK. Which payment methods do you accept?",
]


def main():
    session_id = f"lesson-03-{uuid.uuid4().hex[:6]}"
    history = []  # same list every turn -> the model sees the whole conversation

    for turn, message in enumerate(CONVERSATION):
        # TODO[L03.10]  Wrap the call so each turn's trace gets session_id, user_id="customer-7",
        #           tags=["lesson-03"], metadata={"turn": str(turn)}, trace_name="shopbot-chat".
        #           One trace per turn, grouped into one session.
        result = run_agent(message, history=history)

        print(f"\nCustomer: {message}")
        print(f"ShopBot:  {result['answer']}")
        print(f"          (tools: {result['tools_called']})")

    # TODO[L03.11]  Don't forget to flush.
    print(f"\nSession: {session_id}")


if __name__ == "__main__":
    main()
