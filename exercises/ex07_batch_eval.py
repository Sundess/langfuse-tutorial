"""EXERCISE 07 - Evaluate past production traces (batch evaluation).

In ex04 you scored traces as they were created. Here you invent a NEW metric and
apply it to traces that already exist, without re-running the agent.

Run:  uv run python -m exercises.ex07_batch_eval
Then: Tracing -> Observations, filter type = AGENT, show the score columns.
Solution: solutions/ex07_batch_eval.py
"""

import json
import re
from datetime import datetime, timedelta, timezone

from langfuse import Evaluation, EvaluatorInputs

from exercises.config import langfuse


def mapper(*, item, **kwargs) -> EvaluatorInputs:
    # TODO 7.1  `item` is an observation from the API. item.input and item.output are
    #           raw JSON strings. Parse them and return EvaluatorInputs with:
    #             input  = the "question" from the agent's input dict
    #             output = the agent's output dict
    #             expected_output = None   (production has no ground truth)
    #             metadata = {"trace_id": item.trace_id}
    raise NotImplementedError


def ungrounded_specifics(*, output, **kwargs) -> Evaluation:
    # TODO 7.2  Hallucination heuristic (BOOLEAN): flag the answer if it states specifics
    #           (a $ amount, an order id like A1001, a date, "N days") while
    #           output["tools_called"] is empty.
    raise NotImplementedError


def resolution(*, output, **kwargs) -> Evaluation:
    # TODO 7.3  CATEGORICAL: "unresolved" if the answer contains phrases like
    #           "couldn't", "unable", "not found", "no order"; otherwise "resolved".
    raise NotImplementedError


def main():
    since = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    filter_ = json.dumps([
        {"type": "string", "column": "type", "operator": "=", "value": "AGENT"},
        {"type": "datetime", "column": "startTime", "operator": ">=", "value": since},
    ])
    # TODO 7.4  Call langfuse.run_batched_evaluation(mapper=..., evaluators=[...],
    #           filter=filter_, max_items=200, verbose=True). Flush, then print
    #           how many items were fetched and how many scores were created.


if __name__ == "__main__":
    main()
