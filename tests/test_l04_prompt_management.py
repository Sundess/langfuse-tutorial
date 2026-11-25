"""Lesson 04: the agent reads its prompt from Langfuse; prompt seeding."""

import pytest
from langfuse.model import TextPromptClient

from shopbot.content.prompt_texts import SYSTEM_PROMPT_NAME, SYSTEM_PROMPT_V1, SYSTEM_PROMPT_V2
from tests.conftest import _text_prompt, course_module, shopbot_config

CONFIG = {"model": "gemini-test-model", "temperature": 0.7}


@pytest.fixture
def prompt_calls(monkeypatch):
    """Langfuse 'has' shopbot-system: production -> v1, staging -> v2."""
    calls = []

    def get_prompt(name, **kwargs):
        calls.append({"name": name, **kwargs})
        if name != SYSTEM_PROMPT_NAME:
            return TextPromptClient(_text_prompt(name, kwargs.get("fallback") or "x", 0), is_fallback=True)
        if kwargs.get("label") == "staging":
            return TextPromptClient(_text_prompt(name, SYSTEM_PROMPT_V2, 2, CONFIG, ["staging"]))
        return TextPromptClient(_text_prompt(name, SYSTEM_PROMPT_V1, 1, CONFIG, ["production"]))

    monkeypatch.setattr(shopbot_config().langfuse, "get_prompt", get_prompt)
    return calls


@pytest.fixture
def agent():
    import shopbot.agent

    return shopbot.agent


def test_agent_fetches_prompt_by_label(agent, fake_gemini, spans, prompt_calls):  # L04.1
    agent.run_agent("hi", prompt_label="staging")
    mine = [c for c in prompt_calls if c["name"] == SYSTEM_PROMPT_NAME]
    assert mine, "L04.1: load_system_prompt should call langfuse.get_prompt(SYSTEM_PROMPT_NAME, ...)"
    assert mine[-1].get("label") == "staging", "L04.1: pass label=label"
    assert mine[-1].get("fallback"), "L04.1: pass fallback=SYSTEM_PROMPT_V1"


def test_prompt_compiled_with_store_name(agent, fake_gemini, spans, prompt_calls):  # L04.1
    agent.run_agent("hi", prompt_label="staging")
    system = fake_gemini.calls[0]["config"].system_instruction
    assert "Acme Gadgets" in system and "{{" not in system


def test_prompt_config_used(agent, fake_gemini, spans, prompt_calls):  # L03.5
    agent.run_agent("hi", prompt_label="staging")
    assert fake_gemini.calls[0]["model"] == "gemini-test-model", "use model from prompt.config"
    assert fake_gemini.calls[0]["config"].temperature == 0.7, "use temperature from prompt.config"


def test_generations_linked_to_prompt_version(agent, fake_gemini, spans, prompt_calls):  # L03.5
    agent.run_agent("hi", prompt_label="staging")
    gen = spans.one("llm-step-0")
    assert gen.prompt_name == SYSTEM_PROMPT_NAME and gen.prompt_version == 2, (
        "pass prompt=prompt to generate() so the generation is linked"
    )


def test_fallback_prompt_not_linked(agent, fake_gemini, spans, no_prompts):
    agent.run_agent("hi")
    assert spans.one("llm-step-0").prompt_name is None


# ---- seeding (exercise.py)


class FakePromptStore:
    def __init__(self):
        self.versions: dict[str, list] = {}
        self.created: list[dict] = []

    def create_prompt(self, *, name, prompt, labels=(), type="text", config=None, commit_message=None, **kw):
        self.created.append(
            {
                "name": name,
                "prompt": prompt,
                "labels": list(labels),
                "type": type,
                "config": config,
                "commit_message": commit_message,
            }
        )
        versions = self.versions.setdefault(name, [])
        p = TextPromptClient(_text_prompt(name, prompt, len(versions) + 1, config, list(labels)))
        versions.append(p)
        return p

    def get_prompt(self, name, *, version=None, label=None, **kw):
        versions = self.versions.get(name)
        if not versions:
            raise RuntimeError("404 prompt not found")
        if version is not None:
            return versions[version - 1]
        if label in (None, "latest"):
            return versions[-1]
        for p in reversed(versions):
            if label in p.labels:
                return p
        raise RuntimeError("404 label not found")


@pytest.fixture
def store(monkeypatch):
    s = FakePromptStore()
    lf = shopbot_config().langfuse
    monkeypatch.setattr(lf, "create_prompt", s.create_prompt)
    monkeypatch.setattr(lf, "get_prompt", s.get_prompt)
    return s


def test_ensure_prompt_creates_a_version(store):  # L04.2
    ex = course_module("04_prompt_management.exercise")
    v = ex.ensure_prompt("demo", "Hello {{x}}", ["staging"], {"temperature": 0}, "first")
    assert v == 1, "L04.2: return the created version number"
    c = store.created[-1]
    assert c["type"] == "text" and c["labels"] == ["staging"] and c["config"] == {"temperature": 0}


def test_bonus_ensure_prompt_is_idempotent(store):  # L04.3 (bonus)
    ex = course_module("04_prompt_management.exercise")
    ex.ensure_prompt("demo", "Hello {{x}}", ["production"], {}, "v1")
    ex.ensure_prompt("demo", "Bye {{x}}", ["staging"], {}, "v2")
    v = ex.ensure_prompt("demo", "Hello {{x}}", ["production"], {}, "v1 again")
    assert len(store.created) == 2, "L04.3 (bonus): don't create a duplicate version"
    assert v == 1, "L04.3 (bonus): return the existing version"
