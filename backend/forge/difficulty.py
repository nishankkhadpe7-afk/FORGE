import ast
import subprocess

from .runner import safe_path
from .verification import patched_checkout


FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
WEIGHTS_AND_CAPS = {
    "requirements": (0.20, 10),
    "symbols": (0.10, 5),
    "modules": (0.05, 5),
    "patch_loc": (0.20, 120),
    "edge_cases": (0.10, 10),
    "cyclomatic_complexity": (0.15, 25),
    "files_touched": (0.10, 8),
    "mutants_eligible": (0.10, 40),
}


def _functions(path):
    if not path.is_file():
        return {}

    def definitions(node, scope=()):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (*FUNCTIONS, ast.ClassDef)):
                name = (*scope, child.name)
                if isinstance(child, FUNCTIONS):
                    yield ".".join(name), child
                yield from definitions(child, name)
            else:
                yield from definitions(child, scope)

    return dict(definitions(ast.parse(path.read_bytes(), filename=str(path))))


def _complexity(node):
    def decisions(root):
        for child in ast.iter_child_nodes(root):
            if isinstance(child, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
                continue
            if isinstance(child, (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler)):
                yield 1
            elif isinstance(child, ast.BoolOp):
                yield len(child.values) - 1
            elif isinstance(child, ast.comprehension):
                yield 1 + len(child.ifs)
            elif isinstance(child, ast.match_case):
                unconditional = isinstance(child.pattern, ast.MatchAs) and child.pattern.pattern is None
                yield int(not unconditional or child.guard is not None)
            yield from decisions(child)

    return 1 + sum(decisions(ast.Module(body=node.body)))


def reference_features(task, checkout):
    patch_file = task / "reference.patch"
    if not patch_file.is_file():
        return None
    patch = patch_file.read_bytes()
    result = subprocess.run(["git", "apply", "--numstat", "-z", "-"], cwd=checkout, input=patch,
                            capture_output=True, check=True, timeout=30)
    paths = {}
    for entry in result.stdout.decode("utf-8").split("\0"):
        if entry:
            additions, deletions, filename = entry.split("\t", 2)
            paths[filename] = int(additions) + int(deletions)
    complexities = {}
    with patched_checkout(checkout, patch.decode("utf-8")) as reference:
        for name in sorted(paths):
            if not name.endswith(".py"):
                continue
            original = _functions(safe_path(checkout, name))
            updated = _functions(safe_path(reference, name))
            for function in sorted(original.keys() | updated.keys()):
                before, after = original.get(function), updated.get(function)
                if before is not None and after is not None and ast.dump(before) == ast.dump(after):
                    continue
                complexities[f"{name}:{function}"] = _complexity(after if after is not None else before)
    return {
        "patch_loc": sum(paths.values()),
        "files_touched": len(paths),
        "cyclomatic_complexity": sum(complexities.values()),
        "by_function": complexities,
    }


def difficulty(spec, reference=None, eligible=None):
    symbols = spec["interface"]["symbols"]
    raw = {
        "requirements": len(spec["requirements"]),
        "symbols": len(symbols),
        "modules": len({symbol["module"] for symbol in symbols}),
        "edge_cases": len({case.strip() for case in spec.get("edge_cases", []) if case.strip()}),
        "mutants_eligible": eligible,
        **{name: reference.get(name) if reference else None
           for name in ("patch_loc", "cyclomatic_complexity", "files_touched")},
    }
    features = {}
    for name, (weight, cap) in WEIGHTS_AND_CAPS.items():
        value = raw[name]
        features[name] = {"raw": value, "cap": cap, "weight": weight,
                          "normalized": min(value, cap) / cap if value is not None else 0.0}
    if reference is not None:
        features["cyclomatic_complexity"]["by_function"] = reference["by_function"]
    score = sum(item["normalized"] * item["weight"] for item in features.values())
    return min(score, 1.0), {"formula": "sum(weight * min(raw, cap) / cap); unmeasured inputs contribute zero",
                             **features}
