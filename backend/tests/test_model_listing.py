import io
from urllib.error import HTTPError

from typer.testing import CliRunner

from forge import llm
from forge.cli import app


def test_groq_403_prints_status_and_bounded_redacted_body(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "gsk_fixture_secret")
    seen = []

    def forbidden(request, timeout):
        seen.append(request)
        assert request.get_header("Accept") == "application/json"
        assert "Mozilla/5.0" in request.get_header("User-agent")
        assert request.get_header("Authorization") == "Bearer gsk_fixture_secret"
        body = ("Access denied for gsk_fixture_secret " + "x" * 250 + "HIDDEN_TAIL").encode()
        raise HTTPError(request.full_url, 403, "Forbidden", {}, io.BytesIO(body))

    monkeypatch.setattr(llm, "urlopen", forbidden)
    with llm.model_mode(False):
        result = CliRunner().invoke(app, ["models"])
    assert seen and result.exit_code == 0
    lines = [line for line in result.output.splitlines() if line.startswith("groq:")]
    assert len(lines) == 1
    assert "HTTP 403: Access denied for [redacted]" in lines[0]
    assert len(lines[0].split("HTTP 403: ", 1)[1].removesuffix(")")) == 200
    assert "gsk_fixture_secret" not in result.output and "HIDDEN_TAIL" not in result.output
