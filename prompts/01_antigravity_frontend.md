# Antigravity — Frontend Session 1 (tickets F1 → F2, then F3)

You are the **frontend agent** for FORGE. Read `AGENTS.md`, `contracts/api.md` and every file in `contracts/examples/` first. You edit **only** `frontend/`. Backend isn't ready: build against **mocks** that serve the example files exactly, behind one switch `VITE_MOCK=1`.

## Product in one line
Repo in → verified coding tasks out, each with a Task Quality Passport. The UI must make **evidence** visible: gates lighting up, real counts, the passport.

## Stack (fixed)
Vite + React + TypeScript (strict), Tailwind, shadcn/ui, TanStack Query, React Router, React Flow (`@xyflow/react`), Recharts, lucide-react. No other UI kits.

## Visual direction
Dark technical "forge" look: graphite background (#0f1115 / #171a21 surfaces), single ember accent (#ff7a1a) used sparingly for primary actions and live activity. Monospace (JetBrains Mono) for ids, hashes, gate ids, code; Inter for UI text. Gate colors: pass #22c55e, fail #ef4444, pending #3f4654 with subtle pulse when running, skip #64748b. Dense, calm, legible — think CI dashboard, not marketing site. No gradients-everywhere, no emoji.

## Architecture
```
src/api/types.ts      // types copied 1:1 from contracts/api.md
src/api/client.ts     // real fetch client (VITE_API base)
src/api/mock.ts       // same interface, returns contracts/examples (import JSON via vite alias @contracts -> ../contracts)
src/api/index.ts      // picks client by VITE_MOCK
src/api/sse.ts        // useRunEvents(runId): EventSource; mock replays events.example.jsonl at ~400ms/event
```
All components consume `src/api/index.ts` only. Show a small amber "ILLUSTRATIVE DATA" badge whenever a payload has `illustrative: true`.

## F1 — Shell + Repos + Graph
- Sidebar: Repos, Runs, Metrics. Top bar: FORGE wordmark, mock/live indicator.
- `/repos`: list + "Add repository" dialog (source path). Repo card: name, language, base commit (mono), baseline `24/24 passing`, stats.
- `/repos/:id`: header + "Generate tasks" button (opens dialog: n_candidates 1–10, origin) → POST /runs → navigate to run. Dependency graph with React Flow: dagre/elk layout left→right, node size by centrality, color by kind, click node → side panel with file + kind.

## F2 — Run live view `/runs/:id`
- Header counts: validated · independently verified · rejected · quarantined · in progress.
- **Gate Board** (hero component): rows = tasks, columns = G01…G13, header tooltips with gate meaning (from AGENTS.md list). Cells start pending, transition on SSE events (`gate` + `kind`). Failed cell shows message on hover. Row click → task detail.
- Event log panel (newest first, mono, stage chip, filter by task).

## F3 — Task detail `/tasks/:id`
- Tabs: Spec · Tests · Mutation · Passport.
- Spec: summary, interface contract as code signature block, requirements table (id, behavior, acceptance), constraints, edge cases.
- Tests: visible tests in a code viewer; note "hidden tests sealed".
- Mutation: score ring (killed / eligible), table of mutants with status chips.
- Passport: verification level badge, 13-gate checklist, requirement coverage bars, stub attacks, models used, integrity hashes (mono, copy button), raw JSON toggle, "Download task package" (GET export).

## Rules
- Types must match the contract exactly; if something is missing, write it in `docs/CHANGE_REQUESTS.md` (don't invent backend fields).
- Never fabricate numbers in components — render only what the API returns; empty states when null.
- Accessible: keyboard focus, aria labels on gate cells, contrast AA.
- When done: mark tickets in `docs/PLAN.md`, append to `docs/PROGRESS.md`.

## Done when
`npm run build` passes with zero TS errors, and with `VITE_MOCK=1` you can: open repo → see graph → start run → watch gates animate → open task_001 → view passport.
