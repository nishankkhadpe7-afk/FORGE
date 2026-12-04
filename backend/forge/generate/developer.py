import shutil
import subprocess
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from pydantic import BaseModel, Field

from ..llm import generate_json
from ..patches import apply_patch, unified_patch
from ..runner import safe_path
from .prompts import developer_prompt


class Implementation(BaseModel):
    files: dict[str, str] = Field(min_length=1)


def _checked_patch(spec, checkout, implementation, dropped_edits=None):
    constraints = spec.constraints
    edits = {}
    for name, content in implementation.files.items():
        safe_path(checkout, name)
        path = PurePosixPath(name)
        normalized = path.as_posix()
        protected = any(fnmatchcase(normalized, rule) or normalized.startswith(rule.rstrip("/") + "/")
                        for rule in constraints.protected_paths)
        test_path = (any(part.lower() in {"test", "tests"} for part in path.parts[:-1])
                     or path.name.lower().startswith("test_") or path.name.lower().endswith("_test.py")
                     or path.name.lower() == "conftest.py")
        if dropped_edits is not None and (protected or test_path):
            if name not in dropped_edits:
                dropped_edits.append(name)
            continue
        if (
            not name.endswith(".py") or test_path
            or not any(fnmatchcase(normalized, pattern) for pattern in constraints.allowed_paths)
            or protected
        ):
            raise ValueError(f"Reference edit outside allowed paths: {name}")
        if any(character.isspace() for character in name):
            raise ValueError(f"Reference path contains whitespace: {name}")
        edits[normalized] = content
    patch = unified_patch(checkout, edits)
    if not patch:
        raise ValueError("Reference implementation produced no changes")
    try:
        with TemporaryDirectory(prefix="forge-patch-check-") as temporary:
            worktree = Path(temporary) / "repo"
            shutil.copytree(checkout, worktree,
                            ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache"))
            apply_patch(worktree, patch, timeout=30)
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or b"").decode("utf-8", errors="replace").strip().splitlines()
        raise ValueError(f"Reference patch does not apply: {detail[0] if detail else 'git apply failed'}") from error
    except (subprocess.TimeoutExpired, OSError) as error:
        raise ValueError(f"Reference patch could not be checked: {type(error).__name__}") from error
    return patch


def generate_patch(role, messages, spec, checkout, *, dropped_edits=None):
    patch = None
    if dropped_edits is None and role in {"developer", "solver"}:
        dropped_edits = []

    def check(implementation):
        nonlocal patch
        patch = _checked_patch(spec, checkout, implementation, dropped_edits)

    generate_json(role, messages, Implementation,
                  task_id=spec.task_id, validate_response=check)
    return patch


def develop(spec, excerpts, checkout, *, dropped_edits=None):
    allowed = spec.constraints.allowed_paths
    return generate_patch("developer", developer_prompt(spec.model_dump(), excerpts, allowed), spec, checkout,
                          dropped_edits=dropped_edits if dropped_edits is not None else [])
