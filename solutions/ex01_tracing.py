"""SOLUTION - Exercise 01: Tracing basics (tasks 1.1 - 1.5).

Run:  uv run python -m solutions.ex01_tracing
"""

import time

from langfuse import observe, propagate_attributes

from solutions.config import MODEL, gemini, langfuse


# 1.1  Plain Gemini call, no Langfuse.
def plain_call(question: str) -> str:
    return gemini.models.generate_content(model=MODEL, contents=question).text


# 1.3  A Gemini call recorded as a *generation*: model, input, output, token usage.
def ask_gemini(question: str) -> str:
    with langfuse.start_as_current_observation(
        as_type="generation",
        name="ask-gemini",
        model=MODEL,
        input=[{"role": "user", "content": question}],
    ) as generation:
        response = gemini.models.generate_content(model=MODEL, contents=question)
        usage = response.usage_metadata
        generation.update(
            output=response.text,
            usage_details={
                "input": usage.prompt_token_count or 0,
                # Gemini bills "thinking" tokens as output tokens
                "output": (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0),
            },
        )
        return response.text


# 1.2 + 1.4  Decorated functions. Args become input, return value becomes output.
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

    # 1.4  A `with` block span around arbitrary code.
    with langfuse.start_as_current_observation(as_type="span", name="build-prompt") as span:
        prompt = f"Context: {' '.join(context)}\n\nSummarize in one sentence: {text}"
        span.update(output=prompt, metadata={"prompt_chars": len(prompt)})

    # An event: a point in time, no duration.
    langfuse.create_event(name="cache-miss", metadata={"key": topic})

    return ask_gemini(prompt)


def main():
    print("1.1 plain call:", plain_call("Say hi in 3 words."))

    # 1.5  Trace-level attributes. Enter BEFORE the root observation starts:
    # only spans created inside the block get the attributes.
    with propagate_attributes(
        user_id="user-42",
        session_id="ex-01",
        tags=["ex-01"],
        metadata={"feature": "summarizer"},
        trace_name="ex01-summarize",
    ):
        result = summarize(
            "Our   new wireless   earbuds have 30-hour battery\n and noise cancelling.",
            topic="earbuds",
        )
    print("Result:", result)

    # Getting a trace id/URL: ask while a span is active.
    with langfuse.start_as_current_observation(name="ex01-manual-root") as root:
        answer = ask_gemini("Name one benefit of USB-C in under 10 words.")
        root.update(input="usb-c question", output=answer)
        trace_id = langfuse.get_current_trace_id()
    print("Trace URL:", langfuse.get_trace_url(trace_id=trace_id))

    # Spans export in a background thread; a short script must flush before exit.
    langfuse.flush()


if __name__ == "__main__":
    main()


# ANSWERS
# Q: trace vs span vs generation?
#    A trace is one whole request: the tree with one trace_id. A span is a timed step
#    in that tree. A generation is a span specialised for LLM calls, with extra fields
#    (model, parameters, usage, cost, linked prompt).
# Q: why does a short script need flush()?
#    The SDK batches spans and sends them from a background thread. If the process
#    exits first, the batch is lost.
# Q: what happens if propagate_attributes is entered after the root span started?
#    Only spans created inside the block get the attributes. Traces/observations
#    created earlier miss them, so filters and per-user aggregations become incomplete.
