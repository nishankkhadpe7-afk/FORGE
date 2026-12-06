import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import uuid4
from xml.etree.ElementTree import ParseError

from .runner import TestResult, _read_cases, docker_available


def run_vitest_baseline(repo: Path) -> TestResult:
    """Run the locked Vitest suite in a disposable Node container."""
    started = time.monotonic()

    def failure(message):
        return TestResult(cases=[], isolation="docker", failure_kind="infra_error",
                          duration_s=time.monotonic() - started, output=message)

    lockfile = repo / "package-lock.json"
    try:
        manifest = json.loads((repo / "package.json").read_bytes())
        dependencies = manifest.get("devDependencies", {}) | manifest.get("dependencies", {})
    except (OSError, ValueError, TypeError, AttributeError):
        return failure("The repository needs a readable package.json.")
    if "vitest" not in dependencies or not lockfile.is_file():
        return failure("The repository needs Vitest and a committed npm lockfile at its root.")
    if not docker_available():
        return failure("Docker is unavailable. Start the Linux Docker engine to run the Vitest baseline.")

    with tempfile.TemporaryDirectory(prefix="forge-node-") as workspace:
        checkout = Path(workspace) / "repo"
        report = checkout / ".forge-vitest-results.xml"
        dependency_volume = f"forge-vt-deps-{uuid4().hex}"
        stage = "Preparing the checkout"
        container_started = False
        try:
            shutil.copytree(repo, checkout, symlinks=True, ignore=shutil.ignore_patterns(
                ".git", "node_modules", ".npmrc", ".env", ".env.*",
            ))
            if report.exists() or report.is_symlink():
                return failure("The repository already uses the FORGE Vitest report path.")
            stage = "Installing npm dependencies"
            container_started = True
            install = _container(checkout, [
                "npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund",
                "--fetch-retries=1", "--fetch-retry-mintimeout=1000",
                "--fetch-retry-maxtimeout=2000", "--fetch-timeout=15000",
            ], network="bridge", timeout=180, dependency_volume=dependency_volume)
            if install.returncode:
                return failure("npm ci failed.\n" + install.stdout + install.stderr)
            stage = "Running Vitest"
            result = _container(checkout, [
                "node", "node_modules/vitest/vitest.mjs", "run",
                "--reporter=junit", "--outputFile=.forge-vitest-results.xml",
            ], network="none", timeout=120, dependency_volume=dependency_volume)
            output = result.stdout + result.stderr
            if not report.is_file() or report.is_symlink():
                return failure("Vitest produced no test report.\n" + output)
            cases = _read_cases(report)
        except subprocess.TimeoutExpired as exc:
            output = b"\n".join(part for part in (exc.stdout, exc.stderr) if part)
            detail = output.decode("utf-8", errors="replace").strip()
            return failure(f"{stage} timed out after {exc.timeout} seconds.\n{detail}".strip())
        except (OSError, subprocess.SubprocessError, ParseError) as exc:
            return failure(str(exc))
        finally:
            if container_started:
                _remove_docker_resource("volume", "rm", dependency_volume)

    kind = None
    if not cases or result.returncode or any(case.status in {"failed", "error"} for case in cases):
        kind = "assertion" if any(case.status == "failed" for case in cases) else "infra_error"
    return TestResult(cases=cases, isolation="docker", failure_kind=kind,
                      duration_s=time.monotonic() - started, output=output)


def _container(checkout: Path, command: list[str], *, network: str, timeout: int,
               dependency_volume: str):
    name = f"forge-node-{uuid4().hex}"
    try:
        return subprocess.run([
            "docker", "run", "--rm", "--name", name, "--network", network,
            "--mount", f"type=bind,source={checkout},target=/repo",
            "--mount", f"type=volume,source={dependency_volume},target=/repo/node_modules,volume-nocopy",
            "-w", "/repo", "node:22-bookworm-slim", *command,
        ], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        _remove_docker_resource("rm", "-f", name)
        raise


def _remove_docker_resource(*args: str):
    try:
        subprocess.run(["docker", *args], capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        pass
