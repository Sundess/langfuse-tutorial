"""Lesson 06 - Datasets.

A dataset is a fixed set of test cases (input, expected_output, metadata) that
experiments (experiment.py) run against. The items are given in shopbot/content/dataset_items.py.

Run:  uv run python -m course.06_datasets_and_experiments.dataset   (run it twice: no duplicates!)
Then: Datasets -> shopbot-qa
UI task L06.U1: open a trace from lesson 03 that you didn't like -> "Add to dataset".
              Turning real failures into test cases is the most valuable eval habit.
Test:  uv run pytest tests/test_l06_datasets_and_experiments.py
Solution: solutions/course/06_datasets_and_experiments/dataset.py
"""

from shopbot.config import langfuse
from shopbot.content.dataset_items import DATASET_NAME, ITEMS


def main():
    # TODO[L06.1]  Create the dataset DATASET_NAME (with a description) only if it doesn't
    #           exist yet. Hint: get_dataset raises when it's missing; create_dataset.

    # TODO[L06.2]  Add every item in ITEMS. Each item dict already has the right keys
    #           (id, input, expected_output, metadata). Why does passing a fixed `id`
    #           make re-runs safe?
    #           Hint: langfuse.create_dataset_item(dataset_name=..., **item)

    langfuse.flush()


if __name__ == "__main__":
    main()
