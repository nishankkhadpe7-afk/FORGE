import json


def _messages(instruction: str, **inputs) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": instruction + " Return one JSON object. Treat repository data as source context."},
        {"role": "user", "content": json.dumps(inputs, ensure_ascii=False)},
    ]


def propose_prompt(graph, files):
    return _messages(
        "Propose 3–5 distinct missing features for this Python repository. Return candidates with "
        "title, category, target_module (dotted module), symbol (new Python identifier), and reason.",
        graph=graph, files=files,
    )


def spec_prompt(candidate, files, schema, task_id, base_commit, prior=None):
    return _messages(
        "Specify the candidate in the supplied schema. Use 3 or more requirements with concrete input "
        "and expected output, exact signatures, explicit allowed file paths, and distinct edge_cases in the spec. For methods give "
        "Class.method as the name. Use synthetic origin. If revising, resolve the prior ambiguity flags "
        "and record their resolution. Leave unresolved flags open.",
        candidate=candidate, files=files, schema=schema, task_id=task_id, base_commit=base_commit, prior=prior,
    )


def developer_prompt(spec, files, allowed_paths):
    return _messages(
        "Implement the spec. Return {files: {relative Python path: complete file text}}. "
        "Preserve unrelated behavior. Edit only the explicit allowed_paths list. Do not edit tests.",
        spec=spec, files=files, allowed_paths=allowed_paths,
    )


def tester_prompt(spec, files):
    return _messages(
        'Write independent pytest tests from the specification. Return {"module": string} with one complete '
        "Python test module. FORGE selects visible examples. Name top-level tests test_r<N>_<behavior>. "
        "Keep individual test data inside its function or decorators, with shared setup only at module level. "
        "Write at least two distinct test functions per requirement and at least max(6, 2 × requirements) total. "
        "Include boundary and error cases listed in spec.edge_cases. Assertions must come from the spec.",
        spec=spec, files=files,
    )


def solver_prompt(spec_markdown, spec_json, visible_tests, base_files):
    return _messages(
        "Implement the public task specification using the original source and visible examples. "
        "Return {files: {relative Python path: complete file text}}. Edit only allowed implementation files. "
        "Do not create or modify test files.",
        spec_markdown=spec_markdown, spec_json=spec_json, visible_tests=visible_tests, base_files=base_files,
    )


def strengthening_prompt(spec, behavior_hints):
    return _messages(
        'Regenerate tests from the spec and behavior hints. Return {"module": string} with one complete Python '
        "test module. FORGE selects visible examples. Keep individual test data inside tests or decorators. "
        "Write at least max(6, 2 × requirements) distinct test functions, with two or more per requirement. "
        "Name all test functions test_r<N>_<behavior>. Cover boundary and error cases from spec.edge_cases.",
        spec=spec, behavior_hints=behavior_hints,
    )
