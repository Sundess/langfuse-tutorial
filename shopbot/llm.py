"""Lesson 02 - A reusable traced Gemini call (TODOs L02.2 - L02.5).

Generalises ask_gemini() from course/02_generations so the agent (lesson 03) can pass
chat history, tools, a system prompt, and (lesson 04) a Langfuse prompt version.
Solution: solutions/shopbot/llm.py

Done when: `uv run python -m shopbot.llm` prints an answer and the trace shows a
generation with model, temperature, system + user messages, output and token usage.
"""

from typing import Any

from google.genai import types

from shopbot.config import MODEL, gemini, langfuse


def _content_to_message(content: types.Content | str) -> dict:
    """GIVEN (Gemini formatting, not Langfuse): turn a Gemini Content object into a
    {role, content} dict, which Langfuse renders as a chat message."""
    if isinstance(content, str):
        return {"role": "user", "content": content}
    texts, calls, results = [], [], []
    for part in content.parts or []:
        if part.thought:
            continue
        if part.text:
            texts.append(part.text)
        if part.function_call:
            calls.append({"name": part.function_call.name, "args": part.function_call.args})
        if part.function_response:
            results.append({"name": part.function_response.name,
                            "response": part.function_response.response})
    if results:
        return {"role": "tool", "content": results}
    msg: dict[str, Any] = {"role": "assistant" if content.role == "model" else "user",
                           "content": "\n".join(texts)}
    if calls:
        msg["tool_calls"] = calls
    return msg


def generate(
    contents: list[types.Content | str] | str,
    *,
    name: str = "gemini",
    system: str | None = None,
    tools: list[types.Tool] | None = None,
    model: str | None = None,
    temperature: float = 0.2,
    json_schema: dict | None = None,
    prompt=None,  # a Langfuse prompt client (lesson 04). Links the generation to a prompt version.
) -> types.GenerateContentResponse:
    model = model or MODEL
    if isinstance(contents, str):
        contents = [contents]

    # GIVEN: the Gemini request config.
    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=temperature,
        tools=tools,
        # We run tools ourselves in the agent loop so each call gets its own observation.
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        response_mime_type="application/json" if json_schema else None,
        response_json_schema=json_schema,
    )

    # TODO[L02.2]  Build `messages` for the generation's input: the system prompt as a
    #            {"role": "system", ...} message (if any), then every item of `contents`
    #            converted with _content_to_message.

    # TODO[L02.3]  Open a generation (with block) with name, model, input=messages,
    #            model_parameters={"temperature": ...} and prompt=prompt.

    # TODO[L02.4]  Inside it, call gemini.models.generate_content(model=, contents=, config=).
    #            If it raises, update the generation with level="ERROR" and a
    #            status_message, then re-raise. (Errors then show up red in the UI.)

    # TODO[L02.5]  Update the generation with:
    #              output        -> _content_to_message(response.candidates[0].content)
    #              usage_details -> input / output / total token counts
    #            and return the response.
    raise NotImplementedError


if __name__ == "__main__":
    r = generate("What is 2+2? Answer in one word.", name="llm-selftest",
                 system="You are terse.")
    print(r.text)
    langfuse.flush()
