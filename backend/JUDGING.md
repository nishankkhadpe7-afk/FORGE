# Run FORGE on a fresh checkout

Install Git, Python 3.11, and uv. Install Node.js 20 or newer if you want the dashboard. The first dependency install needs Internet access.

## Reproduce the demo

From the repository root in PowerShell:

```powershell
cd backend
uv sync --locked --python 3.11
$env:FORGE_DATA_DIR = "./data/judge-$([guid]::NewGuid().ToString('N'))"
$env:FORGE_FAKE_LLM = "1"
uv run forge check-repo demo_repos/demo-cart
uv run forge run --repo demo-cart --n 3 --fake
```

On bash or zsh, replace the two PowerShell environment assignments with:

```bash
mkdir -p data
export FORGE_DATA_DIR="$(mktemp -d data/judge-XXXXXXXX)"
export FORGE_FAKE_LLM=1
```

The baseline runs 25 tests. The three candidates demonstrate an independently verified task, a validated task, and a G07 rejection because its feature already exists. Fixture responses stand in for model calls. Git, pytest, mutation checks, and package validation run for real. These runs are labeled illustrative.

To independently verify the exported package's format and hashes, copy the accepted task ID printed by the CLI and run `uv run forge export TASK_ID`. Then pass the printed ZIP path to `uv run forge validate-package ZIP_PATH`.

## View the evidence

To see the fresh run in the dashboard, start the backend **in the same terminal** so it uses the run's data directory:

```powershell
uv run uvicorn forge.api:app --port 8000
```

From `frontend/` in a second PowerShell terminal:

```powershell
npm ci
$env:VITE_MOCK = "0"
$env:VITE_API = "http://localhost:8000"
npm run dev
```

Open [FORGE](http://localhost:5173) and select Runs. On bash or zsh, use `export VITE_MOCK=0 VITE_API=http://localhost:8000` in place of the PowerShell assignments.

To inspect a recorded live-provider run, open [Replay](http://localhost:5173/replay) and upload [live-run-2026-12-04.zip](../demo/recorded-runs/live-run-2026-12-04.zip). Replay works without starting the API. Its accepted candidate passed all 13 gates, killed 18 of 22 eligible mutants, and passed 7 of 7 hidden tests when the saved blind solver response was regraded.

## Current limits

- End-to-end task generation and export support Python repositories with a passing pytest baseline. A ready repository can still produce zero accepted candidates. Node.js and TypeScript repositories can be inspected. `forge check-repo` can try the Vitest baseline for npm-lockfile projects with Docker. VEIL's full run remains unverified.
- Live model generation requires working provider credentials and available quota. The fixture demo and replay work without credentials after dependencies are installed.
- The Python runner uses Docker when the engine and its configured image are available. Otherwise it uses a local subprocess and reports `isolation: "none"`. Use trusted repositories in the local runner.
- Repositories with additional dependencies or services need a prepared test environment. Set `FORGE_PYTEST_PYTHON` to the absolute path to a prepared pytest interpreter for local execution, or `FORGE_DOCKER_IMAGE` to a locally built image with the dependencies. GitHub cloning, dependency installation, and live model calls need the relevant network access.

## Draft tasks before a baseline is ready

From `backend/`, run `uv run forge draft GITHUB_URL --n 3` with a real repository URL. You can also pass a local checkout or an existing FORGE repository ID. The output includes the pinned commit, real source files, draft regression-test tasks, and the verification blocker. Draft mode uses static inspection and runs without model credentials or pytest. It does not produce a verified task package.
