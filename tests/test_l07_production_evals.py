"""Lesson 07: batch evaluation of existing traces."""

import json
from types import SimpleNamespace

import pytest

from tests.conftest import course_module, shopbot_config


@pytest.fixture
def ex():
    return course_module("07_production_evals.exercise")


def test_mapper(ex):  # L07.1
    item = SimpleNamespace(
        input=json.dumps({"question": "Where is A1002?", "previous_turns": 0}),
        output=json.dumps({"answer": "Shipped", "tools_called": ["get_order_status"]}),
        trace_id="t-123",
    )
    m = ex.mapper(item=item)
    assert m.input == "Where is A1002?", "L07.1: input = the question"
    assert m.output == {"answer": "Shipped", "tools_called": ["get_order_status"]}, (
        "L07.1: parse the JSON output"
    )
    assert m.expected_output is None
    assert m.metadata == {"trace_id": "t-123"}


def test_mapper_handles_empty(ex):  # L07.1
    m = ex.mapper(item=SimpleNamespace(input=None, output=None, trace_id="t"))
    assert m.expected_output is None


@pytest.mark.parametrize(
    "answer,tools,flagged",
    [
        ("You'll get $129.99 back.", [], True),
        ("Order A1001 was delivered.", [], True),
        ("You'll get $129.99 back.", ["check_refund_eligibility"], False),
        ("Happy to help! What's your order id?", [], False),
    ],
)
def test_ungrounded_specifics(ex, answer, tools, flagged):  # L07.2
    ev = ex.ungrounded_specifics(
        input="q", output={"answer": answer, "tools_called": tools}, expected_output=None, metadata={}
    )
    assert ev.name == "ungrounded_specifics" and bool(ev.value) is flagged


@pytest.mark.parametrize(
    "answer,label",
    [
        ("No order found with id Z9999.", "unresolved"),
        ("I'm unable to do that.", "unresolved"),
        ("Your order shipped with DHL.", "resolved"),
    ],
)
def test_resolution(ex, answer, label):  # L07.3
    ev = ex.resolution(
        input="q", output={"answer": answer, "tools_called": []}, expected_output=None, metadata={}
    )
    assert ev.name == "resolution" and ev.value == label


def test_batch_evaluation_wiring(ex, monkeypatch):  # L07.4
    lf = shopbot_config().langfuse
    captured = {}

    def fake_run(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            total_items_fetched=3,
            total_items_processed=3,
            total_scores_created=6,
            duration_seconds=0.1,
            evaluator_stats=[],
        )

    monkeypatch.setattr(lf, "run_batched_evaluation", fake_run)
    ex.main()
    assert captured, "L07.4: call langfuse.run_batched_evaluation(...)"
    assert isinstance(captured.get("filter"), str), "the filter must be a JSON string"
    assert any(f.get("value") == "AGENT" for f in json.loads(captured["filter"]))
    assert len(captured.get("evaluators", [])) == 2
