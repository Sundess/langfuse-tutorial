"""A Gemini call wrapped as a Langfuse *generation*.

Langfuse has drop-in integrations for some SDKs (OpenAI, LangChain, ...). For Gemini
we instrument manually, which is the best way to learn what a generation actually
records: model, parameters, input messages, output, token usage, and (optionally)
the managed prompt version that produced it.
"""

from typing import Any

from google.genai import types

from solutions.config import MODEL, gemini, langfuse


def _content_to_message(content: types.Content | str) -> dict:
    """Convert Gemini Content into the {role, content} shape Langfuse renders as chat."""
    if isinstance(content, str):
        return {"role": "user", "content": content}
    texts, calls, results = [], [], []
    for part in content.parts or []:
        if part.thought:
            continue  # skip hidden reasoning parts
        if part.text:
            texts.append(part.text)
        if part.function_call:
            calls.append({"name": part.function_call.name, "args": part.function_call.args})
        if part.function_response:
            results.append({"name": part.function_response.name,
                            "response": part.function_response.response})
    role = "assistant" if content.role == "model" else "user"
    if results:
        return {"role": "tool", "content": results}
    msg: dict[str, Any] = {"role": role, "content": "\n".join(texts)}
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
    prompt=None,  # a Langfuse prompt client; links this generation to a prompt version
) -> types.GenerateContentResponse:
    model = model or MODEL
    if isinstance(contents, str):
        contents = [contents]

    messages = ([{"role": "system", "content": system}] if system else []) + [
        _content_to_message(c) for c in contents
    ]

    with langfuse.start_as_current_observation(
        as_type="generation",
        name=name,
        model=model,
        model_parameters={"temperature": temperature},
        input=messages,
        prompt=prompt,
    ) as generation:
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            tools=tools,
            # We run the tool loop ourselves (in agent.py) so each tool call becomes
            # its own observation in the trace.
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            response_mime_type="application/json" if json_schema else None,
            response_json_schema=json_schema,
        )
        try:
            response = gemini.models.generate_content(model=model, contents=contents, config=config)
        except Exception as exc:
            generation.update(level="ERROR", status_message=str(exc))
            raise

        usage = response.usage_metadata
        usage_details = {}
        if usage:
            # Gemini bills "thinking" tokens as output tokens, so count them as output.
            # Langfuse multiplies these by the model's price table to compute cost.
            usage_details = {
                "input": usage.prompt_token_count or 0,
                "output": (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0),
                "total": usage.total_token_count or 0,
            }

        candidate = response.candidates[0] if response.candidates else None
        output = _content_to_message(candidate.content) if candidate and candidate.content else None
        generation.update(
            output=output,
            usage_details=usage_details,
            metadata={"finish_reason": str(candidate.finish_reason) if candidate else None},
        )
        return response
