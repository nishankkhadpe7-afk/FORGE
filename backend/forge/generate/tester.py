import ast
import re
from collections import Counter

from pydantic import BaseModel

from ..llm import generate_json
from .prompts import strengthening_prompt, tester_prompt


class FeatureTests(BaseModel):
    module: str


def _requirement(name):
    match = re.fullmatch(r"test_r([0-9]+)_.+", name)
    return f"R{match[1]}" if match else None


def visible_selection(tests):
    text = tests["tests/visible/test_visible_feature.py"]
    return sorted(
        [node.name for node in ast.parse(text).body
         if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _requirement(node.name)],
        key=lambda name: (int(_requirement(name)[1:]), _requirement(name)),
    )


def _validated_tests(spec, tests):
    requirements = {requirement.id for requirement in spec.requirements}
    try:
        tree = ast.parse(tests.module)
    except SyntaxError as error:
        raise ValueError(f"Invalid feature test module syntax: {error.msg}") from error
    counts = Counter()
    names = set()
    grouped = {}
    functions = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and node.name.startswith("test")]
    for node in functions:
        identifier = _requirement(node.name)
        if node not in tree.body or identifier not in requirements:
            raise ValueError(f"Invalid feature test name or placement: {node.name}")
        if node.name in names:
            raise ValueError(f"Duplicate feature test name: {node.name}")
        names.add(node.name)
        counts[identifier] += 1
    minimum = max(6, 2 * len(requirements))
    short = [f"{identifier}: {counts[identifier]}/2" for identifier in sorted(requirements) if counts[identifier] < 2]
    if len(names) < minimum or short:
        raise ValueError(f"Require at least {minimum} distinct feature test functions and two per requirement; "
                         f"got {len(names)} total" + (f" ({', '.join(short)})" if short else ""))
    test_nodes = set(functions)
    for node in tree.body:
        if node in test_nodes:
            grouped.setdefault(_requirement(node.name), node)
    examples = {grouped[identifier] for identifier in sorted(requirements, key=lambda req: (int(req[1:]), req))[:2]}
    lines = tests.module.splitlines(keepends=True)

    def without(excluded):
        remove = set()
        for node in excluded:
            first = min([node.lineno, *(decorator.lineno for decorator in node.decorator_list)])
            remove.update(range(first - 1, node.end_lineno))
        return "".join(line for index, line in enumerate(lines) if index not in remove)

    return {
        "tests/visible/test_visible_feature.py": without(test_nodes - examples),
        "tests/hidden/test_hidden_feature.py": without(examples),
    }


def _generate_tests(spec, messages):
    result = None

    def validate(tests):
        nonlocal result
        result = _validated_tests(spec, tests)

    generate_json("tester", messages, FeatureTests, task_id=spec.task_id, validate_response=validate)
    return result


def write_tests(spec, files):
    return _generate_tests(spec, tester_prompt(spec.model_dump(), files))


def strengthen_tests(spec, hints):
    return _generate_tests(spec, strengthening_prompt(spec.model_dump(), hints))
