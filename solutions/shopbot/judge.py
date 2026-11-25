"""LLM-as-a-judge: grade an answer against a reference answer with Gemini.

The judge prompt itself is managed in Langfuse (seeded in lesson 04), and the judge
call is traced as an `evaluator` observation, so you can debug the judge exactly like
you debug the agent.
"""

import json

from langfuse import observe

from shopbot.content.prompt_texts import JUDGE_PROMPT, JUDGE_PROMPT_NAME
from shopbot.config import MODEL, langfuse
from shopbot.llm import generate

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "score": {"type": "integer", "minimum": 1, "maximum": 5},
        "reasoning": {"type": "string"},
    },
    "required": ["score", "reasoning"],
}


@observe(as_type="evaluator", name="llm-judge")
def judge_answer(question: str, answer: str, reference: str) -> dict:
    prompt = langfuse.get_prompt(JUDGE_PROMPT_NAME, label="production", fallback=JUDGE_PROMPT)
    config = prompt.config or {}
    response = generate(
        prompt.compile(question=question, answer=answer, reference=reference),
        name="judge-call",
        model=config.get("model", MODEL),
        temperature=config.get("temperature", 0.0),
        json_schema=JUDGE_SCHEMA,
        prompt=None if prompt.is_fallback else prompt,
    )
    try:
        verdict = json.loads(response.text)
        return {"score": int(verdict["score"]), "reasoning": str(verdict["reasoning"])}
    except (TypeError, ValueError, KeyError) as exc:
        langfuse.update_current_span(level="ERROR", status_message=f"Bad judge output: {exc}")
        return {"score": 1, "reasoning": f"Judge returned unparseable output: {response.text!r}"}
