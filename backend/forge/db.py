import sqlite3
from contextlib import contextmanager
from contextvars import ContextVar

from .config import data_dir
from .models import Repo, RepoGraph


run_context = ContextVar('llm_run_id', default=None)


@contextmanager
def connect():
    root = data_dir()
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / "forge.sqlite")
    try:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS repos (id TEXT PRIMARY KEY, repo TEXT, graph TEXT)")
            db.execute("""CREATE TABLE IF NOT EXISTS llm_calls
                          (model TEXT, cost REAL, succeeded INTEGER, at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            db.execute("BEGIN IMMEDIATE")
            columns = {row[1] for row in db.execute("PRAGMA table_info(llm_calls)")}
            for column in ("prompt_tokens", "completion_tokens", "cached", "simulated"):
                if column not in columns:
                    db.execute(f"ALTER TABLE llm_calls ADD COLUMN {column} INTEGER NOT NULL DEFAULT 0")
            if "run_id" not in columns:
                db.execute("ALTER TABLE llm_calls ADD COLUMN run_id TEXT")
            yield db
    finally:
        db.close()


def save_repo(repo: Repo, graph: RepoGraph) -> None:
    with connect() as db:
        db.execute("INSERT INTO repos VALUES (?, ?, ?)", (repo.id, repo.model_dump_json(), graph.model_dump_json()))


def repos() -> list[Repo]:
    with connect() as db:
        return [Repo.model_validate_json(row[0]) for row in db.execute("SELECT repo FROM repos ORDER BY rowid")]


def get_repo(repo_id: str) -> tuple[Repo, RepoGraph] | None:
    with connect() as db:
        row = db.execute("SELECT repo, graph FROM repos WHERE id = ?", (repo_id,)).fetchone()
    if row:
        return Repo.model_validate_json(row[0]), RepoGraph.model_validate_json(row[1])
    return None


def record_call(model, cost, succeeded, prompt_tokens=0, completion_tokens=0, *, cached=False, simulated=False):
    with connect() as db:
        db.execute(
            """INSERT INTO llm_calls (model, cost, succeeded, prompt_tokens, completion_tokens, cached, simulated, run_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (model, cost, succeeded, prompt_tokens, completion_tokens, cached, simulated, run_context.get()),
        )

def sum_cost(run_id):
    with connect() as db:
        return db.execute("SELECT COALESCE(SUM(cost),0) FROM llm_calls WHERE run_id = ?", (run_id,)).fetchone()[0]
