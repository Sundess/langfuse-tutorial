"""EXERCISE 04 - Scores: evaluating live traces.

A score is any evaluation value attached to a trace, observation, session or
experiment run. Types: NUMERIC, BOOLEAN, CATEGORICAL, TEXT.

Run:  uv run python -m exercises.ex04_scores
Then: open a trace -> Scores tab. Sidebar -> Scores. Add the scores column to the trace list.
Solution: solutions/ex04_scores.py
"""

import re

from exercises.agent import run_agent
from exercises.config import langfuse
from exercises.judge import judge_answer

CASES = [
    {"question": "Can I return order A1001 and how much will I get?",
     "reference": "Yes. A1001 (Wireless Earbuds Pro) was delivered 19 days ago, within the "
                  "30-day window, so a full refund of $129.99 is possible."},
    {"question": "Can I get a refund for order A1004?",
     "reference": "No. A1004 was delivered on 2026-09-05, more than 30 days ago, so it is "
                  "outside the 30-day return window."},
]


# TODO 4.1  Make this the root observation, named "support-request".
def handle_request(question: str) -> dict:
    result = run_agent(question)
    answer = result["answer"]

    # TODO 4.2  Inline scores on the CURRENT TRACE (hint: langfuse.score_current_trace):
    #   - "used_tools": BOOLEAN, 1 if any tool was called. Put the tool list in the comment.
    #   - "mentions_amount": BOOLEAN, 1 if the answer contains a dollar amount (regex \$\d)
    #   - "answer_length": CATEGORICAL, "short" if under 300 chars, else "long"

    # TODO 4.3  Return the answer and the current trace id (needed for scoring later).
    return {"answer": answer, "trace_id": None}


def main():
    for case in CASES:
        out = handle_request(case["question"])
        print(f"\nQ: {case['question']}\nA: {out['answer']}")

        # TODO 4.4  Simulate a thumbs up from a frontend: a "user_feedback" BOOLEAN score
        #           added LATER by trace id. Hint: langfuse.create_score(trace_id=...)

        # TODO 4.5  Run judge_answer and attach its result to the agent's trace as a
        #           NUMERIC score "judge_correctness", with the reasoning as the comment.
        #           Note: the judge runs in its own trace. Find it in the UI. Why is that useful?

    langfuse.flush()


if __name__ == "__main__":
    main()
