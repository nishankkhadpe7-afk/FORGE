from typer.testing import CliRunner

from forge import ingest
from forge.cli import app


def test_draft_command_uses_real_python_source_without_running_pytest(tmp_path, monkeypatch):
    source = tmp_path / "analytics"
    source.mkdir()
    (source / "sales.py").write_text("def summarize_sales(rows):\n    return len(rows)\n", encoding="utf-8")
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path / "data"))

    def unexpected_baseline(*args, **kwargs):
        raise AssertionError("Drafting must not run pytest")

    monkeypatch.setattr(ingest, "run_tests", unexpected_baseline)
    result = CliRunner().invoke(app, ["draft", str(source)])

    assert result.exit_code == 0, result.output
    assert '"status": "draft"' in result.output
    assert '"source_file": "sales.py"' in result.output
    assert '"target": "summarize_sales"' in result.output
    assert '"base_commit":' in result.output
