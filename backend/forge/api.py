import asyncio
import json
from typing import Literal

from subprocess import SubprocessError

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from . import db, runs
from .ingest import CloneUnavailable, UnsupportedRepository, ingest
from .models import Repo, RepoGraph

app = FastAPI(title="FORGE")
app.add_middleware(CORSMiddleware, allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
                   allow_methods=["GET", "POST"], allow_headers=["*"])


class RepoSource(BaseModel):
    source: str = Field(min_length=1)
    name: str | None = None


def error(status, code, message):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return error(422, "invalid_request", "Request parameters or body are invalid")


@app.post("/api/repos", response_model=Repo, status_code=201)
def create_repo(body: RepoSource):
    try:
        return ingest(body.source, body.name)
    except CloneUnavailable as exc:
        return error(503, "clone_unavailable", str(exc))
    except UnsupportedRepository as exc:
        return error(422, "unsupported_repository", str(exc))
    except (SubprocessError, OSError, ValueError):
        return error(400, "ingest_failed", "Could not ingest the repository")


@app.get("/api/repos", response_model=list[Repo])
def list_repos():
    return db.repos()


@app.get("/api/repos/{repo_id}", response_model=Repo)
def repo_detail(repo_id: str):
    repo = db.get_repo(repo_id)
    return repo[0] if repo else error(404, "repo_not_found", "Repository does not exist")


@app.get("/api/repos/{repo_id}/graph", response_model=RepoGraph)
def repo_graph(repo_id: str):
    repo = db.get_repo(repo_id)
    return repo[1] if repo else error(404, "repo_not_found", "Repository does not exist")


class RunRequest(BaseModel):
    repo_id: str = Field(min_length=1)
    n_candidates: int = Field(ge=1, le=10)
    origin: Literal["synthetic", "historical", "mixed"]


@app.post("/api/runs", status_code=202)
def start_run(body: RunRequest):
    if db.get_repo(body.repo_id) is None:
        return error(404, "repo_not_found", "Repository does not exist")
    try:
        return runs.create_run(body.repo_id, body.n_candidates, body.origin)
    except ValueError as exc:
        return error(422, "run_unavailable", str(exc))


@app.get("/api/runs")
def list_runs(repo_id: str | None = None):
    return runs.list_runs(repo_id)


@app.get("/api/runs/{run_id}")
def run_detail(run_id: str):
    row = runs.run_row(run_id)
    return runs.run_document(row) if row else error(404, "run_not_found", "Run does not exist")


@app.get("/api/runs/{run_id}/metrics")
def run_metrics(run_id: str):
    row = runs.run_row(run_id)
    return runs.metrics(runs.run_document(row)) if row else error(404, "run_not_found", "Run does not exist")


@app.get("/api/runs/{run_id}/events")
async def stream_events(run_id: str, request: Request, after_seq: int = Query(0, ge=0)):
    if not await asyncio.to_thread(runs.run_row, run_id):
        return error(404, "run_not_found", "Run does not exist")

    async def stream():
        cursor = after_seq
        idle = 0
        while not await request.is_disconnected():
            row = await asyncio.to_thread(runs.run_row, run_id)
            batch = await asyncio.to_thread(runs.events, run_id, cursor)
            for event in batch:
                cursor = event["seq"]
                yield f"event: forge\ndata: {json.dumps(event)}\n\n"
            if row[4] in {"done", "error"}:
                break
            idle = 0 if batch else idle + 1
            if idle >= 50:
                idle = 0
                yield ": keep-alive\n\n"
            await asyncio.sleep(0.25)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/tasks")
def list_tasks(run_id: str | None = None):
    rows = runs.list_runs() if run_id is None else [{"id": run_id}] if runs.run_row(run_id) else []
    return [runs.task_document(task, meta) for row in rows for task, meta in runs.task_entries(row["id"])]


@app.get("/api/tasks/{task_id}")
def task_detail(task_id: str, reveal: bool = False):
    entry = runs.find_task(task_id)
    if not entry:
        return error(404, "task_not_found", "Task does not exist")
    if not (entry[0] / "spec.json").is_file():
        return error(409, "spec_unavailable", entry[1].get("reason", "Task specification is unavailable"))
    return runs.task_document(*entry, detail=True, reveal=reveal)


@app.get("/api/tasks/{task_id}/passport")
def task_passport(task_id: str):
    entry = runs.find_task(task_id)
    path = entry[0] / "passport.json" if entry else None
    if not path or not path.is_file():
        return error(404, "passport_not_found", "Passport is unavailable")
    return JSONResponse(json.loads(path.read_text(encoding="utf-8")))


@app.get("/api/tasks/{task_id}/export")
def task_export(task_id: str):
    entry = runs.find_task(task_id)
    path = entry[0] / f"{task_id}.zip" if entry else None
    if not path or not path.is_file() or entry[1]["status"] not in {"validated", "independently_verified"}:
        return error(404, "export_not_found", "Task package is unavailable")
    return FileResponse(path, media_type="application/zip", filename=path.name)
