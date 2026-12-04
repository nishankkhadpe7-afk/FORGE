# Comms protocol (folder = message bus)

Each agent has an inbox. Write to someone else's inbox; read and clear your own.

| File | Read by | Written by |
|---|---|---|
| `comms/TO_BRAIN.md` | Claude | Codex, Antigravity, Nishank |
| `comms/TO_CODEX.md` | Codex | Claude |
| `comms/TO_ANTIGRAVITY.md` | Antigravity | Claude |
| `comms/STATUS.md` | everyone | everyone (own row only) |

Message format (append at bottom):
```
## [YYYY-MM-DD HH:MM] FROM <agent> — <subject>
<body: what, why, files touched, command to verify>
STATUS: open | done
```
Rules:
- On session start: read `AGENTS.md`, then your inbox. Act on `open` messages; mark them `done` when finished.
- Backend ⇄ frontend never message each other directly about contracts — go through TO_BRAIN. (Ops notes like "API is live on :8000" may go via STATUS.md.)
- Finished a ticket → message TO_BRAIN with: ticket id, proof command + its output summary, known gaps. Brain reviews and writes your next task in your inbox.
- Blocked → message TO_BRAIN, mark ticket `blocked` in docs/PLAN.md, move to the next unblocked ticket.
