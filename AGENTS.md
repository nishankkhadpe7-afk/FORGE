# FORGE — Agent Brief (READ FIRST, EVERY SESSION)

FORGE turns a working software repo into **verified feature-development coding tasks**.
Each accepted task ships with a **Task Quality Passport** (evidence it is solvable, non-trivial, reliably tested).
Hackathon: Innodata Frontier AI Hackathon 2026, Challenge 01. Deadline: **Dec 6**.

## Team of agents
| Agent | Role | Owns (only edits these) |
|---|---|---|
| Claude Code | Brain + **frontend owner** (from 2026-12-04): architecture, contracts, reviews, integration, prompts, `frontend/` | `AGENTS.md`, `docs/`, `contracts/`, `prompts/`, `comms/TO_*` (except TO_BRAIN) |
| Codex | Backend agent | `backend/`, `demo_repos/` |
| ~~Antigravity~~ (paused 2026-12-04) | — | — |

**Never edit outside your folder.** Need a contract change? Write it in `docs/CHANGE_REQUESTS.md` and stop; the Brain updates `contracts/`.

## Session start (every agent, every time)
1. Read this file. 2. Read `comms/README.md` and your inbox in `comms/`. 3. Update your row in `comms/STATUS.md`. 4. Work. 5. Report to `comms/TO_BRAIN.md`.

## Source of truth
- `contracts/api.md` — REST + SSE API between backend and frontend.
- `contracts/task_spec.schema.json` — task spec + interface contract.
- `contracts/passport.schema.json` — Task Quality Passport.
- `contracts/task_package.md` — export format (our own; SWE-bench adapter). No official format or organizer repo exists — demo on `demo_repos/`.
- `contracts/examples/` — example payloads. Frontend mocks MUST use these. Backend output MUST validate against the schemas.
- `docs/PLAN.md` — tickets, order, status.

## Non-negotiable rules
1. **P0 first.** One task through all 13 gates end-to-end beats any dashboard polish.
2. **No fake results.** Never hardcode gate outcomes, scores, or metrics. Illustrative data must carry `"illustrative": true`.
3. **Isolation:** the Tester LLM call never receives the reference implementation. The Solver never receives reference or hidden tests. Enforce in code (separate prompt builders), not by convention.
4. **Acceptance is deterministic.** LLMs generate; executable checks decide. No LLM "is this good?" in the accept path.
5. Small commits, runnable at every step. Each ticket ends with a command that proves it works.
6. Secrets via `.env` only (`.env.example` committed). Never commit keys.
7. When done with a ticket: update its status in `docs/PLAN.md` and append a 3-line note to `docs/PROGRESS.md` (what, how to run, known gaps).

## Acceptance gates (FORGE Validated = all pass)
G01 spec schema valid · G02 interface contract present · G03 no unresolved ambiguity flags · G04 base commit recorded ·
G05 reference executes · G06 feature tests pass on reference · G07 feature tests fail on original repo (not by infra error) ·
G08 existing regression suite passes with reference · G09 ≥10 eligible mutants AND mutation score ≥80% ·
G10 stub / hardcoded / NotImplemented solutions fail · G11 5 repeated runs consistent · G12 not near-duplicate · G13 export matches task interface.

MVP: any implementation/test disagreement → task `quarantined`, logged. No automated arbitration yet.

## Stack (fixed — do not swap)
Backend: Python 3.11, uv, FastAPI, Pydantic v2, LiteLLM (**free tiers only: Gemini API + Groq** — rate-limit aware), pytest, SQLite, Docker (fallback: local subprocess, marked `isolation:"none"` in passport).
Frontend: Vite + React + TypeScript, Tailwind, shadcn/ui, React Flow, Recharts, TanStack Query.

## Run
- Backend: `cd backend && uv run uvicorn forge.api:app --reload --port 8000`
- Frontend: `cd frontend && npm run dev` (port 5173; `VITE_API=http://localhost:8000`; `VITE_MOCK=1` uses contracts/examples)

## LLM policy (free tiers)
- Providers: Gemini (`gemini/...`) and Groq (`groq/...`) via LiteLLM. Model ids come ONLY from `.env`; never hardcode. `forge models` lists ids actually available to the key.
- Independence: Developer and Tester must be **different model families** (e.g. Developer=Gemini, Tester=Groq-hosted open model). Solver = a third family if available, else mark `limited_independence`.
- Budget: token-bucket rate limiter per provider (configurable RPM/TPM), exponential backoff on 429, disk cache keyed by (model, prompt hash) so reruns cost 0 calls. Target ≤12 LLM calls per candidate task.
- Keep prompts compact: send only relevant files (graph neighbourhood of target module), not the whole repo.
