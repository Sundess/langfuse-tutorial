"""Lesson 02: LLM calls recorded as generations."""

import pytest

from tests.conftest import course_module


@pytest.fixture
def llm():
    import shopbot.llm

    return shopbot.llm


def test_ask_gemini_is_a_generation(fake_gemini, spans):  # L02.1
    ex = course_module("02_generations.exercise")
    assert ex.ask_gemini("hi") == "fake answer"
    gen = spans.one("ask-gemini")
    assert gen.type == "generation"
    assert gen.model, "L02.1: pass model=..."
    assert gen.usage.get("input") == 11, "L02.1: usage_details['input'] = prompt_token_count"
    assert gen.usage.get("output") == 10, "L02.1: output = candidates + thoughts tokens (7 + 3)"


def test_generate_returns_response(llm, fake_gemini, spans):  # L02.4
    r = llm.generate("hi", name="t-gen")
    assert r.text == "fake answer"


def test_generate_records_messages_and_params(llm, fake_gemini, spans):  # L02.2 L02.3
    llm.generate("hello there", name="t-gen", system="be terse", temperature=0.3)
    gen = spans.one("t-gen")
    assert gen.type == "generation", "L02.3: as_type='generation'"
    assert isinstance(gen.input, list), "L02.2: input should be a list of messages"
    assert gen.input[0] == {"role": "system", "content": "be terse"}, "L02.2: system message first"
    assert gen.input[1]["role"] == "user" and gen.input[1]["content"] == "hello there"
    assert float(gen.model_parameters.get("temperature")) == 0.3, (
        "L02.3: model_parameters={'temperature': ...}"
    )
    assert gen.model


def test_generate_records_output_and_usage(llm, fake_gemini, spans):  # L02.5
    llm.generate("hi", name="t-gen")
    gen = spans.one("t-gen")
    assert gen.output == {"role": "assistant", "content": "fake answer"}, (
        "L02.5: output via _content_to_message"
    )
    assert gen.usage == {"input": 11, "output": 10, "total": 21}, "L02.5: input / output(+thoughts) / total"


def test_generate_sends_config_to_gemini(llm, fake_gemini, spans):  # L02.4
    llm.generate("hi", name="t-gen", system="sys")
    cfg = fake_gemini.calls[-1]["config"]
    assert cfg is not None and cfg.system_instruction == "sys", "L02.4: pass config=config"


def test_generate_marks_errors(llm, fake_gemini, spans):  # L02.4
    fake_gemini.push(RuntimeError("429 quota exceeded"))
    with pytest.raises(RuntimeError):
        llm.generate("hi", name="t-gen")
    gen = spans.one("t-gen")
    assert gen.level == "ERROR", "L02.4: update the generation with level='ERROR' and re-raise"
    assert "quota" in (gen.status_message or "")
