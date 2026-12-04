import json
from inspect import signature

import pytest

from forge import solver
from forge.generate.prompts import solver_prompt
from forge.runner import TestCase as Case, TestResult as Result


@pytest.mark.parametrize(("model", "case_status", "expected"), [
    ("groq/qwen-fixture", "passed", "passed"),
    ("gemini/other", "passed", "limited_independence"),
    ("groq/qwen-fixture", "failed", "failed"),
])
def test_solver_only_sends_public_inputs_and_grades_hidden_tests(tmp_path, monkeypatch, model, case_status, expected):
    task = tmp_path / "task"
    checkout = tmp_path / "base"
    (checkout / "cart").mkdir(parents=True)
    (checkout / "cart/source.py").write_text("# ORIGINAL_TARGET", encoding="utf-8")
    (checkout / "cart/other.py").write_text("# UNRELATED_SOURCE", encoding="utf-8")
    visible = task / "tests/visible/test_visible_feature.py"
    hidden = task / "tests/hidden/test_hidden_feature.py"
    for path, text in ((visible, "# VISIBLE_EXAMPLE"), (hidden, "# HIDDEN_SENTINEL")):
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8")
    (task / "reference.patch").write_text("REFERENCE_SENTINEL", encoding="utf-8")
    (task / "meta.json").write_text("TRACE_SENTINEL", encoding="utf-8")
    spec = {
        "task_id": "fixture", "base_commit": "base", "title": "A public task", "origin": "synthetic",
        "category": "pricing", "summary": "PUBLIC_SPEC", "ambiguity_flags": [],
        "interface": {"symbols": [{"kind": "function", "name": "new", "module": "cart.source", "signature": "new()"}]},
        "requirements": [{"id": f"R{i}", "behavior": "Do work", "acceptance": "Example"} for i in range(1, 4)],
        "constraints": {"allowed_paths": ["cart/source.py"]},
    }
    (task / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
    monkeypatch.setenv("FORGE_MODEL_SOLVER", model)
    monkeypatch.setattr(solver, "model_for", lambda _: model)
    seen = []

    def generate(role, messages, typed_spec, source):
        assert role == "solver" and source == checkout and typed_spec.task_id == "fixture"
        payload = json.loads(messages[1]["content"])
        assert set(payload) == {"spec_markdown", "spec_json", "visible_tests", "base_files"}
        assert "PUBLIC_SPEC" in payload["spec_markdown"] and "PUBLIC_SPEC" in messages[1]["content"]
        assert payload["visible_tests"] == {"tests/visible/test_visible_feature.py": "# VISIBLE_EXAMPLE"}
        assert payload["base_files"] == {"cart/source.py": "# ORIGINAL_TARGET"}
        assert all(secret not in messages[1]["content"] for secret in
                   ("REFERENCE_SENTINEL", "TRACE_SENTINEL", "HIDDEN_SENTINEL", "UNRELATED_SOURCE"))
        seen.append("generated")
        return "candidate patch"

    def run(root, **options):
        assert seen == ["generated"] and root == checkout and options["patch"] == "candidate patch"
        assert options["extra_tests"] == {"tests/hidden/test_hidden_feature.py": "# HIDDEN_SENTINEL"}
        assert options["select"] == list(options["extra_tests"])
        return Result(cases=[Case(name="test_hidden::test_one", status=case_status)],
                      isolation="none", duration_s=0, failure_kind=None if case_status == "passed" else "assertion")

    monkeypatch.setattr(solver, "generate_patch", generate)
    monkeypatch.setattr(solver, "run_tests", run)
    result, _ = solver.solve_task(task, checkout, {"developer": "gemini/dev", "tester": "groq/llama-fixture"},
                                  ["test_hidden::test_one"])
    assert list(signature(solver_prompt).parameters) == ["spec_markdown", "spec_json", "visible_tests", "base_files"]
    assert result["status"] == expected and result["hidden_tests_total"] == 1
    assert result["hidden_tests_passed"] == int(case_status == "passed")
    assert result["different_model_family"] is model.startswith("groq/")
