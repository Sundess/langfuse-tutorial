"""Exercise 02 - Tracing an agent, and sessions.

Concepts:
  - An agent run is a tree: agent -> generation -> tool -> generation -> ...
  - Observation types (agent/tool/retriever) get their own icons and filters.
  - Observation `level` (DEBUG/DEFAULT/WARNING/ERROR) flags problems inside a trace.
  - session_id groups several traces (one per user turn) into one conversation.

Run:  uv run python -m solutions.ex02_agent
Then: Tracing -> Sessions -> open "ex-02-<id>" to replay the whole chat.
      Open one trace and switch between the tree view and the timeline view.
      Find the WARNING on the tool call for the bad order id.
"""

import uuid

from langfuse import propagate_attributes

from solutions.agent import run_agent
from solutions.config import langfuse

CONVERSATION = [
    "Hi! Where is my order A1002?",
    "Thanks. And can I return order A1001? How much would I get back?",
    "What about order Z9999?",  # doesn't exist -> tool logs a WARNING
    "OK. Which payment methods do you accept?",
]


def main():
    session_id = f"ex-02-{uuid.uuid4().hex[:6]}"
    history = []  # shared across turns -> the model sees the whole conversation

    for turn, message in enumerate(CONVERSATION):
        # One trace per turn, all tied together by session_id.
        with propagate_attributes(
            session_id=session_id,
            user_id="customer-7",
            tags=["ex-02", "agent"],
            metadata={"turn": str(turn)},
            trace_name="shopbot-chat",
        ):
            result = run_agent(message, history=history)

        print(f"\nCustomer: {message}")
        print(f"ShopBot:  {result['answer']}")
        print(f"          (tools: {result['tools_called'] or 'none'})")

    langfuse.flush()
    print(f"\nSession id: {session_id}  -> open it under Tracing -> Sessions")


if __name__ == "__main__":
    main()
