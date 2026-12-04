# FORGE API Contract v1 (backend ⇄ frontend)

Base: `http://localhost:8000/api`. JSON everywhere. Errors: `{ "error": { "code": str, "message": str } }`.

## Repos
| Method | Path | Body / Query | Returns |
|---|---|---|---|
| POST | `/repos` | `{ "source": "<local path or git URL>", "name"?: str }` | `Repo` |
| GET | `/repos` | – | `Repo[]` |
| GET | `/repos/{repo_id}` | – | `Repo` |
| GET | `/repos/{repo_id}/graph` | – | `RepoGraph` |

```ts
type Repo = { id: string; name: string; source: string; base_commit: string | null;
  language: string; status: "ingesting"|"ready"|"baseline_failed"|"error";
  baseline: { tests_total: number; tests_passed: number; tests_failed: number; duration_s: number } | null;
  stats: { files: number; functions: number; classes: number } | null; created_at: string };

type RepoGraph = { nodes: { id: string; label: string; kind: "module"|"class"|"function";
  file: string; centrality: number }[];
  edges: { source: string; target: string; kind: "imports"|"calls"|"contains" }[] };
```

## Runs (one run = generate N candidate tasks for a repo)
| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/runs` | `{ "repo_id": str, "n_candidates": int (1–10), "origin": "synthetic"|"historical"|"mixed" }` | `Run` |
| GET | `/runs?repo_id=` | – | `Run[]` |
| GET | `/runs/{run_id}` | – | `Run` |
| GET | `/runs/{run_id}/events` | – | **SSE** stream of `Event` (replays history, then live) |
| GET | `/runs/{run_id}/metrics` | – | `RunMetrics` |

```ts
type Run = { id: string; repo_id: string; status: "queued"|"running"|"done"|"error";
  n_candidates: number; counts: { validated: number; independently_verified: number;
  rejected: number; quarantined: number; in_progress: number }; started_at: string; finished_at: string | null };

type Stage = "ingest"|"baseline"|"analyze"|"propose"|"spec"|"implement"|"tests"
  |"verify"|"mutate"|"stability"|"dedupe"|"passport"|"export"|"solve";

type Event = { seq: number; ts: string; run_id: string; task_id: string | null; stage: Stage;
  kind: "started"|"progress"|"passed"|"failed"|"info"; gate: GateId | null; message: string; data?: object };

type GateId = "G01"|"G02"|"G03"|"G04"|"G05"|"G06"|"G07"|"G08"|"G09"|"G10"|"G11"|"G12"|"G13";

type RunMetrics = { candidates: number; accepted: number; accepted_rate: number | null;
  mean_mutation_score: number | null; total_llm_cost_usd: number; cost_per_accepted_usd: number | null;
  mean_task_runtime_s: number | null; ambiguity_or_disagreement: number; near_duplicates: number };
```
Every rate is computed from real counts; `null` when the denominator is 0.

## Tasks
| Method | Path | Returns |
|---|---|---|
| GET | `/tasks?run_id=` | `TaskSummary[]` |
| GET | `/tasks/{task_id}` | `TaskDetail` |
| GET | `/tasks/{task_id}/passport` | Passport (passport.schema.json) |
| GET | `/tasks/{task_id}/export` | `application/zip` task package |

```ts
type TaskStatus = "pending"|"running"|"validated"|"independently_verified"|"rejected"|"quarantined";
type GateResult = { id: GateId; status: "pending"|"pass"|"fail"|"skip"; detail: string };

type TaskSummary = { id: string; run_id: string; title: string; origin: "synthetic"|"historical";
  category: string; status: TaskStatus; difficulty: number | null; mutation_score: number | null;
  gates: GateResult[] };

type TaskDetail = TaskSummary & { spec: TaskSpec /* task_spec.schema.json */;
  visible_tests: string; reference_patch: string | null /* null unless ?reveal=1 */;
  mutants: { id: string; operator: string; location: string; status: "killed"|"survived"|"invalid"|"equivalent_suspected" }[];
  reject_reasons: string[] };
```

## SSE notes
`text/event-stream`, each message `event: forge\ndata: <Event JSON>\n\n`. Client may reconnect with `?after_seq=N`.
