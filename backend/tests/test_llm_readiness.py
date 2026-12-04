import io
import json
from types import SimpleNamespace

import pytest
from pydantic import BaseModel
from typer.testing import CliRunner

from forge import llm, runs
from forge.cli import app
from forge.generate.developer import develop
from forge.generate.spec import Constraints


class Response(BaseModel):
    answer: str


@pytest.fixture
def live(tmp_path, monkeypatch):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("FORGE_CACHE", "0")
    monkeypatch.setenv("FORGE_MODEL_CREATOR", "gemini/configured-creator")
    monkeypatch.setenv("FORGE_MODEL_DEVELOPER", "gemini/configured-developer")
    with llm.model_mode(False):
        yield tmp_path


def test_invalid_json_is_saved_before_repair(live, monkeypatch):
    attempts = []

    def request(_, messages, **kwargs):
        attempts.append(list(messages))
        payload = "invalid json\n" if len(attempts) == 1 else '{"answer":"repaired"}'
        return payload, 0, 0, 0

    monkeypatch.setattr(llm, "_request", request)
    result = llm.generate_json("creator", [{"role": "user", "content": "test"}], Response, task_id="task_test")
    assert result.answer == "repaired"
    assert len(attempts) == 2 and "Repair" in attempts[1][-1]["content"]
    assert (live / "llm_failures" / "task_test-creator-1.txt").read_bytes() == b"invalid json\n"


def test_nonapplying_patch_is_saved_and_rejected(live, monkeypatch):
    (live / "parent.py").write_text("x = 1\n", encoding="utf-8")
    payload = json.dumps({"files": {"parent.py": "y = 2\n"}})
    monkeypatch.setattr("forge.generate.developer.unified_patch", lambda *_: "not a unified diff")
    monkeypatch.setattr(llm, "_request", lambda *_, **__: (payload, 0, 0, 0))
    spec = SimpleNamespace(task_id="task_test", constraints=Constraints(allowed_paths=["parent.py"]),
                           model_dump=lambda: {})
    with pytest.raises(ValueError, match="patch does not apply"):
        develop(spec, {}, live)
    failures = sorted((live / "llm_failures").glob("task_test-developer-*.txt"))
    assert len(failures) == 2 and all(path.read_text(encoding="utf-8") == payload for path in failures)
    assert (live / "parent.py").read_text(encoding="utf-8") == "x = 1\n"


def test_models_lists_providers_and_warns_about_shared_family(live, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fixture-token")
    monkeypatch.setenv("GROQ_API_KEY", "fixture-token")
    monkeypatch.setenv("FORGE_MODEL_TESTER", "gemini/configured-tester")

    def listing(request, timeout):
        if "googleapis" in request.full_url:
            data = {"models": [{"name": "models/configured-developer", "supportedGenerationMethods": ["generateContent"]}]}
        else:
            data = {"data": [{"id": "configured-alternate"}]}
        return io.BytesIO(json.dumps(data).encode())

    monkeypatch.setattr(llm, "urlopen", listing)
    result = CliRunner().invoke(app, ["models"])
    assert result.exit_code == 0, result.output
    assert "gemini/configured-developer" in result.output
    assert "groq/configured-alternate" in result.output
    assert "tester: gemini/configured-tester" in result.output
    assert "different model families" in result.output


@pytest.mark.parametrize(("environment", "flag", "expected"), [("1", "--live", False), ("0", "--fake", True)])
def test_run_mode_flag_overrides_environment(monkeypatch, environment, flag, expected):
    monkeypatch.setenv("FORGE_FAKE_LLM", environment)

    def create(*args, **kwargs):
        assert llm.fake_mode() is expected
        return {"id": "proof", "status": "done", "counts": {"validated": 1, "independently_verified": 0}}

    monkeypatch.setattr(runs, "create_run", create)
    monkeypatch.setattr(runs, "task_entries", lambda _: [])
    result = CliRunner().invoke(app, ["run", "--repo", "demo-cart", flag])
    assert result.exit_code == 0, (result.output, result.exception)
    assert llm.fake_mode() is (environment == "1")
