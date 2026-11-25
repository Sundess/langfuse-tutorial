# Lesson 06: Datasets and experiments

> **Files for this lesson**
>
> | File | What you do |
> |---|---|
> | **`course/06_datasets_and_experiments/dataset.py`** | **edit:** TODOs `L06.1`–`L06.2` |
> | **`course/06_datasets_and_experiments/experiment.py`** | **edit:** TODOs `L06.3`–`L06.8` |
> | `shopbot/content/dataset_items.py` | read only: the 9 test cases |
> | Langfuse UI | UI task `L06.U1` (add a real trace to the dataset) |
> | `tests/test_l06_datasets_and_experiments.py` | run it, don't edit |
> | `solutions/course/06_datasets_and_experiments/dataset.py`, `.../experiment.py` | the answers: look only if you're stuck |

## Why it matters

You changed the prompt. Is the bot better now? Checking three questions by hand
and saying "looks better" is how regressions ship. To actually know, you need to run
**both versions on the same fixed set of test cases**, score them **the same way**,
and compare the numbers. That's an experiment, and the fixed test set is a dataset.

This is **offline evaluation**: before deploying. Lesson 07 covers **online
evaluation**: after deploying, on live traffic. You need both.

## Concepts

### Dataset

A named collection of **items**:

| Field | Example | Purpose |
|---|---|---|
| `input` | `"Can I return A1001?"` | what the task receives |
| `expected_output` | `"Yes, full refund of $129.99"` | ground truth for evaluators (optional) |
| `metadata` | `{"category": "refund", "expected_tool": "check_refund_eligibility"}` | extra info evaluators and filters can use |
| `id` | `"refund-eligible"` | stable id: re-creating with the same id **updates** instead of duplicating |
| `source_trace_id` | a trace id | records which production trace it came from |

Where good items come from:
1. **Production failures.** In the UI: a trace → "Add to dataset". This is the
   highest-value source, because they're real problems.
2. Hand-written cases that cover each feature and edge case.
3. Synthetic generation (an LLM writes variations), reviewed by a human.

A good dataset covers every **category** of request (order status, refunds,
policies, edge cases), not just the happy path. Changes to a dataset are versioned
over time, so a run can be tied to the dataset as it was then.

### Experiment (a.k.a. dataset run)

```
 for each item in dataset:
     output = task(item)                      ← your app, traced → one trace per item
     scores = [ev(input, output, expected) for ev in evaluators]   ← per-item scores
 run_scores = [rev(all results) for rev in run_evaluators]          ← aggregate scores
```

- **Task:** a function that runs your app on one item. Here: `run_agent(item.input, prompt_label=...)`.
- **Item evaluators:** score each output. Rules, LLM judges, anything.
- **Run evaluators:** score the whole run: pass rate, averages, any cross-item statistic.
- Every item's trace is **linked to the run**, and every evaluation becomes a **score**
  on that trace.

Run it once per variant (prompt v1 vs v2, model A vs B, before/after a code change)
with a distinct `run_name`, then **compare the runs** side by side in the UI.

### Evaluate the trajectory, not just the answer

For agents, a correct-looking answer can hide a broken process (it guessed instead
of calling the tool). That's why our task returns
`{"answer": ..., "tools_called": [...]}`, and one evaluator checks
`expected_tool in tools_called`. Return whatever your evaluators need from the task.

### Variance

LLMs are non-deterministic, so one run of 9 items is a noisy measurement. Look at
per-item differences, not just the averages. Re-run if the results are close, and
grow the dataset over time. Temperature 0 helps but doesn't guarantee identical outputs.

### Experiments from the UI

Langfuse can also run **prompt experiments from the UI**: pick a prompt version, a
dataset and an LLM connection, and it runs them for you. That only covers single
prompt calls. For an agent with tools and code, run experiments from the SDK, as here.

## The code you need

### Create a dataset and items

```python
try:
    langfuse.get_dataset("faq-bot-tests")  # raises if missing
except Exception:
    langfuse.create_dataset(name="faq-bot-tests", description="FAQ regression set")

langfuse.create_dataset_item(
    dataset_name="faq-bot-tests",
    id="opening-hours",  # stable → upsert
    input="When are you open on Sunday?",
    expected_output="Closed on Sundays.",
    metadata={"category": "hours", "must_contain": ["closed"]},
)
```

### Read a dataset

```python
ds = langfuse.get_dataset("faq-bot-tests")
for item in ds.items:
    print(item.id, item.input, item.expected_output, item.metadata)
```

### Evaluators: the fixed signature

```python
from langfuse import Evaluation


def exact_match(*, input, output, expected_output, metadata, **kwargs) -> Evaluation:
    return Evaluation(
        name="exact_match",
        value=output.strip().lower() == expected_output.strip().lower(),
        data_type="BOOLEAN",
        comment=None,
    )
```

- Arguments are **keyword-only** (`*`). Take only what you need and swallow the rest with `**kwargs`.
- `output` is exactly what your task returned.
- Return one `Evaluation` or a list of them. Async evaluators work too.

### Run evaluators

```python
def avg_exact(*, item_results, **kwargs) -> Evaluation:
    vals = [e.value for r in item_results for e in r.evaluations if e.name == "exact_match"]
    return Evaluation(name="exact_rate", value=sum(vals) / max(len(vals), 1))
```

Each `r` in `item_results` has `.item`, `.output`, `.evaluations` and `.trace_id`.

### Run the experiment

```python
def task(*, item, **kwargs):
    return my_bot(item.input)  # dataset items: attribute access


result = ds.run_experiment(
    name="faq-bot-prompt-test",  # groups related runs
    run_name="prompt-v2",  # this variant; same name again = same run
    description="v2 adds opening-hours rules",
    task=task,
    evaluators=[exact_match],
    run_evaluators=[avg_exact],
    max_concurrency=2,  # parallel items; mind rate limits
    metadata={"prompt_version": "2"},
)
print(result.format())  # summary table in the terminal
langfuse.flush()
```

There's also `langfuse.run_experiment(name=..., data=[{"input": ..., "expected_output": ...}], ...)`
for quick local lists that aren't stored as a dataset. Those items are dicts, so
use `item["input"]` in the task.

## Your task

1. **`course/06_datasets_and_experiments/dataset.py`**, TODOs `L06.1`–`L06.2`.
   Run `uv run python -m course.06_datasets_and_experiments.dataset` **twice** and confirm there
   are still 9 items. Then do UI task `L06.U1` (add a real trace to the dataset).
2. **`course/06_datasets_and_experiments/experiment.py`**, TODOs `L06.3`–`L06.8`.
   Test: `uv run pytest tests/test_l06_datasets_and_experiments.py`
3. Run both variants:
   ```bash
   uv run python -m course.06_datasets_and_experiments.experiment --label production --no-judge   # cheap first
   uv run python -m course.06_datasets_and_experiments.experiment --label staging    --no-judge
   # then with the judge, once it all works
   ```

## Check it in the UI

- **Datasets → shopbot-qa → Runs:** one row per run, with average scores per column.
- Select both runs → **Compare**: per-item outputs side by side, plus the scores.
  Find the items where v1 skipped `search_knowledge_base`.
- Click any item's trace. It's a full agent trace like in lesson 03.
- **Prompts → shopbot-system:** the versions now also show scores from the experiment traces.

Done when you can finish this sentence with numbers: *"v2 is better/worse than v1
because `correct_tool` went from \_\_ to \_\_ and `must_contain` from \_\_ to \_\_,
mainly on the \_\_ category."*

## Common mistakes

| Symptom | Cause |
|---|---|
| `TypeError: unexpected keyword argument` | evaluator not keyword-only, or missing `**kwargs` |
| `'DatasetItem' object is not subscriptable` | used `item["input"]` on dataset items. Use `item.input` |
| Duplicate dataset items | no `id` on items |
| 429 errors mid-run | `max_concurrency` too high for the Gemini free tier |
| Runs merge into one | the same `run_name` for different variants |

## Self-check

1. Why must both variants run on the *same* dataset with the *same* evaluators?
2. The answer is right but `correct_tool` is false. What happened, and why does it matter?
3. Item evaluator vs run evaluator: give one example of each.
4. Where should most of your dataset items come from over time?

<details><summary>Answers</summary>

1. Otherwise differences could come from the test cases or the scoring rather than
   the change you made. It's a controlled comparison.
2. The model answered without looking anything up (a guess or general knowledge).
   It's ungrounded and will fail on cases it can't guess.
3. Item: `must_contain` for one answer. Run: overall pass rate, or the average
   judge score across items.
4. Real production failures: traces that got bad scores or bad feedback, added to the dataset.
</details>
