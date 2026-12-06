from subprocess import SubprocessError

import typer

from .ingest import ingest as ingest_repo

app = typer.Typer(no_args_is_help=True)


@app.callback()
def main():
    """Generate verified feature-development coding tasks."""


@app.command()
def ingest(source: str):
    """Record a repository's committed state, baseline, and Python graph."""
    try:
        repo = ingest_repo(source)
    except (SubprocessError, OSError, ValueError) as error:
        typer.echo(f"Ingest failed: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(f"{repo.name} ({repo.id}) base commit {repo.base_commit}")
    if repo.language != "python":
        typer.echo(f"Imported for inspection. Task validation for {repo.language} is unavailable.")
        return
    if repo.baseline:
        typer.echo(f"Baseline {repo.baseline.tests_passed}/{repo.baseline.tests_total} passed")
    else:
        typer.echo("Baseline unavailable: pytest returned no test results.", err=True)
    typer.echo(f"Graph: {repo.stats.files} files, {repo.stats.functions} functions, {repo.stats.classes} classes")
    if repo.status != "ready":
        raise typer.Exit(1)


@app.command("check-repo")
def check_repo(source: str):
    """Check the real baseline of a Git URL or local repository."""
    from .config import data_dir
    from .vitest import run_vitest_baseline

    try:
        repo = ingest_repo(source)
    except (SubprocessError, OSError, ValueError) as error:
        typer.echo(f"Import failed: {error}", err=True)
        raise typer.Exit(1) from error

    typer.echo(f"{repo.name} ({repo.language}) at {repo.base_commit}")
    if repo.language == "python":
        if repo.baseline:
            typer.echo(f"pytest: {repo.baseline.tests_passed}/{repo.baseline.tests_total} passed")
        else:
            typer.echo("pytest produced no baseline results.", err=True)
        if repo.status != "ready":
            raise typer.Exit(1)
        return

    result = run_vitest_baseline(data_dir() / "repos" / repo.id)
    passed = sum(case.status == "passed" for case in result.cases)
    typer.echo(f"Vitest: {passed}/{len(result.cases)} passed" if result.cases else "Vitest baseline unavailable.")
    if result.output:
        typer.echo(result.output.strip(), err=not result.passed)
    if not result.passed:
        raise typer.Exit(1)


@app.command()
def gen(repo: str = typer.Option(..., "--repo"), n: int = typer.Option(1, min=1, max=5)):
    """Generate and check synthetic feature tasks."""
    from .generate.pipeline import generate

    rejected = False
    try:
        for path, metadata in generate(repo, n):
            typer.echo(f"{path}: {metadata['status']}")
            if metadata["status"] in {"rejected", "quarantined"}:
                typer.echo(metadata["reason"], err=True)
                rejected = True
    except (ValueError, OSError) as error:
        typer.echo(f"Generation failed: {error}", err=True)
        raise typer.Exit(1) from error
    if rejected:
        raise typer.Exit(1)


@app.command()
def draft(source: str, n: int = typer.Option(3, min=1, max=10)):
    """Draft baseline coverage tasks from a Git URL, local path, or imported repository ID."""
    import json

    from .drafts import draft_tasks

    try:
        document = draft_tasks(source, n)
    except (SubprocessError, OSError, ValueError) as error:
        typer.echo(f"Draft failed: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(json.dumps(document, indent=2))


@app.command()
def models():
    """List available provider models and configured roles."""
    from .llm import PROVIDERS, ModelListingError, fake_mode, list_models, model_family, model_for

    if fake_mode():
        typer.echo("Offline model fixtures enabled")
    for provider in PROVIDERS:
        try:
            available = list_models(provider)
        except ModelListingError as error:
            typer.echo(f"{provider}: listing unavailable ({error})", err=True)
            continue
        except (OSError, ValueError, KeyError) as error:
            typer.echo(f"{provider}: listing unavailable ({type(error).__name__})", err=True)
            continue
        if available is None:
            typer.echo(f"{provider}: {'offline' if fake_mode() else 'key not configured'}")
        else:
            for model in available:
                typer.echo(model)
    roles = {}
    for role in ("creator", "developer", "tester", "solver"):
        try:
            roles[role] = model_for(role)
        except ValueError:
            typer.echo(f"{role}: unset or invalid")
        else:
            typer.echo(f"{role}: {roles[role]}")
    if {"developer", "tester"}.issubset(roles):
        if model_family(roles["developer"]) == model_family(roles["tester"]):
            typer.echo("Warning: developer and tester must use different model families", err=True)


@app.command("verify")
def verify_command(path: str):
    """Run the feature, regression, stub and stability gates."""
    from .verification import resolve_task, verify

    try:
        meta = verify(resolve_task(path))
    except (ValueError, OSError, SubprocessError) as error:
        typer.echo(f"Verification failed: {error}", err=True)
        raise typer.Exit(1) from error
    for gate in meta["gates"]:
        typer.echo(f"{gate['id']}  {gate['status']}  {gate['detail']}")
    if meta["status"] == "quarantined":
        raise typer.Exit(1)


@app.command("mutate")
def mutate_command(path: str):
    """Measure whether feature tests reject changes to the reference."""
    from .mutation import mutate
    from .verification import resolve_task

    try:
        meta = mutate(resolve_task(path))
    except (ValueError, OSError, SubprocessError) as error:
        typer.echo(f"Mutation failed: {error}", err=True)
        raise typer.Exit(1) from error
    gate = next(item for item in meta["gates"] if item["id"] == "G09")
    typer.echo(f"G09  {gate['status']}  {gate['detail']}")
    if gate["status"] != "pass":
        raise typer.Exit(1)


@app.command("run")
def run_command(
    repo: str = typer.Option(..., "--repo", help="Repository name, ID, local path, or HTTP(S) Git URL."),
    n: int = typer.Option(1, min=1, max=10),
    fake: bool | None = typer.Option(None, "--fake/--live", help="Override FORGE_FAKE_LLM for this run."),
):
    """Generate, verify, and package tasks from a repository."""
    from .llm import model_mode
    from .runs import create_run, events, task_entries

    try:
        with model_mode(fake):
            if repo.startswith(("https://", "http://")):
                repo = ingest_repo(repo).id
            run = create_run(repo, n, background=False)
    except (ValueError, OSError, SubprocessError) as error:
        typer.echo(f"Run failed: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(f"Run {run['id']}: {run['status']}")
    if run["status"] == "error":
        failures = events(run["id"])
        if failures and failures[-1]["kind"] == "failed":
            typer.echo(failures[-1]["message"], err=True)
    for _, meta in task_entries(run["id"]):
        failures = ", ".join(gate["id"] for gate in meta["gates"] if gate["status"] == "fail")
        typer.echo(f"{meta['task_id']}: {meta['status']}" + (f" ({failures})" if failures else ""))
    typer.echo(", ".join(f"{key}={value}" for key, value in run["counts"].items()))
    if run["status"] != "done" or not (run["counts"]["validated"] + run["counts"]["independently_verified"]):
        raise typer.Exit(1)


@app.command("validate-package")
def validate_package_command(path: str):
    """Validate a FORGE Task Package ZIP."""
    from .packages import validate_package

    try:
        manifest = validate_package(path)
    except Exception as error:
        typer.echo(f"Invalid package: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(f"Valid FORGE Task Package v{manifest['schema_version']}: {manifest['task_id']}")


@app.command("export")
def export_command(task_id: str, format: str = typer.Option("zip", "--format")):
    """Print the package path or a SWE-bench JSONL row."""
    import json

    from .db import get_repo
    from .packages import swebench
    from .runs import find_task, task_document

    entry = find_task(task_id)
    if not entry or entry[1]["status"] not in {"independently_verified", "validated"}:
        typer.echo("A validated task is required", err=True)
        raise typer.Exit(1)
    task, meta = entry
    if format == "swebench":
        typer.echo(json.dumps(swebench(task, task_document(task, meta, detail=True), get_repo(meta["repo_id"])[0], meta)))
    elif format == "zip":
        typer.echo(task / f"{task_id}.zip")
    else:
        typer.echo("Choose zip or swebench", err=True)
        raise typer.Exit(1)


@app.command("record")
def record_command(run_id: str, out: str = typer.Option("recorded-run", "--out")):
    """Record a completed run for offline replay."""
    from .recording import record

    try:
        folder, archive = record(run_id, out)
    except (ValueError, OSError) as error:
        typer.echo(f"Recording failed: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(f"Replay folder: {folder}")
    typer.echo(f"Replay ZIP: {archive}")


@app.command("calibrate")
def calibrate_command():
    """Evaluate difficulty features against measured solver outcomes."""
    from .calibration import calibrate

    typer.echo(calibrate())


@app.command("doctor")
def doctor_command():
    """Probe each configured completion model and the embedding model."""
    import os

    from .llm import fake_mode, probe_role, redact_secrets, replacement_hint

    if fake_mode():
        typer.echo("Fake mode enabled. Live provider checks skipped.")
        return
    failed = False
    for role in ("creator", "developer", "tester", "solver", "embed"):
        if not os.getenv(f"FORGE_MODEL_{role.upper()}"):
            typer.echo(f"{role}: SKIP (not configured)")
            continue
        try:
            model = probe_role(role)
        except Exception as error:
            failed = True
            message = redact_secrets(str(error))
            typer.echo(f"{role}: FAIL {message[:360]}", err=True)
            hint = replacement_hint(message)
            if hint:
                typer.echo(f"  suggested: {hint}", err=True)
        else:
            typer.echo(f"{role}: OK {model}")
    if failed:
        raise typer.Exit(1)


@app.command("solve")
def solve_command(
    task_id: str,
    fake: bool | None = typer.Option(None, "--fake/--live", help="Override FORGE_FAKE_LLM for this attempt."),
    reuse_saved: bool = typer.Option(False, "--reuse-saved", help="Grade the most recent saved response without calling a provider."),
):
    """Run only the blind solver for a validated task."""
    from .regrade import regrade

    try:
        meta, message = regrade(task_id, fake=fake, reuse_saved=reuse_saved)
    except (OSError, ValueError, SubprocessError) as error:
        typer.echo(f"Solve failed: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(f"{task_id}: {meta['status']}")
    typer.echo(message)
    if meta["independent_verification"]["status"] in {"failed", "not_run"}:
        raise typer.Exit(1)


@app.command("baseline")
def baseline_command(
    repo: str = typer.Option(..., "--repo"),
    n: int = typer.Option(5, min=1, max=10),
    forge_run: str | None = typer.Option(None, "--forge-run", help="FORGE run id to compare against."),
    fake: bool | None = typer.Option(None, "--fake/--live", help="Override FORGE_FAKE_LLM for this run."),
):
    """Judge one-shot (single prompt, single model) tasks with FORGE's own gates."""
    from .baseline import render_markdown, run_baseline
    from .llm import model_mode

    try:
        with model_mode(fake):
            report = run_baseline(repo, n, forge_run=forge_run)
    except (ValueError, OSError, SubprocessError) as error:
        typer.echo(f"Baseline failed: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(render_markdown(report))
    typer.echo(f"Report: {report['report_path']}")


if __name__ == "__main__":
    app()
