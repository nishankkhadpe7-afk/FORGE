from contextlib import nullcontext

import pytest

from forge import verification
from forge.generate.spec import Interface, TaskSpec
from forge.runner import TestCase as Case, TestResult as Result


@pytest.mark.parametrize(("base", "flaky", "status", "g07", "g11"), [
    ("import_or_attribute", False, "pending", "pass", "pass"),
    (None, False, "rejected", "fail", "pass"),
    ("infra_error", False, "quarantined", "fail", "pass"),
    ("import_or_attribute", True, "quarantined", "pass", "fail"),
])
def test_verify_states(tmp_path, monkeypatch, base, flaky, status, g07, g11):
    patch = "reference"
    tests = {"tests/visible/test_visible_feature.py": "def test_r1_example(): pass"}
    meta = {"gates": []}
    symbols = [{"kind": "function", "module": "cart.pricing", "name": "tax", "signature": "tax()"}]
    spec = TaskSpec.model_construct(interface=Interface.model_validate({"symbols": symbols}))
    monkeypatch.setattr(verification, "load_task", lambda task: (meta, spec, None, tmp_path, patch, tests))
    monkeypatch.setattr(verification, "patched_checkout", lambda *args: nullcontext(tmp_path))
    monkeypatch.setattr(verification, "_stub_patches", lambda *args: iter([("return_none", "stub")]))

    def run(_, patch=None, **kwargs):
        label = kwargs["report_path"].stem
        failure = None
        if label == "feature-base":
            failure = base
        elif label.startswith("stub-") or (flaky and label == "repeat-2"):
            failure = "assertion"
        return Result(cases=[Case(name="test::feature", status="failed" if failure else "passed")],
                      isolation="none", duration_s=0, failure_kind=failure)

    monkeypatch.setattr(verification, "run_tests", run)
    result = verification.verify(tmp_path)
    gates = {gate["id"]: gate["status"] for gate in result["gates"]}
    assert result["status"] == status
    assert gates["G07"] == g07
    assert gates["G11"] == g11
    assert result["validation"]["baseline_failure_kind"] == base
    assert result["validation"]["repeat_runs"] == 5
