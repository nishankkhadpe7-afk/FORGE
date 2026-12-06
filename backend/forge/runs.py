import json
import re
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from statistics import mean
from subprocess import SubprocessError
from uuid import uuid4

from . import db
from .config import data_dir
from .difficulty import difficulty, reference_features
from .fingerprints import DUPLICATE_THRESHOLD, compare
from .generate.pipeline import ProposalError, _find_repo, generate
from .llm import ProviderError
from .mutation import mutate
from .packages import encoded, package, passport
from .solver import solve_task
from .strengthening import strengthen
from .verification import result_gate, save_meta, verify


TERMINAL = ("validated", "independently_verified", "rejected", "quarantined")
GATE_STAGES = {
    "G01": "spec", "G02": "spec", "G03": "spec", "G04": "ingest", "G05": "implement",
    "G06": "verify", "G07": "verify", "G08": "verify", "G09": "mutate",
    "G10": "verify", "G11": "stability", "G12": "dedupe", "G13": "export",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def _tables(connection):
    connection.execute("""CREATE TABLE IF NOT EXISTS runs (
        id TEXT PRIMARY KEY, repo_id TEXT, origin TEXT, n INTEGER, status TEXT, started TEXT, finished TEXT)""")
    connection.execute("""CREATE TABLE IF NOT EXISTS run_events (
        run_id TEXT, seq INTEGER, payload TEXT, PRIMARY KEY(run_id, seq))""")


def run_row(run_id):
    with db.connect() as connection:
        _tables(connection)
        return connection.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()


def _set_status(run_id, status):
    with db.connect() as connection:
        connection.execute("UPDATE runs SET status = ?, finished = ? WHERE id = ?",
                           (status, now() if status in {"done", "error"} else None, run_id))


def emit(run_id, stage, kind, message, task_id=None, gate=None, data=None):
    with db.connect() as connection:
        _tables(connection)
        seq = connection.execute("SELECT COALESCE(MAX(seq),0)+1 FROM run_events WHERE run_id = ?", (run_id,)).fetchone()[0]
        event = {"seq": seq, "ts": now(), "run_id": run_id, "task_id": task_id, "stage": stage,
                 "kind": kind, "gate": gate, "message": message}
        if data is not None:
            event["data"] = data
        connection.execute("INSERT INTO run_events VALUES (?, ?, ?)", (run_id, seq, json.dumps(event)))


def events(run_id, after=0):
    with db.connect() as connection:
        _tables(connection)
        rows = connection.execute("SELECT payload FROM run_events WHERE run_id = ? AND seq > ? ORDER BY seq", (run_id, after))
        return [json.loads(row[0]) for row in rows]


def _read(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def task_entries(run_id):
    root = data_dir() / "runs" / run_id
    for directory in sorted(root.glob(f"{run_id}-task_*")):
        stored = _read(directory / "meta.json")
        if stored is not None:
            yield directory, stored


def run_document(row):
    identifier, repo, _, count, status, started, finished = row
    statuses = Counter(meta["status"] for _, meta in task_entries(identifier))
    counts = {state: statuses[state] for state in TERMINAL}
    counts["in_progress"] = count - sum(counts.values())
    return {"id": identifier, "repo_id": repo, "status": status, "n_candidates": count,
            "counts": counts, "started_at": started, "finished_at": finished}


def list_runs(repo_id=None):
    with db.connect() as connection:
        _tables(connection)
        rows = connection.execute("SELECT * FROM runs WHERE (? IS NULL OR repo_id = ?) ORDER BY started DESC",
                                  (repo_id, repo_id)).fetchall()
    return [run_document(row) for row in rows]


def create_run(repo_id, count, origin="synthetic", *, background=True):
    if origin == "historical":
        raise ValueError("Historical task mining is scheduled for B8")
    if not 1 <= count <= 10:
        raise ValueError("Candidate count must be between 1 and 10")
    repo = _find_repo(repo_id)
    if repo.language != "python":
        raise ValueError(f"Task generation for {repo.language} repositories is unavailable. FORGE validates Python with pytest.")
    if repo.status != "ready":
        raise ValueError("Repository needs a passing Python baseline")
    identifier = uuid4().hex
    with db.connect() as connection:
        _tables(connection)
        connection.execute("INSERT INTO runs VALUES (?, ?, ?, ?, 'queued', ?, NULL)",
                           (identifier, repo.id, origin, count, now()))
    initial = run_document(run_row(identifier))
    if background:
        worker = threading.Thread(target=execute, args=(identifier, repo, count), daemon=True)
        worker.start()
        return initial
    execute(identifier, repo, count)
    return run_document(run_row(identifier))


def _accepted_specs(repo):
    source = repo.source.rstrip("/\\")
    matching = {item.id for item in db.repos() if item.source.rstrip("/\\") == source
                or (item.name == repo.name and item.base_commit == repo.base_commit)}
    with db.connect() as connection:
        _tables(connection)
        run_ids = [run_id for run_id, repo_id in connection.execute("SELECT id, repo_id FROM runs")
                   if repo_id in matching]
    for run_id in run_ids:
        for task, meta in task_entries(run_id):
            if meta["status"] in {"validated", "independently_verified"}:
                spec = _read(task / "spec.json")
                if spec:
                    yield spec


def _dedupe(meta, spec, candidates):
    similarity = compare(spec, candidates)
    meta["quality"].update(max_similarity=similarity.score, nearest_task_id=similarity.nearest_task_id,
                           similarity_method=similarity.method)
    detail = (
        f"Nearest cosine similarity {similarity.score:.3f} to {similarity.nearest_task_id} "
        f"({similarity.method}, threshold {DUPLICATE_THRESHOLD:.2f})" if similarity.score is not None
        else "No earlier accepted tasks in this repository"
    )
    result_gate(meta, "G12", not similarity.is_duplicate, detail)
    if similarity.is_duplicate:
        meta["status"] = "rejected"


def _quality(spec, reference=None, eligible=None):
    score, features = difficulty(spec, reference, eligible)
    return {
        "difficulty_method": "heuristic", "difficulty_score": score, "difficulty_features": features,
        "max_similarity": None, "nearest_task_id": None, "capability_tags": spec.get("required_capabilities", []),
    }


def _measure_quality(task, checkout, meta, spec):
    try:
        reference = reference_features(task, checkout)
    except (OSError, ValueError, SubprocessError, SyntaxError) as error:
        reference = None
        meta["difficulty_measurement_issue"] = f"{type(error).__name__}: {error}"
    return _quality(spec, reference, meta.get("mutation", {}).get("eligible"))


def _gate_events(run_id, meta, identifiers):
    for gate in meta["gates"]:
        if gate["id"] in identifiers:
            emit(run_id, GATE_STAGES[gate["id"]], "passed" if gate["status"] == "pass" else "failed",
                 gate["detail"], meta["task_id"], gate["id"])


def _finish_task(run_id, task, meta, repo):
    started = time.monotonic()
    task_id = meta["task_id"]
    spec = _read(task / "spec.json")
    created_at = now()
    checkout = data_dir() / "repos" / repo.id
    provider_stage = "verify"
    if meta["status"] == "pending":
        meta["status"] = "running"
        save_meta(task, meta)
        try:
            emit(run_id, "verify", "started", "Running reference, original, regression and stub checks", task_id)
            emit(run_id, "stability", "started", "Running repeated feature checks", task_id)
            meta = verify(task)
            _gate_events(run_id, meta, {"G06", "G07", "G08", "G10", "G11"})
            if meta["status"] == "pending":
                emit(run_id, "mutate", "started", "Running hidden tests against mutants", task_id)
                meta = mutate(task)
                _gate_events(run_id, meta, {"G09"})
                if any(gate["id"] == "G09" and gate["status"] == "fail" for gate in meta["gates"]):
                    provider_stage = "tests"
                    emit(run_id, "tests", "started", "Strengthening tests using behavior-only mutation hints", task_id)
                    meta = strengthen(task)
                    if meta.get("strengthening_error"):
                        emit(run_id, "tests", "failed", meta["strengthening_error"], task_id)
                    else:
                        _gate_events(run_id, meta, {"G06", "G07", "G08", "G09", "G10", "G11"})
            if meta["status"] == "pending":
                emit(run_id, "dedupe", "started", "Comparing candidate specifications", task_id)
                meta["quality"] = _measure_quality(task, checkout, meta, spec)
                _dedupe(meta, spec, list(_accepted_specs(repo)))
                _gate_events(run_id, meta, {"G12"})
            if meta["status"] == "pending":
                provider_stage = "solve"
                emit(run_id, "solve", "started", "Soliciting a blind solution from public materials", task_id)
                independent, solve_detail = solve_task(task, checkout, meta["models"], meta["hidden_features"])
                meta["independent_verification"] = independent
                if independent["solver_model"]:
                    meta["models"]["solver"] = independent["solver_model"]
                solve_kind = {"passed": "passed", "failed": "failed"}.get(independent["status"], "info")
                emit(run_id, "solve", solve_kind, solve_detail, task_id, data=independent)
                emit(run_id, "passport", "started", "Validating the task passport", task_id)
                emit(run_id, "export", "started", "Building and validating the task package", task_id)
                meta["runtime_s"] = time.monotonic() - started + meta.get("generation_runtime_s", 0)
                try:
                    document = package(task, meta, spec, repo, checkout, created_at)
                except Exception as error:
                    result_gate(meta, "G13", False, f"Package validation failed: {error}")
                    _gate_events(run_id, meta, {"G13"})
                    raise
                (task / "passport.json").write_bytes(encoded(document))
                _gate_events(run_id, meta, {"G13"})
                emit(run_id, "passport", "passed", "Passport validated against schema", task_id)
        except ProviderError as error:
            meta.update(status="quarantined", reason=f"provider_error: {error}", reason_code="provider_error")
            if provider_stage == "tests":
                meta = _read(task / "meta.json", {}) | meta
            emit(run_id, provider_stage, "failed", meta["reason"], task_id)
        except Exception as error:
            meta["status"] = "quarantined"
            meta["reason"] = f"{type(error).__name__}: {error}"
            emit(run_id, "verify", "failed", meta["reason"], task_id)
    if "runtime_s" not in meta:
        meta["runtime_s"] = time.monotonic() - started + meta.get("generation_runtime_s", 0)
    meta["reject_reasons"] = [gate["detail"] for gate in meta["gates"] if gate["status"] == "fail"]
    if meta.get("reason") and not meta["reject_reasons"]:
        meta["reject_reasons"].append(meta["reason"])
    if spec and "quality" not in meta:
        meta["quality"] = _measure_quality(task, checkout, meta, spec)
    if spec and meta["status"] not in {"validated", "independently_verified"}:
        (task / "passport.json").write_bytes(encoded(passport(task, meta, spec, repo, created_at)))
        emit(run_id, "passport", "passed", "Diagnostic passport validated against schema", task_id)
    save_meta(task, meta)
    return meta


def execute(run_id, repo, count):
    token = db.run_context.set(run_id)
    try:
        _set_status(run_id, "running")
        emit(run_id, "ingest", "passed", "Using the recorded base checkout")
        emit(run_id, "baseline", "passed", f"{repo.baseline.tests_passed}/{repo.baseline.tests_total} baseline tests passed")
        emit(run_id, "analyze", "passed", f"Loaded graph of {repo.stats.files} Python files")
        consecutive_errors = 0
        for task, meta in generate(repo.id, count, run_id=run_id,
                                   progress=lambda *args: emit(run_id, *args)):
            _gate_events(run_id, meta, {"G01", "G02", "G03", "G04", "G05"})
            result = _finish_task(run_id, task, meta, repo)
            consecutive_errors = consecutive_errors + 1 if result.get("reason_code") == "provider_error" else 0
            if consecutive_errors >= 2:
                emit(run_id, "export", "failed", "Run stopped after two consecutive provider errors")
                _set_status(run_id, "error")
                return
        document = run_document(run_row(run_id))
        if document["counts"]["in_progress"]:
            raise RuntimeError("At least one candidate did not reach a terminal state")
        emit(run_id, "export", "info", "All candidates reached a terminal state")
        _set_status(run_id, "done")
    except ProposalError as error:
        emit(run_id, "propose", "failed", str(error), data={"reason_code": "proposal_error"})
        _set_status(run_id, "error")
    except Exception as error:
        emit(run_id, "export", "failed", f"Run error: {type(error).__name__}: {error}")
        _set_status(run_id, "error")
    finally:
        db.run_context.reset(token)


def task_document(task, meta, *, detail=False, reveal=False):
    spec = _read(task / "spec.json")
    document = {"id": meta["task_id"], "run_id": meta["run_id"],
                "title": spec["title"] if spec else meta.get("title", "Candidate specification unavailable"),
                "origin": spec["origin"] if spec else "synthetic", "category": spec["category"] if spec else meta.get("category", ""),
                "status": meta["status"], "difficulty": meta.get("quality", {}).get("difficulty_score"),
                "mutation_score": meta.get("mutation", {}).get("score"), "gates": meta["gates"]}
    if detail:
        visible = "\n\n".join(path.read_text(encoding="utf-8") for path in sorted((task / "tests" / "visible").glob("*.py")))
        reference = task / "reference.patch"
        document.update(spec=spec, visible_tests=visible,
                        reference_patch=reference.read_text(encoding="utf-8") if reveal and reference.is_file() else None,
                        mutants=meta.get("mutants", []), reject_reasons=meta.get("reject_reasons", []))
    return document


def find_task(task_id):
    if not re.fullmatch(r"[0-9a-f]{32}-task_\d{3}", task_id):
        return None
    run_id = task_id.split("-", 1)[0]
    if not run_row(run_id):
        return None
    task = data_dir() / "runs" / run_id / task_id
    meta = _read(task / "meta.json")
    return (task, meta) if meta else None


def metrics(run):
    tasks = [meta for _, meta in task_entries(run["id"])]
    accepted = run["counts"]["validated"] + run["counts"]["independently_verified"]
    scores = [task["mutation"]["score"] for task in tasks if task.get("mutation", {}).get("score") is not None]
    times = [task["runtime_s"] for task in tasks if "runtime_s" in task]
    cost = db.sum_cost(run["id"])
    return {
        "candidates": run["n_candidates"], "accepted": accepted,
        "accepted_rate": accepted / run["n_candidates"] if run["n_candidates"] else None,
        "mean_mutation_score": mean(scores) if scores else None, "total_llm_cost_usd": cost,
        "cost_per_accepted_usd": cost / accepted if accepted else None,
        "mean_task_runtime_s": mean(times) if times else None,
        "ambiguity_or_disagreement": sum(
            task["status"] == "quarantined" or any(gate["id"] == "G03" and gate["status"] == "fail" for gate in task["gates"])
            for task in tasks),
        "near_duplicates": sum(any(gate["id"] == "G12" and gate["status"] == "fail" for gate in task["gates"]) for task in tasks),
    }
