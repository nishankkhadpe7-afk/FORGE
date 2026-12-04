
- B1 added repository ingest, graph, API, SQLite, and the demo cart.
- From backend, python -m forge.cli ingest ../demo_repos/demo-cart passed 25/25 baseline tests.
- uv and the Docker daemon were unavailable during verification.

- B2 added disposable test runs with patch application, JUnit parsing, and failure classification.
- From backend, python -m pytest -q tests/test_runner.py passed 6/6.
- Docker execution remains unverified because the daemon was unavailable.
## F1 — Frontend scaffold, API client/mock, App shell, Repos & Dependency Graph (Antigravity)
- What: Scaffolded Vite+React+TS+Tailwind+shadcn/ui+React Query+React Flow+Dagre in `frontend/`, implemented `src/api/{types,gates,client,mock,index,sse}.ts` from `contracts/api.md` & `contracts/examples/*`, dark forge AppShell, `/repos` (list + Add repository dialog + baseline/stats cards), `/repos/:id` (Generate tasks dialog + Dagre LR React Flow dependency graph with centrality node sizing, kind colors, and node inspector side panel), and `ILLUSTRATIVE DATA` badges.
- Proof: `cd frontend && $env:VITE_MOCK='1'; npm run build` -> `tsc -b && vite build` succeeded with 0 TS errors (`dist/assets/index-DcSrWmx1.js`).
- Known gaps: F2 (`RunDetailPage`) and F3 (`TaskDetailPage`) routes currently have placeholders until those tickets complete.
## F2 — Run live view, SSE stream, Stage timeline & Gate Board (Antigravity)
- What: Implemented `/runs` list page, `/runs/:id` (`RunDetailPage`) with live status counts header, `StageTimeline`, `GateBoard` (hero G01–G13 matrix with header tooltips, pending pulse, pass/fail transitions, hover error details, row navigation to `/tasks/:id`), `EventLogPanel` (newest first, stage/gate chips, task filter), and `useRunEvents` SSE hook (live `EventSource` + mock replay of `events.example.jsonl` at 400ms/event).
- Proof: `cd frontend && $env:VITE_MOCK='1'; npm run build` -> `tsc -b && vite build` succeeded with 0 TS errors (`dist/assets/index-qQGNZr6B.js`).
- Known gaps: `TaskDetailPage` (`/tasks/:id`) is still a stub pending F3.

- B3 added candidate generation, schema and interface checks, reference checks, and independent test generation.
- From backend, python -m pytest -q passed 7/7. The controlled-response smoke test passed G01–G05 against demo-cart.
- Live generation awaits local model configuration and approval for the demo source to go to the chosen provider.
## F3 — Task detail, Mutation panel & Passport viewer (Antigravity)
- What: Implemented `/tasks/:id` (`TaskDetailPage`) with Spec, Tests (line-numbered visible tests + hidden-tests sealed banner), Mutation (`MutationPanel` score ring + mutants table), and Passport (`PassportViewer` with verification badge, 13-gate checklist, requirement coverage bars, stub attacks, models/quality metrics, copyable SHA-256 hashes, raw JSON toggle, and package download), plus `ILLUSTRATIVE DATA` badges.
- Proof: `cd frontend && $env:VITE_MOCK='1'; npm run build` -> `tsc -b && vite build` succeeded with 0 TS errors (`dist/assets/index-CQhAK5CT.js`).
- Known gaps: Running against `VITE_MOCK=1` contract examples; live-API integration & polish remain for F4 once backend B6 is live.

- B1.1 and B3 verified.
- FORGE_FAKE_LLM=1 python -m forge.cli models listed the offline roles with separate developer/tester families. In the same mode, python -m forge.cli gen --repo demo-cart --n 1 produced a pending candidate after G01–G05. The host has no uv command. Live provider listing and inference were outside this offline verification.
- See comms/TO_BRAIN.md for the ticket report.
## F5 — Replay mode for recorded runs (Antigravity)
- What: Added `/replay` and `/replay/tasks/:id` (`ReplayContext`, `bundleLoader` supporting `.zip` via `jszip`, folder upload, and `VITE_REPLAY_URL`), shared `deriveRunStateFromEvents` and `TaskDetailContent` components, persistent `RECORDED RUN — replayed, not live` banner with bundle recording timestamp, and `1×/2×/4×` speed controls without touching live/mock API endpoints.
- Proof: `cd frontend && npm run typecheck && $env:VITE_MOCK='1'; npm run build` -> both exited 0 with 0 TS errors (`dist/assets/index-3JEbT6gS.js`).
- Known gaps: Interactive browser check of zip/folder upload deferred until local dev server run; bundles without `tasks/<id>.json` display recorded events for that task only.
## F6 — "How FORGE decides" pipeline & gates explainer page (Antigravity)
- What: Added `/pipeline` (`PipelinePage`) explaining the 7-stage vertical pipeline (`DNA → GENESIS → EVOLVE → VERIFY → TRUST → PACKAGE → ARENA` with `EVOLVE` and `ARENA` marked `phase 2`), the 3 isolation/determinism rules, and the 13-gate (`G01`–`G13`) table from `AGENTS.md` with zero fabricated numbers.
- Proof: `cd frontend && npm run typecheck && $env:VITE_MOCK='1'; npm run build` -> both exited 0 with 0 TS errors (`dist/assets/index-BToPfaYw.js`).
- Known gaps: None (static documentation view).
## F8 Milestone 1 — Forge Floor Tokens, Slim Rail + Ctrl+K & Assembly Line Run View (Antigravity)
- What: Applied `brand/forge-wordmark-dark.png`, added temperature tokens + Fontsource typography (`Cormorant Garamond`, `Inter`, `JetBrains Mono`) in `tailwind.config.js` / `index.css`, built collapsible icon rail + `Ctrl+K` `CommandPalette`, lazy-loaded routes, and built `AssemblyLineBoard` + `Matrix` toggle on `RunDetailPage`/`ReplayPage` (removing fabricated titles and keeping `run.status` from API). Saved `1440×900` screenshots to `docs/ui/run.png` and `docs/ui/run-matrix.png`.
- Proof: `cd frontend && npm run typecheck && $env:VITE_MOCK='1'; npm run build` -> exited 0 (`tsc --noEmit` + `tsc -b && vite build`, 0 TS errors).
- Known gaps: Stopping here per F8 §6 review loop before implementing F8 §3B–3E (Passport certificate, `/` splash home, Repo graph centrality glow/drawer, Metrics rejections-by-gate chart).

- B4 verified.
- FORGE_FAKE_LLM=1 python -m forge.cli verify runs/7c2dd747423e46be881b4755c9976891/task_001 passed G06–G08, G10, and G11. The reference passed 7/7 feature tests, the base failed on the missing contract symbol, all 25 regressions were preserved, four stubs were rejected, and five reruns agreed. Proof used the local runner.
- See comms/TO_BRAIN.md for the ticket report.

- B4 verified.
- Close-out: FORGE_FAKE_LLM=1 python -m pytest -q tests/test_verification.py passed 4/4. Cases cover the passing task, tests already passing on base (rejected), infrastructure failure (quarantined), and flaky repeat (quarantined). The earlier local CLI proof exercised real pytest runs against demo-cart.
- See comms/TO_BRAIN.md for the ticket report.

- B5 verified.
- FORGE_FAKE_LLM=1 python -m forge.cli mutate runs/fe8a93e37f054a13a0ccea193ce11736/task_001 passed G09. Hidden tests killed 29 of 30 eligible mutants (96.7%) against the verified bulk-pricing reference. Mutant evaluations use up to four workers and retain JUnit evidence when pytest emits it. Docker remains unverified on this host.
- See comms/TO_BRAIN.md for the ticket report.

- B6 verified.
- FORGE_FAKE_LLM=1 python -m forge.cli run --repo demo-cart --n 3 completed run f67bf5b0aba54c77ad41f56d605910e7 with 3 validated, 0 rejected, 0 quarantined. Local curl checked all passports against the schema and downloaded and validated all 3 packages. SSE replay returned 81 events and resumed at the requested cursor. A separate API POST progressed from queued to done and streamed 31 events. CORS, reveal handling, metrics, and the validate-package CLI passed. Dedupe compares candidates within one run; historical mining and independent solve are B8/B7. Docker remains unverified.
- See comms/TO_BRAIN.md for the ticket report.

- B6.1 verified.
- FORGE_FAKE_LLM=1 python -m forge.cli record f67bf5b0aba54c77ad41f56d605910e7 --out data/recorded-run wrote run.json, 81 ordered events, 3 task details, 3 schema-valid passports, and data/recorded-run.zip. All 8 ZIP members matched the recorded folder byte for byte, and task details kept reference_patch null. Full backend pytest suite passed 11/11. Replay layout was checked against the frontend loader; browser playback was not exercised and frontend files were not edited.
- See comms/TO_BRAIN.md for the ticket report.

- B7 (P1) verified.
- FORGE_FAKE_LLM=1 python -m pytest -q tests/test_solver.py tests/test_prompt_isolation.py passed 4/4. python -m forge.cli run --repo demo-cart --n 3 --fake completed 1cf2931cc04748688f0a7c545e6596ec: bulk pricing independently verified (7/7 hidden cases), inventory stayed validated (5/6, solver failed), existing tax rejected at G07 with solve not run. Solver events and both sealed solver JUnit reports were verified, and every passport validated against the schema. Shared-family solutions that pass are marked limited_independence and remain validated. No live provider calls or frontend edits.
- See comms/TO_BRAIN.md for the ticket report.

- Difficulty features verified.
- FORGE_FAKE_LLM=1 python -m pytest -q passed 22/22. python -m forge.cli run --repo demo-cart --n 3 --fake completed f8e5f228094f4d0c872329cfe69b481f. Normalized scores: independently verified bulk pricing 0.287833, validated inventory 0.246833, and G07-rejected existing tax 0.137500. Passport difficulty_features records patch LOC, distinct documented edge cases, AST cyclomatic complexity of changed functions, touched files, eligible mutants, and the formula, weights, and caps. Unmeasured mutation count is null on the G07 reject. All three schema-valid passports matched task summaries and recomputed scores; both accepted packages validated. No live calls or frontend edits.
- See comms/TO_BRAIN.md for the ticket report.

- B7 replay refresh verified.
- FORGE_FAKE_LLM=1 python -m forge.cli record f8e5f228094f4d0c872329cfe69b481f --out data/recorded-run refreshed the demo fallback. The replay has one independently verified, one validated, one G07-rejected task, 75 events, and three distinct schema-valid difficulty scores. The ZIP matched every folder file byte for byte. The previous recording was archived.
- See comms/TO_BRAIN.md for the ticket report.

- B10 verified.
- FORGE_FAKE_LLM=1 python -m pytest -q tests/test_fingerprints.py passed 4/4. A fake embedder produced a near duplicate that failed the real G12 decision; a second comparison reused disk vectors. Tests cover TF-IDF fallback, fake mode ignoring configured keys, and accepted-task history across runs for the same repo. Passport schema accepted quality.similarity_method without a contract change. No live embedding calls were made. Rerunning the same specs against accumulated history can now reject them at G12; the refreshed replay was recorded first.
- See comms/TO_BRAIN.md for the ticket report.

- Calibration verified.
- FORGE_FAKE_LLM=1 python -m pytest -q passed 28/28. python -m forge.cli calibrate exited 0 with insufficient data (n=0) for the current corpus of scripted solver runs. The training-path test used 24 synthetic labelled records across three repositories and verified held-out-repository folds, AUC reporting, the saved scikit-learn model, and report.json. Calibration excludes illustrative passports, scripted fake solvers, and attempts without measured hidden-test outcomes. No production model was fitted; acceptance gates do not read calibration outputs.
- See comms/TO_BRAIN.md for the ticket report.

- B10.2 verified.
- FORGE_FAKE_LLM=1 python -m pytest -q tests/test_provider_recovery.py tests/test_llm_readiness.py tests/test_solver.py passed 11/11. Mocked Gemini 404 recovered by dropping response_format and parsing fenced JSON. Provider diagnostics retain a redacted message and save task/role request logs. A five-candidate run stopped after two consecutive provider errors, quarantining both attempted candidates with reason provider_error and ending in error. forge doctor probes configured completion roles and uses a tiny embedding request for embed. Fake-mode doctor skipped live checks. Nishank can run doctor against configured live providers.
- See comms/TO_BRAIN.md for the ticket report.

- B10.1 verified.
- FORGE_FAKE_LLM=1 python -m pytest -q passed 32/32. The mocked Groq 403 checked User-Agent and Accept headers and verified that forge models prints the HTTP status plus a redacted diagnostic limited to 200 characters. Offline forge models and forge doctor also completed. No live provider calls were made.
- See comms/TO_BRAIN.md for the ticket report.

- B10.4 verified.
- FORGE_FAKE_LLM=1 python -m pytest -q tests/test_provider_fallback.py tests/test_provider_recovery.py tests/test_fake_existing_feature.py tests/test_solver.py passed 10/10. Mocked 408 recovered after Retry-After using its role timeout. Exhausted 503 retries used the configured fallback and recorded its identity. The tester skipped a fallback sharing the developer's actual family. Graph-neighbourhood context and an estimated 12k-token cap bound creator/developer prompts. The two-error cutoff applies once chains are exhausted. No live calls.
- See comms/TO_BRAIN.md for the ticket report.

- B10.3 verified.
- FORGE_FAKE_LLM=1 python -m pytest -q passed 37/37. Mocked doctor printed the Gemini replacement hint and the LiteLLM shim verified warning-level logging and suppress_debug_info. The sample environment now carries the requested provider model defaults. Fake-mode doctor skipped live checks. No README changes or live calls.
- See comms/TO_BRAIN.md for the ticket report.

- B10.5 verified.
- FORGE_FAKE_LLM=1 python -m pytest -q passed 42/42. Added envelope regression tests for a bare list, renamed key, correct envelope, and ambiguous two-list payload. An exhausted shared proposal schema failure now produces one propose-stage run error reason in SSE and the CLI and creates no rejected task rows. Provider errors continue to quarantine and trigger the existing cutoff. No live calls.
- See comms/TO_BRAIN.md for the ticket report.

- B11 verified.
- FORGE_FAKE_LLM=1 python -m pytest -q passed 48/48. Tester output now requires at least two distinct tests per requirement and max(6, 2 × requirements) overall, with one repair when short. A real fake-model mutation run strengthened bulk pricing from 21/30 kills (70.0%) to 29/30 (96.7%) in one round and passed all gates. Hidden-test line tracing mapped hints to requirements when possible. The tester isolation test confirmed the strengthening prompt contains no reference or mutant code, diffs, or file locations. The passport preserves initial/final mutation scores, the round count, and dropped protected paths. Developer prompts include allowed paths. G05 tested qualified method resolution and failed missing and zero-symbol checks. No live calls or frontend/README edits.
- See comms/TO_BRAIN.md for the ticket report.

- B12 verified.
- FORGE_FAKE_LLM=1 python -m pytest -q passed 51/51. The tester and strengthening now return one module, and FORGE records the first test for each of the two lowest numeric requirements as visible while keeping the rest hidden. Existing minimum counts and gate thresholds remain in effect. The saved live error explicitly rejected tests/test_cart.py in both otherwise valid solver responses. The patch builder now drops that test edit and applies the allowed full-file replacement. The exact saved response is a regression fixture and an offline replay passed all 7 original hidden tests. Passports now include a short solver failure reason and actual counts when cases run. The archived run was not modified. No live calls or frontend/README edits.
- See comms/TO_BRAIN.md for the ticket report.

- B13 verified.
- FORGE_FAKE_LLM=1 python -m pytest -q passed 52/52. The focused test regraded the newest saved fixture response without a provider call, refreshed the passport and package, appended an event, and refused a task no longer in validated status. python -m forge.cli solve 0edd26297e414a8982dc480e1a751673-task_001 --reuse-saved promoted the original discount task to independently_verified (7/7 hidden tests). The stored passport labels source=saved_response, the package and passport validate, event 43 was appended, and all original gate results and integrity hashes match. No live calls or frontend/README edits.
- See comms/TO_BRAIN.md for the ticket report.
