import json

import joblib
from typer.testing import CliRunner

from forge.calibration import FEATURES
from forge.cli import app


def _passport(repository, passed, model="groq/qwen-fixture"):
    return {
        "illustrative": False, "status": "independently_verified" if passed else "validated",
        "repository": {"name": repository},
        "independent_verification": {"status": "passed" if passed else "failed", "solver_model": model,
                                     "hidden_tests_passed": 3 if passed else 1, "hidden_tests_total": 3},
        "quality": {"difficulty_features": {name: {"raw": 3 if passed else 11} for name in FEATURES}},
    }


def _write(data, number, passport):
    task = data / "runs" / "fixture" / str(number)
    task.mkdir(parents=True)
    (task / "passport.json").write_text(json.dumps(passport), encoding="utf-8")


def test_calibrate_reports_insufficient_real_outcomes(tmp_path, monkeypatch):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    _write(tmp_path, 1, _passport("demo", True))
    _write(tmp_path, 2, _passport("demo", False, "fake-qwen/solver"))
    result = CliRunner().invoke(app, ["calibrate"])
    assert result.exit_code == 0 and result.output.strip() == "insufficient data (n=1)"
    assert not (tmp_path / "calibration").exists()


def test_calibrate_saves_model_and_held_out_repository_auc(tmp_path, monkeypatch):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    for index in range(24):
        _write(tmp_path, index, _passport(f"repo-{index // 8}", index % 2 == 0))
    result = CliRunner().invoke(app, ["calibrate"])
    assert result.exit_code == 0, (result.output, result.exception)
    assert "Leave-one-repository-out AUC: 1.0000" in result.output
    output = tmp_path / "calibration"
    report = json.loads((output / "report.json").read_bytes())
    assert report["samples"] == 24 and report["repository_count"] == 3 and report["auc"] == 1
    assert {fold["held_out_repository"] for fold in report["folds"]} == {"repo-0", "repo-1", "repo-2"}
    assert all(fold["test_samples"] == 8 and fold["training_samples"] == 16 for fold in report["folds"])
    pipeline = joblib.load(output / "model.joblib")
    assert pipeline.predict([[3] * len(FEATURES), [11] * len(FEATURES)]).tolist() == [1, 0]
