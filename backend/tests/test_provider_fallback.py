import sys
from types import SimpleNamespace

from pydantic import BaseModel

from forge import llm
from forge.generate.pipeline import _context
from forge.models import Edge, Node, RepoGraph


class Reply(BaseModel):
    ok: bool


class Timeout(Exception):
    status_code = 408
    headers = {"Retry-After": "3"}


class Busy(Exception):
    status_code = 503


def _provider(monkeypatch, completion):
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    monkeypatch.setattr(llm, "_throttle", lambda *_: None)


def _reply():
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok": true}'))], usage=None)


def test_timeout_retries_and_honours_role_timeout_and_retry_after(monkeypatch, tmp_path):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("FORGE_MODEL_CREATOR", "gemini/creator")
    monkeypatch.setenv("FORGE_TIMEOUT_S_CREATOR", "81")
    monkeypatch.setenv("FORGE_REASONING_EFFORT", "low")
    attempts, delays, logs = [], [], []

    def completion(**kwargs):
        attempts.append(kwargs)
        if len(attempts) == 1:
            raise Timeout("retry later")
        return _reply()

    _provider(monkeypatch, completion)
    monkeypatch.setattr(llm.time, "sleep", delays.append)
    monkeypatch.setattr(llm, "record_call", lambda *args, **kwargs: logs.append((args, kwargs)))
    with llm.model_mode(False):
        assert llm.generate_json("creator", [{"role": "user", "content": "test"}], Reply).ok
    assert delays == [3]
    assert all(r["timeout"] == 81 and r["reasoning_effort"] == "low" and r["drop_params"] for r in attempts)
    assert logs[0][1]["prompt_tokens"] > 0
    assert logs[-1][0][3] > 0


def test_503_exhaustion_falls_back_and_filters_same_family_tester(monkeypatch, tmp_path):
    monkeypatch.setenv("FORGE_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("FORGE_MODEL_DEVELOPER", "gemini/busy")
    monkeypatch.setenv("FORGE_MODEL_DEVELOPER_FALLBACK", "groq/qwen/dev")
    monkeypatch.setenv("FORGE_MODEL_TESTER", "groq/qwen/tester")
    monkeypatch.setenv("FORGE_MODEL_TESTER_FALLBACK", "groq/llama/tester")
    attempts = []

    def completion(**kwargs):
        model = kwargs["model"]
        attempts.append(model)
        if model == "gemini/busy":
            raise Busy("at capacity")
        return _reply()

    _provider(monkeypatch, completion)
    monkeypatch.setattr(llm.time, "sleep", lambda _: None)
    models = {}
    messages = [{"role": "user", "content": "test"}]
    with llm.model_mode(False), llm.model_usage(models):
        assert llm.generate_json("developer", messages, Reply).ok
        assert llm.generate_json("tester", messages, Reply).ok
    assert attempts == ["gemini/busy"] * 5 + ["groq/qwen/dev", "groq/llama/tester"]
    assert models == {"developer": "groq/qwen/dev", "tester": "groq/llama/tester"}


def test_context_keeps_only_anchors_and_graph_neighbours():
    graph = RepoGraph(nodes=[Node(id=name, label=name, kind="module", file=f"{name}.py")
                             for name in ("target", "dependency", "unrelated")],
                      edges=[Edge(source="target", target="dependency", kind="imports")])
    files = {"target.py": "original file", "dependency.py": "dependency file", "unrelated.py": "private unused"}
    result = _context(graph, files, {"target"})
    assert result == {"target.py": "original file", "dependency.py": "dependency file"}
    assert _context(graph, files, {"target"}, budget=40) == {"target.py": "original file"}
