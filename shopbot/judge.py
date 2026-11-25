"""Lesson 05 - LLM-as-a-judge (TODOs L05.1 - L05.4).

Gemini grades an answer against a reference answer: score 1-5 plus reasoning.
The judge prompt lives in Langfuse (you created it in lesson 04), and the judge call
itself is traced, so you can debug the judge like any other LLM feature.

Done when: `uv run python -m shopbot.judge` prints a score dict, and the trace
shows an `evaluator` observation containing a generation linked to shopbot-judge.
Solution: solutions/shopbot/judge.py
"""

import json

from shopbot.config import MODEL, langfuse
from shopbot.content.prompt_texts import JUDGE_PROMPT, JUDGE_PROMPT_NAME
from shopbot.llm import generate

# GIVEN: forces Gemini to answer with this JSON shape.
JUDGE_SCHEMA = {
    "type": "object",
    "properties": {"score": {"type": "integer", "minimum": 1, "maximum": 5}, "reasoning": {"type": "string"}},
    "required": ["score", "reasoning"],
}


# TODO[L05.1]  Make this an observation of type "evaluator" named "llm-judge".
def judge_answer(question: str, answer: str, reference: str) -> dict:
    # TODO[L05.2]  Fetch JUDGE_PROMPT_NAME (label "production", fallback JUDGE_PROMPT).
    # TODO[L05.3]  Compile it with question/answer/reference and call your `generate`
    #            with json_schema=JUDGE_SCHEMA, model/temperature from the prompt config,
    #            and the prompt linked (unless it's a fallback).
    # TODO[L05.4]  json.loads the response text and return {"score": int, "reasoning": str}.
    #            If parsing fails, mark this observation level="ERROR" and return score 1.
    raise NotImplementedError


if __name__ == "__main__":
    print(
        judge_answer(
            "Where is A1002?",
            "It shipped with DHL, arriving Nov 27.",
            "A1002 shipped via DHL, ETA 2026-11-27.",
        )
    )
    langfuse.flush()
