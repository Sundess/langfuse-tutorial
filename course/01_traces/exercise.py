"""Lesson 01 - Traces and observations.     Read: course/01_traces/LESSON.md

You'll practise: @observe, observation types, `with` spans, events, trace
attributes (user_id, session_id, tags, trace name), trace URLs, flush.

Run:   uv run python -m course.01_traces.exercise
Test:  uv run pytest tests/test_l01_traces.py
Then:  http://localhost:3000 -> Tracing -> Traces -> "lesson01-summarize"
Solution: solutions/course/01_traces/exercise.py
"""

import time

from shopbot.config import MODEL, gemini, langfuse


# TODO[L01.1]  Make a plain Gemini call using MODEL. Both MODEL and your Gemini key are
#              already set up in .env and loaded by shopbot/config.py. No Langfuse yet:
#              this just checks the LLM works.
#
#              Hint: gemini.models.generate_content(model=..., contents=...) returns a
#                    response object. Return only its `.text`.
def plain_call(question: str) -> str:
    raise NotImplementedError


# TODO[L01.2]  Decorate these three functions with @observe so each becomes an observation.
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

    # TODO[L01.3]  Wrap the next line in a span named "build-prompt" using a `with` block
    #              (langfuse.start_as_current_observation) and record the prompt as its output.
    prompt = f"Context: {' '.join(context)}\n\nSummarize in one sentence: {text}"

    # TODO[L01.4]  Record an EVENT named "cache-miss" here (no duration).
    #              Hint: langfuse.create_event

    # (In lesson 02 you'll record this LLM call as a proper "generation".)
    return plain_call(prompt)


def main():
    print("plain call:", plain_call("Say hi in 3 words."))

    # TODO[L01.5]  Give this trace user_id="user-42", session_id="lesson-01", tags=["lesson-01"]
    #              and trace_name="lesson01-summarize".
    #              Hint: `from langfuse import propagate_attributes` (a context manager).
    #              Experiment: what changes if you enter it INSIDE summarize() instead?
    result = summarize(
        "Our   new wireless   earbuds have 30-hour battery\n and noise cancelling.",
        topic="earbuds",
    )
    print("Result:", result)

    # TODO[L01.6]  Print a link to a trace: open a root span named "lesson01-manual-root" with a
    #              `with` block, call plain_call inside it, and grab the trace id while the
    #              span is active. Hints: langfuse.get_current_trace_id(), langfuse.get_trace_url()

    # TODO[L01.7]  Your traces won't show up without one more call here. Which one?


if __name__ == "__main__":
    main()
