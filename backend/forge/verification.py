import ast
import json
import re
import shutil
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from . import db
from .config import data_dir
from .generate.spec import TaskSpec
from .patches import apply_patch, module_source, symbol_node, unified_patch
from .runner import run_tests


def result_gate(meta, identifier, passed, detail):
    meta["gates"] = [gate for gate in meta["gates"] if gate["id"] != identifier]
    meta["gates"].append({"id": identifier, "status": "pass" if passed else "fail", "detail": detail})
    meta["gates"].sort(key=lambda gate: gate["id"])


def save_meta(task, meta):
    temporary = task / "meta.tmp"
    temporary.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    temporary.replace(task / "meta.json")


def resolve_task(path):
    direct = Path(path)
    if direct.is_dir():
        return direct
    destination = data_dir() / direct
    if destination.is_dir():
        return destination
    raise ValueError(f"Task directory not found: {path}")


def load_task(task):
    meta = json.loads((task / "meta.json").read_text(encoding="utf-8"))
    spec = TaskSpec.model_validate_json((task / "spec.json").read_text(encoding="utf-8"))
    record = db.get_repo(meta["repo_id"]) if "repo_id" in meta else None
    if record:
        repo = record[0]
    else:
        repo = next((repo for repo in reversed(db.repos()) if repo.base_commit == spec.base_commit), None)
    if not repo or repo.base_commit != spec.base_commit:
        raise ValueError(f"Task base commit is unavailable: {spec.base_commit}")
    checkout = data_dir() / "repos" / repo.id
    patch = (task / "reference.patch").read_bytes().decode("utf-8")
    tests = {}
    for path in sorted((task / "tests").rglob("*.py")):
        tests[path.relative_to(task).as_posix()] = path.read_text(encoding="utf-8")
    if not tests or any((checkout / path).exists() for path in tests):
        raise ValueError("Generated tests are missing or would overwrite base files")
    return meta, spec, repo, checkout, patch, tests


@contextmanager
def patched_checkout(checkout, patch):
    with TemporaryDirectory(prefix="forge-reference-") as directory:
        root = Path(directory) / "repo"
        shutil.copytree(checkout, root, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache"))
        apply_patch(root, patch)
        yield root


def _stub_patches(root, checkout, patch, symbols):
    for kind in ("return_none", "not_implemented", "return_first_arg", "constant_zero"):
        trees = {}
        for symbol in symbols:
            filename, source = module_source(root, symbol.module)
            tree = trees.setdefault(filename, ast.parse(source))
            node = symbol_node(tree, symbol.name)
            if isinstance(node, ast.ClassDef):
                methods = [child for child in node.body if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))]
            else:
                methods = [node]
            for method in methods:
                args = method.args.posonlyargs + method.args.args
                first = next((arg.arg for arg in args if arg.arg not in {"self", "cls"}), None)
                statements = {
                    "return_none": "return None",
                    "not_implemented": "raise NotImplementedError",
                    "return_first_arg": f"return {first or 'None'}",
                    "constant_zero": "return 0",
                }
                method.body = ast.parse(statements[kind]).body
        changes = {name: ast.unparse(tree) + "\n" for name, tree in trees.items()}
        patched = unified_patch(root, changes)
        yield kind, patched


def _signature(result):
    return result.failure_kind, sorted((case.name, case.status) for case in result.cases)


def verify(task):
    meta, spec, repo, checkout, patch, tests = load_task(task)
    proof = task / "validation"
    proof.mkdir(exist_ok=True)
    names = {part for symbol in spec.interface.symbols
             for part in (symbol.module, symbol.name, symbol.name.rsplit(".", 1)[-1])}

    def feature(label, reference=None, followup=None):
        return run_tests(checkout, patch=reference, followup_patch=followup, extra_tests=tests, select=list(tests),
                         contract_symbols=names, report_path=proof / f"{label}.xml")

    reference = feature("feature-reference", patch)
    base = feature("feature-base")
    baseline = run_tests(checkout, report_path=proof / "regression-base.xml")
    regression = run_tests(checkout, patch=patch, report_path=proof / "regression-reference.xml")
    full_reference = reference.passed and all(case.status == "passed" for case in reference.cases)
    expected_failure = base.failure_kind in {"assertion", "import_or_attribute"}
    result_gate(meta, "G06", full_reference, f"{sum(case.status == 'passed' for case in reference.cases)}/{len(reference.cases)} passed")
    base_detail = (
        "Feature tests already pass on the base repository; the proposed behavior already exists."
        if base.passed else f"Base failure category: {base.failure_kind or 'no tests passed'}"
    )
    result_gate(meta, "G07", expected_failure, base_detail)
    preserved = baseline.passed and regression.passed and _signature(baseline) == _signature(regression)
    result_gate(meta, "G08", preserved, f"Compared identities and outcomes of {len(baseline.cases)} original tests")

    stubs = []
    with patched_checkout(checkout, patch) as reference_root:
        for kind, stub in _stub_patches(reference_root, checkout, patch, spec.interface.symbols):
            result = feature(f"stub-{kind}", patch, stub)
            expected_exception = kind == "not_implemented" and result.cases and any(
                case.status == "failed" and "NotImplementedError" in case.detail for case in result.cases
            ) and not any(case.status == "error" for case in result.cases)
            stubs.append({"kind": kind, "rejected": bool(result.failure_kind == "assertion" or expected_exception)})
    result_gate(meta, "G10", all(stub["rejected"] for stub in stubs), f"{sum(stub['rejected'] for stub in stubs)}/{len(stubs)} stubs rejected")

    repeats = [feature(f"repeat-{index}", patch) for index in range(1, 6)]
    inconsistent = sum(_signature(result) != _signature(reference) for result in repeats)
    result_gate(meta, "G11", full_reference and inconsistent == 0, f"{inconsistent}/{len(repeats)} runs differed")
    coverage = Counter()
    for source in tests.values():
        for child in ast.parse(source).body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                match = re.match(r"test_r(\d+)_", child.name)
                if match:
                    coverage[f"R{match.group(1)}"] += 1
    meta["environment"] = {"isolation": reference.isolation}
    meta["validation"] = {
        "baseline_feature_tests_failed": expected_failure,
        "baseline_failure_kind": base.failure_kind,
        "reference_feature_pass": full_reference,
        "reference_regression_pass": preserved,
        "regression_tests_total": len(regression.cases),
        "feature_tests_total": len(reference.cases),
        "requirement_coverage": dict(coverage),
        "stub_attacks": stubs,
        "repeat_runs": len(repeats),
        "inconsistent_runs": inconsistent,
    }
    meta["hidden_features"] = [case.name for case in reference.cases if "hidden_feature::" in case.name]
    meta["features"] = [case.name for case in reference.cases]
    meta["regression"] = [case.name for case in regression.cases if case.status == "passed"]
    if not expected_failure and base.passed:
        meta["status"] = "rejected"
    elif any(gate["status"] == "fail" for gate in meta["gates"]):
        meta["status"] = "quarantined"
    else:
        meta["status"] = "pending"
    save_meta(task, meta)
    return meta
