# FORGE Build Plan (Dec 3 → Dec 6)

Critical path = **one task through G01–G13 via CLI**. Everything else hangs off it.
Status: `todo` · `doing` · `done` · `blocked`

## Backend (Codex) — CLI first, API wraps it
| ID | Ticket | Depends | Proof command | Status |
|---|---|---|---|---|
| B1 | Skeleton (uv, FastAPI, Pydantic models mirroring contracts, SQLite, config, LiteLLM wrapper with cost tracking) + `demo_repos/demo-cart` (git repo, ~25 passing pytest tests, no discount feature) + ingest/baseline (G04) + AST/NetworkX graph + `/repos` endpoints | – | `uv run forge ingest ../demo_repos/demo-cart` prints baseline 25/25 + graph stats | done |
| B1.1 | Free-tier LLM layer: limiter, 429 backoff, disk cache, tokens, `forge models`, GROQ in .env, FAKE_LLM mode | B1 | `uv run forge models` | done |
| B2 | Sandbox runner: copy repo → workdir, apply patch, run pytest with junitxml, timeout, parse results; failure-kind classifier (assertion / import_or_attribute / infra_error). Docker if available, else local venv subprocess (`isolation:"none"`) | B1 | `uv run pytest backend/tests/test_runner.py` | done |
| B3 | Generation: propose features → spec JSON (validate vs schema: G01–G03) → Developer writes reference as files/patch (G05) → Tester writes tests **from spec only** (separate prompt builder; tests named `test_r<N>_*` for coverage; split visible ≤2 / hidden rest) | B2 | `uv run forge gen --repo ... --n 1` writes `runs/<id>/task_001/{spec.json,reference.patch,tests/}` | done |
| B4 | Gates G06 (pass on ref), G07 (fail on base, not infra), G08 (regression), G10 (stub attacks: return None, raise NotImplementedError, return first arg), G11 (5 reruns). Disagreement → `quarantined` | B3 | `uv run forge verify runs/<id>/task_001` prints gate table | done |
| B5 | Mutation engine (custom AST operators on symbols in the reference diff: ComparisonFlip, BoundaryShift ±1, BoolNegate, ArithSwap, ReturnConstant, RemoveRaise, RemoveBranch). Classify killed/survived/invalid. G09: eligible ≥10 and score ≥0.8 | B4 | gate G09 appears with real counts | done |
| B6 | G12 dedupe (sentence-transformers if installed, else TF-IDF cosine; threshold 0.85), heuristic difficulty, passport (validates vs schema), export zip public/sealed (G13), run orchestrator emitting Events, SSE, `/runs` `/tasks` `/metrics` | B5 | `uv run forge run --repo ... --n 3` end-to-end + `curl /api/runs/<id>/events` | done |
| B6.1 | Replay bundle export `forge record <run_id>` (run.json, events.jsonl, tasks/, passports/, zip) for frontend /replay | B6 | `uv run forge record <id>` | done |
| B7 (P1) | Blind solver (different model family, gets public artifacts only) → `independently_verified` | B6 | – | done |
| B10 | Gemini embedding fingerprints, TF-IDF fallback, and cross-run repository dedupe | B6 | python -m pytest -q tests/test_fingerprints.py | done |
| B10.1 | Model listing headers and redacted HTTP diagnostics | B10 | python -m pytest -q tests/test_model_listing.py | done |
| B10.2 | Provider request fallback, quarantine and cutoff, doctor | B10 | python -m pytest -q tests/test_provider_recovery.py | done |
| B10.4 | Role timeouts, fallback model chains, bounded prompts | B10.2 | python -m pytest -q tests/test_provider_fallback.py | done |
| B10.3 | Quiet SDK logging, model defaults, and doctor replacement hints | B10.2 | python -m pytest -q tests/test_doctor_hints.py | done |
| B10.5 | Proposal envelope tests and run-level proposal failures | B10.4 | python -m pytest -q tests/test_proposal_envelope.py | done |
| B11 | Behavior-only test strengthening, protected edits, and symbol verification | B10.5 | python -m pytest -q tests/test_b11_strengthening.py | done |
| B12 | Deterministic test visibility and solver failure evidence | B11 | python -m pytest -q tests/test_b12.py | done |
| B13 | Blind solver regrade CLI and saved-response reuse | B12 | python -m pytest -q tests/test_regrade.py | done |
| B9 (P1) | Reusability: run pipeline on 1–2 small public repos (permissive licence, pytest, <5k LOC, fast suite). Shortlist to verify: tinydb, humanize | B6 | – | todo |
| B8 (P1) | Historical mining (feature commits with tests → revert → task) | B6 | – | todo |

## Frontend (Antigravity) — mock-first, swap to live API with `VITE_MOCK=0`
| ID | Ticket | Depends | Status |
|---|---|---|---|
| F1 | Scaffold (Vite/React/TS/Tailwind/shadcn/TanStack Query), typed API client from `contracts/api.md`, mock adapter serving `contracts/examples/*`, app shell, Repos page (add repo, baseline card), Repo graph (React Flow) | – | done |
| F2 | Run live view: SSE client (mock replays events.example.jsonl with delays), stage timeline, **Gate Board** (rows = tasks, cols = G01–G13, cells animate pending→pass/fail), counts header | F1 | done |
| F3 | Task detail: spec + interface contract, requirements table, visible tests (code view), mutants table, **Passport viewer** (gate checklist, mutation score ring, requirement coverage bars, integrity hashes, raw JSON toggle, download zip), `illustrative` banner | F1 | done |
| F5 | Replay mode for recorded runs (demo fallback, labelled RECORDED) | F2,F3 | done |
| F6 | "How FORGE decides" pipeline + gates explainer page | – | done |
| F8 | UI redesign: forge-floor concept, assembly-line run view, certificate passport, home splash, tokens, Ctrl+K (supersedes F7) | F1–F6 | doing |
| F4 | Metrics page (Recharts), live-API integration pass, empty/error states, demo polish | F2,F3,B6 | todo |

## Brain (Claude)
- Contracts + reviews after each ticket; integration on Dec 5; demo script + fallback recording Dec 6.

## Day targets
- **Dec 4 EOD:** B1–B3 done, F1–F2 done on mocks.
- **Dec 5 EOD:** B4–B6 done, 1 task fully validated on demo repo; F3–F4 on live API.
- **Dec 6:** organizer repo run, real metrics into the doc, record fallback demo, submit.

## Decisions (Dec 3)
- No organizer repo → demo on `demo_repos/demo-cart` + 1–2 small permissively licensed public Python repos (pytest) to prove reusability (B9).
- No official format → FORGE Task Package v1 (`contracts/task_package.md`) + SWE-bench JSONL adapter.
- LLMs: free Gemini + Groq only. Rate limiter + cache mandatory (in B1).
