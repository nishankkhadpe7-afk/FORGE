import ast
import copy
from concurrent.futures import ThreadPoolExecutor

from .patches import module_source, symbol_node, unified_patch
from .runner import run_tests
from .verification import load_task, patched_checkout, result_gate, save_meta


COMPARISONS = {ast.Lt: ast.GtE, ast.LtE: ast.Gt, ast.Gt: ast.LtE, ast.GtE: ast.Lt,
               ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
ARITHMETIC = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.Div: ast.Mult,
              ast.FloorDiv: ast.Mult, ast.Mod: ast.FloorDiv}


def _edits(node):
    if isinstance(node, ast.Compare):
        for index, operator in enumerate(node.ops):
            alternate = COMPARISONS.get(type(operator))
            if alternate:
                altered = copy.deepcopy(node)
                altered.ops[index] = alternate()
                yield "ComparisonFlip", altered
            boundary = node.comparators[index]
            if isinstance(boundary, ast.Constant) and type(boundary.value) is int:
                for step in (-1, 1):
                    altered = copy.deepcopy(node)
                    altered.comparators[index] = ast.Constant(boundary.value + step)
                    yield "BoundaryShift", altered
    if isinstance(node, ast.BoolOp):
        yield "BoolNegate", ast.UnaryOp(op=ast.Not(), operand=copy.deepcopy(node))
    if isinstance(node, ast.BinOp) and type(node.op) in ARITHMETIC:
        altered = copy.deepcopy(node)
        altered.op = ARITHMETIC[type(node.op)]()
        yield "ArithSwap", altered
    if isinstance(node, ast.Return):
        for value in (None, 0, 1):
            replacement = ast.Return(value=ast.Constant(value))
            if ast.dump(replacement) != ast.dump(node):
                yield "ReturnConstant", replacement
    if isinstance(node, ast.Raise):
        yield "RemoveRaise", ast.Pass()
    if isinstance(node, ast.If):
        yield "RemoveBranch", node.orelse or [ast.Pass()]


def _definitions(root, checkout, symbols):
    for symbol in symbols:
        path, text = module_source(root, symbol.module)
        tree = ast.parse(text)
        target = symbol_node(tree, symbol.name)
        original = checkout / path
        if original.is_file():
            try:
                old = symbol_node(ast.parse(original.read_text(encoding="utf-8")), symbol.name)
            except ValueError:
                pass
            else:
                if ast.dump(old) == ast.dump(target):
                    continue
        yield path, tree, target


def _mutants(root, checkout, symbols):
    seen = set()
    for path, tree, target in _definitions(root, checkout, symbols):
        for parent in ast.walk(target):
            for field, value in ast.iter_fields(parent):
                children = enumerate(value) if isinstance(value, list) else [(None, value)]
                for index, node in children:
                    if not isinstance(node, ast.AST):
                        continue
                    for operator, replacement in _edits(node):
                        altered = copy.deepcopy(tree)
                        correspondence = {id(old): new for old, new in zip(ast.walk(tree), ast.walk(altered))}
                        destination = correspondence[id(parent)]
                        if index is None:
                            if isinstance(replacement, list):
                                continue
                            setattr(destination, field, replacement)
                        else:
                            bucket = getattr(destination, field)
                            bucket[index:index + 1] = replacement if isinstance(replacement, list) else [replacement]
                        key = path, ast.dump(altered)
                        if key in seen:
                            continue
                        seen.add(key)
                        changed = unified_patch(root, {path: ast.unparse(altered) + "\n"})
                        if changed:
                            yield operator, f"{path}:{node.lineno}", changed


def mutate(task):
    meta, spec, _, checkout, patch, tests = load_task(task)
    if not any(gate["id"] == "G06" and gate["status"] == "pass" for gate in meta["gates"]):
        raise ValueError("Run feature verification before mutation")
    proof = task / "validation"
    tests = {name: text for name, text in tests.items() if name.startswith("tests/hidden/")}
    expected = set(meta["hidden_features"])
    if not tests or not expected:
        raise ValueError("No verified hidden tests are available")
    with patched_checkout(checkout, patch) as root:
        entries = list(_mutants(root, checkout, spec.interface.symbols))

    def evaluate(entry):
        number, (operator, location, alteration) = entry
        identifier = f"M{number:03d}"
        result = run_tests(checkout, patch=patch, followup_patch=alteration, extra_tests=tests,
                           select=list(tests), report_path=proof / f"mutant-{identifier}.xml")
        same_cases = {case.name for case in result.cases} == expected
        if not same_cases or any(case.status not in {"passed", "failed"} for case in result.cases):
            status = "invalid"
        elif any(case.status == "failed" for case in result.cases):
            status = "killed"
        elif result.passed:
            status = "survived"
        else:
            status = "invalid"
        return {"id": identifier, "operator": operator, "location": location, "status": status}

    with ThreadPoolExecutor(max_workers=4) as pool:
        mutants = list(pool.map(evaluate, enumerate(entries, 1)))
    killed = sum(mutant["status"] == "killed" for mutant in mutants)
    survived = sum(mutant["status"] == "survived" for mutant in mutants)
    eligible = killed + survived
    score = killed / eligible if eligible else None
    meta["mutants"] = mutants
    meta["mutation"] = {"eligible": eligible, "killed": killed, "survived": survived,
                        "invalid": len(mutants) - eligible, "score": score, "threshold": 0.8, "min_eligible": 10}
    accepted = eligible >= 10 and score >= 0.8
    result_gate(meta, "G09", accepted, f"{killed}/{eligible} eligible mutants killed")
    if not accepted and meta["status"] != "quarantined":
        meta["status"] = "rejected"
    save_meta(task, meta)
    return meta
