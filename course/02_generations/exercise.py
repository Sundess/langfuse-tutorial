"""Lesson 02 - Generations: recording LLM calls.     Read: course/02_generations/LESSON.md

Part 1 (this file, TODO L02.1): record one Gemini call as a generation by hand.
Part 2 (shopbot/llm.py, TODOs L02.2 - L02.5): the reusable generate() the rest of
the course uses. This file then calls it as a self-test.

Run:   uv run python -m course.02_generations.exercise
Test:  uv run pytest tests/test_l02_generations.py
Then:  open the "lesson02-generations" trace: model, messages, token usage (and cost).
Solution: solutions/course/02_generations/exercise.py and solutions/shopbot/llm.py
"""

from langfuse import propagate_attributes

from shopbot.config import MODEL, gemini, langfuse
from shopbot.llm import generate


# TODO[L02.1]  Make this Gemini call an OBSERVATION of type "generation".
#
#   A generation is the observation type for LLM calls. Besides input and output, it
#   records the model and the tokens used, and Langfuse turns those into cost.
#   Read first: LESSON.md -> "What a generation records" and
#               "A generation with a `with` block".
#
#   Inside this function:
#     1. Open a `with` block:  langfuse.start_as_current_observation(...) as generation
#        passing:  as_type="generation"
#                  name="ask-gemini"
#                  model=MODEL
#                  input=[{"role": "user", "content": question}]
#     2. Inside the block, call Gemini and keep the FULL response (not just .text):
#        you need its token counts in step 3.
#     3. Record the result:  generation.update(output=..., usage_details=...)
#          output        = the answer text (response.text)
#          usage_details = {"input": ..., "output": ...}, read from response.usage_metadata:
#            "input"  = prompt_token_count
#            "output" = candidates_token_count + thoughts_token_count
#                       (thinking tokens are billed as output; a count can be None, so use `or 0`)
#     4. Return the answer text.
#
#   Check: uv run pytest tests/test_l02_generations.py::test_ask_gemini_is_a_generation
def ask_gemini(question: str) -> str:
    raise NotImplementedError


def main():
    with (
        propagate_attributes(tags=["lesson-02"], trace_name="lesson02-generations"),
        langfuse.start_as_current_observation(name="lesson02-generations") as root,
    ):
        print("ask_gemini:", ask_gemini("Name one benefit of USB-C in under 10 words."))
        # Part 2: now go to shopbot/llm.py and do TODOs L02.2 - L02.5 (the reusable generate()).
        #         Until you do, the next line fails with NotImplementedError.
        r = generate("What is 2+2? Answer in one word.", name="llm-selftest", system="You are terse.")
        print("generate():", r.text)
        root.update(output="done")
        trace_id = langfuse.get_current_trace_id()
    print("Trace URL:", langfuse.get_trace_url(trace_id=trace_id))
    langfuse.flush()


if __name__ == "__main__":
    main()
