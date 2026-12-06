from pathlib import PurePosixPath

from . import db
from .ingest import ingest


def draft_tasks(source: str, count: int) -> dict:
    record = db.get_repo(source)
    if record is None:
        repo = ingest(source, inspect_only=True)
        record = db.get_repo(repo.id)
    repo, graph = record
    targets = sorted(
        (node for node in graph.nodes if node.kind == "module" and not _test_file(node.file)),
        key=lambda node: (-node.centrality, node.file),
    )
    if not targets:
        raise ValueError("No supported application source files were found in this checkout.")

    if repo.language != "python":
        blocker = f"The verified pipeline does not support {repo.language} task execution."
    elif repo.status == "ready":
        blocker = "This command did not run the verification gates."
    elif repo.baseline is None:
        blocker = "A passing pytest baseline has not been established."
    else:
        blocker = "The repository's pytest baseline did not pass."

    tasks = []
    for node in targets[:count]:
        symbols = sorted(
            symbol.label for symbol in graph.nodes
            if symbol.file == node.file and symbol.kind in {"function", "class"}
            and not symbol.label.startswith("_")
        )
        target = symbols[0] if symbols else node.file
        tasks.append({
            "title": f"Add regression coverage for {target}",
            "source_file": node.file,
            "target": target,
            "acceptance": [
                "Use deterministic inputs or small local fixtures.",
                "Assert an observable result for a representative input and an edge case.",
                "Document how to run the tests against the pinned checkout.",
            ],
        })
    return {"status": "draft", "repository": repo.source, "base_commit": repo.base_commit,
            "verification_blocker": blocker, "tasks": tasks}


def _test_file(file: str) -> bool:
    path = PurePosixPath(file)
    return (bool({"tests", "test", "__tests__"}.intersection(path.parts))
            or path.stem.startswith("test_") or path.stem.endswith(("_test", ".test", ".spec")))
