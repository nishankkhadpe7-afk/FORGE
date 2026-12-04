from pathlib import Path
from uuid import uuid4

from forge.generate.pipeline import generate
from forge.ingest import ingest
from forge.verification import verify


def test_existing_fake_feature_is_rejected_by_real_g07(tmp_path, monkeypatch):
    monkeypatch.setenv("FORGE_FAKE_LLM", "1")
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path / "data"))
    demo = Path(__file__).resolve().parents[2] / "demo_repos" / "demo-cart"
    repo = ingest(str(demo))
    [(task, generated)] = list(generate(repo.id, 1, run_id=uuid4().hex))
    assert generated["status"] == "pending"
    result = verify(task)
    assert result["status"] == "rejected"
    failures = [gate for gate in result["gates"] if gate["status"] == "fail"]
    assert [gate["id"] for gate in failures] == ["G07"]
    assert "Feature tests already pass on the base repository" in failures[0]["detail"]
    assert result["validation"]["baseline_failure_kind"] is None
