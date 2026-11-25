"""SOLUTION - Lesson 05: Scores: evaluating live traces.

A *score* is any evaluation attached to a trace, an observation, a session, or an
experiment run. Every eval method in Langfuse ends up as scores, so learn them first.

  data types  NUMERIC (0.87), BOOLEAN (0/1), CATEGORICAL ("polite"), TEXT
  sources     API/SDK (this file), ANNOTATION (humans in the UI), EVAL (Langfuse-
              managed LLM-as-a-judge configured in the UI)

This exercise shows four ways to produce scores:
  a) inline, from inside the traced code      -> score_current_trace / score_current_span
  b) later, by trace id (e.g. user feedback)  -> create_score(trace_id=...)
  c) a cheap deterministic check              -> rule-based score
  d) LLM-as-a-judge, run from your own code   -> shopbot/judge.py

Run:  uv run python -m solutions.course.05_scores_and_judges.exercise
Then: Tracing -> Traces, add the "Scores" column. Open a trace -> Scores tab.
      Scores -> see all scores; Dashboards -> build a chart of avg "judge_correctness".
"""

import os

os.environ.setdefault("SHOPBOT_IMPL", "solutions")  # use the solution app


import re

from langfuse import observe, propagate_attributes

from shopbot.agent import run_agent
from shopbot.config import langfuse
from shopbot.judge import judge_answer

CASES = [
    {
        "question": "Can I return order A1001 and how much will I get?",
        "reference": "Yes. A1001 (Wireless Earbuds Pro) was delivered 19 days ago, within the "
        "30-day window, so a full refund of $129.99 is possible.",
    },
    {
        "question": "Can I get a refund for order A1004?",
        "reference": "No. A1004 was delivered on 2026-09-05, more than 30 days ago, so it is "
        "outside the 30-day return window.",
    },
]


@observe(name="support-request")
def handle_request(question: str) -> dict:
    result = run_agent(question)
    answer = result["answer"]

    # a) Inline scores, from inside the trace. score_current_trace targets the trace;
    #    score_current_span would target the current observation instead.
    langfuse.score_current_trace(
        name="used_tools",
        value=1 if result["tools_called"] else 0,
        data_type="BOOLEAN",
        comment=f"tools: {result['tools_called']}",
    )
    # c) Deterministic rule: did the answer include a dollar amount? Cheap, fast, and
    #    good for catching regressions. Use rules wherever a rule is enough.
    has_amount = bool(re.search(r"\$\d", answer))
    langfuse.score_current_trace(name="mentions_amount", value=1 if has_amount else 0, data_type="BOOLEAN")
    langfuse.score_current_trace(
        name="answer_length",
        value="short" if len(answer) < 300 else "long",
        data_type="CATEGORICAL",
    )
    return {"answer": answer, "trace_id": langfuse.get_current_trace_id()}


def main():
    for case in CASES:
        with propagate_attributes(tags=["lesson-05"], user_id="customer-9"):
            out = handle_request(case["question"])
        trace_id = out["trace_id"]
        print(f"\nQ: {case['question']}\nA: {out['answer']}")

        # b) Scores added after the fact, by trace id. This is how you'd record a
        #    thumbs up/down from your frontend: send the trace_id along with the answer,
        #    then call create_score when the user clicks.
        langfuse.create_score(
            trace_id=trace_id,
            name="user_feedback",
            value=1,
            data_type="BOOLEAN",
            comment="thumbs up (simulated)",
        )

        # d) LLM-as-a-judge. The judge call creates its own trace (type: evaluator),
        #    and we attach its verdict as a score on the agent's trace.
        with propagate_attributes(tags=["lesson-05", "judge"]):
            verdict = judge_answer(case["question"], out["answer"], case["reference"])
        langfuse.create_score(
            trace_id=trace_id,
            name="judge_correctness",
            value=verdict["score"],
            data_type="NUMERIC",
            comment=verdict["reasoning"],
        )
        print(f"Judge: {verdict['score']}/5 - {verdict['reasoning']}")
        print("Trace:", langfuse.get_trace_url(trace_id=trace_id))

    langfuse.flush()


if __name__ == "__main__":
    main()
