import json
from inspect import signature
from pathlib import Path

import pytest

from forge import fake_llm, llm, runs
from forge.gates import verify_reference
from forge.generate.developer import develop
from forge.generate.pipeline import generate
from forge.generate.prompts import strengthening_prompt
from forge.generate.spec import Constraints, Symbol
from forge.generate.tester import FeatureTests, _generate_tests
from forge.ingest import ingest
from forge.packages import validate_schema
from forge.strengthening import behavior_hints


def weak_tests():
    header = "from decimal import Decimal as D\nimport pytest\nfrom cart.pricing import bulk_total\n"
    return {
        "module": header + """
def test_r1_lower_quantity():
    assert bulk_total(D("5"), 2, D("2"), 4) == D("10")
def test_r2_higher_quantity():
    assert bulk_total(D("5"), 5, D("2"), 4) == D("15")
def test_r1_other_price():
    assert bulk_total(D("6"), 2, D("2"), 4) == D("12")
def test_r2_other_price():
    assert bulk_total(D("6"), 5, D("2"), 4) == D("20")
def test_r3_negative_quantity():
    with pytest.raises(ValueError):
        bulk_total(D("5"), -1, D("2"), 4)
def test_r3_other_negative_quantity():
    with pytest.raises(ValueError):
        bulk_total(D("5"), -2, D("2"), 4)
""",
    }


def test_short_test_suite_is_repaired_once(monkeypatch, tmp_path):
    from types import SimpleNamespace

    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("FORGE_MODEL_TESTER", "groq/fixture")
    spec = SimpleNamespace(task_id="task", requirements=[SimpleNamespace(id=f"R{i}") for i in range(1, 4)])
    weak = weak_tests()
    short = {"module": "def test_r3_short(): pass\n"}
    calls = []

    def request(model, messages, **kwargs):
        calls.append(list(messages))
        return json.dumps(short if len(calls) == 1 else weak), 0, 1, 1

    monkeypatch.setattr(llm, "_request", request)
    with llm.model_mode(False):
        result = _generate_tests(spec, [{"role": "user", "content": "tests"}])
    assert len(calls) == 2
    assert "at least 6 distinct feature test functions" in calls[1][-1]["content"]
    assert "test_r3_other_negative_quantity" in result["tests/hidden/test_hidden_feature.py"]


def test_strengthening_prompt_has_no_mutant_or_reference_code():
    sentinel = "secret_reference_statement = total >= threshold"
    mutants = [
        {"operator": "BoundaryShift", "location": f"path.py:5{sentinel}", "status": "survived", "source": sentinel},
        {"operator": "RemoveRaise", "location": "private.py:7", "status": "survived", "diff": sentinel},
    ]
    hints = behavior_hints(mutants, {mutants[0]["location"]: ["R2", sentinel]}, {"R2"})
    messages = strengthening_prompt({"summary": "public spec"}, hints)
    assert list(signature(strengthening_prompt).parameters) == ["spec", "behavior_hints"]
    assert all(sentinel not in message["content"] and "private.py" not in message["content"] for message in messages)
    assert [hint["requirement"] for hint in hints] == ["R2", "unmapped"]
    assert set(json.loads(messages[1]["content"])) == {"spec", "behavior_hints"}


def test_developer_drops_test_and_protected_edits_in_fake_mode(monkeypatch, tmp_path):
    from types import SimpleNamespace

    (tmp_path / "pricing.py").write_text("value = 1\n", encoding="utf-8")
    (tmp_path / "guard.py").write_text("protected = 1\n", encoding="utf-8")
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path / "data"))
    spec = SimpleNamespace(task_id="task", model_dump=lambda: {}, constraints=Constraints(
        allowed_paths=["pricing.py", "guard.py", "tests/*"], protected_paths=["guard.py"]))

    def respond(schema, payload, **kwargs):
        assert payload["allowed_paths"] == spec.constraints.allowed_paths
        return {"files": {"pricing.py": "value = 2\n", "guard.py": "protected = 0\n",
                          "tests/test_pricing.py": "def test_bogus(): pass\n"}}

    monkeypatch.setattr(fake_llm, "respond", respond)
    dropped = []
    with llm.model_mode(True):
        patch = develop(spec, {}, tmp_path, dropped_edits=dropped)
    assert dropped == ["guard.py", "tests/test_pricing.py"]
    assert "guard.py" not in patch and "test_pricing" not in patch and "+value = 2" in patch


def test_g05_resolves_methods_and_rejects_missing_or_zero_symbols(tmp_path):
    (tmp_path / "stock.py").write_text("class Inventory:\n    def reserve(self):\n        return True\n", encoding="utf-8")
    symbol = Symbol(kind="method", module="stock", name="Inventory.reserve", signature="reserve(self)")
    gates = []
    verify_reference(gates, tmp_path, "", [symbol])
    assert gates[0]["status"] == "pass" and "1/1" in gates[0]["detail"]
    for checks in ([], [symbol.model_copy(update={"name": "Inventory.missing"})]):
        gates = []
        with pytest.raises(ValueError):
            verify_reference(gates, tmp_path, "", checks)
        assert gates[0]["status"] == "fail"


def test_real_mutation_failure_gets_one_strengthening_round(monkeypatch, tmp_path):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path / "data"))
    original = fake_llm.respond
    repairs = []

    def respond(schema, payload, *, role=None):
        if schema == FeatureTests.__name__:
            if "behavior_hints" not in payload:
                return weak_tests()
            repairs.append(payload)
        return original(schema, payload, role=role)

    monkeypatch.setattr(fake_llm, "respond", respond)
    demo = Path(__file__).resolve().parents[2] / "demo_repos" / "demo-cart"
    with llm.model_mode(True):
        repo = ingest(str(demo))
        [(task, meta)] = list(generate(repo.id, 1))
        assert meta["status"] == "pending", meta
        result = runs._finish_task(meta["run_id"], task, meta, repo)
    assert len(repairs) == 1
    assert any(hint["requirement"] != "unmapped" for hint in repairs[0]["behavior_hints"])
    assert result["status"] == "independently_verified", result["gates"]
    assert result["strengthening_rounds"] == 1
    assert result["mutation_score_before_strengthening"] < 0.8 <= result["mutation_score_after_strengthening"]
    passport = json.loads((task / "passport.json").read_bytes())
    validate_schema(passport, "passport")
    assert passport["history"]["strengthening_rounds"] == 1
    assert passport["history"]["mutation_score_before_strengthening"] == result["mutation_score_before_strengthening"]
    assert (task / "validation" / "initial-feature-reference.xml").is_file()
