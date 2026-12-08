"""Lesson 06 - Experiments: is prompt v2 actually better than v1?

experiment = dataset x task x evaluators
  task             runs your app on one dataset item
  evaluators       score each item  -> Evaluation(name, value, comment, data_type)
  run_evaluators   score the whole run (aggregates)

Run:  uv run python -m course.06_datasets_and_experiments.experiment --label production
      uv run python -m course.06_datasets_and_experiments.experiment --label staging
      (add --no-judge to halve the Gemini calls)
Then: Datasets -> shopbot-qa -> Runs -> select both -> Compare.
Done when: you can say, with numbers, which prompt is better and on which items.
Test:  uv run pytest tests/test_l06_datasets_and_experiments.py
Solution: solutions/course/06_datasets_and_experiments/experiment.py
"""

import argparse

from langfuse import Evaluation

from shopbot.agent import run_agent
from shopbot.config import langfuse
from shopbot.content.dataset_items import DATASET_NAME
from shopbot.judge import judge_answer

# Evaluator signature is fixed by the SDK: keyword-only args
#   input, output, expected_output, metadata, **kwargs
# `output` is whatever your task returned: here {"answer": ..., "tools_called": [...]}.


def must_contain(*, output, metadata, **kwargs) -> Evaluation:
    # TODO[L06.3]  Deterministic: value = fraction of metadata["must_contain"] strings found
    #           in the answer (case-insensitive). Put the found/required lists in the comment.
    #           output["answer"] is the text; metadata["must_contain"] is a list, e.g. ["DHL", "27"].
    #           Example: 1 of 2 found -> 0.5.
    raise NotImplementedError


def correct_tool(*, output, metadata, **kwargs) -> Evaluation:
    # TODO[L06.4]  BOOLEAN: was metadata["expected_tool"] in output["tools_called"]?
    #           This evaluates the agent's trajectory, not just its final answer.
    #           expected_tool is ONE string; tools_called is a list. Use `in`, not ==
    #           (the agent may call other tools too).
    raise NotImplementedError


def llm_judge(*, input, output, expected_output, **kwargs) -> Evaluation:
    # TODO[L06.5]  Use judge_answer -> Evaluation "judge_correctness" with the reasoning as comment.
    #           Pass input (the question), output["answer"] and expected_output (the reference).
    #           The name must be exactly "judge_correctness": the UI compares runs by score name.
    raise NotImplementedError


def pass_rate(*, item_results, **kwargs) -> Evaluation:
    # TODO[L06.6]  Run-level: share of items where correct_tool is true AND must_contain == 1.0.
    #           Each item result has .evaluations (a list of Evaluation objects).
    #           Runs ONCE after all items. Per item: {e.name: e.value for e in r.evaluations},
    #           count the items that pass both, return Evaluation "pass_rate" = passed / total.
    raise NotImplementedError


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", default="production")
    parser.add_argument("--no-judge", action="store_true")
    args = parser.parse_args()

    prompt = langfuse.get_prompt("shopbot-system", label=args.label, cache_ttl_seconds=0)

    # TODO[L06.7]  Write the task: def task(*, item, **kwargs). Run the agent on item.input
    #           with prompt_label=args.label and return its result.
    #           `item` comes from Langfuse: use item.input (not item["input"]). What you return
    #           becomes `output` in every evaluator above.

    # TODO[L06.8]  Fetch the dataset and call dataset.run_experiment(...) with:
    #             name="shopbot-prompt-comparison",
    #             run_name=f"{args.label}-v{prompt.version}",
    #             task, evaluators (skip llm_judge if --no-judge), run_evaluators=[pass_rate],
    #             max_concurrency=2 (Gemini free tier), metadata with label + version.
    #           Print result.format(). Flush.
    #           Use a different --label per run: the same run_name twice merges the runs.


if __name__ == "__main__":
    main()
