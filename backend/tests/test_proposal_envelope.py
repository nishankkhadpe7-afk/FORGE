import json

import pytest
from typer.testing import CliRunner

from forge import runs
from forge.cli import app
from forge.generate.propose import Proposals
from forge.llm import _coerce_envelope
from forge.models import Baseline, Repo, RepoGraph, Stats


@pytest.mark.parametrize(("source", "expected"), [
    ('[{"title":"Bulk pricing"}]', {"candidates": [{"title": "Bulk pricing"}]}),
    ('{"features":[{"title":"Bulk pricing"}]}', {"candidates": [{"title": "Bulk pricing"}]}),
])
def test_coerce_envelope_wraps_one_list(source, expected):
    assert json.loads(_coerce_envelope(source, Proposals)) == expected


@pytest.mark.parametrize("source", [
    '{"candidates": [{"title": "Bulk pricing"}]}',
    '{"features": [], "alternatives": []}',
])
def test_coerce_envelope_leaves_ambiguous_and_correct_input_unchanged(source):
    assert _coerce_envelope(source, Proposals) == source


def test_invalid_shared_proposal_is_one_run_error_without_task_rejections(monkeypatch, tmp_path):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    repo = Repo(id="fixture", name="fixture", source="fixture", base_commit="base",
                language="python", status="ready", created_at="2026-01-01",
                baseline=Baseline(tests_total=1, tests_passed=1, tests_failed=0, duration_s=0),
                stats=Stats(files=0, functions=0, classes=0))
    runs.db.save_repo(repo, RepoGraph(nodes=[], edges=[]))
    attempts = []

    def invalid(*args, **kwargs):
        attempts.append(kwargs["task_id"])
        raise ValueError("Creator returned invalid JSON or schema after repair")

    monkeypatch.setattr("forge.generate.pipeline.propose", invalid)
    result = CliRunner().invoke(app, ["run", "--repo", repo.id, "--n", "3", "--fake"])
    assert result.exit_code == 1
    assert result.output.count("Shared proposal failed: Creator returned invalid JSON or schema after repair") == 1
    [run] = runs.list_runs(repo.id)
    assert run["status"] == "error" and run["counts"]["rejected"] == run["counts"]["quarantined"] == 0
    assert len(attempts) == 1 and not list(runs.task_entries(run["id"]))
    assert [event["stage"] for event in runs.events(run["id"]) if event["kind"] == "failed"] == ["propose"]
