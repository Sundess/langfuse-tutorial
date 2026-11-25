"""SOLUTION - Lesson 01: Traces and observations.

Run:  uv run python -m solutions.course.01_traces.exercise
"""

import os

os.environ.setdefault("SHOPBOT_IMPL", "solutions")  # use the solution app

import time  # noqa: E402

from langfuse import observe, propagate_attributes  # noqa: E402

from shopbot.config import MODEL, gemini, langfuse  # noqa: E402


# L01.1  Plain Gemini call, no Langfuse.
def plain_call(question: str) -> str:
    return gemini.models.generate_content(model=MODEL, contents=question).text


# L01.2  Decorated functions. Args become input, the return value becomes output.
@observe()
def clean_text(text: str) -> str:
    time.sleep(0.1)  # fake work so durations show up in the timeline
    return " ".join(text.split())


@observe(as_type="retriever")
def fetch_context(topic: str) -> list[str]:
    return [f"{topic} is a gadget category.", f"Our best-selling {topic} costs $129."]


@observe(name="summarize-pipeline")
def summarize(raw_text: str, topic: str) -> str:
    text = clean_text(raw_text)
    context = fetch_context(topic)

    # L01.3  A `with` block span around arbitrary code.
    with langfuse.start_as_current_observation(as_type="span", name="build-prompt") as span:
        prompt = f"Context: {' '.join(context)}\n\nSummarize in one sentence: {text}"
        span.update(output=prompt, metadata={"prompt_chars": len(prompt)})

    # L01.4  An event: a point in time, no duration.
    langfuse.create_event(name="cache-miss", metadata={"key": topic})

    return plain_call(prompt)


def main():
    print("plain call:", plain_call("Say hi in 3 words."))

    # L01.5  Trace-level attributes. Enter BEFORE the root observation starts:
    #        only spans created inside the block get the attributes.
    with propagate_attributes(
        user_id="user-42",
        session_id="lesson-01",
        tags=["lesson-01"],
        metadata={"feature": "summarizer"},
        trace_name="lesson01-summarize",
    ):
        result = summarize(
            "Our   new wireless   earbuds have 30-hour battery\n and noise cancelling.",
            topic="earbuds",
        )
    print("Result:", result)

    # L01.6  Getting a trace id/URL: ask while a span is active.
    with langfuse.start_as_current_observation(name="lesson01-manual-root") as root:
        answer = plain_call("Name one benefit of USB-C in under 10 words.")
        root.update(input="usb-c question", output=answer)
        trace_id = langfuse.get_current_trace_id()
    print("Trace URL:", langfuse.get_trace_url(trace_id=trace_id))

    # L01.7  Spans export in a background thread; a short script must flush before exit.
    langfuse.flush()


if __name__ == "__main__":
    main()
