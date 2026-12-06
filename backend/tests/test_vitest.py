from subprocess import CompletedProcess, TimeoutExpired
from types import SimpleNamespace

from typer.testing import CliRunner

from forge import cli, runs
from forge import vitest


def test_vitest_uses_lockfile_and_reads_real_test_counts(tmp_path, monkeypatch):
    (tmp_path / "package.json").write_text('{"devDependencies":{"vitest":"3.2.7"}}', encoding="utf-8")
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(vitest, "docker_available", lambda: True)
    calls = []

    def execute(checkout, command, *, network, timeout, dependency_volume):
        calls.append((command, network, dependency_volume))
        if command[0] == "node":
            (checkout / ".forge-vitest-results.xml").write_text(
                '<testsuites><testsuite><testcase classname="example" name="passes" />'
                '<testcase classname="example" name="skipped"><skipped /></testcase></testsuite></testsuites>',
                encoding="utf-8",
            )
        return CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(vitest, "_container", execute)
    removed = []
    monkeypatch.setattr(vitest, "_remove_docker_resource", lambda *args: removed.append(args))

    result = vitest.run_vitest_baseline(tmp_path)

    assert result.passed
    assert [case.status for case in result.cases] == ["passed", "skipped"]
    assert calls[0][0][:3] == ["npm", "ci", "--ignore-scripts"]
    assert "--fetch-timeout=15000" in calls[0][0]
    assert calls[1][1] == "none"
    assert calls[0][2] == calls[1][2]
    assert removed == [("volume", "rm", calls[0][2])]
    assert not (tmp_path / ".forge-vitest-results.xml").exists()


def test_vitest_reports_an_unavailable_docker_engine(tmp_path, monkeypatch):
    (tmp_path / "package.json").write_text('{"devDependencies":{"vitest":"3.2.7"}}', encoding="utf-8")
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(vitest, "docker_available", lambda: False)

    result = vitest.run_vitest_baseline(tmp_path)

    assert not result.passed
    assert "Docker is unavailable" in result.output


def test_install_timeout_preserves_registry_error_and_cleans_up(tmp_path, monkeypatch):
    (tmp_path / "package.json").write_text('{"devDependencies":{"vitest":"3.2.7"}}', encoding="utf-8")
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(vitest, "docker_available", lambda: True)
    removed = []
    monkeypatch.setattr(vitest, "_remove_docker_resource", lambda *args: removed.append(args))

    def timeout(checkout, command, *, network, timeout, dependency_volume):
        assert command[:2] == ["npm", "ci"]
        raise TimeoutExpired(command, timeout, stderr=b"registry connection failed")

    monkeypatch.setattr(vitest, "_container", timeout)

    result = vitest.run_vitest_baseline(tmp_path)

    assert not result.passed
    assert "Installing npm dependencies timed out" in result.output
    assert "registry connection failed" in result.output
    assert removed[0][:2] == ("volume", "rm")


def test_run_from_git_url_uses_the_ingested_repo(monkeypatch):
    source = "https://github.com/example/project.git"

    def ingest(url):
        assert url == source
        return SimpleNamespace(id="pinned-checkout")

    def create(repo, count, *, background):
        assert (repo, count, background) == ("pinned-checkout", 1, False)
        return {"id": "proof", "status": "done", "counts": {"validated": 1, "independently_verified": 0}}

    monkeypatch.setattr(cli, "ingest_repo", ingest)
    monkeypatch.setattr(runs, "create_run", create)
    monkeypatch.setattr(runs, "task_entries", lambda _: [])

    result = CliRunner().invoke(cli.app, ["run", "--repo", source, "--n", "1", "--fake"])

    assert result.exit_code == 0, result.output
