import json
from pathlib import Path
from zipfile import ZipFile

from typer.testing import CliRunner

from forge import llm, runs
from forge.cli import app
from forge.models import Repo, RepoGraph
from forge.packages import encoded, refresh_package, validate_package, validate_schema
from forge.patches import unified_patch
from test_b12 import _fixture_task


def test_solve_cli_reuses_saved_response_and_keeps_gates(monkeypatch, tmp_path):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    task, checkout = _fixture_task(tmp_path)
    run_id = "42" * 16
    task_id = f"{run_id}-task_001"
    run = tmp_path / "runs" / run_id
    run.mkdir(parents=True)
    task = task.rename(run / task_id)
    (tmp_path / "repos").mkdir()
    checkout = checkout.rename(tmp_path / "repos/demo")
    repo = Repo(id="demo", name="demo-cart", source="fixture", base_commit="demo", language="python",
                status="ready", baseline=None, stats=None, created_at="2026-01-01T00:00:00Z")
    runs.db.save_repo(repo, RepoGraph(nodes=[], edges=[]))
    with runs.db.connect() as db:
        runs._tables(db)
        db.execute("INSERT INTO runs VALUES (?, ?, 'synthetic', 1, 'done', ?, ?)",
                   (run_id, repo.id, repo.created_at, repo.created_at))
    spec_path = task / "spec.json"
    spec = json.loads(spec_path.read_bytes())
    spec["task_id"] = task_id
    spec_path.write_bytes(encoded(spec))
    (task / "tests/visible").mkdir()
    (task / "tests/visible/test_visible_feature.py").write_text(
        "def test_r1_example():\n    assert True\n", encoding="utf-8")
    (task / "validation").mkdir()
    (task / "validation/feature-reference.xml").write_text("<testsuite/>", encoding="utf-8")
    fixture = Path(__file__).parent / "fixtures/solver_full_file_with_tests.json"
    replacement = json.loads(fixture.read_bytes())["files"]["cart/pricing.py"]
    (task / "reference.patch").write_bytes(unified_patch(checkout, {"cart/pricing.py": replacement}).encode())
    gates = [{"id": f"G{number:02d}", "status": "pass", "detail": f"Stored gate {number} evidence"}
             for number in range(1, 14)]
    meta = {"task_id": task_id, "repo_id": repo.id, "run_id": run_id, "status": "validated", "gates": gates,
            "regression": [], "models": {"developer": "gemini/dev", "tester": "groq/llama/tester"},
            "hidden_features": ["tests.hidden.test_hidden_feature::test_r1_discount"],
            "independent_verification": {"status": "failed", "solver_model": "groq/qwen/saved"}}
    (task / "meta.json").write_bytes(encoded(meta))
    document = refresh_package(task, meta, spec, repo, checkout, repo.created_at)
    (task / "passport.json").write_bytes(encoded(document))
    failure_dir = tmp_path / "llm_failures"
    failure_dir.mkdir()
    (failure_dir / f"{task_id}-solver-2.txt").write_text("old response", encoding="utf-8")
    (failure_dir / f"{task_id}-solver-10.txt").write_bytes(fixture.read_bytes())
    (failure_dir / f"{task_id}-solver-request.txt").write_text("request error", encoding="utf-8")
    runs.emit(run_id, "export", "passed", "original event")

    def unexpected_request(*args, **kwargs):
        raise AssertionError("Saved-response regrade must never call the model")

    monkeypatch.setattr(llm, "_request", unexpected_request)
    cli = CliRunner()
    result = cli.invoke(app, ["solve", task_id, "--live", "--reuse-saved"])
    assert result.exit_code == 0, (result.output, result.exception)
    assert "independently_verified" in result.output and "all 1 hidden cases" in result.output
    updated = json.loads((task / "passport.json").read_bytes())
    validate_schema(updated, "passport")
    assert updated["gates"] == gates and updated["integrity"] == document["integrity"]
    assert updated["independent_verification"]["source"] == "saved_response"
    assert updated["independent_verification"]["hidden_tests_passed"] == 1
    assert runs.run_document(runs.run_row(run_id))["counts"]["independently_verified"] == 1
    events = runs.events(run_id)
    assert [event["seq"] for event in events] == [1, 2] and events[-1]["stage"] == "solve"
    package = task / f"{task_id}.zip"
    validate_package(package)
    with ZipFile(package) as archive:
        assert json.loads(archive.read(f"{task_id}/sealed/passport.json")) == updated
        assert f"{task_id}/sealed/validation/solver-hidden.xml" in archive.namelist()
    refused = cli.invoke(app, ["solve", task_id, "--reuse-saved"])
    assert refused.exit_code == 1 and "Only validated tasks" in refused.output
