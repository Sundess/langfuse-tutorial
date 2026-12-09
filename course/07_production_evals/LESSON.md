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
3. **Scope:** evaluators run on **observations**. The test panel and the rule filter choose which
   ones, e.g. `isRootObservation:true` (Root spans) gives one per trace.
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

#### LLM judges at scale: cost

An evaluator can call an LLM judge, but `run_batched_evaluation` calls it once per item as a normal
real-time request: full price, and it counts against your rate limit (200 items ≈ 200 judge calls).
For large backfills, use the provider's **batch API**: same models, asynchronous (results within
~24h), about half the price.

| Provider | Batch API | Prompt caching (repeated prompt prefix, e.g. judge instructions) |
|---|---|---|
| Google Gemini | Batch Mode: 50% off | cached tokens ~90% off, plus an hourly storage fee |
| OpenAI | Batch API: 50% off | cached input discounted (varies by model); can combine with batch |
| Anthropic Claude | Message Batches: 50% off | cache reads ~90% off (0.1×); cache writes cost ~1.25× |

Prices change often: check each provider's pricing page before relying on these numbers.

**To get the discount with Langfuse:**
1. Use the SDK to fetch traces, as your mapper does.
2. Build a batch job containing all the judge prompts (e.g. a Gemini Batch API job), then submit it.
3. When it finishes, write each result back with
   `langfuse.create_score(trace_id=..., observation_id=..., name=..., value=...)`.

### Dashboards and metrics

The **Dashboards** page charts cost, latency, token usage and score averages. Build **widgets**
first (Dashboards → Widgets → New Widget: choose a view such as Observations or Scores, a metric
and aggregation, an optional breakdown such as Model or Name, and filters), then add them to a
dashboard. Breakdown options depend on the view; prompt version and tags are often only
available as *filters*, so "score per prompt version" may need one widget per version.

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

### 1. Code: `course/07_production_evals/exercise.py`

TODOs `L07.1`–`L07.4`.

- Run: `uv run python -m course.07_production_evals.exercise`
- Test: `uv run pytest tests/test_l07_production_evals.py`

### 2. UI tasks (no code, no solutions)

#### `L07.U1` LLM connection

**Goal:** let Langfuse call Gemini for judges and the Playground.

1. Project Settings → **LLM Connections**.
2. Add a connection: provider **Google AI Studio**, paste your Gemini key.

#### `L07.U2` Managed LLM judge

**Goal:** Langfuse scores new traces automatically, with no code change.

**Create the evaluator**

1. Evaluation → **Evaluators** → **New evaluator** → template **Judge on One Quality Criterion**.
2. Model: your U1 connection.
3. Criterion: *"Don't state order IDs, prices or dates unless they came from a tool result."*
4. Check the mapping: `{{assistant_output}}` → **Output**.

**Test it**

5. Right panel → **Root spans** → pick a `shopbot-agent` row → **Run test on this sample**.
   No rows? Set the time range to **Past 7 days** or rerun lesson 03.
6. If the verdict makes sense → **Save changes**.

**Switch it on with a rule**

7. **Rules** (top right) → new rule:

   | Field | Value |
   |---|---|
   | Filter | `isRootObservation:true` **and** tags contains `lesson-03` |
   | Sampling | 100% (for now) |
   | Name | e.g. `ungrounded-specifics-lesson-03` |

   Without the tag filter it also judges experiment runs and your lesson 05 judge spans.

**Check it**

8. Rerun lesson 03: `uv run python -m course.03_agent_tracing.exercise`.
9. Wait about a minute, then open a new trace → root `shopbot-agent` → a score with source `EVAL`.
10. Set the rule's sampling to **0%** when done (each match costs a Gemini call).

> A rule only scores **new** observations. To score old ones, use batch evaluation (L07.1–4).
> **Think:** how is this different from lesson 05, and from your `ungrounded_specifics` regex?

#### `L07.U3` Annotation queue

**Goal:** humans score a few traces, the standard you check the LLM judge against.

**Create the score config**

1. Settings → **Scores** → create a score config:

   | Field | Value |
   |---|---|
   | Name | `helpfulness` |
   | Data type | Numeric, min 1, max 5 |
   | Description | *5 = fully solved · 4 = solved, minor gaps · 3 = partly, customer must ask again · 2 = on topic but not useful · 1 = wrong or misleading* |

   `helpfulness` measures *did the customer get what they needed?*, a judgement your automatic checks can't make.

**Create the queue and fill it**

2. Evaluation → **Human annotation** → **New Queue**:

   | Field | Value |
   |---|---|
   | Name | `shopbot-review` |
   | Description | `Weekly human review of ShopBot answers: score helpfulness 1-5` |
   | Score config | `helpfulness` |

3. **Tracing** → tick 5 `lesson-03` traces → use the **bar at the bottom** to add them to `shopbot-review`.

**Score and compare**

4. Open the queue → score each item 1-5 → next.
5. Compare your `helpfulness` (`ANNOTATION`) with the judge's score (`EVAL`) on the same traces.

> **Example:** *"I couldn't find order Z9999, please double-check the number"* is `unresolved` by
> your keyword metric, but a human would likely give it a 4. Where else do they disagree?

#### `L07.U4` Playground

**Goal:** fix a prompt starting from a real trace.

1. Open a trace → click a **generation** → **Add to → Playground**.
2. Change the prompt → **Submit** to rerun → compare the answer.
3. **Save as prompt**, or paste your edit into Prompts → `shopbot-system` to create a new version.

#### `L07.U5` Dashboard

**Goal:** see cost, speed and quality at a glance.

1. **Dashboards** → **New Dashboard** → name `ShopBot health`, description
   `Cost, speed and answer quality of ShopBot`.
2. Inside it, **Add Widget** offers three ways:
   - **Home cards:** ready-made charts.
   - **Custom Chart:** build your own.
   - **Langfuse Halo:** describe the chart in plain English.
3. Add these three widgets:

   **Widget 1: Model costs.** Add Widget → Home cards → **Model Costs**.

   **Widget 2: Agent p95 latency.** Add Widget → **Custom Chart**:

   | Field | Value |
   |---|---|
   | View | Observations |
   | Metric | Latency + **P95** |
   | Filter | Observation name = `shopbot-agent` |
   | Breakdown Dimension | None |
   | Chart Type | Line Chart |
   | Name | `Agent p95 latency` |
   | Description | `95% of ShopBot answers are faster than this` |

   **Widget 3: Resolution split.** Add Widget → **Custom Chart**:

   | Field | Value |
   |---|---|
   | View | Scores (categorical) |
   | Metric | Count |
   | Filter | Score name = `resolution` |
   | Filter | Observation name = `shopbot-agent` |
   | Breakdown Dimension | value (resolved / unresolved) |
   | Chart Type | Bar or Pie |
   | Name | `Resolution split` |
   | Description | `How many ShopBot answers resolved the request (from the batch job)` |

4. **Save Widget** each time. Saved widgets appear under Add Widget → **Your widgets**.
5. Set the date range to **Past 7 days**.

> **Why filter on observation name, not trace name?** A trace holds every step (agent, LLM calls,
> tools). Filtering by trace name mixes a 3s agent run with 5ms tool calls. Add
> Trace name = `shopbot-chat` as well to exclude experiment runs.
> **Think:** can you break a score down by prompt version, or only filter by it?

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
