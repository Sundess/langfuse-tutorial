"""Lesson 05: the LLM judge and scores."""

import pytest

from shopbot.content.prompt_texts import JUDGE_PROMPT, JUDGE_PROMPT_NAME
from tests.conftest import course_module, shopbot_config, text_response, tool_call_response


@pytest.fixture(autouse=True)
def _no_prompts(no_prompts):
    pass


@pytest.fixture
def judge():
    import shopbot.judge
    return shopbot.judge


@pytest.fixture
def recorded_scores(monkeypatch):
    lf = shopbot_config().langfuse
    rec = {"trace": [], "by_id": []}
    monkeypatch.setattr(lf, "score_current_trace", lambda **kw: rec["trace"].append(kw))
    monkeypatch.setattr(lf, "create_score", lambda **kw: rec["by_id"].append(kw))
    return rec


# ---- judge (L05.1 - L05.4)

def test_judge_parses_verdict(judge, fake_gemini, spans):
    fake_gemini.push(text_response('{"score": 4, "reasoning": "mostly right"}'))
    assert judge.judge_answer("q", "a", "ref") == {"score": 4, "reasoning": "mostly right"}


def test_judge_is_an_evaluator_with_a_generation(judge, fake_gemini, spans):  # L05.1 L05.3
    fake_gemini.push(text_response('{"score": 5, "reasoning": "ok"}'))
    judge.judge_answer("q", "a", "ref")
    ev = spans.one("llm-judge")
    assert ev.type == "evaluator", "L05.1: @observe(as_type='evaluator', name='llm-judge')"
    assert any(s.type == "generation" for s in spans.children(ev)), "L05.3: call generate() inside"


def test_judge_uses_structured_output_and_prompt(judge, fake_gemini, spans):  # L05.2 L05.3
    fake_gemini.push(text_response('{"score": 5, "reasoning": "ok"}'))
    judge.judge_answer("Where is A1002?", "Shipped", "It shipped with DHL")
    call = fake_gemini.calls[-1]
    assert call["config"].response_json_schema, "L05.3: pass json_schema=JUDGE_SCHEMA"
    sent = str(call["contents"])
    assert "Where is A1002?" in sent and "It shipped with DHL" in sent, \
        "L05.3: compile the judge prompt with question/answer/reference"


def test_judge_handles_bad_output(judge, fake_gemini, spans):  # L05.4
    fake_gemini.push(text_response("I think it's a 4"))
    verdict = judge.judge_answer("q", "a", "ref")
    assert verdict["score"] == 1
    assert spans.one("llm-judge").level == "ERROR", "L05.4: mark the evaluator ERROR on bad output"


# ---- scores (exercise.py, L05.5 - L05.9)

@pytest.fixture
def ex():
    return course_module("05_scores_and_judges.exercise")


def _refund_answer(fake_gemini):
    fake_gemini.push(
        tool_call_response(("check_refund_eligibility", {"order_id": "A1001"})),
        text_response("Yes, you'll get $129.99 back."),
    )


def test_handle_request_root_and_trace_id(ex, fake_gemini, spans, recorded_scores):  # L05.5 L05.8
    _refund_answer(fake_gemini)
    out = ex.handle_request("Can I return A1001?")
    root = spans.one("support-request")
    assert root.parent_id is None, "L05.5: support-request should be the root observation"
    assert out["trace_id"] == format(root.trace_id, "032x"), "L05.8: return the current trace id"


def test_inline_scores(ex, fake_gemini, spans, recorded_scores):  # L05.6 L05.7
    _refund_answer(fake_gemini)
    ex.handle_request("Can I return A1001?")
    by_name = {s["name"]: s for s in recorded_scores["trace"]}
    assert by_name.get("used_tools", {}).get("value") == 1, "L05.6: used_tools = 1 when a tool was called"
    assert by_name["used_tools"].get("data_type") == "BOOLEAN"
    assert by_name.get("mentions_amount", {}).get("value") == 1, "L05.6: the answer contains $129.99"
    assert by_name.get("answer_length", {}).get("value") == "short"
    assert by_name["answer_length"].get("data_type") == "CATEGORICAL"


def test_feedback_and_judge_scores_by_trace_id(ex, fake_gemini, spans, recorded_scores, monkeypatch):  # L05.9
    monkeypatch.setattr(ex, "judge_answer", lambda q, a, r: {"score": 3, "reasoning": "partial"})
    ex.main()
    by_name = {}
    for s in recorded_scores["by_id"]:
        by_name.setdefault(s["name"], []).append(s)
    assert len(by_name.get("user_feedback", [])) == 2, "user_feedback score for each case (create_score)"
    judged = by_name.get("judge_correctness", [])
    assert len(judged) == 2, "L05.9: judge_correctness score for each case"
    assert judged[0]["value"] == 3 and judged[0].get("comment") == "partial"
    assert all(s.get("trace_id") for s in by_name["user_feedback"] + judged), "scores need trace_id"
