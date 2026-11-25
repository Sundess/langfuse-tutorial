"""SOLUTION - Lesson 07: Evaluating production traces after the fact (batch evaluation).

Lesson 05 scored traces as they were created. Often you want the opposite: run a
NEW evaluator over traces that already exist (e.g. last week's production traffic),
without re-running the agent. run_batched_evaluation does this:

  filter      which observations to fetch (here: every `agent` observation from the
              last 7 days, i.e. every ShopBot run from lessons 03-06)
  mapper      turn each fetched observation into evaluator inputs
  evaluators  same Evaluation-returning functions as in experiments

Scores are attached to the evaluated observation, so they show up on the trace.

Run:  uv run python -m solutions.course.07_production_evals.exercise
Then: Tracing -> Observations, filter type = AGENT, add the score columns.
"""

import os

os.environ.setdefault("SHOPBOT_IMPL", "solutions")  # use the solution app


import json
import re
from datetime import UTC, datetime, timedelta

from langfuse import Evaluation, EvaluatorInputs

from shopbot.config import langfuse


def _parse(raw):
    try:
        return json.loads(raw) if isinstance(raw, str) else raw
    except json.JSONDecodeError:
        return raw


def mapper(*, item, **kwargs) -> EvaluatorInputs:
    # input/output arrive as raw JSON strings from the API
    inp, out = _parse(item.input) or {}, _parse(item.output) or {}
    return EvaluatorInputs(
        input=inp.get("question") if isinstance(inp, dict) else inp,
        output=out,
        expected_output=None,  # production traffic has no ground truth
        metadata={"trace_id": item.trace_id},
    )


def ungrounded_specifics(*, output, **kwargs) -> Evaluation:
    """Flags possible hallucinations: the answer states order ids, prices or dates,
    but the agent never called a tool to look them up."""
    if not isinstance(output, dict):
        return Evaluation(name="ungrounded_specifics", value=False, data_type="BOOLEAN")
    answer = output.get("answer", "")
    has_specifics = bool(re.search(r"\$\d|\bA\d{4}\b|\d{4}-\d{2}-\d{2}|\d+ ?days", answer))
    flagged = has_specifics and not output.get("tools_called")
    return Evaluation(
        name="ungrounded_specifics",
        value=flagged,
        data_type="BOOLEAN",
        comment="specifics stated without any tool call" if flagged else None,
    )


def resolution(*, output, **kwargs) -> Evaluation:
    """Categorical: did the bot fail to resolve the request?"""
    answer = (output or {}).get("answer", "").lower() if isinstance(output, dict) else ""
    if any(p in answer for p in ["couldn't", "could not", "unable", "not found", "no order"]):
        label = "unresolved"
    else:
        label = "resolved"
    return Evaluation(name="resolution", value=label, data_type="CATEGORICAL")


def main():
    since = (datetime.now(UTC) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    filter_ = json.dumps(
        [
            {"type": "string", "column": "type", "operator": "=", "value": "AGENT"},
            {"type": "datetime", "column": "startTime", "operator": ">=", "value": since},
        ]
    )

    result = langfuse.run_batched_evaluation(
        mapper=mapper,
        evaluators=[ungrounded_specifics, resolution],
        filter=filter_,
        max_items=200,
        metadata={"eval_job": "lesson-07"},
        verbose=True,
    )
    langfuse.flush()

    print(
        f"\nFetched {result.total_items_fetched}, evaluated {result.total_items_processed}, "
        f"created {result.total_scores_created} scores in {result.duration_seconds:.1f}s"
    )
    for stat in result.evaluator_stats:
        print(" ", stat)


if __name__ == "__main__":
    main()
