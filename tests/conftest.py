"""Test harness for the course. No Gemini key, no Langfuse server needed.

- Gemini is replaced by a scripted fake (`fake_gemini` fixture).
- Langfuse spans are captured in memory instead of being sent (`spans` fixture),
  so tests can check names, types, nesting, levels and trace attributes.

Run one lesson:      uv run pytest tests/test_l03_agent_tracing.py
Run everything:      uv run pytest
Check the solutions: SHOPBOT_IMPL=solutions uv run pytest
"""

import contextlib
import importlib
import json
import os

# Must be set before anything imports shopbot.config (load_dotenv won't override these).
os.environ.update(
    LANGFUSE_PUBLIC_KEY="pk-lf-test",
    LANGFUSE_SECRET_KEY="sk-lf-test",
    LANGFUSE_BASE_URL="http://127.0.0.1:9",  # nothing listens here: no real network
    GEMINI_API_KEY="test-key",
    LANGFUSE_PROMPT_CACHE_DEFAULT_TTL_SECONDS="0",
)

import pytest  # noqa: E402
from google.genai import types  # noqa: E402
from langfuse import Langfuse  # noqa: E402
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter  # noqa: E402

_EXPORTER = InMemorySpanExporter()
# The first client created registers the OTel tracer provider; every later client
# (including the one in shopbot.config) exports through it, into our exporter.
_CLIENT = Langfuse(
    public_key="pk-lf-test", secret_key="sk-lf-test", base_url="http://127.0.0.1:9", span_exporter=_EXPORTER
)

USING_SOLUTIONS = os.getenv("SHOPBOT_IMPL", "").strip() == "solutions"


def course_module(name: str):
    """Import a course script, e.g. course_module("03_agent_tracing.exercise").
    With SHOPBOT_IMPL=solutions it imports the solution version instead."""
    prefix = "solutions.course" if USING_SOLUTIONS else "course"
    return importlib.import_module(f"{prefix}.{name}")


def shopbot_config():
    cfg = importlib.import_module("shopbot.config")
    if cfg.langfuse is None or cfg.gemini is None:
        pytest.fail("shopbot/config.py is not finished yet: do lesson 00 (TODOs L00.*) first")
    return cfg


# ---------------------------------------------------------------- spans


class Span:
    """A captured observation, simplified for assertions."""

    def __init__(self, raw):
        a = dict(raw.attributes or {})
        self.raw = raw
        self.name = raw.name
        self.id = raw.context.span_id
        self.trace_id = raw.context.trace_id
        self.parent_id = raw.parent.span_id if raw.parent else None
        self.type = a.get("langfuse.observation.type", "span")
        self.level = a.get("langfuse.observation.level", "DEFAULT")
        self.status_message = a.get("langfuse.observation.status_message")
        self.model = a.get("langfuse.observation.model.name")
        self.user_id = a.get("user.id")
        self.session_id = a.get("session.id")
        self.tags = list(a.get("langfuse.trace.tags", []) or [])
        self.trace_name = a.get("langfuse.trace.name")
        self.prompt_name = a.get("langfuse.observation.prompt.name")
        self.prompt_version = a.get("langfuse.observation.prompt.version")
        self.input = _maybe_json(a.get("langfuse.observation.input"))
        self.output = _maybe_json(a.get("langfuse.observation.output"))
        self.usage = _maybe_json(a.get("langfuse.observation.usage_details")) or {}
        self.model_parameters = _maybe_json(a.get("langfuse.observation.model.parameters")) or {}
        self.metadata = {
            k.rsplit(".", 1)[-1]: _maybe_json(v)
            for k, v in a.items()
            if k.startswith("langfuse.observation.metadata.")
        }

    def __repr__(self):
        return f"<Span {self.type}:{self.name} level={self.level}>"


def _maybe_json(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


class SpanRecorder:
    def all(self) -> list[Span]:
        _CLIENT.flush()
        with contextlib.suppress(Exception):
            importlib.import_module("shopbot.config").langfuse.flush()
        return [Span(s) for s in _EXPORTER.get_finished_spans()]

    def named(self, name: str) -> list[Span]:
        return [s for s in self.all() if s.name == name]

    def one(self, name: str) -> Span:
        found = self.named(name)
        names = sorted({s.name for s in self.all()})
        assert found, f"no observation named {name!r}. Observations recorded: {names}"
        return found[-1]

    def of_type(self, type_: str) -> list[Span]:
        return [s for s in self.all() if s.type == type_]

    def children(self, parent: Span) -> list[Span]:
        return [s for s in self.all() if s.parent_id == parent.id]


@pytest.fixture(autouse=True)
def _offline_langfuse(monkeypatch):
    """Stub the Langfuse calls that would hit the (absent) server."""
    try:
        lf = importlib.import_module("shopbot.config").langfuse
    except Exception:
        lf = None
    for client in filter(None, {id(c): c for c in [lf, _CLIENT]}.values()):
        monkeypatch.setattr(
            client, "get_trace_url", lambda *, trace_id=None: f"http://langfuse.test/trace/{trace_id}"
        )


@pytest.fixture
def spans():
    _EXPORTER.clear()
    yield SpanRecorder()
    _EXPORTER.clear()


# ---------------------------------------------------------------- fake Gemini


def text_response(text: str, in_tokens=11, out_tokens=7, thoughts=3):
    return types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                content=types.Content(role="model", parts=[types.Part(text=text)]), finish_reason="STOP"
            )
        ],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=in_tokens,
            candidates_token_count=out_tokens,
            thoughts_token_count=thoughts,
            total_token_count=in_tokens + out_tokens + thoughts,
        ),
    )


def tool_call_response(*calls: tuple[str, dict]):
    parts = [types.Part(function_call=types.FunctionCall(name=n, args=a)) for n, a in calls]
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=parts), finish_reason="STOP")],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=20, candidates_token_count=5, total_token_count=25
        ),
    )


class FakeGemini:
    """Replays queued responses; when the queue is empty, returns `default`."""

    def __init__(self):
        self.queue: list = []
        self.calls: list[dict] = []
        self.default = text_response("fake answer")

    def push(self, *responses):
        self.queue.extend(responses)

    def __call__(self, *, model, contents, config=None):
        self.calls.append({"model": model, "contents": contents, "config": config})
        item = self.queue.pop(0) if self.queue else self.default
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def fake_gemini(monkeypatch):
    cfg = shopbot_config()
    fake = FakeGemini()
    monkeypatch.setattr(cfg.gemini.models, "generate_content", fake)
    return fake


@pytest.fixture
def no_prompts(monkeypatch):
    """Make langfuse.get_prompt behave as if Langfuse has no prompts (-> fallbacks)."""
    cfg = shopbot_config()

    def missing(name, **kwargs):
        if kwargs.get("fallback") is None:
            raise RuntimeError(f"prompt {name} not found")
        from langfuse.model import TextPromptClient

        return TextPromptClient(_text_prompt(name, kwargs["fallback"], 0), is_fallback=True)

    monkeypatch.setattr(cfg.langfuse, "get_prompt", missing)


def _text_prompt(name, text, version, config=None, labels=None):
    from langfuse.api import Prompt_Text

    return Prompt_Text(
        name=name,
        version=version,
        prompt=text,
        config=config or {},
        labels=labels or [],
        tags=[],
        type="text",
    )
