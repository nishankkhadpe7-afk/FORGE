import json

import pytest

from forge import baseline
from forge.baseline import NaiveTask, render_markdown, summarize


def outcome(accepted, gate=None, score=None):
    return {"task_id": "t", "title": "T title", "accepted": accepted, "first_failure": gate,
            "failed_gates": [gate] if gate else [], "mutation_score": score, "gates": {}}


def test_summarize_counts_first_failures_and_wrong_solutions():
    result = summarize([outcome(True, None, 0.9), outcome(False, "G09", 0.5), outcome(False, "G06"), outcome(False, "G09", 0.7)])
    assert result["candidates"] == 4 and result["passed_all_gates"] == 1
    assert result["first_failure_by_gate"] == {"G06": 1, "G09": 2}
    assert result["mean_mutation_score"] == pytest.approx(0.7)
    assert result["wrong_solutions_let_through"] == pytest.approx(0.3)


def test_summarize_handles_no_mutation_data():
    result = summarize([outcome(False, "G06")])
    assert result["mean_mutation_score"] is None and result["wrong_solutions_let_through"] is None


def test_markdown_flags_scripted_data_and_never_hides_it():
    report = {"illustrative": True, "repo": "demo-cart", "method": "m", "model": "scripted-offline",
              "summary": summarize([outcome(False, "G06")]), "tasks": [outcome(False, "G06")], "forge": None}
    text = render_markdown(report)
    assert "SCRIPTED OFFLINE DATA" in text and "G06" in text
    report["illustrative"] = False
    assert "SCRIPTED" not in render_markdown(report)


def test_naive_prompt_contains_no_forge_machinery():
    messages = baseline.naive_messages({"cart/a.py": "x = 1"}, ["Old title"])
    body = messages[0]["content"] + messages[1]["content"]
    assert "Old title" in body and "ambiguity" not in body.lower() and "mutation" not in body.lower()
    assert json.loads(messages[1]["content"])["files"] == {"cart/a.py": "x = 1"}


def test_scripted_tasks_are_valid_and_cycle():
    files = {"cart/pricing.py": "from decimal import Decimal, ROUND_HALF_UP\n"}
    first, wrapped = baseline._scripted(0, files), baseline._scripted(5, files)
    assert isinstance(first, NaiveTask) and first.symbol == wrapped.symbol


def test_offline_baseline_runs_real_gates_end_to_end(tmp_path, monkeypatch):
    """Scripted tasks, real Git/pytest/mutation: the good task passes, the weak-tests task is caught."""
    monkeypatch.setenv("FORGE_FAKE_LLM", "1")
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    report = baseline.run_baseline("demo-cart", 2)
    good, weak = report["tasks"]
    assert report["illustrative"] is True
    assert good["accepted"] and good["stubs_rejected"] == "4/4" and good["mutation_score"] >= 0.8
    assert not weak["accepted"] and {"G09", "G10"} <= set(weak["failed_gates"])
    assert json.loads(open(report["report_path"], encoding="utf-8").read())["summary"]["passed_all_gates"] == 1
