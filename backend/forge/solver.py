import json
import os
from collections import Counter
from pathlib import Path

from .generate.developer import Implementation, _checked_patch, generate_patch
from .generate.prompts import solver_prompt
from .generate.spec import TaskSpec
from .llm import ProviderError, _unfence, fake_mode, model_family, model_for, model_usage, redact_secrets
from .packages import spec_markdown
from .runner import run_tests, safe_path


def _test_sources(task: Path, visibility: str) -> dict[str, str]:
    return {
        path.relative_to(task).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted((task / "tests" / visibility).glob("*.py"))
    }


def _base_sources(checkout: Path, spec: TaskSpec) -> dict[str, str]:
    modules = set(spec.target_modules)
    modules.update(symbol.module for symbol in spec.interface.symbols)
    sources = {}
    for module in sorted(modules):
        if not all(part.isidentifier() for part in module.split(".")):
            continue
        relative = module.replace(".", "/")
        for name in (f"{relative}.py", f"{relative}/__init__.py", f"src/{relative}.py", f"src/{relative}/__init__.py"):
            path = safe_path(checkout, name)
            if path.is_file():
                sources[name] = path.read_text(encoding="utf-8-sig")
                break
    return sources


def solve_task(task: Path, checkout: Path, models: dict, hidden_test_ids: list[str], *, saved_response=None):
    report = {"status": "not_run", "solver_model": None, "different_model_family": None,
              "hidden_tests_passed": None, "hidden_tests_total": None}
    if saved_response is not None:
        solver = models.get("solver")
        report["source"] = "saved_response"
    else:
        if not fake_mode() and not os.getenv("FORGE_MODEL_SOLVER"):
            return report, "Solver model is not configured"
        solver = model_for("solver")

    family = model_family(solver) if solver else None
    developer_family = model_family(models["developer"])
    tested_family = model_family(models["tester"]) if models.get("tester") else None
    report.update(solver_model=solver, different_model_family=family != developer_family if family else None)
    try:
        document = json.loads((task / "spec.json").read_bytes())
        spec = TaskSpec.model_validate(document)
        if saved_response is not None:
            implementation = Implementation.model_validate_json(_unfence(saved_response))
            patch = _checked_patch(spec, checkout, implementation, dropped_edits=[])
        else:
            messages = solver_prompt(spec_markdown(document), document, _test_sources(task, "visible"),
                                     _base_sources(checkout, spec))
            with model_usage(models):
                patch = generate_patch("solver", messages, spec, checkout)
            solver = models.get("solver", solver)
            family = model_family(solver)
            report.update(solver_model=solver, different_model_family=family != developer_family)
        hidden = _test_sources(task, "hidden")
        if not hidden or not hidden_test_ids or any((checkout / path).exists() for path in hidden):
            raise ValueError("Verified hidden tests are missing or would overwrite base files")
        result = run_tests(checkout, patch=patch, extra_tests=hidden, select=list(hidden),
                           report_path=task / "validation" / "solver-hidden.xml")
    except ProviderError:
        raise
    except Exception as error:
        reason = " ".join(redact_secrets(str(error)).split())[:240] or type(error).__name__
        report.update(status="failed", failure_reason=reason)
        return report, f"Solver could not be graded: {reason}"

    expected = Counter(hidden_test_ids)
    observed = [case for case in result.cases if case.name in expected]
    passed = sum(case.status == "passed" for case in observed)
    if observed:
        report.update(hidden_tests_passed=passed, hidden_tests_total=len(observed))
    matched = Counter(case.name for case in result.cases) == expected
    if not (result.passed and matched and passed == len(hidden_test_ids)):
        if not observed:
            reason = f"Hidden tests did not run ({result.failure_kind or 'no cases collected'})"
        elif not matched:
            reason = f"Hidden-test case set changed: observed {len(observed)} of {len(hidden_test_ids)} expected cases"
        else:
            reason = f"Passed {passed}/{len(observed)} hidden cases ({result.failure_kind or 'incomplete pass'})"
        report.update(status="failed", failure_reason=reason)
        return report, f"Solver failed: {reason}"
    if not family or family in {developer_family, tested_family}:
        report["status"] = "limited_independence"
        reason = "a shared model family" if family else "unknown solver model provenance"
        return report, f"Solver passed all {passed} hidden cases with {reason}"
    report["status"] = "passed"
    return report, f"Solver passed all {passed} hidden cases from a third model family"
