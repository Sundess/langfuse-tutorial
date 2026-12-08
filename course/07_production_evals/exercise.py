"""Lesson 07 - Evaluate past production traces (batch evaluation).

In lesson 05 you scored traces as they were created. Here you invent a NEW metric and
apply it to traces that already exist, without re-running the agent.

Run:  uv run python -m course.07_production_evals.exercise
Then: Tracing -> Observations, filter type = AGENT, show the score columns.
Test:  uv run pytest tests/test_l07_production_evals.py
Solution: solutions/course/07_production_evals/exercise.py
"""

import json
import re
from datetime import UTC, datetime, timedelta, timezone

from langfuse import Evaluation, EvaluatorInputs

from shopbot.config import langfuse


def mapper(*, item, **kwargs) -> EvaluatorInputs:
    # TODO[L07.1]  `item` is an observation from the API. item.input and item.output are
    #           raw JSON strings. Parse them and return EvaluatorInputs with:
    #             input  = the "question" from the agent's input dict
    #             output = the agent's output dict
    #             expected_output = None   (production has no ground truth)
    #             metadata = {"trace_id": item.trace_id}
    raise NotImplementedError


def ungrounded_specifics(*, output, **kwargs) -> Evaluation:
    # TODO[L07.2]  Hallucination heuristic (BOOLEAN). `output` is the agent's dict:
    #           {"answer": "...", "tools_called": [...]}.
    #           1. answer = output.get("answer", "")
    #           2. has_specifics = re.search(...) finds a $ amount, an order id like A1001,
    #              a date like 2026-01-31, or "N days"  (hint: one regex with | between parts)
    #           3. flagged = has_specifics and not output.get("tools_called")
    #           Return Evaluation(name="ungrounded_specifics", value=flagged, data_type="BOOLEAN")
    #           (the comment= argument is optional, e.g. "specifics stated without any tool call").
    raise NotImplementedError


def resolution(*, output, **kwargs) -> Evaluation:
    # TODO[L07.3]  CATEGORICAL: did the bot fail to help?
    #           Lowercase output["answer"]. If it contains any of "couldn't", "could not",
    #           "unable", "not found", "no order", the label is "unresolved"; otherwise "resolved".
    #           (hint: any(p in answer for p in [...]))
    #           Return Evaluation(name="resolution", value=label, data_type="CATEGORICAL").
    raise NotImplementedError


def main():
    since = (datetime.now(UTC) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    filter_ = json.dumps(
        [
            {"type": "string", "column": "type", "operator": "=", "value": "AGENT"},
            {"type": "datetime", "column": "startTime", "operator": ">=", "value": since},
        ]
    )
    # TODO[L07.4]  Call langfuse.run_batched_evaluation(mapper=..., evaluators=[...],
    #           filter=filter_, max_items=200, verbose=True). Flush, then print
    #           how many items were fetched and how many scores were created.


if __name__ == "__main__":
    main()
