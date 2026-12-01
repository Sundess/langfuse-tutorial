# Lesson 02: Generations (recording LLM calls)

> **Files for this lesson**
>
> | File | What you do |
> |---|---|
> | **`course/02_generations/exercise.py`** | **edit:** TODO `L02.1` (one generation by hand) |
> | **`shopbot/llm.py`** | **edit:** TODOs `L02.2`–`L02.5` (the reusable `generate()`) |
> | `tests/test_l02_generations.py` | run it, don't edit |
> | `solutions/course/02_generations/exercise.py`, `solutions/shopbot/llm.py` | the answers: look only if you're stuck |

## Why it matters

The LLM call is the most important, most expensive and least predictable step in
your app. For every call you want to know: which model, which settings, the exact
messages sent, the exact reply, how many tokens, how much it cost, how long it took,
and which prompt version produced it. A **generation** is an observation that
records all of this.

## Concepts

### What a generation records

| Field | Example | Why |
|---|---|---|
| `model` | `gemini-3.5-flash-lite` | filter and compare by model; used to look up the price |
| `model_parameters` | `{"temperature": 0.2}` | reproduce the call |
| `input` | list of chat messages | see exactly what the model saw |
| `output` | the reply message | see exactly what it said |
| `usage_details` | `{"input": 812, "output": 95}` | token counts |
| `cost_details` | `{"input": 0.0002, ...}` | optional: set the cost yourself |
| `completion_start_time` | timestamp | time-to-first-token for streaming |
| `prompt` | a Langfuse prompt object | links the call to a prompt version (lesson 04) |
| `level` / `status_message` | `ERROR`, "429 quota" | failed calls are visible |

### How cost is calculated

Langfuse has a table of **model definitions** (Settings → Models). Each one has a
regex that matches model names and a price per usage type (`input`, `output`, ...).
When a generation arrives with `model="gemini-3.5-flash-lite"` and `usage_details`,
Langfuse finds the matching definition and multiplies:

```
cost = input_tokens × input_price + output_tokens × output_price
```

- If no definition matches your model name, you get tokens but **no cost**. Add a
  custom model definition in the UI, or pass `cost_details` yourself.
- If you send `cost_details`, Langfuse uses your numbers instead of calculating.
- Usage keys are free-form, but `input`, `output` and `total` are the standard ones
  that prices attach to.

### Three ways to get generations

| Approach | When |
|---|---|
| **Drop-in integration**, e.g. `from langfuse.openai import openai` | OpenAI SDK, LangChain, LlamaIndex, ... One import change and done |
| **OTel auto-instrumentation** (OpenInference, OpenLLMetry, ...) | other SDKs, including Google GenAI. Spans flow into Langfuse automatically |
| **Manual**: wrap the call yourself | full control, any provider. **This course**, because it shows what a generation actually is |

In real projects, prefer an integration. Doing it manually once teaches you what
those integrations do for you.

### Chat-shaped input renders nicely

If `input` is a list of `{"role": ..., "content": ...}` dicts, the UI shows it as a
chat with system/user/assistant/tool bubbles. Anything else is shown as JSON.
Gemini's SDK uses its own `Content`/`Part` objects, so we convert them; the helper
`_content_to_message` is given to you in `shopbot/llm.py`.

### Gemini response anatomy (what you read from)

```python
response = gemini.models.generate_content(model=..., contents=..., config=...)

response.text  # final text (None if it only called tools)
response.function_calls  # list of tool calls requested (lesson 03)
response.candidates[0].content  # the full model message (a Content)
response.candidates[0].finish_reason  # STOP, MAX_TOKENS, SAFETY, ...
response.usage_metadata.prompt_token_count  # input tokens
response.usage_metadata.candidates_token_count  # output tokens (visible answer)
response.usage_metadata.thoughts_token_count  # "thinking" tokens: billed as output!
response.usage_metadata.total_token_count
```

Gemini 2.5+ models "think" before answering. Thinking tokens are billed at the
output price, so count them as output, or your costs will look too low.

## The code you need

### A generation with a `with` block

```python
with langfuse.start_as_current_observation(
    as_type="generation",
    name="translate",
    model="some-model",
    model_parameters={"temperature": 0.0},
    input=[
        {"role": "system", "content": "Translate to French."},
        {"role": "user", "content": "Good morning"},
    ],
) as gen:
    reply = call_my_llm(...)  # the real API call
    gen.update(
        output={"role": "assistant", "content": reply.text},
        usage_details={
            "input": reply.in_tokens,
            "output": reply.out_tokens,
            "total": reply.in_tokens + reply.out_tokens,
        },
    )
```

### Recording failures

```python
try:
    reply = call_my_llm(...)
except Exception as exc:
    gen.update(level="ERROR", status_message=str(exc))
    raise  # don't swallow it
```

### Gemini request config (given in `llm.py`, read it once)

```python
from google.genai import types

config = types.GenerateContentConfig(
    system_instruction="You are terse.",  # system prompt goes here, not in contents
    temperature=0.2,
    tools=[...],  # lesson 03
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    response_mime_type="application/json",  # lesson 05 (structured output)
    response_json_schema={...},
)
```

## Your task

1. **`course/02_generations/exercise.py` TODO `L02.1`**: make `ask_gemini` a real generation.
2. **`shopbot/llm.py` TODOs `L02.2`–`L02.5`**: the reusable `generate()` that the agent,
   the judge and everything else will use.
3. Run: `uv run python -m course.02_generations.exercise` (it calls both)
4. Test: `uv run pytest tests/test_l02_generations.py`

## Check it in the UI

- Open the `lesson02-generations` trace. It has two generations: `ask-gemini` (yours, from L02.1) and `llm-selftest` (from `generate()`). The `llm-selftest` generation shows the model, the temperature,
  a **system** bubble and a **user** bubble, and the reply.
- Token counts are shown, and so is cost if a price matches your model name.
  Check Settings → Models.
- Latency is shown on the generation.
- Break it on purpose (set `GEMINI_MODEL=does-not-exist`) and check the generation is
  red with the error message. Then set it back.

## Common mistakes

| Symptom | Cause |
|---|---|
| Input shows `[Content(parts=[Part(...)])]` | passing Gemini objects. Convert with `_content_to_message` |
| Cost is empty | no model definition matches your model name |
| Cost looks too low | thinking tokens weren't counted as output |
| Generation appears outside the agent trace | it wasn't created while a parent was current |

## Self-check

1. Langfuse shows tokens but no cost. What are two ways to fix it?
2. Why disable Gemini's automatic function calling?
3. Why send the system prompt as a message in `input`, even though Gemini receives it via `system_instruction`?

<details><summary>Answers</summary>

1. Add a model definition with prices (Settings → Models) whose regex matches the
   model name, or pass `cost_details` yourself.
2. With automatic calling, the SDK runs the tools inside one API call, so you can't
   wrap each tool in its own observation, and the trace would hide the agent's steps.
3. The generation's `input` should show *everything* the model saw. Without the
   system prompt, you can't debug instruction-following problems.
</details>
