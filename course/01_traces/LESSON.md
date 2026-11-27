# Lesson 01: Traces and observations

> **Files for this lesson**
>
> | File | What you do |
> |---|---|
> | **`course/01_traces/exercise.py`** | **edit:** TODOs `L01.1`–`L01.7` |
> | `tests/test_l01_traces.py` | run it, don't edit |
> | `solutions/course/01_traces/exercise.py` | the answer: look only if you're stuck |

## Why it matters

When a user says "the bot gave me a weird answer", you need to replay exactly what
happened: what came in, which steps ran, in what order, how long each took, and
what each one returned. A **trace** is that replay.

## Concepts

### The data model

```
Session  (optional; groups traces, e.g. one chat conversation)
 └── Trace  (one request, end to end; has a trace_id)
      └── Observation  (a step; observations nest into a tree)
           ├── Observation
           │    └── Observation
           └── Observation
```

- **Trace:** one unit of work, such as one user message or one API request. It holds
  trace-level attributes: name, `user_id`, `session_id`, `tags`, `metadata`.
- **Observation:** one step inside the trace, with a start time, an end time,
  `input`, `output`, `metadata`, a `level` and a parent. Each observation has a **type**:

| Type | Use it for |
|---|---|
| `span` | any generic step (the default) |
| `generation` | an LLM call: has model, tokens, cost (lesson 02) |
| `agent` | the step where an LLM decides what to do next (lesson 03) |
| `tool` | a tool or function the agent calls |
| `retriever` | fetching documents/context (vector search, DB lookup) |
| `chain` | a fixed pipeline linking several steps |
| `evaluator` | a step that judges something (lesson 05) |
| `embedding` | an embedding model call |
| `guardrail` | a safety or policy check |
| `event` | a point in time with no duration ("cache miss", "user clicked") |

Types change the icon in the UI and let you filter ("show me every retriever call").
They don't change behaviour, but typing your spans properly makes traces much
easier to read.

### "Current" observation and nesting

You never pass parent ids around by hand. The SDK keeps a **current observation**
in the execution context (OTel context, built on Python `contextvars`). Any
observation created while another is current becomes its child:

```
summarize()            ← current while summarize runs
  clean_text()         ← created while summarize is current → its child
  fetch_context()      ← also a child of summarize
```

This works across function calls, and with `async` code too. The first
observation created when nothing is current becomes the **root** and starts a new trace.

## The code you need

### 1. `@observe`: turn a function into an observation

```python
from langfuse import observe


@observe()  # type=span, name=function name
def parse_csv(raw: str) -> list[str]:
    return raw.split(",")


@observe(name="weather-lookup", as_type="tool")
def get_weather(city: str) -> dict:
    return {"city": city, "temp_c": 21}


@observe()  # parent of both calls below
def plan_trip(city: str):
    days = parse_csv("mon,tue")
    return get_weather(city), days
```

- The arguments are recorded as the **input** and the return value as the **output**.
- `name=` overrides the name, and `as_type=` sets the type.
- `capture_input=False` / `capture_output=False` turn auto-capture off, for large or
  sensitive data, or objects that serialize badly. You can then set the input
  yourself (see `update_current_span` below).
- It works on `async def` functions, and on generators (the output is collected).

### 2. Context manager: wrap any block of code

This gives granular control for the observation.

Context manager vs @observe
They do the same job, wrapping a piece of code into an observation, at different sizes:

* @observe wraps a whole function. Its arguments become the input and its return value becomes the output.
* with ...start_as_current_observation wraps any block of lines, and gives you the span object to fill in yourself.



```python
from langfuse import get_client

langfuse = get_client()

with langfuse.start_as_current_observation(as_type="span", name="resize-image") as span:
    small = resize(img)
    span.update(output={"width": small.width}, metadata={"algo": "lanczos"})
```

Use it when the step isn't a whole function. The span ends automatically when the
`with` block exits, and it's the *current* observation inside the block, so nested
things become its children.

### 3. Updating the current observation from inside

```python
@observe()
def risky_step(x):
    langfuse.update_current_span(metadata={"x_was_negative": x < 0})
    if x < 0:
        langfuse.update_current_span(level="WARNING", status_message="negative input")
    return abs(x)
```

`level` can be `DEBUG`, `DEFAULT`, `WARNING` or `ERROR`. WARNING and ERROR are
highlighted in the UI and you can filter on them. If a decorated function raises an
exception, the SDK marks that observation as an ERROR automatically.

### 4. Events: something happened, no duration

An event is an observation for something that happened at one moment. It has no duration.

Spans and generations have a start and an end, because they measure work that takes time. An event just marks a point on the timeline: "this happened, here".


```python
langfuse.create_event(name="cache-miss", metadata={"key": "user:42"})
```

### 5. Trace attributes with `propagate_attributes`

Say three customers use your bot today. Langfuse records a trace for every request, but each trace only knows what ran, not who it ran for.

You add a label when the request starts: "this one is for u-123":

"Propagate" means spread down: you set the label once, and every step created inside the with block gets it automatically. You don't write user_id= on each function.

That's also why its position matters. Only steps that start inside the block get the label:

```python
from langfuse import propagate_attributes

with propagate_attributes(
    user_id="u-123",  # who asked
    session_id="chat-abc",  # which conversation
    tags=["beta", "mobile"],  # keywords to filter by
    metadata={"plan": "pro"},  # extra context (short strings)
    trace_name="trip-planner",  # name in the trace list
):
    plan_trip("Kathmandu")  # this step and everything it calls get the labels
```

**Key rule:** open the block *before* the request starts, or earlier steps miss the labels.

> Coming from older tutorials? In SDK v2/v3 this was `langfuse.trace(user_id=...)`
> or `update_current_trace(...)`. Neither exists in v5.

### 6. Getting the trace id and URL

Every trace has a unique ID: a long string like 4bf92f3577b34da6a3ce929d0e0e4736. Langfuse also has a URL that opens that trace directly in the UI. 

Why you'd want them

When your script runs, you then have to go and hunt for the trace in the Langfuse UI. With the ID and URL you can:

1. Jump straight to it. Print the URL and click it, with no searching or filtering. This is what you'll do in lesson 01.
2. Attach things to it later. A user clicks 👎 a minute after getting an answer, and you send that feedback to Langfuse with the trace ID so it lands on the right trace. (Lesson 05.)
3. Connect it to your other logs. If your app logs an error, include the trace ID, and you can go from the error log straight to what the LLM did.


```python
with langfuse.start_as_current_observation(name="job") as span:
    do_work()
    trace_id = langfuse.get_current_trace_id()  # only works while something is current

print(langfuse.get_trace_url(trace_id=trace_id))
```

You'll need trace ids later to attach scores, such as user feedback, to a trace.

### 7. Flushing

Langfuse sends traces in the background. Your code creates spans and carries on straight away, while a background thread collects them and sends them in batches (roughly every 5 seconds). langfuse.flush() means "send everything you're holding, right now, and wait until it's done."

**Use it at the end of:** short scripts (like this lesson's exercise), tests, notebooks
and serverless functions.
**Not needed in:** long-running servers, where the background thread keeps sending.

```python
langfuse.flush()  # send everything buffered now (blocks until done)
langfuse.shutdown()  # flush + stop background threads (end of program)
```

### Bonus: useful env vars

| Env var | Effect |
|---|---|
| `LANGFUSE_DEBUG=true` | logs what the SDK does: good for "why isn't my trace showing up?" |
| `LANGFUSE_TRACING_ENVIRONMENT=dev` | tags everything with an environment (a filter in the UI) |
| `LANGFUSE_SAMPLE_RATE=0.1` | keep only 10% of traces (high-traffic production) |
| `LANGFUSE_TRACING_ENABLED=false` | turn tracing off entirely (e.g. in unit tests) |

## Your task

**`course/01_traces/exercise.py`**: TODOs `L01.1`–`L01.7`. The LLM call stays a plain
call for now. Lesson 02 turns it into a proper generation.

Run: `uv run python -m course.01_traces.exercise`
Test: `uv run pytest tests/test_l01_traces.py`

## Check it in the UI

Tracing → Traces → open `lesson01-summarize`:

- The tree is `summarize-pipeline` → `clean_text`, `fetch_context` (retriever icon),
  `build-prompt`, `cache-miss` (event) (There is LLM Step not recorded now - will be done in lesson-02).
- Click each node to see its input and output. `clean_text` shows the messy and the clean text.
- In the timeline view, `clean_text` takes about 100 ms (the `sleep`).
- The trace header shows the user `user-42`, the session `lesson-01` and the tag `lesson-01`.
- In the trace list, filter by user id or tag.

**Experiment:** move `propagate_attributes` inside `summarize()` (after
`clean_text`), re-run, and look at which observations lost the user id.

## Common mistakes

| Symptom | Cause |
|---|---|
| Nothing appears | no `flush()`; or wait a few seconds and refresh |
| Every function shows up as a separate trace | the parent wasn't current, e.g. you called the children *outside* the `with`/decorated parent |
| `get_current_trace_id()` returns None | called outside any active observation |
| Input shows an ugly object repr | you passed non-JSON-serializable objects. Use `capture_input=False` and set a clean input yourself |

## Self-check

1. What's the difference between a trace, a span and a generation?
2. How does a child observation know its parent?
3. You call `propagate_attributes(user_id=...)` halfway through a request. What breaks?
4. When would you use `capture_input=False`?

<details><summary>Answers</summary>

1. A trace is the whole request: one tree with one trace_id. A span is a timed step
   in that tree. A generation is a span specialised for LLM calls (model, usage, cost, prompt link).
2. Through the context: whatever observation is current when the child is created
   becomes its parent. No ids are passed by hand.
3. Observations created before that point don't carry the user id, so per-user filters
   and aggregations (cost per user, for example) are incomplete.
4. When inputs are large, sensitive (PII, secrets), or not JSON-friendly (SDK objects).
   Log a curated input with `update_current_span(input=...)` instead.
</details>
