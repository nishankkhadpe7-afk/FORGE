# Demo script (about 3 minutes) and judge Q&A

Prepare first: fresh `FORGE_DATA_DIR`, API on :8000, dashboard on :5173, Docker running, replay zip
(`demo/recorded-runs/live-run-2026-12-04.zip`) ready as a fallback. Do the live run beforehand and record it.

| Time | Screen | Say |
|---|---|---|
| 0:00 | Home | "Public benchmarks leak into training data and say nothing about your code. Auto-generated tasks are cheap but often wrong. FORGE keeps generation automatic and makes quality provable." |
| 0:25 | Pipeline page | "Models generate, executable checks decide. Three model families: Gemini writes, GPT-OSS writes the tests from the spec only, Qwen solves blind." |
| 0:50 | Run view (assembly line) | "Each candidate walks the line; the 13 rivets fill as gates pass. This one was rejected here, and the reason is recorded." |
| 1:20 | Baseline table | "We also asked one model, one prompt, to make the same tasks. X of N were defective and our gates catch them." (only if the live baseline exists) |
| 1:50 | Task, Mutation tab | "18 of 22 mutants killed. Weak tests get one round of behaviour-only hints, never code." |
| 2:15 | Passport | "Every task ships with a passport: gates, hashes, models used, cost, isolation mode." |
| 2:40 | Terminal: `forge validate-package` | "The package is public/sealed, graders get only `public/` plus the repo. SWE-bench export is one flag." |
| 2:55 | Limitations slide | "One accepted live task is an existence proof. Python and pytest only. Next: more repositories and learned difficulty." |

## Hard questions, honest answers

- **Only one accepted live task?** Yes, labelled an existence proof. The failures are the evidence: we show what
  each rejected run caught (weak tests at G09, duplicate at G12, provider quarantines).
- **Is anything an LLM opinion?** G03 uses the creator's own ambiguity flags, so that gate is self-reported.
  The spec-only tester and the blind solver are the independent checks behind it. Everything else is executed.
- **Why is the solver result "saved response"?** The first solve failed on a path rule; we fixed the patch builder
  and re-graded the exact saved response. The passport labels it `saved_response`.
- **Is difficulty meaningful?** It is a transparent heuristic until 20 real solver outcomes exist; `forge calibrate`
  is built and waiting for data. The first task scored 0.25, so we say it is easy.
- **Can the tests be gamed by a solver?** Stub attacks and mutation catch generic shortcuts. A lookup-table solver
  that special-cases the visible examples is not yet an explicit attack; hidden tests cover it in practice.
- **Why Python only?** The gates need an executable test runner and an AST for mutation; pytest was the fastest
  honest path. Other languages are roadmap.
