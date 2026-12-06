import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from . import db
from .config import data_dir
from .graph import JS_EXTENSIONS, build_graph, source_file_graph
from .models import Baseline, Repo, Stats
from .runner import run_tests


class UnsupportedRepository(ValueError):
    """The repository has no Python source for the current validation pipeline."""


class CloneUnavailable(ValueError):
    """The repository could not be reached from the FORGE backend."""


DEMO_REPOS = Path(__file__).resolve().parents[2] / "demo_repos"


def git(*args: str, env: dict[str, str] | None = None) -> str:
    return subprocess.run(
        ["git", "-c", "protocol.ext.allow=never", *args], check=True,
        capture_output=True, text=True, timeout=120, env=env,
    ).stdout.strip()


def ingest(source: str, name: str | None = None, *, inspect_only: bool = False) -> Repo:
    local = Path(source).expanduser()
    if not local.is_dir() and local.parts[:1] == ("demo_repos",):
        bundled = (DEMO_REPOS.parent / local).resolve()
        if bundled.is_relative_to(DEMO_REPOS) and bundled.is_dir():
            local = bundled
    src = str(local.resolve()) if local.is_dir() else source
    repo_id = uuid4().hex
    checkout = data_dir() / "repos" / repo_id
    checkout.parent.mkdir(parents=True, exist_ok=True)
    snapshot = local.is_dir() and not (local / ".git").exists()
    try:
        if snapshot:
            shutil.copytree(local, checkout, ignore=shutil.ignore_patterns(
                "__pycache__", "*.pyc", ".pytest_cache", "node_modules",
            ))
        else:
            try:
                git("clone", "-c", "core.autocrlf=false", "--no-local", "--", src, str(checkout))
            except subprocess.CalledProcessError as exc:
                if any(marker in (exc.stderr or "").lower()
                       for marker in ("could not resolve host", "could not resolve hostname")):
                    raise CloneUnavailable(
                        "The FORGE backend could not resolve the Git host. Use a local checkout "
                        "or try the bundled demo_repos/demo-cart."
                    ) from exc
                raise
            except subprocess.TimeoutExpired as exc:
                raise CloneUnavailable(
                    "Git clone timed out. Use a local checkout or try the bundled demo_repos/demo-cart."
                ) from exc
        graph = build_graph(checkout)
        stats = Stats(
            files=sum(node.kind == "module" for node in graph.nodes),
            functions=sum(node.kind == "function" for node in graph.nodes),
            classes=sum(node.kind == "class" for node in graph.nodes),
        )
        language = "python"
        if not stats.files:
            node_project = any((checkout / name).is_file() for name in ("tsconfig.json", "package.json"))
            if not node_project and not inspect_only:
                raise UnsupportedRepository(
                    "This repository has no supported source files. FORGE validates Python with pytest "
                    "and can inspect JavaScript and TypeScript files."
                )
            extensions = JS_EXTENSIONS if node_project else JS_EXTENSIONS | {
                ".c", ".cpp", ".cs", ".go", ".java", ".kt", ".php", ".rb", ".rs", ".sh", ".sql", ".swift",
                ".dart", ".vue", ".svelte",
            }
            graph = source_file_graph(checkout, extensions)
            language = "unknown"
            if node_project:
                language = (
                    "typescript" if any(Path(node.file).suffix in {".ts", ".tsx", ".mts", ".cts"}
                                        for node in graph.nodes)
                    else "javascript"
                )
            stats = None
        if snapshot:
            # Plain folders still need a pinned base commit for the acceptance gates.
            snapshot_date = "2026-01-01T00:00:00Z"
            git("-C", str(checkout), "init", "-q")
            git("-C", str(checkout), "-c", "core.autocrlf=false", "add", "-A")
            git("-C", str(checkout), "-c", "commit.gpgsign=false",
                "commit", "-q", "-m", "FORGE snapshot", "--date", snapshot_date,
                env=os.environ | {
                    "GIT_AUTHOR_NAME": "FORGE", "GIT_AUTHOR_EMAIL": "forge@localhost",
                    "GIT_COMMITTER_NAME": "FORGE", "GIT_COMMITTER_EMAIL": "forge@localhost",
                    "GIT_COMMITTER_DATE": snapshot_date,
                })
        commit = git("-C", str(checkout), "rev-parse", "HEAD")
        result = run_tests(checkout) if language == "python" and not inspect_only else None
        repo = Repo(
            id=repo_id, name=name or Path(src.rstrip("/")).stem, source=source, base_commit=commit,
            language=language, status="ready" if result and result.passed else "baseline_failed",
            baseline=Baseline(
                tests_total=len(result.cases), tests_passed=sum(case.status == "passed" for case in result.cases),
                tests_failed=sum(case.status in {"failed", "error"} for case in result.cases),
                duration_s=result.duration_s,
            ) if result else None,
            stats=stats, created_at=datetime.now(timezone.utc).isoformat(),
        )
        db.save_repo(repo, graph)
        return repo
    except Exception:
        shutil.rmtree(checkout, ignore_errors=True)
        raise
