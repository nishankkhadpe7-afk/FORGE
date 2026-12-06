import ast
import hashlib
import json
import platform
import xml.etree.ElementTree as ET
from importlib.metadata import version
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile

from jsonschema import Draft202012Validator

from .verification import result_gate


CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"
VALIDATION_DEFAULTS = {
    "baseline_feature_tests_failed": None, "baseline_failure_kind": None,
    "reference_feature_pass": None, "reference_regression_pass": None,
    "regression_tests_total": None, "feature_tests_total": None, "requirement_coverage": {},
    "repeat_runs": 0, "inconsistent_runs": None,
}


def validate_schema(payload, name):
    schema = json.loads((CONTRACTS / f"{name}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(payload)


def encoded(document):
    return (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def spec_markdown(spec):
    parts = [f"# {spec['title']}", spec["summary"], "## Interface"]
    parts.extend(f"- `{item['module']}.{item['signature']}`" for item in spec["interface"]["symbols"])
    parts.append("## Requirements")
    parts.extend(f"- **{item['id']}** {item['behavior']} Example: {item['acceptance']}" for item in spec["requirements"])
    parts.append("## Constraints")
    for key, value in spec["constraints"].items():
        parts.append(f"- {key.replace('_', ' ')}: {value}")
    return "\n\n".join(parts) + "\n"


def passport(task, meta, spec, repo, created_at):
    tests = {visibility: sorted((task / "tests" / visibility).glob("*.py")) for visibility in ("visible", "hidden")}
    def test_hash(visibility):
        return digest(b"".join(path.read_bytes() for path in tests[visibility])) if tests[visibility] else None

    status = meta["status"] if meta["status"] in {"validated", "independently_verified", "rejected", "quarantined"} else "rejected"
    independent = meta.get("independent_verification", {"status": "not_run"})
    verification_level = "none"
    if status == "independently_verified":
        verification_level = "independently_verified"
    elif status == "validated":
        verification_level = "limited_independence" if independent["status"] == "limited_independence" else "validated"
    reference = task / "reference.patch"
    document = {
        "schema_version": "1.0", "task_id": spec["task_id"], "illustrative": meta.get("illustrative", False),
        "status": status, "verification_level": verification_level,
        "origin": spec["origin"], "repository": {"name": repo.name, "base_commit": spec["base_commit"], "source": repo.source},
        "specification": {"version": 1, "requirement_count": len(spec["requirements"]),
                          "interface_symbols": len(spec["interface"]["symbols"]),
                          "unresolved_ambiguity_flags": sum(not flag["resolved"] for flag in spec["ambiguity_flags"])},
        "gates": meta["gates"],
        "validation": VALIDATION_DEFAULTS | meta.get("validation", {}),
        "mutation": meta.get("mutation", {"eligible": 0, "killed": 0, "survived": 0, "invalid": 0, "score": None}),
        "independent_verification": independent,
        "models": meta.get("models", {}),
        "quality": meta.get("quality", {}),
        "history": {"reject_reasons": meta.get("reject_reasons", []), "runtime_s": meta.get("runtime_s", 0),
                    "llm_cost_usd": meta.get("llm_cost_usd", 0),
                    "strengthening_rounds": meta.get("strengthening_rounds", 0),
                    "mutation_score_before_strengthening": meta.get("mutation_score_before_strengthening"),
                    "mutation_score_after_strengthening": meta.get("mutation_score_after_strengthening"),
                    "dropped_edits": meta.get("dropped_edits", []),
                    "visible_test_selection": meta.get("visible_test_selection", [])},
        "integrity": {"spec_sha256": digest((task / "spec.json").read_bytes()),
                      "reference_sha256": digest(reference.read_bytes()) if reference.is_file() else None,
                      "visible_tests_sha256": test_hash("visible"), "hidden_tests_sha256": test_hash("hidden")},
        "environment": {"isolation": meta.get("environment", {}).get("isolation", "none"), "python": platform.python_version()},
        "created_at": created_at,
    }
    validate_schema(document, "passport")
    return document


def _archive(path, task, spec, document, repo, checkout, regression):
    files = {
        "public/spec.md": spec_markdown(spec).encode(),
        "public/spec.json": (task / "spec.json").read_bytes(),
        "sealed/reference.patch": (task / "reference.patch").read_bytes(),
        "sealed/regression.txt": ("python -m pytest -q\n" + "\n".join(regression) + "\n").encode(),
        "sealed/passport.json": encoded(document),
        "README.md": (
            "# Reproduce grading\n\nUse a clean checkout with its test dependencies installed.\n\n"
            "1. Run `git checkout " + spec["base_commit"] + "` from the repository root.\n"
            "2. Run `git apply \"PATH_TO_EXTRACTED_PACKAGE/sealed/reference.patch\"`, substituting the package path.\n"
            "3. Run `python -m pytest -q` to check the existing regression suite.\n"
            "4. Copy the package's `public/tests/visible` and `sealed/tests/hidden` folders into the checkout's `tests` directory.\n"
            "5. Run `python -m pytest -q tests/visible tests/hidden` to check the generated feature tests.\n"
        ).encode(),
    }
    pytest_lock = f"pytest=={version('pytest')}\n"
    source_lock = checkout / "uv.lock"
    source_project = checkout / "pyproject.toml"
    if source_lock.is_file() and source_project.is_file():
        files["environment/uv.lock"] = source_lock.read_bytes()
        files["environment/pyproject.toml"] = source_project.read_bytes()
        installation = "RUN pip install uv\nCOPY pyproject.toml uv.lock ./\nRUN uv sync --locked --no-install-project"
    else:
        files["environment/requirements.lock"] = pytest_lock.encode()
        installation = "COPY requirements.lock .\nRUN pip install -r requirements.lock"
    files["environment/Dockerfile"] = f"FROM python:{platform.python_version()}-slim\nWORKDIR /app\n{installation}\n".encode()
    for visibility, section in (("visible", "public"), ("hidden", "sealed")):
        for source in sorted((task / "tests" / visibility).glob("*.py")):
            files[f"{section}/tests/{visibility}/{source.name}"] = source.read_bytes()
    for source in sorted((task / "validation").glob("*.xml")):
        files[f"sealed/validation/{source.name}"] = source.read_bytes()
    manifest = {
        "schema_version": "1.0", "task_id": spec["task_id"], "repo_name": repo.name,
        "base_commit": spec["base_commit"], "origin": spec["origin"], "created_at": document["created_at"],
        "files": {name: digest(data) for name, data in files.items()},
    }
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        for name, data in {**files, "manifest.json": encoded(manifest)}.items():
            archive.writestr(f"{spec['task_id']}/{name}", data)


def validate_package(path):
    with ZipFile(path) as archive:
        names = archive.namelist()
        roots = [name for name in names if name.count("/") == 1 and name.endswith("/manifest.json")]
        if len(roots) != 1 or len(set(names)) != len(names):
            raise ValueError("Package must have one manifest and unique members")
        root = roots[0].split("/")[0]
        if not root or root in {".", ".."}:
            raise ValueError("Invalid package root")
        manifest = json.loads(archive.read(roots[0]))
        if set(manifest) != {"schema_version", "task_id", "repo_name", "base_commit", "origin", "created_at", "files"}:
            raise ValueError("Invalid manifest fields")
        if manifest["schema_version"] != "1.0" or manifest["task_id"] != root:
            raise ValueError("Package version or identity mismatch")
        files = manifest["files"]
        if set(names) != {roots[0], *(f"{root}/{name}" for name in files)}:
            raise ValueError("Manifest does not account for every member")
        required = {"public/spec.md", "public/spec.json", "sealed/reference.patch", "sealed/regression.txt",
                    "sealed/passport.json", "environment/Dockerfile", "README.md"}
        locks = {"environment/requirements.lock"} if "environment/requirements.lock" in files else {
            "environment/pyproject.toml", "environment/uv.lock"}
        if not (required | locks).issubset(files):
            raise ValueError("Missing required package members")
        tests = {"visible": [], "hidden": []}
        evidence = []
        for name, checksum in files.items():
            relative = PurePosixPath(name)
            if relative.is_absolute() or ".." in relative.parts or "\\" in name:
                raise ValueError(f"Invalid member path: {name}")
            data = archive.read(f"{root}/{name}")
            if digest(data) != checksum:
                raise ValueError(f"Hash mismatch: {name}")
            if name in required | locks:
                if not data:
                    raise ValueError(f"Empty required member: {name}")
            elif relative.parent.as_posix() in {"public/tests/visible", "sealed/tests/hidden"} and relative.suffix == ".py":
                tests[relative.parent.name].append(data)
            elif relative.parent.as_posix() == "sealed/validation" and relative.suffix == ".xml":
                ET.fromstring(data)
                evidence.append(relative.name)
            else:
                raise ValueError(f"Unexpected package member: {name}")
        count = sum(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")
                    for source in tests["visible"] for node in ast.parse(source).body)
        if not 1 <= count <= 2 or not tests["hidden"] or not evidence:
            raise ValueError("Missing test evidence or more than two visible examples")
        spec = json.loads(archive.read(f"{root}/public/spec.json"))
        document = json.loads(archive.read(f"{root}/sealed/passport.json"))
        validate_schema(spec, "task_spec")
        validate_schema(document, "passport")
        if any(spec[field] != manifest[field] for field in ("task_id", "base_commit", "origin")):
            raise ValueError("Spec identity does not match the manifest")
        if (document["task_id"], document["origin"], document["repository"]["base_commit"],
            document["repository"]["name"], document["created_at"]) != (
                root, manifest["origin"], manifest["base_commit"], manifest["repo_name"], manifest["created_at"]):
            raise ValueError("Passport identity does not match the manifest")
        expected_integrity = {
            "spec_sha256": files["public/spec.json"], "reference_sha256": files["sealed/reference.patch"],
            **{f"{kind}_tests_sha256": digest(b"".join(sources)) for kind, sources in tests.items()},
        }
        if document["integrity"] != expected_integrity:
            raise ValueError("Passport integrity hashes do not match the package")
    return manifest


def package(task, meta, spec, repo, checkout, created_at):
    destination = task / f"{spec['task_id']}.zip"
    provisional = task / "package.tmp"
    try:
        draft = passport(task, meta, spec, repo, created_at)
        _archive(provisional, task, spec, draft, repo, checkout, meta["regression"])
        validate_package(provisional)
        result_gate(meta, "G13", True, "Package layout, schemas and hashes verified")
        meta["status"] = (
            "independently_verified" if meta.get("independent_verification", {}).get("status") == "passed" else "validated"
        )
        final = passport(task, meta, spec, repo, created_at)
        _archive(provisional, task, spec, final, repo, checkout, meta["regression"])
        validate_package(provisional)
        provisional.replace(destination)
        return final
    finally:
        provisional.unlink(missing_ok=True)


def refresh_package(task, meta, spec, repo, checkout, created_at):
    """Rebuild an existing accepted package without changing its gate results."""
    if not any(gate["id"] == "G13" and gate["status"] == "pass" for gate in meta["gates"]):
        raise ValueError("The existing task package has not passed G13")
    document = passport(task, meta, spec, repo, created_at)
    destination = task / f"{spec['task_id']}.zip"
    _archive(destination, task, spec, document, repo, checkout, meta["regression"])
    validate_package(destination)
    return document


def pytest_id(name, root):
    """Turn a JUnit id (`tests.test_cart.TestX::test_y[1]`) into a pytest node id (`tests/test_cart.py::TestX::test_y[1]`).

    SWE-bench style harnesses select tests by node id; JUnit classnames use dots and omit `.py`.
    Falls back to the original string when no matching file exists under `root`.
    """
    classname, separator, test = name.partition("::")
    parts = classname.split(".")
    for end in range(len(parts), 0, -1):
        candidate = "/".join(parts[:end]) + ".py"
        if (root / candidate).is_file():
            return "::".join([candidate, *parts[end:], test]) if separator else candidate
    return name


def swebench(task, detail, repo, meta):
    from .config import data_dir
    from .patches import unified_patch

    hidden = {path.relative_to(task).as_posix(): path.read_text(encoding="utf-8")
              for path in (task / "tests" / "hidden").glob("*.py")}
    checkout = data_dir() / "repos" / repo.id
    return {"instance_id": detail["id"], "repo": repo.name, "base_commit": detail["spec"]["base_commit"],
            "problem_statement": spec_markdown(detail["spec"]), "patch": (task / "reference.patch").read_text(encoding="utf-8"),
            "test_patch": unified_patch(task.parent, hidden),
            "FAIL_TO_PASS": [pytest_id(name, task) for name in meta["hidden_features"]],
            "PASS_TO_PASS": [pytest_id(name, checkout) for name in meta["regression"]]}
