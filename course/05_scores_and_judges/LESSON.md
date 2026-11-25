# Lesson 05: Scores and LLM-as-a-judge

> **Files for this lesson**
>
> | File | What you do |
> |---|---|
> | **`shopbot/judge.py`** | **edit:** TODOs `L05.1`–`L05.4` (the LLM judge) |
> | **`course/05_scores_and_judges/exercise.py`** | **edit:** TODOs `L05.5`–`L05.9` (scores) |
> | `tests/test_l05_scores_and_judges.py` | run it, don't edit |
> | `solutions/shopbot/judge.py`, `solutions/course/05_scores_and_judges/exercise.py` | the answers: look only if you're stuck |

## Why it matters

Tracing shows you *what* happened. It doesn't tell you whether it was *good*.
Reading traces by hand doesn't scale beyond a few dozen. You need a number (or a
label) on each trace, and then you can filter, chart, compare and alert on quality,
just as you do with latency and cost.

In Langfuse, every evaluation method produces the same thing: a **score**.

## Concepts

### What a score is

A score is a named value attached to something:

| Field | Example |
|---|---|
| `name` | `"correctness"`, `"user_feedback"`, `"toxicity"` |
| `value` | `4`, `0.87`, `1`, `"polite"` |
| `data_type` | `NUMERIC`, `BOOLEAN`, `CATEGORICAL`, `TEXT` |
| `comment` | why: the judge's reasoning, the user's complaint |
| target | a **trace**, an **observation**, a **session**, or an **experiment run** |
| source | `API` (your code), `ANNOTATION` (human in the UI), `EVAL` (Langfuse-managed evaluator) |

Data types:

| Type | Values | Good for |
|---|---|---|
| `NUMERIC` | any number | judge scores 1-5, similarity 0-1 |
| `BOOLEAN` | 0 / 1 (or True / False) | pass/fail checks, thumbs up/down |
| `CATEGORICAL` | a string from a set | "resolved"/"unresolved", "short"/"long" |
| `TEXT` | free text | qualitative notes |

**Score configs** (Settings → Scores) let a team standardise a score: its name,
type, allowed range or categories. Annotation in the UI uses these configs.

### Four ways to produce scores

| Method | Cost | Quality signal | Example |
|---|---|---|---|
| **User feedback** | free | real but sparse and noisy | thumbs up/down in your UI |
| **Rule-based** (code) | ~free, instant | precise for what it checks | "contains a $ amount", "valid JSON", "called the right tool", regex, length |
| **LLM-as-a-judge** | one extra LLM call | flexible and nuanced, but imperfect | "is this answer correct vs. the reference?" |
| **Human annotation** | expensive | the gold standard | expert reviewers in annotation queues (lesson 07) |

**Rule of thumb:** use a rule wherever a rule is enough, and an LLM judge only for
what rules can't capture. Use human labels to check that your judge agrees with
humans.

### Scoring "now" vs "later"

```
 inside the traced code              after the fact, by id
 ─────────────────────               ────────────────────────
 score_current_trace(...)            create_score(trace_id=..., ...)
 score_current_span(...)             create_score(trace_id=..., observation_id=...)
                                     create_score(session_id=..., ...)
```

User feedback is always "later": the user clicks thumbs-down seconds or minutes
afterwards, in another request. The pattern:

1. Your backend returns the answer **and its `trace_id`** to the frontend.
2. The user clicks 👎. The frontend sends `(trace_id, 0)` to your backend.
3. Your backend calls `create_score(trace_id=..., name="user_feedback", value=0)`.

### LLM-as-a-judge: how to build a good one

A judge is an LLM call that grades another LLM's output. Design choices:

- **Reference-based vs reference-free.** With a reference answer (ground truth),
  the judge checks facts against it, which is much more reliable. Without one, it
  judges general qualities (helpfulness, tone, "does it contradict the context?").
- **A clear rubric** with an explicit scale: what does a 5 mean, what does a 1 mean?
  Vague rubrics give noisy scores.
- **Structured output:** force JSON `{"score": int, "reasoning": str}`, so you never
  parse free text. With Gemini: `response_mime_type="application/json"` plus
  `response_json_schema`.
- **Reasoning:** asking for a short justification improves consistency, and it's
  invaluable when you disagree with a score. Store it as the score's `comment`.
- **Temperature 0:** you want a consistent grader, not a creative one.
- **Known biases:** judges favour longer answers, answers in their own style, and
  the first option shown. Calibrate the judge: compare it with human labels on 20–50 cases.
- **Treat the judge as a product:** its prompt goes into prompt management, its calls
  are traced (type `evaluator`), and you debug it like any other feature.

## The code you need

### Inline scores (inside the traced code)

```python
@observe()
def answer_question(q):
    ans = agent(q)
    langfuse.score_current_trace(name="has_citation", value=1 if "[1]" in ans else 0, data_type="BOOLEAN")
    langfuse.score_current_trace(name="tone", value="formal", data_type="CATEGORICAL")
    langfuse.score_current_span(name="answer_chars", value=len(ans))  # on this observation
    return ans
```

If you hold an observation object, you can also call `span.score(...)` and
`span.score_trace(...)` on it.

### Scores by id (after the fact)

```python
langfuse.create_score(
    trace_id=trace_id,
    name="user_feedback",
    value=0,
    data_type="BOOLEAN",
    comment="user: 'that's not my order'",
)
# also: observation_id=..., session_id=..., metadata={...}
```

### A judge with structured output

```python
SCHEMA = {
    "type": "object",
    "properties": {"score": {"type": "integer", "minimum": 1, "maximum": 5}, "reasoning": {"type": "string"}},
    "required": ["score", "reasoning"],
}


@observe(as_type="evaluator", name="tone-judge")
def judge_tone(text: str) -> dict:
    p = langfuse.get_prompt("tone-judge", fallback="Rate the politeness of: {{text}} ...")
    resp = generate(
        p.compile(text=text),
        name="judge-call",
        temperature=0.0,
        json_schema=SCHEMA,
        prompt=None if p.is_fallback else p,
    )
    try:
        v = json.loads(resp.text)
        return {"score": int(v["score"]), "reasoning": v["reasoning"]}
    except (TypeError, ValueError, KeyError) as e:
        langfuse.update_current_span(level="ERROR", status_message=f"bad judge output: {e}")
        return {"score": 1, "reasoning": "unparseable"}
```

Then attach the verdict to the trace being judged:

```python
verdict = judge_tone(answer)
langfuse.create_score(
    trace_id=answer_trace_id, name="politeness", value=verdict["score"], comment=verdict["reasoning"]
)
```

Note that the judge call runs in **its own trace**: you call it after the agent's
trace has finished. That's fine, and even helpful: judge traces are separate (filter
by tag), and the score still lands on the right trace through `trace_id`.

## Your task

1. **`shopbot/judge.py`**, TODOs `L05.1`–`L05.4`. Try it: `uv run python -m shopbot.judge`
   (it needs the `shopbot-judge` prompt from lesson 04).
2. **`course/05_scores_and_judges/exercise.py`**, TODOs `L05.5`–`L05.9`.
   Run: `uv run python -m course.05_scores_and_judges.exercise`
3. Test: `uv run pytest tests/test_l05_scores_and_judges.py`
4. In `main.py`, use `+` and `-` to send feedback on a few answers.

## Check it in the UI

- Open a `support-request` trace and its **Scores** tab: `used_tools`, `mentions_amount`,
  `answer_length`, `user_feedback`, and `judge_correctness` with the reasoning.
- Find the judge's own trace (an `llm-judge` evaluator plus a `judge-call` generation linked to `shopbot-judge`).
- **Scores** (sidebar): all scores, filterable by name and source.
- Trace list: add score columns and filter on `judge_correctness < 4`.
- Try **Dashboards**: a new chart of average `judge_correctness` over time.

## Common mistakes

| Symptom | Cause |
|---|---|
| Score attached to the wrong trace | you captured the trace id outside the observation (None), or from the judge's trace |
| `score_current_trace` does nothing | called outside any active observation |
| Judge returns prose / markdown fences | no `json_schema` / response MIME type |
| Judge scores everything 5 | rubric too vague, no reference, or the judge sees no failure examples |
| Same score name, different scales | define a score config and stick to it |

## Self-check

1. Which is better for "the answer must mention the refund amount": a rule or an LLM judge?
2. How does a thumbs-down in a web UI become a score on the right trace?
3. Why ask the judge for reasoning?
4. How would you know whether your judge is trustworthy?

<details><summary>Answers</summary>

1. A rule (substring or regex): it's precise, free, instant and deterministic.
2. The backend returns the trace id with the answer. The frontend sends it back with
   the feedback, and the backend calls `create_score(trace_id=..., ...)`.
3. It makes scores more consistent, and you can check whether you agree with the
   score. Disagreements are where you improve the rubric.
4. Human-label a sample (an annotation queue) and measure agreement with the judge.
   Iterate on the judge prompt until agreement is acceptable.
</details>
