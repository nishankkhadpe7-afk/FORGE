import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from .packages import encoded, validate_schema
from .runs import events, run_document, run_row, task_document, task_entries


def record(run_id: str, out: str) -> tuple[Path, Path]:
    row = run_row(run_id)
    if not row:
        raise ValueError("Run does not exist")
    run = run_document(row)
    if run["status"] != "done" or run["counts"]["in_progress"]:
        raise ValueError("A completed run is required")

    document_entries = {
        "run.json": encoded(run),
        "events.jsonl": "".join(json.dumps(event, ensure_ascii=False) + "\n" for event in events(run_id)).encode(),
    }
    for task, meta in task_entries(run_id):
        identifier = meta["task_id"]
        passport = task / "passport.json"
        detail = task_document(task, meta, detail=True)
        if detail["spec"] is None or not passport.is_file():
            raise ValueError(f"Task {identifier} has no specification or passport to record")
        passport_bytes = passport.read_bytes()
        validate_schema(json.loads(passport_bytes), "passport")
        document_entries[f"tasks/{identifier}.json"] = encoded(detail)
        document_entries[f"passports/{identifier}.json"] = passport_bytes

    destination = Path(out).resolve()
    zip_path = destination.with_name(destination.name + ".zip")
    if destination.exists() or zip_path.exists():
        raise ValueError("Choose an unused output folder and ZIP name")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".forge-record-", dir=destination.parent) as temporary:
        staged = Path(temporary) / "bundle"
        archive_path = Path(temporary) / "recorded.zip"
        with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
            for name, data in document_entries.items():
                target = staged / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                archive.writestr(name, data)
        with ZipFile(archive_path) as archive:
            if any(archive.read(name) != data for name, data in document_entries.items()):
                raise ValueError("Replay ZIP failed its byte-for-byte verification")
        staged.rename(destination)
        archive_path.rename(zip_path)
    return destination, zip_path
