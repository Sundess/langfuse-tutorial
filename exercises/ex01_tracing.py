"""EXERCISE 01 - Tracing basics.

You'll learn: traces, observations, generations, @observe, context managers,
events, and trace attributes (user_id, session_id, tags).

Run:  uv run python -m exercises.ex01_tracing
Then: http://localhost:3000 -> Tracing -> Traces
Solution: solutions/ex01_tracing.py

Questions to answer when you're done (answers at the bottom of the solution):
  - What's the difference between a trace, a span and a generation?
  - Why does a short script need langfuse.flush()?
  - What happens if propagate_attributes is entered AFTER the root span started?
"""

import time

from exercises.config import MODEL, gemini, langfuse


# TODO 1.1  Plain Gemini call, no Langfuse yet. Make sure the LLM works first.
#           Hint: gemini.models.generate_content(model=..., contents=...).text
def plain_call(question: str) -> str:
    raise NotImplementedError


# TODO 1.3  Record the Gemini call as a GENERATION.
#   - open `langfuse.start_as_current_observation(as_type="generation", ...)` as a
#     `with` block, passing name, model and input (a list of {"role","content"} dicts)
#   - call Gemini inside it
#   - call `.update(...)` on the generation with `output` and `usage_details`
#     ({"input": ..., "output": ...}). Token counts are in `response.usage_metadata`
#     (prompt_token_count, candidates_token_count, thoughts_token_count)
# Done when: the generation in the UI shows token counts (and a cost if the model is priced).
def ask_gemini(question: str) -> str:
    raise NotImplementedError


# TODO 1.2  Decorate these three functions with @observe so each becomes an observation.
#   - fetch_context should be typed as a retriever (look at @observe's `as_type` param)
#   - summarize should show up as "summarize-pipeline" (look at the `name` param)
def clean_text(text: str) -> str:
    time.sleep(0.1)
    return " ".join(text.split())


def fetch_context(topic: str) -> list[str]:
    return [f"{topic} is a gadget category.", f"Our best-selling {topic} costs $129."]


def summarize(raw_text: str, topic: str) -> str:
    text = clean_text(raw_text)
    context = fetch_context(topic)

    # TODO 1.4  Wrap the next two lines in a span named "build-prompt" using a `with`
    #           block (start_as_current_observation), and record the prompt as its output.
    prompt = f"Context: {' '.join(context)}\n\nSummarize in one sentence: {text}"

    # TODO 1.4b Record an EVENT named "cache-miss" here (no duration).
    #           Hint: langfuse.create_event

    return ask_gemini(prompt)


def main():
    print("1.1 plain call:", plain_call("Say hi in 3 words."))

    # TODO 1.5  Give this trace user_id="user-42", session_id="ex-01", tags=["ex-01"]
    #           and trace_name="ex01-summarize".
    #           Hint: `from langfuse import propagate_attributes` (a context manager).
    #           Experiment: what changes if you enter it INSIDE summarize() instead?
    result = summarize(
        "Our   new wireless   earbuds have 30-hour battery\n and noise cancelling.",
        topic="earbuds",
    )
    print("Result:", result)

    # TODO 1.6  Print a link to a trace. Open a root span with a `with` block, call
    #           ask_gemini inside it, and grab the trace id while the span is active.
    #           Hints: langfuse.get_current_trace_id(), langfuse.get_trace_url(trace_id=...)

    # TODO 1.7  Your traces won't show up without one more call here. Which one?


if __name__ == "__main__":
    main()
