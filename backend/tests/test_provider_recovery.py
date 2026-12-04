import sys
from types import SimpleNamespace

from pydantic import BaseModel
from typer.testing import CliRunner

from forge import llm, runs
from forge.cli import app
from forge.models import Baseline, Repo, RepoGraph, Stats


class Response(BaseModel):
    ok: bool


class Provider404(Exception):
    status_code = 404


def test_completion_falls_back_to_fenced_json_and_redacts_request(monkeypatch, tmp_path):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("FORGE_MODEL_CREATOR", "gemini/test-model")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-private-provider-key")
    seen = []

    def completion(**kwargs):
        seen.append(kwargs)
        if "response_format" in kwargs:
            raise Provider404("response_format unavailable for key fake-private-provider-key")
        message = SimpleNamespace(content="```json\n{\"ok\": true}\n```")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=None)

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    with llm.model_mode(False):
        assert llm.generate_json("creator", [{"role": "user", "content": "test"}], Response, task_id="task_001").ok
    assert len(seen) == 2 and "response_format" not in seen[-1]
    message = (tmp_path / "llm_failures" / "task_001-creator-request.txt").read_text()
    assert "404" in message and "response_format unavailable" in message
    assert "[redacted]" in message and "fake-private-provider-key" not in message


def test_run_stops_after_two_provider_errors(monkeypatch, tmp_path):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    with llm.model_mode(True):
        repo = Repo(id="fixture", name="fixture", source="fixture", base_commit="base",
                    language="python", status="ready", created_at="2026-01-01",
                    baseline=Baseline(tests_total=1, tests_passed=1, tests_failed=0, duration_s=0),
                    stats=Stats(files=0, functions=0, classes=0))
        runs.db.save_repo(repo, RepoGraph(nodes=[], edges=[]))
        attempts = []

        def fail(*args, task_id):
            attempts.append(task_id)
            raise llm.ProviderError("gemini model request failed (404): model not enabled")

        monkeypatch.setattr("forge.generate.pipeline.propose", fail)
        result = runs.create_run(repo.id, 5, background=False)
    assert result["status"] == "error"
    assert result["counts"]["quarantined"] == 2 and result["counts"]["rejected"] == 0
    assert len(attempts) == 2
    tasks = list(runs.task_entries(result["id"]))
    assert all(meta["reason_code"] == "provider_error" and "model not enabled" in meta["reason"] for _, meta in tasks)
    assert "two consecutive provider errors" in runs.events(result["id"])[-1]["message"]


def test_doctor_probes_only_configured_roles(monkeypatch):
    for role in ("CREATOR", "DEVELOPER", "TESTER", "SOLVER", "EMBED"):
        monkeypatch.delenv(f"FORGE_MODEL_{role}", raising=False)
    monkeypatch.setenv("FORGE_MODEL_CREATOR", "gemini/creator")
    monkeypatch.setenv("FORGE_MODEL_EMBED", "gemini/embed")
    seen = []

    def probe(role):
        seen.append(role)
        if role == "embed":
            raise llm.ProviderError("embedding endpoint unavailable")
        return "gemini/creator"

    monkeypatch.setattr(llm, "probe_role", probe)
    with llm.model_mode(False):
        result = CliRunner().invoke(app, ["doctor"])
    assert result.exit_code == 1 and seen == ["creator", "embed"]
    assert "creator: OK" in result.output and "embed: FAIL" in result.output
    assert "developer: SKIP" in result.output
