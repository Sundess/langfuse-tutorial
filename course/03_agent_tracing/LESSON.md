# Lesson 03: Agent tracing and sessions

> **Files for this lesson**
>
> | File | What you do |
> |---|---|
> | **`shopbot/tools.py`** | **edit:** TODOs `L03.1`–`L03.2` |
> | **`shopbot/agent.py`** | **edit:** TODOs `L03.3`–`L03.9` (leave `L04.5` for the next lesson) |
> | **`course/03_agent_tracing/exercise.py`** | **edit:** TODOs `L03.10`–`L03.11` |
> | `shopbot/content/store_data.py` | read only: the fake orders and policies the tools use |
> | `tests/test_l03_agent_tracing.py` | run it, don't edit |
> | `solutions/shopbot/tools.py`, `solutions/shopbot/agent.py`, `solutions/course/03_agent_tracing/exercise.py` | the answers: look only if you're stuck |

## Why it matters

An agent isn't one LLM call. It's a **loop** where the model decides, step by step,
what to do. Failures hide in the steps:

- it called the wrong tool, or no tool at all, and made up the answer
- it called the right tool with the wrong argument (`"a1001 "` instead of `"A1001"`)
- the tool returned an error and the model ignored it
- it looped too many times (slow and expensive)

The final answer alone can't tell you which of these happened. The **trace tree** can.

## Concepts

### The tool-calling loop

```
 user question
      │
      ▼
 ┌─────────────┐   "call get_order_status(A1002)"   ┌──────────┐
 │  LLM step   │ ─────────────────────────────────► │   tool   │
 │ (generation)│ ◄───────────────────────────────── │  (code)  │
 └─────┬───────┘         {"status": "shipped"}      └──────────┘
       │ repeat until the model replies with text instead of tool calls
       ▼
 final answer
```

1. Send the conversation and the **tool declarations** (name, description, JSON schema) to the model.
2. The model replies with either text (done) or one or more **function calls**.
3. Your code runs those functions.
4. Append the model's message *and* the tool results to the conversation, then go back to 1.
5. Stop on a text answer, or when you hit a max-steps limit.

The trace you want shows that loop directly:

```
shopbot-agent                 agent
├── llm-step-0                generation   → asks for check_refund_eligibility
├── check_refund_eligibility  tool         → {"eligible": true, "refund_amount": 129.99}
└── llm-step-1                generation   → "Yes, you'll get $129.99 back."
```

The model only *requests* tools. Your code executes them. Keeping control of that
loop is what makes each step visible as its own observation.

### Gemini function-calling mechanics

```python
from google.genai import types

# 1. declare a tool (given to you in tools.py)
decl = types.FunctionDeclaration(
    name="get_weather",
    description="Current weather for a city.",
    parameters_json_schema={
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"],
    },
)
tools = [types.Tool(function_declarations=[decl])]

# 2. the model asks for calls
response.function_calls  # e.g. [FunctionCall(name="get_weather", args={"city": "Pokhara"})]

# 3. keep the model's message in history (it carries the call; also "thought signatures"
#    Gemini needs on the next turn, so append the original object, don't rebuild it)
history.append(response.candidates[0].content)

# 4. send results back: one Content with role "user" holding all function responses
history.append(
    types.Content(
        role="user",
        parts=[
            types.Part.from_function_response(name="get_weather", response={"result": {...}}),
        ],
    )
)
```

### Typing observations in an agent

| Piece | Type |
|---|---|
| the loop / orchestrator | `agent` |
| each model call | `generation` |
| actions (look up an order, send an email) | `tool` |
| fetching knowledge (search, RAG) | `retriever` |
| a safety check on input or output | `guardrail` |

### Levels inside agents

A tool that "fails" usually doesn't raise an exception. It returns
`{"error": "not found"}` and the agent carries on. Mark it with
`level="WARNING"` so these silent failures are findable: filter traces by
level and you get every bad order id that users typed this week.

### Sessions: multi-turn conversations

A chat has many turns. Use **one trace per turn** (each user message is one
request), and tie the traces together with the same **`session_id`**:

```
Session chat-abc
 ├── Trace (turn 1) "Where is A1002?"
 ├── Trace (turn 2) "Can I return A1001?"
 └── Trace (turn 3) "What about Z9999?"
```

The **Sessions** view replays the whole conversation in order. Why not one giant
trace per conversation? A conversation can last hours, and per-turn traces give you
per-turn latency, cost and scores.

For the model to "remember" earlier turns, you pass the **history** (all previous
messages) on each call. That's your code's job. `session_id` is only for Langfuse
grouping and doesn't give the model any memory.

### What to log (and not)

`run_agent(question, history)` receives `history`, a list of Gemini objects that
grows every turn. Auto-capturing it would log a huge, ugly, repeated blob in every
trace. Turn it off and log a curated input instead:

```python
@observe(as_type="agent", name="planner", capture_input=False)
def planner(task: str, memory: list):
    langfuse.update_current_span(
        input={"task": task, "memory_items": len(memory)},
        metadata={"strategy": "greedy"},
    )
```

The same applies to anything sensitive (PII, tokens). What you log is what you'll
be debugging from later, so choose it deliberately.

## The code you need

Everything in lessons 01–02, plus this pattern:

```python
@observe(as_type="tool")
def get_weather(city: str) -> dict:
    data = WEATHER.get(city)
    if data is None:
        langfuse.update_current_span(level="WARNING", status_message=f"unknown city {city}")
        return {"error": f"no data for {city}"}
    return data


TOOLS = {"get_weather": get_weather}


@observe(as_type="agent", name="weather-agent", capture_input=False)
def run(question, history):
    langfuse.update_current_span(input={"question": question})
    history.append(types.Content(role="user", parts=[types.Part(text=question)]))
    for step in range(5):
        response = generate(history, name=f"llm-step-{step}", tools=GEMINI_TOOLS)
        history.append(response.candidates[0].content)
        if not response.function_calls:
            return response.text
        parts = []
        for call in response.function_calls:
            result = TOOLS[call.name](**(call.args or {}))  # @observe'd → child span
            parts.append(types.Part.from_function_response(name=call.name, response={"result": result}))
        history.append(types.Content(role="user", parts=parts))
    langfuse.update_current_span(level="WARNING", status_message="max steps")
```

And for sessions:

```python
history = []
for msg in messages:
    with propagate_attributes(session_id=sid, user_id="u-1", trace_name="chat"):
        run(msg, history)
```

## Your task

1. **`shopbot/tools.py`**, TODOs `L03.1`–`L03.2`.
2. **`shopbot/agent.py`**, TODOs `L03.3`–`L03.9`. Leave `L04.5` for lesson 04.
   The `_LocalPrompt` stub gives you a working system prompt until then.
3. **`course/03_agent_tracing/exercise.py`**, TODOs `L03.10`–`L03.11`.
   Run: `uv run python -m course.03_agent_tracing.exercise`
4. Test: `uv run pytest tests/test_l03_agent_tracing.py`
5. Chat with your agent: `uv run python main.py`

## Check it in the UI

- Open a turn's trace. The tree matches the diagram above, and the tools have tool icons.
- Open `llm-step-1`'s input. You can see the tool results the model received.
- Turn 3 (Z9999) has a **WARNING** on the tool. Filter the trace list by level.
- Use the timeline view. Which steps take the most time? (Almost always the LLM steps.)
- **Tracing → Sessions:** your session shows all 4 turns as a conversation.
- If your Langfuse version offers an agent **graph** view on the trace, look at it.

## Common mistakes

| Symptom | Cause |
|---|---|
| Gemini error about function response / thought signature | you rebuilt the model message instead of appending `response.candidates[0].content` |
| Model doesn't remember turn 1 | new `history` list per turn, or the model's reply wasn't appended |
| Tools appear as separate traces | the tool ran outside the agent's observation |
| Tool args fail: `TypeError` | `call.args` can be None. Use `**(call.args or {})` |
| Each turn has a different session | `session_id` was regenerated inside the loop |

## Self-check

1. The final answer is correct, but the trace shows no tool was called. Problem or not?
2. Why one trace per turn rather than one per conversation?
3. Does `session_id` give the model memory?
4. A tool returns `{"error": ...}` without raising. How do you make that findable?

<details><summary>Answers</summary>

1. A problem: the model answered from its own "knowledge" (it guessed). It was right
   this time, but it's ungrounded. That's why lesson 06 evaluates the trajectory
   (`correct_tool`), not just the answer.
2. Per-turn latency, cost and scores; manageable trace sizes; conversations can be
   unbounded. The session still groups them.
3. No. Memory is the history you pass to the model. `session_id` is only for grouping in Langfuse.
4. Set `level="WARNING"` (with a status message) on the tool's observation, then filter by level.
</details>
