# FORGE Task Package v1 (our own interface — no official format was provided)

Export = `<task_id>.zip`. G13 passes when the package validates against this spec (`forge validate-package <zip>`).

```
<task_id>/
  manifest.json            # {schema_version:"1.0", task_id, repo_name, base_commit, origin, created_at, files:{path: sha256}}
  public/                  # everything an evaluated agent may see
    spec.md                # human-readable spec (summary, interface, requirements, constraints)
    spec.json              # task_spec.schema.json
    tests/visible/*.py     # ≤2 example tests
  sealed/                  # grader-only, never mounted into the agent workspace
    reference.patch        # unified diff against base_commit
    tests/hidden/*.py      # feature tests
    regression.txt         # command + list of existing tests that must stay green
    passport.json          # passport.schema.json
    validation/*.xml       # raw junit results backing every gate
  environment/
    requirements.lock      # or pyproject/uv.lock copy
    Dockerfile             # reproducible runner
  README.md                # how to reproduce grading in 3 commands
```

## Adapters (secondary exports)
- `--format swebench` → one JSONL row: `instance_id, repo, base_commit, problem_statement (=spec.md), patch (=reference), test_patch (=hidden tests), FAIL_TO_PASS (hidden test ids), PASS_TO_PASS (regression ids)`.
  This makes FORGE tasks runnable by existing SWE-bench-style harnesses.
- If the organizer later publishes a format, add one adapter module; core pipeline unchanged.
