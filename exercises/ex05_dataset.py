"""EXERCISE 05 - Datasets.

A dataset is a fixed set of test cases (input, expected_output, metadata) that
experiments (ex06) run against. The items are given in shared/dataset_items.py.

Run:  uv run python -m exercises.ex05_dataset   (run it twice: no duplicates!)
Then: Datasets -> shopbot-qa
UI task 5.U1: open a trace from ex02 that you didn't like -> "Add to dataset".
              Turning real failures into test cases is the most valuable eval habit.
Solution: solutions/ex05_dataset.py
"""

from exercises.config import langfuse
from shared.dataset_items import DATASET_NAME, ITEMS


def main():
    # TODO 5.1  Create the dataset DATASET_NAME (with a description) only if it doesn't
    #           exist yet. Hint: get_dataset raises when it's missing; create_dataset.

    # TODO 5.2  Add every item in ITEMS. Each item dict already has the right keys
    #           (id, input, expected_output, metadata). Why does passing a fixed `id`
    #           make re-runs safe?
    #           Hint: langfuse.create_dataset_item(dataset_name=..., **item)

    langfuse.flush()


if __name__ == "__main__":
    main()
