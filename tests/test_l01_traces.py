"""Lesson 01: course/01_traces/exercise.py produces the expected trace."""

import pytest

from tests.conftest import course_module


@pytest.fixture
def ex():
    return course_module("01_traces.exercise")


@pytest.fixture
def ran(ex, fake_gemini, spans):
    ex.main()
    return spans


def test_plain_call_returns_text(ex, fake_gemini):  # L01.1
    assert ex.plain_call("hi") == "fake answer"


def test_pipeline_is_one_tree(ran):  # L01.2
    root = ran.one("summarize-pipeline")
    child_names = {s.name for s in ran.children(root)}
    for expected in ["clean_text", "fetch_context"]:
        assert expected in child_names, f"L01.2: {expected} should be a child of summarize-pipeline"


def test_observation_types(ran):  # L01.2
    assert ran.one("fetch_context").type == "retriever", "L01.2: fetch_context should be a retriever"


def test_clean_text_captures_output(ran):  # L01.2
    out = ran.one("clean_text").output
    assert "Our new wireless earbuds" in str(out)


def test_build_prompt_span(ran):  # L01.3
    span = ran.one("build-prompt")
    assert span.parent_id == ran.one("summarize-pipeline").id, "L01.3: build-prompt belongs inside summarize"
    assert "Summarize in one sentence" in str(span.output), "L01.3: record the prompt as the span's output"


def test_cache_miss_event(ran):  # L01.4
    assert ran.one("cache-miss").type == "event", "L01.4: use langfuse.create_event"


def test_trace_attributes(ran):  # L01.5
    for name in ["summarize-pipeline", "clean_text"]:
        s = ran.one(name)
        assert s.user_id == "user-42", (
            f"L01.5: {name} has no user_id. Enter propagate_attributes before the root span"
        )
        assert s.session_id == "lesson-01"
        assert "lesson-01" in s.tags
        assert s.trace_name == "lesson01-summarize"


def test_manual_root_span(ran):  # L01.6
    ran.one("lesson01-manual-root")
