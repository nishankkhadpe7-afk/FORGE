import logging
import sys
from types import SimpleNamespace

from typer.testing import CliRunner

from forge import llm
from forge.cli import app


def test_doctor_displays_suggested_provider_model(monkeypatch):
    for role in ("CREATOR", "DEVELOPER", "TESTER", "SOLVER", "EMBED"):
        monkeypatch.delenv(f"FORGE_MODEL_{role}", raising=False)
    monkeypatch.setenv("FORGE_MODEL_CREATOR", "gemini/retired")
    def probe(role):
        raise llm.ProviderError("models/gemini-2.5-flash is no longer available. Please use models/gemini-3.5-flash-lite instead.")
    monkeypatch.setattr(llm, "probe_role", probe)
    with llm.model_mode(False):
        result = CliRunner().invoke(app, ["doctor"])
    assert result.exit_code == 1
    assert "suggested: gemini/gemini-3.5-flash-lite" in result.output


def test_litellm_logging_is_quiet(monkeypatch):
    provider = SimpleNamespace()
    monkeypatch.setitem(sys.modules, "litellm", provider)
    assert llm._load_litellm() is provider
    assert provider.suppress_debug_info is True
    assert logging.getLogger("LiteLLM").level == logging.WARNING
