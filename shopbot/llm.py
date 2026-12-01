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
            results.append({"name": part.function_response.name, "response": part.function_response.response})
    if results:
        return {"role": "tool", "content": results}
    msg: dict[str, Any] = {
        "role": "assistant" if content.role == "model" else "user",
        "content": "\n".join(texts),
    }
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

    # ------------------------------------------------------------------------------------
    # Lesson 02, Part 2: the same idea as ask_gemini() in course/02_generations/exercise.py,
    # made reusable. The agent (lesson 03) and the judge (lesson 05) call generate() for
    # EVERY LLM call, so it handles a system prompt, chat history, settings and errors.
    # Everything above is GIVEN. You write the four steps below, in order.
    # ------------------------------------------------------------------------------------

    # TODO[L02.2]  Build `messages`: what the generation shows as its INPUT in Langfuse.
    #   - start with an empty list
    #   - if there is a `system` prompt, add {"role": "system", "content": system} FIRST
    #   - then add every item of `contents`, converted with _content_to_message(...)
    #     (it turns plain strings and Gemini objects into {"role", "content"} dicts)
    #   Read: LESSON.md -> "Chat-shaped input renders nicely"

    # TODO[L02.3]  Open the generation with a `with` block, like in ask_gemini:
    #   langfuse.start_as_current_observation(...) as generation, passing:
    #     as_type="generation", name=name, model=model, input=messages,
    #     model_parameters={"temperature": temperature}   (true: config sends it to Gemini)
    #     prompt=prompt                                    (stays None until lesson 04)
    #   Steps L02.4 and L02.5 go INSIDE this block.

    # TODO[L02.4]  Call Gemini, and record a failure before letting it continue:
    #   try:    response = gemini.models.generate_content(model=..., contents=..., config=...)
    #   except Exception as exc:
    #           generation.update(level="ERROR", status_message=str(exc))
    #           raise          # re-raise, so the caller still sees the error
    #   A failed call then shows up red in Langfuse, with its error message.
    #   Read: LESSON.md -> "Recording failures"

    # TODO[L02.5]  Record the result, then return it:
    #   generation.update(
    #     output=_content_to_message(response.candidates[0].content),
    #            (not response.text: an answer can be tool calls instead of text)
    #     usage_details={"input": ..., "output": ..., "total": ...},
    #            from response.usage_metadata, same as ask_gemini (with `or 0`),
    #            plus "total" = total_token_count
    #   )
    #   Return the FULL response, not .text: the agent in lesson 03 needs its tool calls.
    #
    #   Check: uv run pytest tests/test_l02_generations.py      (6 tests)
    #   Then delete the `raise NotImplementedError` line below.
    raise NotImplementedError


if __name__ == "__main__":
    r = generate("What is 2+2? Answer in one word.", name="llm-selftest", system="You are terse.")
    print(r.text)
    langfuse.flush()
