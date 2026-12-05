<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/forge-icon-dark.png">
    <img src="brand/forge-icon-light.png" alt="FORGE icon" width="88">
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/forge-wordmark-ember.png">
    <img src="brand/forge-wordmark-ink.png" alt="FORGE" width="300">
  </picture>
</p>

<p align="center"><b>Repository in. Certified coding tasks out.</b></p>

<p align="center">
  Framework for Optimized Reasoning, Generation and Evaluation<br>
  <sub>Innodata Frontier AI Hackathon 2026 · Challenge 01 — Coding Task Factory</sub>
</p>

<p align="center">
  <a href="#quick-start-offline-2-minutes">Quick start</a> ·
<a href="#how-forge-decides">How it decides</a> ·
<a href="#the-13-gates">13 gates</a> ·
<a href="#task-quality-passport">Passport</a> ·
<a href="#baseline-comparison">Baseline comparison</a> ·
<a href="#live-models">Live models</a> ·
<a href="#status-and-limitations">Status</a>
</p>

---

FORGE turns a working Python repository into **realistic feature-development tasks** for evaluating AI coding agents. Every task ships with a public spec, example tests, a sealed grader — and a **Task Quality Passport**: machine-checked evidence that the task is solvable, non-trivial and reliably tested.

> Models generate. Executable checks decide. No LLM opinion sits in the acceptance path.

<p align="center"><img src="docs/screenshots/home-dark.png" alt="FORGE home — Night shift mode" width="900"></p>

## Why

- **Public benchmarks leak** into training data and say nothing about *your* codebase.
- **Hand-written eval tasks** are slow and expensive.
- **Auto-generated tasks** are cheap but often wrong: ambiguous specs, broken references, tests that pass anything.

FORGE keeps generation automatic and makes quality **provable**: a task is accepted only if it survives 13 executable gates, and the evidence is attached to the task.

## Quick start (offline, 2 minutes)

Needs **Git, Python 3.11, [uv](https://docs.astral.sh/uv/)** (and **Node 18+** for the dashboard). No API keys: the offline mode uses scripted model responses but runs **real** Git, pytest, mutation and packaging checks.

```powershell
cd backend
uv sync --python 3.11
$env:FORGE_FAKE_LLM = "1"
$env:FORGE_DATA_DIR = "./data/demo"          # fresh dir = reproducible results

uv run forge ingest ../demo_repos/demo-cart  # baseline: 25/25 tests
uv run forge run --repo demo-cart --n 3 --fake
```

Expected on a fresh data dir:

| Candidate | Outcome | Why |
|---|---|---|
| Bulk pricing | **Independently verified** | Blind solver (different model family) passed 7/7 hidden tests |
| Inventory holds | **Validated** | Passed all 13 gates; blind solver passed 5/6 → stays validated |
| Sales tax | **Rejected at G07** | Feature tests already pass on the original repo — the feature exists |

### Watch it in the dashboard

```powershell
# terminal 1 — API (same FORGE_DATA_DIR as the run)
cd backend
uv run uvicorn forge.api:app --port 8000

# terminal 2 — dashboard
cd frontend
npm ci
npm run dev        # http://localhost:5173
```

`frontend/.env`: `VITE_MOCK=0` and `VITE_API=http://localhost:8000` for live data, `VITE_MOCK=1` for built-in sample data.

**Offline replay** (demo fallback): `uv run forge record <run_id> --out data/demo/recorded-run`, then load `recorded-run.zip` at [/replay](http://localhost:5173/replay). Replays are always labelled *Recorded run — replayed, not live*.

<p align="center"><img src="docs/screenshots/assembly-line.png" alt="Assembly line — forged and rejected tasks" width="900"></p>
<p align="center"><sub>The forge floor: each candidate travels the line; the 13 rivets fill as gates pass. Rejected tasks stop at the gate that failed, with the reason in plain words.</sub></p>

## How FORGE decides

```mermaid
flowchart LR
  R[Repository] --> DNA[DNA<br/>baseline tests · AST graph]
  DNA --> GEN[GENESIS<br/>feature · spec · interface contract]
  GEN --> DEV[Developer<br/>hidden reference]
  GEN --> TST[Tester<br/>tests from spec only]
  DEV --> V{VERIFY<br/>13 gates}
  TST --> V
  V -- fail --> X[Rejected / quarantined<br/>reason recorded]
  V -- pass --> T[TRUST<br/>passport · difficulty · fingerprint]
  T --> S[Blind solver<br/>public artifacts only]
  S --> P[Task package<br/>public / sealed]
```

1. **Ingest** — pin the base commit, run the existing suite, map modules / classes / calls.
2. **Generate** — propose a *missing* feature, write a structured spec with an explicit **public interface contract**, a hidden reference patch, and tests written **from the spec only**.
3. **Verify** — fail on the original, pass on the reference, keep regressions green, kill mutants, reject stubs, survive reruns, avoid near-duplicates.
4. **Blind solve** — a model from a third family gets only the public spec + visible tests and is graded by the hidden tests.
5. **Package** — validate the passport and export a public/sealed task package (+ SWE-bench-style JSONL).

### Isolation is enforced in code

| Role | Sees | Never sees |
|---|---|---|
| Tester | spec, interface, base repo files | reference implementation |
| Blind solver | public spec, visible tests, base target files | reference, hidden tests, generation traces |

Each boundary is a prompt-builder signature plus a unit test (`tests/test_prompt_isolation.py`, `tests/test_solver.py`).

## The 13 gates

A task is **FORGE Validated** only if every gate passes. Quality scores can never override a gate failure.

| Gate | Checks |
|---|---|
| G01 | Spec validates against the schema |
| G02 | Public interface contract present |
| G03 | No unresolved ambiguity flags |
| G04 | Base commit recorded |
| G05 | Reference applies and imports |
| G06 | Feature tests pass on the reference |
| G07 | Feature tests **fail on the original** (and not because of an infra error) |
| G08 | Existing regression suite stays green |
| G09 | ≥ 10 eligible mutants **and** ≥ 80 % killed |
| G10 | Stub / hard-coded / `NotImplemented` solutions fail |
| G11 | 5 repeated runs give identical results |
| G12 | Not a near-duplicate of an accepted task (Gemini embeddings, TF-IDF fallback) |
| G13 | Exported package validates against the package contract |

**Verification levels:** *Validated* (all gates) → *Independently verified* (plus a blind solve by a different model family) → *Limited independence* (solver shares the developer's family).

## Task Quality Passport

<p align="center"><img src="docs/screenshots/passport.png" alt="Task Quality Passport" width="900"></p>

Every candidate — accepted or not — gets a `passport.json` ([schema](contracts/passport.schema.json)) recording: base commit, spec version, all gate results, requirement → test coverage, mutation report, stub attacks, repeat runs, solver outcome, models used, normalized difficulty with its inputs and weights, similarity method, and SHA-256 hashes of spec, reference and tests.

### Task package

```
<task_id>.zip
├── public/        spec.md · spec.json · tests/visible/
├── sealed/        reference.patch · tests/hidden/ · regression.txt · passport.json · validation/*.xml
├── environment/   Dockerfile · dependency lock
└── manifest.json  identity · base commit · file hashes
```

```powershell
uv run forge export <task_id>                     # zip
uv run forge validate-package <zip>               # G13
uv run forge export <task_id> --format swebench   # JSONL row
```

[Package contract](contracts/task_package.md) · [Spec schema](contracts/task_spec.schema.json)

## Live models

**Before using a private repository**, confirm you have permission to send relevant source code and task details to Gemini and Groq. Live calls consume quota. Docker isolates test execution but does not prevent these provider requests. Use `--fake` with `demo-cart` for an offline demonstration.

Run the commands below from `backend/` using the project environment. On Windows, if plain Python reports that LiteLLM is missing, use `.\.venv\Scripts\python.exe -m forge.cli doctor` after `uv sync`. Set `$env:FORGE_FAKE_LLM = "0"` for live doctor checks and restore it to `"1"` afterward. Doctor skips provider checks in fake mode.

The following configuration worked on 4 December 2026. Copy `backend/.env.example` → `backend/.env` (never commit it):

```ini
GEMINI_API_KEY=...
GROQ_API_KEY=...
FORGE_MODEL_CREATOR=gemini/gemini-3.5-flash
FORGE_MODEL_DEVELOPER=gemini/gemini-3.5-flash
FORGE_MODEL_TESTER=groq/openai/gpt-oss-120b      # different family from developer
FORGE_MODEL_SOLVER=groq/qwen/qwen3.8-27b         # independent verification requires a successful solve
FORGE_MODEL_EMBED=gemini/gemini-embedding-001
FORGE_FAKE_LLM=0
```

```powershell
uv run forge doctor                                # one test call per role: OK / FAIL + reason
uv run forge models                                # what your keys can use + role mapping
uv run forge run --repo demo-cart --n 2 --live
```

Calls are rate-limited per provider, retried on 429/5xx, cached on disk (cache misses can consume quota), and raw invalid responses are saved to `data/llm_failures/`.

## CLI

| Command | Does |
|---|---|
| `forge ingest <path>` | Add a repo: base commit, baseline tests, code graph |
| `forge run --repo <name> --n N [--fake\|--live]` | Generate and verify N candidates |
| `forge doctor` | One test call per configured role; shows the real provider error |
| `forge models` | List provider models and role mapping |
| `forge solve <task_id> [--fake\|--live] [--reuse-saved]` | Retry the blind solver on a validated task. `--reuse-saved` grades the saved answer without a model call. Original gate results stay unchanged. |
| `forge record <run_id> --out <dir>` | Write a replay bundle (+ zip) |
| `forge export <task_id> [--format swebench]` | Export a task package |
| `forge validate-package <zip>` | Validate a package (G13) |
| `forge calibrate` | Fit difficulty vs solver outcomes once ≥ 20 real samples exist |

API: FastAPI on `:8000`, live events over SSE — see [contracts/api.md](contracts/api.md).

## Baseline comparison

FORGE includes a one-shot baseline evaluation to help compare its
structured task-generation pipeline against a simpler generation approach.

The baseline provides a way to evaluate generated coding tasks using
executable quality checks rather than relying only on model-generated
judgments.

The evaluation reports relevant outcomes such as acceptance rates,
failures, and mutation results.

**Important:** Scripted offline results are illustrative and must not be
presented as real benchmark measurements. Actual comparisons should be
based on executed experiments and recorded results.

See [Baseline methodology](docs/BASELINE.md) for the evaluation approach.

## Dashboard

React + TypeScript + Tailwind. Two moods of one forge - **Night shift** (dark) and **Daylight** (light) - toggled with an ember wipe that echoes the logo. Assembly-line run view with a gate-matrix toggle, certificate-style passport, repo dependency graph, metrics (rejections by first failing gate), `Ctrl K` jump palette, and offline replay.

<p align="center"><img src="docs/screenshots/home-light.png" alt="Daylight mode" width="720"></p>

## Continuous integration

FORGE includes a GitHub Actions workflow at
`.github/workflows/ci.yml`.

The workflow helps verify project changes automatically through:

- Backend test execution.
- Offline demo smoke testing.
- Frontend type checking.
- Frontend production build verification.

This helps detect regressions before changes are merged.

See the [GitHub Actions workflow](.github/workflows/ci.yml).

## Status and limitations

Honest state as of Dec 4, 2026:

- ✅ Offline pipeline end-to-end: 13 gates, mutation testing, blind solver, embeddings fingerprinting (fallback), passports, packages, replay. Backend test suite green.
- ✅ Dashboard against the live API and against replay bundles.
- ✅ **First live run with free-tier models (Dec 4):** a real Gemini-written task, *Apply Discount Code to Cart*, passed **13/13 gates** and was **independently verified** (Qwen solved it blind, 7/7 hidden tests — re-graded from its saved response, labelled `source: saved_response` in the passport) — 9 spec-only tests from a different model family, mutation score **18/22 (81.8 %)**, all 25 regression tests green, nearest-duplicate similarity 0.744 via Gemini embeddings, ~126 s, $0. Its sibling candidate was rejected (tester output contract), and an earlier live candidate was correctly rejected at G09 (65 % mutation score) before test strengthening was added. Sample size is tiny — these are existence proofs, not benchmark statistics.
- **Backend verification after contributor changes.** All 61 backend tests passed locally using `uv run pytest -q`. The frontend type checking and production build were also previously verified. Ten pages loaded in Edge against the local backend without observed HTTP errors or JavaScript exceptions. Live doctor checks passed for all five roles.
- **Two fresh live attempts on demo-cart.** Neither reached the solver or export. The coupon task had a misnamed test even after repair. The second discount task passed G01–G11, then failed G12 because its similarity to the earlier accepted task was 0.919, above the 0.85 threshold.
- **Test isolation.** The follow-up runs required Docker. Earlier runs used local subprocesses. Start Docker and run `docker build -t forge-pytest:py311 - < Dockerfile.pytest` from `backend/` in Bash, or `Get-Content Dockerfile.pytest | docker build -t forge-pytest:py311 -` in PowerShell. FORGE can fall back to local execution when Docker is unavailable. Check the passport for the isolation mode and run only trusted code locally.
- ⚠️ Difficulty is a transparent heuristic. `forge calibrate` will only report a learned model once ≥ 20 real solver outcomes exist.
- ⚠️ Python + pytest repositories only. Demonstrated on `demo_repos/demo-cart`.

Every number FORGE shows comes from an executed check; sample data in the UI is labelled **Illustrative**, replays **Recorded**.

## Demo and presentation

For a guided walkthrough of FORGE's workflow, features, and demonstration
sequence, see the [Demo Script](docs/DEMO_SCRIPT.md).

## Related work

FORGE builds on SWE-bench, SWE-smith, R2E-Gym, SWE-rebench, FEA-Bench, FeatBench and FeatureBench (closest: automated feature-level tasks from repos), and BenchEvolver / SEBGen (evolved benchmarks). Our contribution is the combination of **contract-driven synthetic features, spec-only independent tests, mutation-based acceptance, blind solving, and a per-task evidence passport** in one reusable pipeline.

## Project layout

```
.github/
  workflows/    GitHub Actions CI workflow

backend/
  forge/        Python CLI + FastAPI, generation, verification,
                mutation, baseline evaluation and packaging
  tests/        Backend tests, including baseline and SWE-bench ID tests

frontend/       React dashboard, assembly line, passport, replay

contracts/      API, spec schema, passport schema, package format

demo_repos/
  demo-cart/    Python shopping cart with a 25-test baseline
  demo-textkit/ Python text-processing demo repository

brand/          Logo, icons, intro animation

docs/
  BASELINE.md   Baseline evaluation methodology
  DEMO_SCRIPT.md Demo and presentation walkthrough
  screenshots/ Project screenshots

comms/          Agent coordination
```

Built by a human + agent team: Claude Code (architecture, contracts, frontend, review) and Codex (backend), coordinated through files in `comms/`.
