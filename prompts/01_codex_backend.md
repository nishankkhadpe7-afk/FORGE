# Codex — Backend Session 1 (tickets B1 → B3)

You are the **backend agent** for FORGE. Read `AGENTS.md`, `contracts/api.md`, `contracts/task_spec.schema.json`, `contracts/passport.schema.json`, `docs/PLAN.md` before writing code. You edit **only** `backend/` and `demo_repos/`.

## Goal of this session
Get a single candidate task generated end-to-end through the CLI: ingest → baseline → spec → reference → spec-only tests. Gates G01–G05 real. No UI work.

## B1 — Skeleton + demo repo + ingest
1. `backend/` as a uv project, package `forge`. Deps: fastapi, uvicorn, pydantic>=2, litellm, jsonschema, networkx, typer, python-dotenv, pytest. `.env.example` with:
   `GEMINI_API_KEY=`, `GROQ_API_KEY=`, `FORGE_RPM_GEMINI=`, `FORGE_RPM_GROQ=`, `FORGE_MODEL_CREATOR=`, `FORGE_MODEL_DEVELOPER=`, `FORGE_MODEL_TESTER=`, `FORGE_MODEL_SOLVER=`, `FORGE_DATA_DIR=./data`.
2. Layout:
   ```
   forge/
     config.py  models.py (Pydantic mirrors of contracts)  db.py (SQLite)  llm.py (LiteLLM wrapper: json-mode, per-provider token-bucket limiter, backoff on 429, disk cache by (model,prompt-hash), records model + tokens + cost per call; `forge models` lists available model ids)
     ingest.py (copy/clone repo, git base commit, detect language, run baseline)  graph.py (ast + networkx, PageRank centrality)
     runner.py (B2)  generate/ {propose.py, spec.py, developer.py, tester.py, prompts.py}  gates.py  cli.py  api.py
   ```
3. `demo_repos/demo-cart`: small Python package `cart` (models.py Cart/LineItem, pricing.py tax, inventory.py stock) with ~25 passing pytest tests, its own `git init` + one commit. **No discount feature** (so it can be generated). Use `Decimal` for money.
4. `forge ingest <path>` → stores Repo, prints base commit, baseline passed/total, graph stats. `GET /api/repos`, `/api/repos/{id}`, `/api/repos/{id}/graph` per contract.

## B2 — Runner
`runner.run_tests(repo_dir, patch=None, extra_tests=None, select=None, timeout=120) -> TestResult` : copy repo to a temp workdir, apply patch/files, run `pytest -q --junitxml`, parse per-test outcome. Classify failures: `assertion`, `import_or_attribute` (ImportError/ModuleNotFoundError/AttributeError on the contract symbol), `infra_error` (timeout, collection crash unrelated to symbol, missing deps). Docker if `docker info` works, else local subprocess; return `isolation`. Unit tests in `backend/tests/test_runner.py`.

## B3 — Generation (strict isolation)
- `propose`: given graph summary + key file excerpts → 3–5 candidate features (title, category, target module, why it's missing). Must not already exist (grep for symbol names).
- `spec`: produce spec JSON matching `task_spec.schema.json` (≥3 requirements, each with concrete example acceptance; interface with exact signature). Validate → G01, G02. Ask the model to list ambiguity flags; if any unresolved after one self-resolution pass → G03 fail.
- `developer`: input = spec + relevant repo files. Output = full file contents for allowed paths → build unified diff `reference.patch`. Apply in runner, import contract symbols → G05.
- `tester`: input = **spec + repo files only. The prompt builder must not accept a reference argument** (enforce by function signature; add a unit test asserting the tester prompt never contains reference code). Output pytest file; every test named `test_r<N>_...` covering its requirement; 2 marked visible (`tests/visible/`), rest hidden (`tests/hidden/`).
- Use different models for developer and tester when configured. Record models in task metadata.
- Write to `data/runs/<run_id>/<task_id>/{spec.json, reference.patch, tests/visible, tests/hidden, meta.json}`.
- CLI: `forge gen --repo <repo_id|path> --n 1`.

## Rules
- No hardcoded gate outcomes. No fake numbers. LLM failures → retry ≤2 then mark candidate `rejected` with reason.
- Keep prompts in `generate/prompts.py`. Ask for JSON; validate with Pydantic; on parse error retry once with the error.
- When done: mark B1–B3 in `docs/PLAN.md`, append to `docs/PROGRESS.md`, and print the exact commands to reproduce. If a contract field is wrong/missing, write it in `docs/CHANGE_REQUESTS.md` instead of diverging.

## Done when
`uv run forge ingest ../demo_repos/demo-cart && uv run forge gen --repo demo-cart --n 1` produces a task folder with a schema-valid spec, a reference patch that imports cleanly, and spec-only tests — and `uv run pytest` passes.
