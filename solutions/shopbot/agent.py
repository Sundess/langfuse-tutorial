"""ShopBot: a tool-calling support agent on Gemini, fully traced with Langfuse.

One call to run_agent() produces one trace that looks like:

    shopbot-agent            (agent)
    ├── llm-step-0           (generation)  -> decides to call tools
    ├── get_order_status     (tool)
    ├── check_refund_eligibility (tool)
    ├── llm-step-1           (generation)  -> writes the final answer
"""

from google.genai import types
from langfuse import observe

from shopbot.content.prompt_texts import (
    SYSTEM_PROMPT_CONFIG,
    SYSTEM_PROMPT_NAME,
    SYSTEM_PROMPT_V1,
)
from shopbot.config import MODEL, langfuse
from shopbot.llm import generate
from shopbot.tools import GEMINI_TOOLS, TOOL_FUNCTIONS

STORE_NAME = "Acme Gadgets"
MAX_STEPS = 5


def load_system_prompt(label: str = "production"):
    """Fetch the system prompt from Langfuse Prompt Management.

    - `label` picks which version: "production" by default, or "staging", "latest", ...
    - The SDK caches prompts client-side (60s default), so this is cheap to call per request.
    - `fallback` is used if the prompt doesn't exist yet or Langfuse is down. Fallback
      prompts are NOT linked to generations (prompt.is_fallback is True).
    """
    return langfuse.get_prompt(
        SYSTEM_PROMPT_NAME,
        label=label,
        fallback=SYSTEM_PROMPT_V1,
    )


@observe(as_type="agent", name="shopbot-agent", capture_input=False)
def run_agent(
    question: str,
    history: list[types.Content] | None = None,
    prompt_label: str = "production",
) -> dict:
    """Answer one customer message.

    `history` is the conversation so far (Gemini Content objects). It is extended in
    place with this turn, so passing the same list across calls gives a multi-turn chat.
    Returns {"answer": str, "tools_called": [names]}.
    """
    history = history if history is not None else []
    # capture_input=False above + set input manually: the raw `history` list of Gemini
    # objects would be noisy. Choose what you log; it's what you'll debug from later.
    langfuse.update_current_span(
        input={"question": question, "previous_turns": len(history) // 2},
        metadata={"prompt_label": prompt_label},
    )

    prompt = load_system_prompt(prompt_label)
    config = prompt.config or SYSTEM_PROMPT_CONFIG
    system = prompt.compile(store_name=STORE_NAME)

    history.append(types.Content(role="user", parts=[types.Part(text=question)]))
    tools_called: list[str] = []

    for step in range(MAX_STEPS):
        response = generate(
            history,
            name=f"llm-step-{step}",
            system=system,
            tools=GEMINI_TOOLS,
            model=config.get("model", MODEL),
            temperature=config.get("temperature", 0.2),
            prompt=None if prompt.is_fallback else prompt,
        )
        model_content = response.candidates[0].content
        history.append(model_content)

        calls = response.function_calls or []
        if not calls:
            return {"answer": response.text or "", "tools_called": tools_called}

        # Run every requested tool. Each one is @observe'd, so it shows up as a child
        # observation of this agent span, between the two LLM steps.
        result_parts = []
        for call in calls:
            tools_called.append(call.name)
            fn = TOOL_FUNCTIONS.get(call.name)
            result = fn(**(call.args or {})) if fn else {"error": f"unknown tool {call.name}"}
            result_parts.append(
                types.Part.from_function_response(name=call.name, response={"result": result})
            )
        history.append(types.Content(role="user", parts=result_parts))

    langfuse.update_current_span(level="WARNING", status_message="Hit MAX_STEPS")
    return {"answer": "Sorry, I couldn't complete that request.", "tools_called": tools_called}
