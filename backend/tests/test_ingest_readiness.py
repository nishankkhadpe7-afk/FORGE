from subprocess import CalledProcessError

from fastapi.testclient import TestClient

from forge import ingest, runner
from forge.api import app
from forge.models import Repo


def test_bundled_demo_path_imports_from_backend(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(runner, "docker_available", lambda: False)

    client = TestClient(app)
    response = client.post("/api/repos", json={"source": "demo_repos/demo-cart"})

    assert response.status_code == 201
    assert response.json()["status"] == "ready"
    assert response.json()["baseline"]["tests_passed"] == 25
    second = client.post("/api/repos", json={"source": "demo_repos/demo-cart"})
    assert second.status_code == 201
    assert second.json()["base_commit"] == response.json()["base_commit"]


def test_typescript_import_can_be_inspected_without_running_tests(tmp_path, monkeypatch):
    source = tmp_path / "veil"
    source.mkdir()
    (source / "tsconfig.json").write_text("{}", encoding="utf-8")
    (source / "redact.ts").write_text("export const redact = () => '';", encoding="utf-8")
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path / "data"))

    client = TestClient(app)
    response = client.post("/api/repos", json={"source": str(source)})

    assert response.status_code == 201
    repo = response.json()
    assert repo["language"] == "typescript"
    assert repo["status"] == "baseline_failed"
    assert repo["baseline"] is None
    graph = client.get(f"/api/repos/{repo['id']}/graph").json()
    assert [node["file"] for node in graph["nodes"]] == ["redact.ts"]
    assert graph["edges"] == []
    run = client.post("/api/runs", json={"repo_id": repo["id"], "n_candidates": 1, "origin": "synthetic"})
    assert run.status_code == 422
    assert "typescript" in run.json()["error"]["message"]


def test_git_dns_failure_explains_local_fallback(tmp_path, monkeypatch):
    def fail_clone(*args):
        raise CalledProcessError(128, args, stderr="fatal: Could not resolve host: github.com")

    monkeypatch.setattr(ingest, "git", fail_clone)
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path / "data"))

    response = TestClient(app).post("/api/repos", json={"source": "https://github.com/example/repo"})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "clone_unavailable"
    assert "local checkout" in response.json()["error"]["message"]


def test_legacy_zero_test_baseline_is_absent():
    repo = Repo(
        id="repo", name="sample", source="sample", base_commit=None, language="unknown",
        status="baseline_failed", stats=None, created_at="2026-12-06T00:00:00Z",
        baseline={"tests_total": 0, "tests_passed": 0, "tests_failed": 0, "duration_s": 0},
    )

    assert repo.model_dump()["baseline"] is None
