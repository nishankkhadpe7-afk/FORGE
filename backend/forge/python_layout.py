import os
import tomllib
from pathlib import Path, PurePosixPath, PureWindowsPath


def import_roots(repo: Path) -> tuple[str, ...]:
    """Resolve repository-relative Python source roots without running build code."""
    candidates = os.getenv("FORGE_PYTHON_IMPORT_PATHS", "").split(",")
    project = repo / "pyproject.toml"
    if project.is_file() and not project.is_symlink():
        try:
            with project.open("rb") as file:
                setuptools = tomllib.load(file).get("tool", {}).get("setuptools", {})
            package_dir = setuptools.get("package-dir", {}).get("")
            if isinstance(package_dir, str):
                candidates.append(package_dir)
            discovery = setuptools.get("packages", {})
            if isinstance(discovery, dict):
                where = discovery.get("find", {}).get("where", [])
                if isinstance(where, list):
                    candidates.extend(path for path in where if isinstance(path, str))
        except (OSError, ValueError, AttributeError):
            # A project's pytest startup will report malformed configuration.
            pass

    candidates.append("src")
    root = repo.resolve()
    roots = {".": None}
    for candidate in candidates:
        candidate = candidate.strip()
        if not candidate:
            continue
        path = PurePosixPath(candidate)
        if PureWindowsPath(candidate).anchor or path.is_absolute() or ".." in path.parts or "\\" in candidate:
            continue
        # Both runners encode PYTHONPATH as a path list.
        if ":" in candidate or ";" in candidate:
            continue
        target = root / path
        if target.is_dir() and target.resolve().is_relative_to(root):
            roots[path.as_posix()] = None
    return tuple(roots)
