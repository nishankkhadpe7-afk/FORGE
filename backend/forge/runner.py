import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Literal

from pydantic import BaseModel, Field

from .python_layout import import_roots


class TestCase(BaseModel):
    name: str
    status: Literal["passed", "failed", "error", "skipped"]
    detail: str = ""


class TestResult(BaseModel):
    cases: list[TestCase]
    duration_s: float
    isolation: Literal["docker", "none"]
    failure_kind: Literal["assertion", "import_or_attribute", "infra_error"] | None = None
    output: str = ""
    line_coverage: dict[str, list[str]] = Field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return self.failure_kind is None and any(case.status == "passed" for case in self.cases)



def safe_path(root: Path, name: str) -> Path:
    # Resolve the root first so Windows path comparisons are consistent.
    root = root.resolve()
    path = PurePosixPath(name)

    # Reject absolute paths, Windows drives, traversal and backslashes.
    if (
        path.is_absolute()
        or PureWindowsPath(name).drive
        or ".." in path.parts
        or "\\" in name
    ):
        raise ValueError(f"Invalid relative path: {name}")

    # Resolve the target and ensure it stays inside the repository.
    target = (root / path).resolve()

    if (
        target == root
        or not target.is_relative_to(root)
        or ".git" in path.parts
    ):
        raise ValueError(f"Invalid relative path: {name}")

    return target



@lru_cache
def docker_available() -> bool:
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@lru_cache
def _image_available(image: str) -> bool:
    try:
        return subprocess.run(["docker", "image", "inspect", image], capture_output=True,
                              timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _read_cases(report: Path) -> list[TestCase]:
    cases = []
    for case in ET.parse(report).iter("testcase"):
        outcome = next((child for child in case if child.tag in {"failure", "error", "skipped"}), None)
        status = "passed" if outcome is None else {"failure": "failed", "error": "error", "skipped": "skipped"}[outcome.tag]
        detail = "" if outcome is None else outcome.get("message", "") + "\n" + (outcome.text or "")
        cases.append(TestCase(name=f"{case.get('classname', '')}::{case.get('name', '')}", status=status, detail=detail))
    return cases


def run_tests(repo_dir, patch=None, extra_tests=None, select=None, timeout=120, *, contract_symbols=(), report_path=None, followup_patch=None, coverage_lines=()) -> TestResult:
    started = time.monotonic()
    image = os.getenv("FORGE_DOCKER_IMAGE", "forge-pytest:py311")
    isolation = "docker" if docker_available() and _image_available(image) else "none"
    with tempfile.TemporaryDirectory(prefix="forge-tests-") as temp:
        workspace = Path(temp)
        checkout = workspace / "repo"
        try:
            shutil.copytree(repo_dir, checkout, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache"))
            if patch:
                subprocess.run(
        ["git", "apply", "--ignore-whitespace", "--whitespace=nowarn", "-"],
        cwd=checkout,
        input=patch.encode("utf-8"),
        capture_output=True,
        check=True,
        timeout=timeout,
    )
            if followup_patch:
                subprocess.run(
        ["git", "apply", "--ignore-whitespace", "--whitespace=nowarn", "-"],
        cwd=checkout,
        input=followup_patch.encode("utf-8"),
        capture_output=True,
        check=True,
        timeout=timeout,
    )
            for name, content in (extra_tests or {}).items():
                target = safe_path(checkout, name)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            selection = [select] if isinstance(select, str) else list(select or [])
            if any(item.startswith("-") for item in selection):
                raise ValueError("Test selection must contain paths or test node IDs")
            report = checkout / ".forge-results.xml"
            args = ["python", "-m", "pytest", "-q", "--junitxml=.forge-results.xml"]
            traced = checkout / ".forge-coverage-result.json"
            if coverage_lines:
                plugin = checkout / "forge_coverage_probe.py"
                arguments = checkout / ".forge-coverage-input.json"
                if any(path.exists() for path in (plugin, arguments, traced)):
                    raise ValueError("Repository already contains a Forge coverage probe path")
                shutil.copyfile(Path(__file__).with_name("coverage_probe.py"), plugin)
                arguments.write_text(json.dumps(sorted(set(coverage_lines))), encoding="utf-8")
                args += ["-p", "forge_coverage_probe"]
            args += selection
            env = os.environ.copy()
            for key in list(env):
                if key.endswith(("_API_KEY", "_TOKEN", "_SECRET")) or key.startswith(("PYTEST_", "PYTHONPATH")):
                    env.pop(key)
            env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
            roots = import_roots(checkout)
            env["PYTHONPATH"] = os.pathsep.join(str(checkout / root) for root in roots)
            if isolation == "docker":
                container = f"forge-{workspace.name}"
                pythonpath = ":".join(str(PurePosixPath("/repo") / root) for root in roots)
                args = [
                    "docker", "run", "--rm", "--name", container, "--network", "none",
                    "--mount", f"type=bind,source={checkout},target=/repo",
                    "-e", "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1", "-e", f"PYTHONPATH={pythonpath}",
                    "-w", "/repo", image, *args,
                ]
            else:
                interpreter = Path(os.getenv("FORGE_PYTEST_PYTHON") or sys.executable)
                if not interpreter.is_absolute() or not interpreter.is_file():
                    raise ValueError("FORGE_PYTEST_PYTHON must point to an existing absolute Python executable")
                args[0] = str(interpreter)
            try:
                result = subprocess.run(args, cwd=checkout, env=env, capture_output=True, text=True,
                                        encoding="utf-8", errors="replace", timeout=timeout)
            except subprocess.TimeoutExpired:
                if isolation == "docker":
                    subprocess.run(["docker", "rm", "-f", container], capture_output=True, timeout=10)
                raise
            if report_path is not None and report.is_file():
                report_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(report, report_path)
            output = result.stdout + result.stderr
            if not report.is_file():
                return TestResult(cases=[], failure_kind="infra_error",
                                  output=output or f"pytest exited {result.returncode} without a test report",
                                  isolation=isolation, duration_s=time.monotonic() - started)
            cases = _read_cases(report)
            coverage = json.loads(traced.read_bytes()) if coverage_lines and traced.is_file() else {}
        except (OSError, subprocess.SubprocessError, ET.ParseError, ValueError) as error:
            detail = getattr(error, "stderr", None)
            if isinstance(detail, bytes):
                detail = detail.decode("utf-8", errors="replace")
            return TestResult(cases=[], failure_kind="infra_error", output=detail or str(error),
                              isolation=isolation, duration_s=time.monotonic() - started)

    failures = [case for case in cases if case.status in {"failed", "error"}]
    kind = None
    
    if result.returncode:
        kinds = set()
        for case in failures:
            detail = case.detail

            if case.status == "failed":
                # A collected test that fails is an assertion failure.
                kinds.add("assertion")

            elif any(
                marker in detail
                for marker in (
                    "ImportError",
                    "ModuleNotFoundError",
                    "AttributeError",
                )
            ):
                matched = any(
                    f"'{symbol}'" in detail or f'"{symbol}"' in detail
                    for symbol in contract_symbols
                )
                kinds.add(
                    "import_or_attribute" if matched else "infra_error"
                )

            else:
                kinds.add("infra_error")

        if result.returncode not in {1, 2} or not kinds or "infra_error" in kinds:
            kind = "infra_error"
        else:
            kind = "import_or_attribute" if "import_or_attribute" in kinds else "assertion"
    return TestResult(cases=cases, failure_kind=kind, output=output,
                      isolation=isolation, duration_s=time.monotonic() - started, line_coverage=coverage)
