# Baseline: one-shot generation vs. FORGE

**Claim to test:** asking one model, in one prompt, for a coding task (spec + implementation + tests) and
shipping the result produces many defective tasks, and FORGE's executable gates catch them.

**Method.** `forge baseline` asks a single model (default: the developer model) for one task per call
(title, signature, requirements, implementation, tests) with no interface contract, no ambiguity loop, no
separate tester family, no strengthening and no repair. Each task is then judged by the same gate code FORGE
uses: G05 reference resolves, G06 tests pass on reference, G07 tests fail on original, G08 regressions stay
green, G09 mutation >= 80 % with >= 10 eligible mutants, G10 stubs rejected, G11 five identical reruns.
Not evaluated for the naive path: G03 (no ambiguity process), G12 (diversity), G13 (no package).

## Run it (PowerShell, from `backend/`)

```powershell
$env:FORGE_FAKE_LLM = "0"
$env:FORGE_DATA_DIR = "./data/final"        # fresh folder so G12 does not reject repeats
uv run forge doctor
uv run forge run --repo demo-cart --n 5 --live        # note the run id it prints
uv run forge baseline --repo demo-cart --n 8 --live --forge-run <run_id> | Out-File -Encoding utf8 ..\docs\BASELINE_RESULTS.md
```

Free-tier quota: the baseline costs about one model call per task, the FORGE run costs many. Run the baseline
first, then FORGE. If quota runs out mid-run, wait for the reset or lower `FORGE_RPM_*`; do not edit results.

`uv run forge baseline --repo demo-cart --n 5 --fake` runs scripted tasks to check the plumbing. Its output is
stamped SCRIPTED and must never be quoted.

## Results (fill from `BASELINE_RESULTS.md`; leave blank until the live run exists)

| | Naive one-shot | FORGE |
|---|---|---|
| Candidates generated | | |
| Passed every evaluated gate | | |
| Mean mutation score | | |
| Wrong solutions the tests let through | | |
| First failing gates | | |

## How to quote it honestly

- Say counts ("3 of 8"), not percentages as if this were a benchmark; n is small and one repository.
- The FORGE column is after test strengthening and fallback; the naive column gets neither. That is the point,
  and it is also the limitation to state out loud.
- Both columns are judged by FORGE's own gates, so this measures defect rate under executable checks, not
  downstream agent performance.
- Add the same table for `demo-textkit` if the second repository run completes.
