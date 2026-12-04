import json
import re
import shutil
from tempfile import TemporaryDirectory
from pathlib import Path

from .config import data_dir
from .llm import ProviderError, fake_mode, model_mode, redact_secrets
from .packages import encoded, refresh_package
from .runs import emit, find_task, run_row
from .solver import solve_task
from .verification import load_task, save_meta


def _saved_solver_response(task_id):
    directory = data_dir() / "llm_failures"
    pattern = re.compile(rf"{re.escape(task_id)}-solver-(\d+)\.txt")
    matches = [(int(match[1]), path) for path in directory.glob(f"{task_id}-solver-*.txt")
               if (match := pattern.fullmatch(path.name)) and path.is_file()]
    if not matches:
        raise ValueError(f"No saved raw solver response for {task_id}")
    return max(matches)[1].read_text(encoding="utf-8")


def _publish(staged, task, paths, record_event):
    backup = staged / ".previous"
    touched = []
    try:
        for name in paths:
            source, dest = staged / name, task / name
            if dest.exists():
                previous = backup / name
                previous.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dest, previous)
            if source.is_file():
                dest.parent.mkdir(parents=True, exist_ok=True)
                source.replace(dest)
            else:
                dest.unlink(missing_ok=True)
            touched.append(name)
        record_event()
    except Exception:
        for name in reversed(touched):
            previous, dest = backup / name, task / name
            if previous.is_file():
                previous.replace(dest)
            else:
                dest.unlink(missing_ok=True)
        raise


def regrade(task_id, *, fake=None, reuse_saved=False):
    entry = find_task(task_id)
    if not entry:
        raise ValueError(f"Task not found: {task_id}")
    task, _ = entry
    lock = task / ".forge-solve.lock"
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise ValueError(f"A solver regrade is already in progress for {task_id}") from None
    try:
        current = json.loads((task / "meta.json").read_bytes())["status"]
        if current != "validated":
            raise ValueError(f"Only validated tasks can be solved again (current status: {current})")
        meta, spec, repo, checkout, _, _ = load_task(task)
        row = run_row(meta["run_id"])
        if row[4] != "done":
            raise ValueError("The task must belong to a completed run")
        original = json.loads((task / "passport.json").read_bytes())
        prior_report = original.get("independent_verification", {})
        saved = _saved_solver_response(task_id) if reuse_saved else None
        with TemporaryDirectory(prefix="forge-solve-", dir=task.parent) as temporary:
            staged = Path(temporary) / "task"
            shutil.copytree(task, staged, ignore=shutil.ignore_patterns("*.zip", ".forge-solve.lock"))
            evidence = "validation/solver-hidden.xml"
            (staged / evidence).unlink(missing_ok=True)
            models = dict(meta["models"])
            if reuse_saved:
                if prior_report.get("solver_model"):
                    models["solver"] = prior_report["solver_model"]
            else:
                models.pop("solver", None)
            with model_mode(fake):
                source = "saved_response" if reuse_saved else "fake" if fake_mode() else "live"
                try:
                    verification, message = solve_task(staged, checkout, models, meta["hidden_features"],
                                                       saved_response=saved)
                except ProviderError as error:
                    reason = " ".join(redact_secrets(str(error)).split())[:240]
                    verification = {"status": "failed", "failure_reason": reason,
                                    "hidden_tests_passed": None, "hidden_tests_total": None}
                    message = f"Solver failed: {reason}"
            verification["source"] = source
            if verification.get("solver_model"):
                models["solver"] = verification["solver_model"]
            meta["models"] = models
            meta["independent_verification"] = verification
            if verification["status"] == "passed":
                meta["status"] = "independently_verified"
            document = refresh_package(staged, meta, spec.model_dump(), repo, checkout, original["created_at"])
            (staged / "passport.json").write_bytes(encoded(document))
            save_meta(staged, meta)
            kind = {"passed": "passed", "failed": "failed"}.get(verification["status"], "info")
            _publish(staged, task, [f"{task_id}.zip", "passport.json", evidence, "meta.json"],
                     lambda: emit(meta["run_id"], "solve", kind, message, task_id, data=verification))
        return meta, message
    finally:
        lock.unlink(missing_ok=True)
