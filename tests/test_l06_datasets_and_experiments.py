"""Lesson 06: dataset seeding, evaluators, and the experiment run."""

import sys
from types import SimpleNamespace

import pytest
from langfuse import Evaluation

from shopbot.content.dataset_items import DATASET_NAME, ITEMS
from tests.conftest import course_module, shopbot_config, text_response


@pytest.fixture(autouse=True)
def _no_prompts(no_prompts):
    pass


# ---- dataset.py (L06.1 - L06.2)


@pytest.fixture
def dataset_calls(monkeypatch):
    lf = shopbot_config().langfuse
    rec = {"created": [], "items": [], "exists": False, "checked": []}

    def get_dataset(name, **kw):
        rec["checked"].append(name)
        if not rec["exists"]:
            raise RuntimeError("404")
        return SimpleNamespace(name=name, items=[])

    monkeypatch.setattr(lf, "get_dataset", get_dataset)
    monkeypatch.setattr(lf, "create_dataset", lambda **kw: rec["created"].append(kw))
    monkeypatch.setattr(lf, "create_dataset_item", lambda **kw: rec["items"].append(kw))
    return rec


def test_dataset_created_when_missing(dataset_calls):  # L06.1
    course_module("06_datasets_and_experiments.dataset").main()
    assert [c["name"] for c in dataset_calls["created"]] == [DATASET_NAME]


def test_dataset_not_recreated(dataset_calls):  # L06.1
    dataset_calls["exists"] = True
    course_module("06_datasets_and_experiments.dataset").main()
    assert dataset_calls["checked"] == [DATASET_NAME], "L06.1: check whether it exists with get_dataset"
    assert dataset_calls["created"] == [], "L06.1: only create the dataset if get_dataset fails"
    assert len(dataset_calls["items"]) == len(ITEMS), "L06.2: still upsert the items"


def test_items_upserted_with_ids(dataset_calls):  # L06.2
    course_module("06_datasets_and_experiments.dataset").main()
    items = dataset_calls["items"]
    assert len(items) == len(ITEMS)
    assert all(i.get("dataset_name") == DATASET_NAME for i in items)
    assert sorted(i.get("id") for i in items) == sorted(i["id"] for i in ITEMS), (
        "L06.2: pass each item's id so re-runs update instead of duplicating"
    )


# ---- evaluators (L06.3 - L06.6)


@pytest.fixture
def ex():
    return course_module("06_datasets_and_experiments.experiment")


OUT = {"answer": "Your order shipped with DHL and arrives on the 27th.", "tools_called": ["get_order_status"]}


def test_must_contain(ex):  # L06.3
    full = ex.must_contain(
        input="q", output=OUT, expected_output="x", metadata={"must_contain": ["dhl", "27"]}
    )
    half = ex.must_contain(
        input="q", output=OUT, expected_output="x", metadata={"must_contain": ["DHL", "PayPal"]}
    )
    assert isinstance(full, Evaluation) and full.name == "must_contain"
    assert full.value == 1.0, "case-insensitive: 'dhl' matches 'DHL'"
    assert half.value == 0.5


def test_correct_tool(ex):  # L06.4
    yes = ex.correct_tool(
        input="q", output=OUT, expected_output=None, metadata={"expected_tool": "get_order_status"}
    )
    no = ex.correct_tool(
        input="q", output=OUT, expected_output=None, metadata={"expected_tool": "search_knowledge_base"}
    )
    assert yes.name == "correct_tool" and bool(yes.value) is True and bool(no.value) is False


def test_llm_judge_evaluator(ex, monkeypatch):  # L06.5
    def fake_judge(question, answer, reference):  # same parameter names as the real judge_answer
        return {"score": 4, "reasoning": "fine"}

    monkeypatch.setattr(ex, "judge_answer", fake_judge)
    ev = ex.llm_judge(input="q", output=OUT, expected_output="ref", metadata={})
    assert ev.name == "judge_correctness" and ev.value == 4 and ev.comment == "fine"


def test_pass_rate(ex):  # L06.6
    def result(tool_ok, contain):
        return SimpleNamespace(
            evaluations=[
                Evaluation(name="correct_tool", value=tool_ok),
                Evaluation(name="must_contain", value=contain),
            ]
        )

    ev = ex.pass_rate(
        item_results=[result(True, 1.0), result(True, 0.5), result(False, 1.0), result(True, 1.0)]
    )
    assert ev.name == "pass_rate" and ev.value == 0.5


# ---- main (L06.7 - L06.8)


def test_experiment_wiring(ex, fake_gemini, spans, monkeypatch):
    lf = shopbot_config().langfuse
    from langfuse.model import TextPromptClient

    from tests.conftest import _text_prompt

    monkeypatch.setattr(
        lf,
        "get_prompt",
        lambda name, **kw: TextPromptClient(
            _text_prompt(name, "You work for {{store_name}}.", 2, {}, ["staging"])
        ),
    )
    captured = {}

    class FakeDataset:
        def run_experiment(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(format=lambda **kw: "formatted result")

    monkeypatch.setattr(lf, "get_dataset", lambda name, **kw: FakeDataset())
    monkeypatch.setattr(sys, "argv", ["experiment", "--label", "staging", "--no-judge"])
    ex.main()

    assert captured, "L06.8: call dataset.run_experiment(...)"
    assert captured.get("run_name") == "staging-v2"
    names = [f.__name__ for f in captured.get("evaluators", [])]
    assert "must_contain" in names and "correct_tool" in names and "llm_judge" not in names, (
        "L06.8: --no-judge leaves out llm_judge"
    )
    assert [f.__name__ for f in captured.get("run_evaluators", [])] == ["pass_rate"]
    assert captured.get("max_concurrency", 50) <= 5, "keep concurrency low for Gemini rate limits"

    fake_gemini.push(text_response("It shipped."))
    out = captured["task"](item=SimpleNamespace(input="Where is A1002?"))
    assert out["answer"] == "It shipped.", "L06.7: the task returns run_agent's result"
