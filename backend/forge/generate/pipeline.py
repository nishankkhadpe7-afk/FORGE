import json
import time
from fnmatch import fnmatchcase
from pathlib import Path
from uuid import uuid4

from .. import db
from ..config import data_dir
from ..fake_llm import EXISTING_SYMBOL
from ..gates import check_base, check_spec, verify_reference
from ..graph import python_files
from ..ingest import ingest
from ..llm import ProviderError, fake_mode, generate_json, model_for, model_usage
from .developer import develop
from .prompts import spec_prompt
from .propose import propose
from .spec import TaskSpec
from .tester import visible_selection, write_tests


class ProposalError(ValueError):
    """The run could not obtain a usable shared proposal response."""


def _save_json(path, document):
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _find_repo(key):
    results = [repo for repo in db.repos() if repo.id == key or repo.name == key]
    if Path(key).is_dir():
        return ingest(key)
    if not results and key == "demo-cart":
        bundled = Path(__file__).resolve().parents[3] / "demo_repos" / "demo-cart"
        if bundled.is_dir():
            return ingest(str(bundled))
    if not results:
        raise ValueError(f"Repository not found: {key}")
    return results[-1]


def _context(graph, files, targets, *, required=(), budget=32000):
    node_by_id = {node.id: node for node in graph.nodes}
    anchors = [node.file for node in graph.nodes if node.kind == "module" and node.id in targets]
    neighbours = set()
    for edge in graph.edges:
        source, target = node_by_id[edge.source].file, node_by_id[edge.target].file
        if source in anchors:
            neighbours.add(target)
        if target in anchors:
            neighbours.add(source)
    paths = dict.fromkeys([*required, *anchors, *sorted(neighbours)])
    result = {}
    for path in paths:
        if path not in files:
            continue
        content = files[path]
        size = len(json.dumps({path: content}, ensure_ascii=False).encode("utf-8"))
        if size > budget:
            if path in required:
                raise ValueError(f"Complete editable file exceeds the prompt context budget: {path}")
            continue
        result[path] = content
        budget -= size
    return result


def generate(key, count, *, run_id=None, progress=None):
    repo = _find_repo(key)
    if repo.status != "ready" or repo.language != "python":
        raise ValueError(f"Repository {repo.name} needs a passing Python baseline")
    checkout = data_dir() / "repos" / repo.id
    files = {
        path.relative_to(checkout).as_posix(): path.read_text(encoding="utf-8-sig")
        for path in python_files(checkout)
    }
    graph = db.get_repo(repo.id)[1]
    roots = sorted((node for node in graph.nodes if node.kind == "module" and not node.file.startswith("tests/")),
                   key=lambda node: node.centrality, reverse=True)[:4]
    excerpts = _context(graph, files, {node.id for node in roots}, budget=22000)
    nodes = [node.model_dump() for node in graph.nodes if node.kind == "module" and node.file in excerpts] + [
        node.model_dump() for node in roots if node.file not in excerpts]
    overview = {"nodes": nodes[:50]}
    schema_path = Path(__file__).resolve().parents[3] / "contracts" / "task_spec.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    registered = run_id is not None
    run_id = run_id or uuid4().hex
    run = data_dir() / "runs" / run_id
    run.mkdir(parents=True)
    def emit(*args):
        if progress:
            progress(*args)

    choices = None
    proposal_models = {}
    choice_index = 0
    consecutive_errors = 0
    for index in range(count):
        started = time.monotonic()
        task_id = f"task_{index + 1:03d}"
        if registered:
            task_id = f"{run_id}-{task_id}"
        destination = run / task_id
        metadata = {"task_id": task_id, "run_id": run_id, "repo_id": repo.id, "gates": [],
                    "status": "rejected", "models": dict(proposal_models), "illustrative": fake_mode()}
        with model_usage(metadata["models"]):
            try:
                if choices is None:
                    emit("propose", "started", "Requesting missing feature candidates", task_id)
                    try:
                        for role in ("creator", "developer", "tester"):
                            model_for(role)
                        choices = propose(overview, files, excerpts, task_id=task_id)
                        proposal_models = dict(metadata["models"])
                        if fake_mode():
                            existing = next((choice for choice in choices if choice.symbol == EXISTING_SYMBOL), None)
                            if existing is not None:
                                choices.remove(existing)
                                choices.insert(min(count - 1, len(choices)) if registered else len(choices), existing)
                        emit("propose", "passed", f"{len(choices)} distinct features proposed", task_id)
                    except ProviderError:
                        raise
                    except Exception as error:
                        raise ProposalError(f"Shared proposal failed: {error}") from error
                if choice_index >= len(choices):
                    raise ValueError("No additional distinct missing feature was proposed")
                destination.mkdir()
                candidate = choices[choice_index].model_dump()
                choice_index += 1
                meta_title = {"title": candidate["title"], "category": candidate["category"]}
                metadata.update(meta_title)
                emit("spec", "started", "Generating the feature specification", task_id)
                context = _context(graph, files, {candidate["target_module"]}, budget=28000)
                args = (candidate, context, schema, task_id, repo.base_commit)
                spec = generate_json("creator", spec_prompt(*args), TaskSpec, task_id=task_id)
                if any(not flag.resolved or not flag.resolution.strip() for flag in spec.ambiguity_flags):
                    initial_flags = {flag.id: flag for flag in spec.ambiguity_flags}
                    spec = generate_json("creator", spec_prompt(*args, prior=spec.model_dump()), TaskSpec, task_id=task_id)
                    resulting_ids = {flag.id for flag in spec.ambiguity_flags}
                    spec.ambiguity_flags.extend(
                        flag.model_copy(update={"resolved": False}) for key, flag in initial_flags.items()
                        if key not in resulting_ids
                    )
                spec = spec.model_copy(update={"task_id": task_id, "base_commit": repo.base_commit, "origin": "synthetic"})
                document = spec.model_dump()
                _save_json(destination / "spec.json", document)
                gates = metadata["gates"]
                check_spec(gates, document, schema)
                check_base(gates, checkout, repo.base_commit)
                emit("implement", "started", "Generating the reference patch", task_id)
                targets = {candidate["target_module"], *spec.target_modules, *(symbol.module for symbol in spec.interface.symbols)}
                required = sorted(name for name in files if any(fnmatchcase(name, rule) for rule in spec.constraints.allowed_paths))
                context = _context(graph, files, targets, required=required)
                patch = develop(spec, context, checkout, dropped_edits=metadata.setdefault("dropped_edits", []))
                (destination / "reference.patch").write_text(patch, encoding="utf-8", newline="\n")
                verify_reference(gates, checkout, patch, spec.interface.symbols, destination / "validation" / "reference-import.xml")
                emit("tests", "started", "Generating tests from the specification and original files", task_id)
                tests = write_tests(spec, context)
                metadata["visible_test_selection"] = visible_selection(tests)
                for name, content in tests.items():
                    target = destination / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(content, encoding="utf-8")
                metadata["status"] = "pending"
                emit("tests", "passed", "Visible and hidden test modules written", task_id)
            except ProposalError:
                raise
            except ProviderError as error:
                metadata.update(status="quarantined", reason=f"provider_error: {error}", reason_code="provider_error")
            except Exception as error:
                metadata["reason"] = f"{type(error).__name__}: {error}"
        metadata["generation_runtime_s"] = time.monotonic() - started
        if metadata.get("reason"):
            emit("tests", "failed", metadata["reason"], task_id)
        destination.mkdir(exist_ok=True)
        _save_json(destination / "meta.json", metadata)
        yield destination, metadata
        consecutive_errors = consecutive_errors + 1 if metadata.get("reason_code") == "provider_error" else 0
        if consecutive_errors >= 2:
            break
