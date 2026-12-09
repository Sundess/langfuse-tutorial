# Lesson 07: Evaluating production

> **Files for this lesson**
>
> | File | What you do |
> |---|---|
> | **`course/07_production_evals/exercise.py`** | **edit:** TODOs `L07.1`–`L07.4` |
> | Langfuse UI | UI tasks `L07.U1`–`L07.U5` (listed under *Your task*) |
> | `tests/test_l07_production_evals.py` | run it, don't edit |
> | `solutions/course/07_production_evals/exercise.py` | the answer: look only if you're stuck (UI tasks have no solutions) |

## Why it matters

Your dataset covers the cases you thought of. Real users send the ones you didn't.
After deploying, you need to keep measuring quality on **live traffic**, find new
failure patterns, and feed them back into the dataset. That's **online evaluation**.

```
 offline (lesson 06)                     online (this lesson)
 ───────────────────                     ────────────────────
 before deploy                           after deploy
 fixed dataset, has expected outputs     real traffic, usually no ground truth
 compare variants                        monitor trends, catch regressions, find new cases
 run on demand / in CI                   continuous or periodic
```

## Concepts

### Online evaluation methods

| Method | Where | When to use |
|---|---|---|
| **Inline scores in your code** | your app (lesson 05) | cheap rules on every request |
| **User feedback** | your frontend → `create_score` (lesson 05) | always, if your UI can collect it |
| **Managed LLM-as-a-judge** | configured in the Langfuse UI; Langfuse runs it | continuous judging without changing app code |
| **Batch evaluation from the SDK** | a script you run (or cron) | a new metric applied to existing traces; backfills |
| **Annotation queues** | humans in the UI | gold labels, calibrating judges, reviewing flagged traces |

### Without ground truth, what can you judge?

Production traces have no `expected_output`, so evaluators judge properties instead:

- **Groundedness / hallucination:** are claims supported by the tool outputs or retrieved context?
- **Helpfulness / resolution:** did it address the request? Did it fail or escalate?
- **Safety / policy:** toxicity, leaking PII, off-topic answers.
- **Trajectory heuristics:** "stated specifics without calling any tool" (this lesson's exercise).
- **Format:** valid JSON, length limits, language.

### Managed LLM-as-a-judge (UI)

You configure it once in the UI, and Langfuse runs the judge on matching data. In v4 the
**evaluator** (how to score) and the **rule** (what to score) are separate:

1. **LLM connection:** Project Settings → LLM Connections → Google AI Studio + your Gemini key.
2. **Evaluator:** Evaluation → Evaluators → New evaluator. Use a template (e.g. Judge on One
   Quality Criterion, Check Answer Relevance) or start from scratch (LLM, Decision model, Code).
3. **Scope** ("Evaluate" in the form): what one judge run scores. **Observations** (recommended)
   scores a single step, such as the agent span; **Traces** scores the whole conversation.
   It can't be changed after creation.
4. **Mapping:** `{{input}}`/`{{output}}` → observation fields. Test on real data before saving.
5. **Rule:** filters (name, tags, Is Root Observation, ...) and sampling, e.g. 10% to control cost.

Results appear as scores with source `EVAL`, and each judge run can be inspected.

**Managed vs in-code judges (lesson 05):** managed needs no deploy, runs
asynchronously and adds no latency to your app, and non-engineers can configure it.
An in-code judge has full flexibility (custom logic, any model or library) and lives
in version control.

### Annotation queues

A queue is a to-do list of traces for humans to review:

1. Create **score configs** (e.g. `helpfulness`, NUMERIC 1-5; `correct`, BOOLEAN).
2. Create a queue that uses those configs.
3. Add traces: manually, or in bulk from a filtered trace list (e.g. every trace
   with `user_feedback = 0`, or `judge_correctness <= 2`).
4. Reviewers work through the queue and score each trace. These scores have source `ANNOTATION`.

Uses: building gold labels, **measuring judge agreement** (human vs `EVAL` scores
on the same traces), and reviewing everything users disliked.

### Batch evaluation (SDK)

`run_batched_evaluation` fetches observations that match a **filter**, maps each
one to evaluator inputs, runs your evaluators, and writes the scores back onto
those observations. You don't need to re-run the agent. Use it when you invent a new
metric and want last month's numbers, or for scheduled offline jobs over production data.

### Dashboards and metrics

The **Dashboards** page charts any of this: cost, latency, token usage and score
averages, broken down by model, prompt version, user, tag, environment or time. A
good starter dashboard has cost per day, p95 latency, average judge score per prompt
version, and the share of negative user feedback.

## The code you need

### Batch evaluation

```python
import json
from langfuse import Evaluation, EvaluatorInputs


def mapper(*, item, **kwargs) -> EvaluatorInputs:
    # item = one observation from the API; input/output are raw JSON strings
    inp = json.loads(item.input) if item.input else {}
    out = json.loads(item.output) if item.output else {}
    return EvaluatorInputs(input=inp, output=out, expected_output=None, metadata={"trace_id": item.trace_id})


def too_long(*, output, **kwargs) -> Evaluation:
    text = output.get("answer", "") if isinstance(output, dict) else str(output)
    return Evaluation(name="too_long", value=len(text) > 600, data_type="BOOLEAN")


filter_ = json.dumps(
    [
        {"type": "string", "column": "type", "operator": "=", "value": "AGENT"},
        {"type": "datetime", "column": "startTime", "operator": ">=", "value": "2026-11-18T00:00:00Z"},
    ]
)

result = langfuse.run_batched_evaluation(
    mapper=mapper,
    evaluators=[too_long],
    filter=filter_,  # JSON *string* of a list of conditions
    max_items=200,  # cap while testing
    verbose=True,
)
langfuse.flush()
print(result.total_items_fetched, result.total_scores_created)
```

Always include a `startTime` lower bound in the filter. Without one, the server
scans back years.

### Regex helpers you'll want for the exercise

```python
import re

re.search(r"\$\d", s)  # a dollar amount
re.search(r"\bA\d{4}\b", s)  # an order id like A1001
re.search(r"\d{4}-\d{2}-\d{2}", s)  # an ISO date
re.search(r"\d+ ?days", s)  # "19 days"
```

## Your task

1. **`course/07_production_evals/exercise.py`**, TODOs `L07.1`–`L07.4`.
   Run: `uv run python -m course.07_production_evals.exercise`
   Test: `uv run pytest tests/test_l07_production_evals.py`
2. The UI tasks (no code, no solutions):
   - **`L07.U1` LLM connection:** Project Settings → LLM Connections → Google AI Studio + Gemini key.
   - **`L07.U2` Managed judge:** New evaluator → **Judge on One Quality Criterion**, scope
     Observations. Criterion: *"Don't state order IDs, prices or dates unless they came from a
     tool result."* Map `{{input}}`/`{{output}}`, then add a rule: tags contains `lesson-03`,
     Is Root Observation = true. Rerun lesson 03: are the new traces scored? How does this differ
     from lesson 05 and your regex? Afterwards, set sampling to 0% (each trace costs a Gemini call).
   - **`L07.U3` Annotation queue:** create a queue with a `helpfulness` 1-5 score config.
     Score 5 traces by hand. Do your scores agree with the LLM judge?
   - **`L07.U4` Playground:** open a generation → Open in Playground → change the prompt →
     rerun → save as a new prompt version.
   - **`L07.U5` Dashboard:** chart cost by model, p95 latency of `shopbot-agent`, and
     average `judge_correctness` by prompt version.

## Check it in the UI

- **Tracing → Observations:** filter type `AGENT` and show the `ungrounded_specifics`
  and `resolution` score columns. Were any v1-prompt runs flagged?
- After setting up the managed judge: run `course.03_agent_tracing.exercise` again. New traces get
  `EVAL` scores after a short delay, with no code change.
- After annotating: compare your human `helpfulness` scores with the judge's on the same traces.

## Common mistakes

| Symptom | Cause |
|---|---|
| Batch eval fetches 0 items | wrong filter (column/value), the time window is too narrow, or no agent runs yet |
| `ValueError` about the filter | you passed a Python list. It must be a JSON **string** of a list |
| Mapper crashes on `json.loads` | input/output can be None or non-JSON. Guard it |
| Managed judge never runs | no LLM connection, the filter matches nothing, or sampling is too low |
| Managed judge variables empty | variable mapping points at the wrong field (trace vs observation input) |

## Final challenge (no solution provided)

1. Write a **v3** system prompt in the UI with the label `candidate`.
2. Run `course.06_datasets_and_experiments.experiment` with `--label candidate`. Compare against v1 and v2.
3. If v3 wins on every metric, move `production` to v3.
4. Find a question v3 still gets wrong (try `main.py`), add that trace to `shopbot-qa`,
   and you've closed the loop from lesson 00.

## Self-check

1. Why can't you use `must_contain` on production traffic?
2. Managed judge or in-code judge for a PM who wants to try a "tone" metric this week?
3. What's the point of an annotation queue if you already have an LLM judge?
4. You invented a new metric today. How do you get last week's numbers for it?

<details><summary>Answers</summary>

1. It needs per-item expected facts, i.e. ground truth. Live traffic doesn't have any.
2. Managed: they can configure it in the UI with no code or deploy, and it adds no app latency.
3. Human labels are the ground truth that tells you whether the judge can be trusted
   (and they catch what the judge misses).
4. Batch evaluation (`run_batched_evaluation`) over observations filtered to last week.
</details>
