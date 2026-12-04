import pytest

from forge.difficulty import difficulty, reference_features
from forge.patches import unified_patch


def _spec(count):
    return {
        "edge_cases": ["boundary", "boundary", " "],
        "requirements": [{"behavior": "Return a value", "acceptance": "Example"}] * count,
        "interface": {"symbols": [{"module": f"module_{n}", "signature": "feature()"} for n in range(count)]},
    }


def test_difficulty_weights_clip_and_record_missing_inputs():
    empty_score, empty = difficulty(_spec(1))
    assert empty["mutants_eligible"]["raw"] is None
    assert empty["patch_loc"]["normalized"] == 0
    assert empty["edge_cases"]["raw"] == 1
    full, features = difficulty(_spec(100), {"patch_loc": 400, "cyclomatic_complexity": 30,
                                            "files_touched": 20, "by_function": {}}, eligible=100)
    assert empty_score < full <= 1
    measured = [feature for key, feature in features.items() if key != "formula"]
    assert sum(item["weight"] for item in measured) == pytest.approx(1)
    assert sum(item["weight"] * item["normalized"] for item in measured) == pytest.approx(full)
    assert all(0 <= item["normalized"] <= 1 for item in measured)


def test_reference_features_count_changed_functions_and_files(tmp_path):
    base = tmp_path / "base"
    task = tmp_path / "task"
    base.mkdir()
    task.mkdir()
    (base / "a.py").write_text("def untouched(x):\n    if x:\n        return x\n    return 0\n", encoding="utf-8")
    original = (base / "a.py").read_text(encoding="utf-8")
    changes = {
        "a.py": original + "\ndef classify(x, y):\n    if x and y:\n        return 1\n    return 0\n",
        "b.py": "class Inventory:\n    def check(self, stock):\n        return 1 if stock else 0\n",
    }
    (task / "reference.patch").write_bytes(unified_patch(base, changes).encode())
    raw = reference_features(task, base)
    assert raw == {"patch_loc": 8, "files_touched": 2, "cyclomatic_complexity": 5,
                   "by_function": {"a.py:classify": 3, "b.py:Inventory.check": 2}}
