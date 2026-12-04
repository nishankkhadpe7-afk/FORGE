from .generate.tester import strengthen_tests, visible_selection
from .llm import ProviderError, model_usage
from .mutation import mutate
from .runner import run_tests, safe_path
from .verification import load_task, save_meta, verify


HINTS = {
    "BoundaryShift": "An off-by-one change at a boundary was not detected.",
    "ComparisonFlip": "Reversing a comparison was not detected. Check outcomes on both sides and at equality.",
    "BoolNegate": "Reversing a condition was not detected. Check both outcomes.",
    "ArithSwap": "Changing an arithmetic operation was not detected. Use examples that distinguish results.",
    "ReturnConstant": "A constant return was not detected. Check different inputs with different expected results.",
    "RemoveRaise": "Removing an exception was not detected. Assert the documented error behavior.",
    "RemoveBranch": "Omitting a decision branch was not detected. Exercise the alternate behavior.",
}


def behavior_hints(mutants, coverage, requirement_ids):
    pairs = {}
    for mutant in mutants:
        operator = mutant["operator"]
        if mutant["status"] != "survived" or operator not in HINTS:
            continue
        mapped = sorted(set(coverage.get(mutant["location"], ())) & requirement_ids)
        for requirement in mapped or ["unmapped"]:
            key = requirement, operator
            pairs[key] = {"requirement": requirement, "operator": operator, "hint": HINTS[operator]}
    return list(pairs.values())[:16]


def strengthen(task):
    meta, spec, _, checkout, patch, tests = load_task(task)
    if meta.get("strengthening_rounds"):
        return meta
    meta["strengthening_rounds"] = 1
    meta["mutation_score_before_strengthening"] = meta["mutation"]["score"]
    meta["mutation_score_after_strengthening"] = None
    save_meta(task, meta)
    survivors = [item for item in meta["mutants"] if item["status"] == "survived"]
    hidden = {name: text for name, text in tests.items() if name.startswith("tests/hidden/")}
    coverage = {}
    if survivors:
        evidence = run_tests(checkout, patch=patch, extra_tests=hidden, select=list(hidden),
                             coverage_lines={item["location"] for item in survivors})
        if evidence.passed:
            coverage = evidence.line_coverage
    hints = behavior_hints(survivors, coverage, {item.id for item in spec.requirements})
    try:
        with model_usage(meta["models"]):
            replacement = strengthen_tests(spec, hints)
    except ProviderError:
        raise
    except ValueError as error:
        meta["strengthening_error"] = str(error)
        save_meta(task, meta)
        return meta
    meta["visible_test_selection"] = visible_selection(replacement)
    for name, source in replacement.items():
        safe_path(task, name).write_text(source, encoding="utf-8")
    for report in (task / "validation").glob("*.xml"):
        if report.name != "reference-import.xml":
            report.rename(report.with_name(f"initial-{report.name}"))
    meta["gates"] = [gate for gate in meta["gates"] if gate["id"] != "G09"]
    meta.pop("mutation", None)
    meta.pop("mutants", None)
    save_meta(task, meta)
    meta = verify(task)
    if any(gate["id"] == "G06" and gate["status"] == "pass" for gate in meta["gates"]):
        meta = mutate(task)
        meta["mutation_score_after_strengthening"] = meta["mutation"]["score"]
    save_meta(task, meta)
    return meta
