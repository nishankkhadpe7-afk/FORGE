import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from . import db
from .config import data_dir
from .graph import build_graph
from .models import Baseline, Repo, Stats
from .runner import run_tests


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-c", "protocol.ext.allow=never", *args], check=True,
        capture_output=True, text=True, timeout=120,
    ).stdout.strip()


def ingest(source: str, name: str | None = None) -> Repo:
    local = Path(source).expanduser()
    src = str(local.resolve()) if local.is_dir() else source
    repo_id = uuid4().hex
    checkout = data_dir() / "repos" / repo_id
    checkout.parent.mkdir(parents=True, exist_ok=True)
    try:
        if local.is_dir() and not (local / ".git").exists():
            # Plain folder (e.g. a demo repo inside a cloned project): snapshot it into a fresh,
            # deterministic single-commit repository so a base commit can still be pinned.
            shutil.copytree(local, checkout, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
            git("-C", str(checkout), "init", "-q")
            git("-C", str(checkout), "add", "-A")
            git("-C", str(checkout), "-c", "user.name=FORGE", "-c", "user.email=forge@localhost",
                "commit", "-q", "-m", "FORGE snapshot", "--date", "2026-01-01T00:00:00Z")
        else:
            git("clone", "-c", "core.autocrlf=false", "--no-local", "--", src, str(checkout))
        commit = git("-C", str(checkout), "rev-parse", "HEAD")
        graph = build_graph(checkout)
        result = run_tests(checkout)
        stats = Stats(
            files=sum(node.kind == "module" for node in graph.nodes),
            functions=sum(node.kind == "function" for node in graph.nodes),
            classes=sum(node.kind == "class" for node in graph.nodes),
        )
        repo = Repo(
            id=repo_id, name=name or Path(src.rstrip("/")).stem, source=source, base_commit=commit,
            language="python" if stats.files else "unknown", status="ready" if result.passed else "baseline_failed",
            baseline=Baseline(
                tests_total=len(result.cases), tests_passed=sum(case.status == "passed" for case in result.cases),
                tests_failed=sum(case.status in {"failed", "error"} for case in result.cases),
                duration_s=result.duration_s,
            ),
            stats=stats, created_at=datetime.now(timezone.utc).isoformat(),
        )
        db.save_repo(repo, graph)
        return repo
    except Exception:
        shutil.rmtree(checkout, ignore_errors=True)
        raise
