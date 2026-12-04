import json
import math
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from .config import data_dir
from .difficulty import WEIGHTS_AND_CAPS


MIN_SAMPLES = 20
FEATURES = tuple(WEIGHTS_AND_CAPS)


@dataclass(frozen=True)
class Sample:
    repository: str
    passed: int
    features: tuple[float, ...]


def _sample(passport):
    if passport.get("illustrative") or passport.get("status") not in {"validated", "independently_verified"}:
        return None
    verification = passport.get("independent_verification", {})
    model = verification.get("solver_model")
    total = verification.get("hidden_tests_total")
    passed = verification.get("hidden_tests_passed")
    if (not model or model.startswith("fake-")
            or verification.get("status") not in {"passed", "failed", "limited_independence"}
            or type(total) is not int or total <= 0
            or type(passed) is not int or not 0 <= passed <= total):
        return None
    repository = passport.get("repository", {}).get("name")
    difficulty = passport.get("quality", {}).get("difficulty_features", {})
    if not repository or not difficulty:
        return None

    def raw_feature(name):
        feature = difficulty.get(name)
        value = feature.get("raw") if isinstance(feature, dict) else feature
        return float(value) if type(value) in {int, float} and math.isfinite(value) and value >= 0 else math.nan

    row = tuple(raw_feature(name) for name in FEATURES)
    if all(math.isnan(value) for value in row):
        return None
    return Sample(repository, int(passed == total), row)


def collect_samples(root: Path):
    samples = []
    for path in sorted((root / "runs").glob("*/*/passport.json")):
        try:
            sample = _sample(json.loads(path.read_bytes()))
        except (OSError, ValueError, TypeError, AttributeError):
            continue
        if sample is not None:
            samples.append(sample)
    return samples


def calibrate():
    root = data_dir()
    samples = collect_samples(root)
    count = len(samples)
    if count < MIN_SAMPLES:
        return f"insufficient data (n={count})"
    groups = [sample.repository for sample in samples]
    labels = [sample.passed for sample in samples]
    if len(set(groups)) < 2:
        return f"insufficient data (n={count}): need solver outcomes from at least two repositories"
    if len(set(labels)) < 2:
        return f"insufficient data (n={count}): need solver passes and failures"

    import joblib
    from sklearn.base import clone
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import LeaveOneGroupOut
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    values = [sample.features for sample in samples]
    model = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                          LogisticRegression(random_state=0, max_iter=1000))
    predictions = [0.0] * count
    folds = []
    for train, test in LeaveOneGroupOut().split(values, labels, groups):
        training_labels = [labels[index] for index in train]
        repository = groups[test[0]]
        if len(set(training_labels)) < 2:
            return f"insufficient data (n={count}): training without {repository} has only one outcome class"
        fold_model = clone(model).fit([values[index] for index in train], training_labels)
        test_labels = [labels[index] for index in test]
        probabilities = fold_model.predict_proba([values[index] for index in test])[:, 1]
        for index, probability in zip(test, probabilities):
            predictions[index] = float(probability)
        folds.append({"held_out_repository": repository, "training_samples": len(train), "test_samples": len(test),
                      "solver_passes": sum(test_labels),
                      "auc": float(roc_auc_score(test_labels, probabilities)) if len(set(test_labels)) == 2 else None})

    auc = float(roc_auc_score(labels, predictions))
    model.fit(values, labels)
    output = root / "calibration"
    output.mkdir(parents=True, exist_ok=True)
    report = {
        "samples": count, "repository_count": len(set(groups)), "solver_passes": sum(labels),
        "feature_order": list(FEATURES), "method": "logistic_regression", "cross_validation": "leave_one_repository_out",
        "auc": auc, "auc_aggregation": "pooled_out_of_fold_predictions", "folds": folds,
        "excluded": "simulated solvers, illustrative passports, and attempts without measured hidden-test outcomes",
    }
    with TemporaryDirectory(prefix=".calibration-", dir=output) as directory:
        staging = Path(directory)
        joblib.dump(model, staging / "model.joblib")
        (staging / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        for name in ("model.joblib", "report.json"):
            (staging / name).replace(output / name)
    return f"Leave-one-repository-out AUC: {auc:.4f} (n={count}, repos={len(set(groups))})\nSaved {output}"
