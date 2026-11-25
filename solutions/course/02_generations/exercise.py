"""SOLUTION - Lesson 02: Generations. (Part 2 is solutions/shopbot/llm.py.)

Run:  uv run python -m solutions.course.02_generations.exercise
"""

import os

os.environ.setdefault("SHOPBOT_IMPL", "solutions")

from langfuse import propagate_attributes  # noqa: E402

from shopbot.config import MODEL, gemini, langfuse  # noqa: E402
from shopbot.llm import generate  # noqa: E402


# L02.1  A Gemini call recorded as a generation: model, input, output, token usage.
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


def main():
    with propagate_attributes(tags=["lesson-02"], trace_name="lesson02-generations"):
        with langfuse.start_as_current_observation(name="lesson02-generations") as root:
            print("ask_gemini:", ask_gemini("Name one benefit of USB-C in under 10 words."))
            r = generate("What is 2+2? Answer in one word.", name="llm-selftest",
                         system="You are terse.")
            print("generate():", r.text)
            root.update(output="done")
            trace_id = langfuse.get_current_trace_id()
    print("Trace URL:", langfuse.get_trace_url(trace_id=trace_id))
    langfuse.flush()


if __name__ == "__main__":
    main()


# ANSWERS (lessons 01-02)
# Q: trace vs span vs generation?
#    A trace is one whole request (one tree, one trace_id). A span is a timed step in it.
#    A generation is a span specialised for LLM calls (model, params, usage, cost, prompt link).
# Q: why does a short script need flush()?
#    Spans are batched and sent from a background thread; if the process exits first, they're lost.
# Q: propagate_attributes entered after the root span started?
#    Only spans created inside the block get the attributes, so filters/aggregations are incomplete.
