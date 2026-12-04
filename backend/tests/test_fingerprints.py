import json
from types import SimpleNamespace

from forge import fingerprints, runs


def _spec(task_id, summary):
    return {
        "task_id": task_id, "summary": summary,
        "requirements": [{"behavior": "calculation", "acceptance": "correct result"}],
        "interface": {"symbols": [{"module": "cart.pricing", "signature": "total(quantity, price)"}]},
    }


def test_near_duplicate_fails_g12_and_embeddings_are_cached(monkeypatch, tmp_path):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    embedded = []

    def embed(text):
        embedded.append(text)
        assert "cart.pricing.total(quantity, price)" in text
        if text.startswith("Unrelated"):
            return [0.0, 1.0]
        return [1.0, 0.02] if text.startswith("Compute") else [1.0, 0.01]

    monkeypatch.setattr(fingerprints, "_configured_embedder", lambda: ("gemini/test-model", embed))
    current = _spec("current", "Compute net price after a coupon")
    prior = [_spec("original", "Apply vouchers and produce the net price"), _spec("different", "Unrelated spec")]
    for _ in range(2):
        meta = {"quality": {}, "gates": [], "status": "pending"}
        runs._dedupe(meta, current, prior)
        assert meta["status"] == "rejected"
        assert len(meta["gates"]) == 1 and meta["gates"][0]["id"] == "G12"
        assert meta["gates"][0]["status"] == "fail"
        assert meta["quality"]["nearest_task_id"] == "original"
        assert meta["quality"]["similarity_method"] == "embedding:test-model"
    assert len(embedded) == 3


def test_provider_failure_falls_back_to_tfidf(monkeypatch, tmp_path):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    def offline(_):
        raise RuntimeError("provider unavailable")
    monkeypatch.setattr(fingerprints, "_configured_embedder", lambda: ("gemini/test-model", offline))
    result = fingerprints.compare(_spec("current", "Same text"), [_spec("earlier", "Same text")])
    assert result.method == "tfidf" and result.is_duplicate


def test_fake_mode_ignores_provider_configuration(monkeypatch):
    monkeypatch.setenv("FORGE_FAKE_LLM", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    monkeypatch.setenv("FORGE_MODEL_EMBED", "gemini/test-model")
    assert fingerprints._configured_embedder() is None


def test_catalogue_filters_by_repo_and_accepted_status(monkeypatch, tmp_path):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(runs.db, "repos", lambda: [
        SimpleNamespace(id="previous", source="same/cart", name="cart", base_commit="old"),
        SimpleNamespace(id="new", source="same/cart", name="cart", base_commit="new"),
        SimpleNamespace(id="unrelated", source="other/repo", name="other", base_commit="other"),
    ])
    with runs.db.connect() as db:
        runs._tables(db)
        for run, repo in (("oldrun", "previous"), ("newrun", "new"), ("other", "unrelated")):
            db.execute("INSERT INTO runs VALUES (?, ?, 'synthetic', 1, 'done', '', '')", (run, repo))
    for run, number, status in (
        ("oldrun", 1, "validated"), ("oldrun", 2, "rejected"),
        ("newrun", 1, "independently_verified"), ("other", 1, "validated"),
    ):
        identifier = f"{run}-task_{number:03d}"
        task = tmp_path / "runs" / run / identifier
        task.mkdir(parents=True)
        (task / "spec.json").write_text(json.dumps(_spec(identifier, "Example")), encoding="utf-8")
        (task / "meta.json").write_text(json.dumps({"status": status}), encoding="utf-8")
    repo = SimpleNamespace(source="same/cart", name="cart", base_commit="new")
    assert {item["task_id"] for item in runs._accepted_specs(repo)} == {"oldrun-task_001", "newrun-task_001"}
