"""SOLUTION - Lesson 06: Experiments: run the agent over a dataset and score every answer.

An experiment = dataset x task x evaluators.
  task         your app (here: run_agent with a chosen prompt label)
  evaluators   functions (input, output, expected_output, metadata) -> Evaluation
               scores for EACH item
  run evaluators  functions over ALL item results -> aggregate scores for the run

Every item becomes a trace linked to the dataset run, and every Evaluation becomes
a score on that trace. Run it twice with different prompt labels, then compare the
runs side by side in the UI. This is how you answer "is v2 actually better?" with
evidence instead of vibes.

Run:  uv run python -m solutions.course.06_datasets_and_experiments.experiment --label production
      uv run python -m solutions.course.06_datasets_and_experiments.experiment --label staging
      uv run python -m solutions.course.06_datasets_and_experiments.experiment --label staging --no-judge
      (--no-judge skips the LLM judge: cheaper)
Then: Datasets -> shopbot-qa -> Runs. Select both runs -> Compare.
"""

import os

os.environ.setdefault("SHOPBOT_IMPL", "solutions")  # use the solution app


import argparse

from langfuse import Evaluation

from shopbot.agent import run_agent
from shopbot.config import langfuse
from shopbot.content.dataset_items import DATASET_NAME
from shopbot.judge import judge_answer

# ---- item-level evaluators ---------------------------------------------------
# Signature is fixed by the SDK: keyword args input, output, expected_output,
# metadata (+ **kwargs). `output` is whatever the task returned.


def must_contain(*, output, metadata, **kwargs) -> Evaluation:
    """Deterministic: fraction of required substrings present in the answer."""
    required = (metadata or {}).get("must_contain", [])
    answer = output["answer"].lower()
    hits = [s for s in required if s.lower() in answer]
    return Evaluation(
        name="must_contain",
        value=len(hits) / len(required) if required else 1.0,
        comment=f"found {hits} of {required}",
    )


def correct_tool(*, output, metadata, **kwargs) -> Evaluation:
    """Deterministic: did the agent call the tool this question needs?
    Evaluating the agent's *trajectory*, not just its final answer."""
    expected = (metadata or {}).get("expected_tool")
    called = output["tools_called"]
    return Evaluation(
        name="correct_tool",
        value=expected in called,
        data_type="BOOLEAN",
        comment=f"expected {expected}, called {called}",
    )


def llm_judge(*, input, output, expected_output, **kwargs) -> Evaluation:
    """Model-based: Gemini grades the answer against the reference (1-5)."""
    verdict = judge_answer(input, output["answer"], expected_output)
    return Evaluation(name="judge_correctness", value=verdict["score"], comment=verdict["reasoning"])


# ---- run-level evaluator -----------------------------------------------------


def pass_rate(*, item_results, **kwargs) -> Evaluation:
    """Aggregate: share of items that used the right tool AND contained all facts."""
    passed = 0
    for r in item_results:
        scores = {e.name: e.value for e in r.evaluations}
        if scores.get("correct_tool") and scores.get("must_contain") == 1.0:
            passed += 1
    total = len(item_results) or 1
    return Evaluation(
        name="pass_rate", value=passed / total, comment=f"{passed}/{len(item_results)} items passed"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", default="production", help="prompt label to test")
    parser.add_argument("--no-judge", action="store_true", help="skip the LLM judge")
    args = parser.parse_args()

    prompt = langfuse.get_prompt("shopbot-system", label=args.label, cache_ttl_seconds=0)

    # The task receives each dataset item. Return anything; evaluators get it as `output`.
    def task(*, item, **kwargs):
        return run_agent(item.input, prompt_label=args.label)

    evaluators = [must_contain, correct_tool] + ([] if args.no_judge else [llm_judge])

    dataset = langfuse.get_dataset(DATASET_NAME)
    result = dataset.run_experiment(
        name="shopbot-prompt-comparison",
        run_name=f"{args.label}-v{prompt.version}",  # same run_name again = same run
        description=f"System prompt '{args.label}' (v{prompt.version})",
        task=task,
        evaluators=evaluators,
        run_evaluators=[pass_rate],
        max_concurrency=2,  # keep it low for Gemini free-tier rate limits
        metadata={"prompt_label": args.label, "prompt_version": str(prompt.version)},
    )

    print(result.format())
    langfuse.flush()


if __name__ == "__main__":
    main()
