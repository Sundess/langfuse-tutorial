"""Lesson 03 + 04 - The agent loop, traced.

Target trace for one run_agent() call:

    shopbot-agent              (agent)
    ├── llm-step-0             (generation)  -> model asks for tools
    ├── check_refund_eligibility (tool)
    ├── llm-step-1             (generation)  -> final answer

Lesson 03: TODOs L03.3 - L03.9
Lesson 04: TODO[L04.1], replace the local prompt stub with Langfuse Prompt Management.
Solution: solutions/shopbot/agent.py
"""

from google.genai import types

from shopbot.config import MODEL, langfuse
from shopbot.llm import generate
from shopbot.tools import GEMINI_TOOLS, TOOL_FUNCTIONS
from shopbot.content.prompt_texts import (
    SYSTEM_PROMPT_CONFIG,
    SYSTEM_PROMPT_NAME,
    SYSTEM_PROMPT_V1,
)

STORE_NAME = "Acme Gadgets"
MAX_STEPS = 5


class _LocalPrompt:
    """Temporary stand-in for a Langfuse prompt object (same attributes), so the agent
    works before lesson 04. Delete it when you do TODO[L04.1]."""
    is_fallback = True
    config = SYSTEM_PROMPT_CONFIG

    def compile(self, **variables) -> str:
        text = SYSTEM_PROMPT_V1
        for key, value in variables.items():
            text = text.replace("{{" + key + "}}", value)
        return text


def load_system_prompt(label: str = "production"):
    # TODO[L04.1]  (do this in lesson 04, not now) Fetch SYSTEM_PROMPT_NAME from Langfuse by
    #           `label`, with SYSTEM_PROMPT_V1 as `fallback`. Hint: langfuse.get_prompt
    return _LocalPrompt()


# TODO[L03.3]  Make run_agent an `agent` observation named "shopbot-agent".
#            Set capture_input=False: `history` holds Gemini objects that would make
#            the logged input noisy. Log a clean input yourself in 2b.2.
def run_agent(question: str, history: list[types.Content] | None = None,
              prompt_label: str = "production") -> dict:
    """Answer one customer message. `history` is extended in place (multi-turn chat).
    Returns {"answer": str, "tools_called": [tool names]}."""
    history = history if history is not None else []

    # TODO[L03.4]  Set this observation's input to {"question": ..., "previous_turns": ...}
    #            and metadata to {"prompt_label": prompt_label}.

    prompt = load_system_prompt(prompt_label)
    config = prompt.config or SYSTEM_PROMPT_CONFIG
    system = prompt.compile(store_name=STORE_NAME)

    history.append(types.Content(role="user", parts=[types.Part(text=question)]))
    tools_called: list[str] = []

    for step in range(MAX_STEPS):
        # TODO[L03.5]  Call your `generate` with history, name=f"llm-step-{step}", the
        #            system prompt, GEMINI_TOOLS, and model/temperature from `config`.
        #            (lesson 04) Also pass prompt=prompt, but only when not prompt.is_fallback.
        #            Why shouldn't a fallback prompt be linked?

        # TODO[L03.6]  Append the model's message (response.candidates[0].content) to history.

        # TODO[L03.7]  If response.function_calls is empty, return
        #            {"answer": response.text, "tools_called": tools_called}.

        # TODO[L03.8]  For each function call: record its name in tools_called, run it via
        #            TOOL_FUNCTIONS[call.name](**call.args), and wrap the result with
        #            types.Part.from_function_response(name=..., response={"result": ...}).
        #            Then append ONE Content(role="user", parts=[...all results...]) to history.
        #            Your tools are @observe'd, so where do they appear in the trace tree?
        raise NotImplementedError

    # TODO[L03.9]  If we get here the loop ran out of steps: flag a WARNING on this observation.
    return {"answer": "Sorry, I couldn't complete that request.", "tools_called": tools_called}
