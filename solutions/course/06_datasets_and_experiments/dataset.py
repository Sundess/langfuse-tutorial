"""SOLUTION - Lesson 06: Datasets.

A dataset is a list of test cases: input + expected_output (+ metadata). It's the
fixed benchmark that experiments (exercise 06) run against, so you can compare prompt
versions, models or code changes on the same inputs.

Ways to fill a dataset:
  - from code (this file)
  - from a production trace: in the UI, open a trace -> "Add to dataset". This is
    the habit that makes evals good: every bad answer you find becomes a test case.
  - CSV upload in the UI

Each item gets a fixed `id`, so re-running this script updates items instead of
duplicating them.

Run:  uv run python -m solutions.course.06_datasets_and_experiments.dataset
Then: Datasets -> shopbot-qa
"""

import os

os.environ.setdefault("SHOPBOT_IMPL", "solutions")  # use the solution app


from shopbot.content.dataset_items import DATASET_NAME, ITEMS
from shopbot.config import langfuse


def main():
    try:
        langfuse.get_dataset(DATASET_NAME)
        print(f"Dataset '{DATASET_NAME}' exists, upserting items")
    except Exception:
        langfuse.create_dataset(
            name=DATASET_NAME,
            description="Support questions with ground-truth answers for ShopBot",
            metadata={"owner": "lesson-06"},
        )
        print(f"Created dataset '{DATASET_NAME}'")

    for item in ITEMS:
        langfuse.create_dataset_item(dataset_name=DATASET_NAME, **item)
        print(f"  upserted item {item['id']}")

    langfuse.flush()
    print(f"\n{len(ITEMS)} items. Open Datasets -> {DATASET_NAME}")


if __name__ == "__main__":
    main()
