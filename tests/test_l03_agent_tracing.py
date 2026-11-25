"""Lesson 03: traced tools, the agent loop, and sessions."""

import pytest

from tests.conftest import course_module, text_response, tool_call_response


@pytest.fixture(autouse=True)
def _no_prompts(no_prompts):
    """Lesson 03 runs before prompt management: get_prompt always falls back."""


@pytest.fixture
def tools():
    import shopbot.tools
    return shopbot.tools


@pytest.fixture
def agent():
    import shopbot.agent
    return shopbot.agent


# ---- tools (L03.1 - L03.2)

def test_tool_types(tools, spans):
    tools.get_order_status("A1002")
    tools.search_knowledge_base("express shipping")
    tools.check_refund_eligibility("A1001")
    assert spans.one("get_order_status").type == "tool", "L03.1"
    assert spans.one("check_refund_eligibility").type == "tool", "L03.1"
    assert spans.one("search_knowledge_base").type == "retriever", "L03.1"


def test_unknown_order_is_a_warning(tools, spans):
    assert "error" in tools.get_order_status("Z9999")
    assert spans.one("get_order_status").level == "WARNING", "L03.2: mark unknown orders as WARNING"
    tools.check_refund_eligibility("Z9999")
    assert spans.one("check_refund_eligibility").level == "WARNING", "L03.2"


def test_known_order_is_not_a_warning(tools, spans):
    tools.get_order_status("A1002")
    assert spans.one("get_order_status").level == "DEFAULT"


# ---- agent loop (L03.3 - L03.9)

def _run_refund(agent, fake_gemini, history=None):
    fake_gemini.push(
        tool_call_response(("check_refund_eligibility", {"order_id": "A1001"})),
        text_response("Yes, you'll get $129.99 back."),
    )
    return agent.run_agent("Can I return A1001?", history=history)


def test_agent_returns_answer_and_tools(agent, fake_gemini, spans):  # L03.7 L03.8
    result = _run_refund(agent, fake_gemini)
    assert result == {"answer": "Yes, you'll get $129.99 back.",
                      "tools_called": ["check_refund_eligibility"]}


def test_agent_span(agent, fake_gemini, spans):  # L03.3 L03.4
    _run_refund(agent, fake_gemini)
    root = spans.one("shopbot-agent")
    assert root.type == "agent", "L03.3: @observe(as_type='agent', name='shopbot-agent')"
    assert isinstance(root.input, dict) and root.input.get("question") == "Can I return A1001?", \
        "L03.4: set a clean input with the question (and capture_input=False)"


def test_agent_trace_tree(agent, fake_gemini, spans):  # L03.5 L03.8
    _run_refund(agent, fake_gemini)
    root = spans.one("shopbot-agent")
    kids = sorted(spans.children(root), key=lambda s: s.raw.start_time)
    got = [(s.name, s.type) for s in kids]
    assert got == [("llm-step-0", "generation"),
                   ("check_refund_eligibility", "tool"),
                   ("llm-step-1", "generation")], f"trace tree is {got}"


def test_tool_results_sent_back_to_model(agent, fake_gemini, spans):  # L03.6 L03.8
    _run_refund(agent, fake_gemini)
    second_call = fake_gemini.calls[1]["contents"]
    parts = [p for c in second_call for p in (c.parts or [])]
    assert any(p.function_call for p in parts), "L03.6: append the model's message to history"
    assert any(p.function_response for p in parts), "L03.8: append the tool results to history"


def test_history_extended_in_place(agent, fake_gemini, spans):  # L03.6 L03.8
    history = []
    _run_refund(agent, fake_gemini, history=history)
    assert len(history) == 4, "history: user, model(tool call), tool results, model(answer)"


def test_max_steps_warning(agent, fake_gemini, spans):  # L03.9
    fake_gemini.default = tool_call_response(("get_order_status", {"order_id": "A1002"}))
    result = agent.run_agent("loop forever")
    assert "couldn't" in result["answer"].lower()
    assert spans.one("shopbot-agent").level == "WARNING", "L03.9: flag the WARNING when MAX_STEPS is hit"


# ---- sessions (L03.10)

def test_conversation_is_one_session(fake_gemini, spans):
    course_module("03_agent_tracing.exercise").main()
    roots = spans.named("shopbot-agent")
    assert len(roots) == 4, "one agent run per turn"
    sessions = {s.session_id for s in roots}
    assert len(sessions) == 1 and None not in sessions, "L03.10: same session_id on every turn"
    assert all(s.user_id == "customer-7" for s in roots)
    assert all(s.trace_name == "shopbot-chat" for s in roots)
    assert len({s.trace_id for s in roots}) == 4, "one trace per turn"
