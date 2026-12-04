import json
import shutil
from pathlib import Path
from types import SimpleNamespace

from forge import llm, solver
from forge.generate.tester import FeatureTests, _validated_tests, visible_selection


def test_forge_selects_first_examples_for_two_lowest_numeric_requirements():
    spec = SimpleNamespace(requirements=[SimpleNamespace(id=identifier) for identifier in ("R10", "R2", "R11")])
    source = """import pytest

def shared():
    return 7

def test_r11_first():
    assert shared() == 7

@pytest.mark.parametrize("n", [7])
def test_r10_first(n):
    assert shared() == n

def test_r2_first():
    assert shared() == 7

def test_r2_second():
    assert shared() != 0

def test_r10_second():
    assert shared() != 0

def test_r11_second():
    assert shared() != 0
"""
    tests = _validated_tests(spec, FeatureTests(module=source))
    assert visible_selection(tests) == ["test_r2_first", "test_r10_first"]
    visible, hidden = tests.values()
    assert '@pytest.mark.parametrize("n", [7])' in visible and "pytest.mark.parametrize" not in hidden
    assert "test_r11_first" not in visible and "test_r11_first" in hidden
    assert "test_r2_first" not in hidden and "test_r10_second" in hidden
    assert "def shared" in visible and "def shared" in hidden
    compile(visible, "<visible>", "exec")
    compile(hidden, "<hidden>", "exec")


def _fixture_task(tmp_path):
    checkout = tmp_path / "checkout"
    task = tmp_path / "task"
    original = Path(__file__).resolve().parents[2] / "demo_repos" / "demo-cart"
    shutil.copytree(original, checkout, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    (task / "tests/hidden").mkdir(parents=True)
    spec = {
        "task_id": "fixture", "base_commit": "demo", "title": "Apply discount", "origin": "synthetic",
        "category": "pricing", "summary": "Apply a fixed or percentage discount.", "ambiguity_flags": [],
        "interface": {"symbols": [{"kind": "function", "name": "apply_discount", "module": "cart.pricing",
                                   "signature": "apply_discount(subtotal, discount, is_percentage=False)"}]},
        "requirements": [{"id": f"R{i}", "behavior": "Calculate discount", "acceptance": "Return Decimal"}
                         for i in range(1, 4)],
        "constraints": {"allowed_paths": ["cart/pricing.py", "tests/test_cart.py"]},
    }
    (task / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
    (task / "tests/hidden/test_hidden_feature.py").write_text(
        'from decimal import Decimal as D\nfrom cart.pricing import apply_discount\n'
        'def test_r1_discount():\n    assert apply_discount(D("20"), D("3")) == D("17.00")\n',
        encoding="utf-8",
    )
    return task, checkout


def test_saved_solver_response_reaches_hidden_grading(monkeypatch, tmp_path):
    raw = (Path(__file__).parent / "fixtures/solver_full_file_with_tests.json").read_text(encoding="utf-8")
    assert set(json.loads(raw)["files"]) == {"cart/pricing.py", "tests/test_cart.py"}
    task, checkout = _fixture_task(tmp_path)
    original_tests = (checkout / "tests/test_cart.py").read_bytes()
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("FORGE_MODEL_SOLVER", "groq/qwen/fixture")
    monkeypatch.setattr(llm, "_request", lambda *args, **kwargs: (raw, 0, 0, 0))
    with llm.model_mode(False):
        report, message = solver.solve_task(task, checkout, {"developer": "gemini/dev", "tester": "groq/llama/tester"},
                                            ["tests.hidden.test_hidden_feature::test_r1_discount"])
    assert report["status"] == "passed", (report, message)
    assert report["hidden_tests_passed"] == report["hidden_tests_total"] == 1
    assert (checkout / "tests/test_cart.py").read_bytes() == original_tests


def test_solver_records_short_reason_before_tests(monkeypatch, tmp_path):
    task, checkout = _fixture_task(tmp_path)
    def fail(*args):
        raise ValueError("Reference patch does not apply")
    monkeypatch.setenv("FORGE_MODEL_SOLVER", "groq/qwen/fixture")
    monkeypatch.setattr(solver, "generate_patch", fail)
    with llm.model_mode(False):
        report, _ = solver.solve_task(task, checkout, {"developer": "gemini/dev"}, ["test_hidden::test_one"])
    assert report["status"] == "failed"
    assert report["failure_reason"] == "Reference patch does not apply"
    assert report["hidden_tests_passed"] is None and report["hidden_tests_total"] is None
