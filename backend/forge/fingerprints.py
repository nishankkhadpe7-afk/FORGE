import hashlib
import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass
from uuid import uuid4

from .config import data_dir
from .llm import _load_litellm, _throttle, fake_mode


DUPLICATE_THRESHOLD = 0.85


@dataclass(frozen=True)
class Similarity:
    score: float | None
    nearest_task_id: str | None
    method: str

    @property
    def is_duplicate(self) -> bool:
        return self.score is not None and self.score >= DUPLICATE_THRESHOLD


def fingerprint_text(spec):
    fields = [spec["summary"]]
    fields.extend(f"{item['behavior']} {item['acceptance']}" for item in spec["requirements"])
    fields.extend(f"{item['module']}.{item['signature']}" for item in spec["interface"]["symbols"])
    return "\n".join(fields)


def _configured_embedder():
    model = os.getenv("FORGE_MODEL_EMBED", "")
    if fake_mode() or not os.getenv("GEMINI_API_KEY") or not model.startswith("gemini/"):
        return None

    def embed(text):
        litellm = _load_litellm()

        _throttle("gemini", [{"content": text}])
        response = litellm.embedding(model=model, input=[text], timeout=30, num_retries=0)
        return response.data[0]["embedding"]

    return model, embed


def _unit_vector(vector):
    values = tuple(float(item) for item in vector)
    norm = math.hypot(*values)
    if not values or not math.isfinite(norm) or norm == 0:
        raise ValueError("Embedding is empty, nonfinite, or zero")
    return tuple(value / norm for value in values)


def _cached_vector(model, text, embed):
    key = hashlib.sha256(json.dumps([model, text], ensure_ascii=False).encode()).hexdigest()
    path = data_dir() / "embedding_cache" / f"{key}.json"
    if path.is_file():
        try:
            return _unit_vector(json.loads(path.read_bytes()))
        except (ValueError, TypeError, OSError):
            pass
    vector = _unit_vector(embed(text))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(f".{uuid4().hex}.tmp")
        try:
            temporary.write_text(json.dumps(vector), encoding="utf-8")
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    except OSError:
        pass
    return vector


def _tfidf(texts):
    counts = [Counter(re.findall(r"[a-z0-9_]+", text.lower())) for text in texts]
    frequencies = Counter(word for vector in counts for word in vector)
    vectors = [{word: count * (1 + math.log((1 + len(counts)) / (1 + frequencies[word])))
                for word, count in vector.items()} for vector in counts]
    query = vectors[0]
    for vector in vectors[1:]:
        norm = math.hypot(*query.values()) * math.hypot(*vector.values())
        yield sum(value * vector.get(word, 0) for word, value in query.items()) / norm if norm else 0.0


def compare(spec, candidates):
    documents = [fingerprint_text(spec), *(fingerprint_text(candidate) for candidate in candidates)]
    provider = _configured_embedder()
    if provider and candidates:
        model, embed = provider
        try:
            query, *history = [_cached_vector(model, document, embed) for document in documents]
            if any(len(vector) != len(query) for vector in history):
                raise ValueError("Embedding dimensions do not match")
            scores = [sum(left * right for left, right in zip(query, vector)) for vector in history]
        except Exception:
            pass
        else:
            return _nearest(scores, candidates, f"embedding:{model.removeprefix('gemini/')}")
    return _nearest(_tfidf(documents), candidates, "tfidf")


def _nearest(scores, candidates, method):
    if not candidates:
        return Similarity(None, None, method)
    score, nearest = max((score, candidate["task_id"]) for score, candidate in zip(scores, candidates))
    return Similarity(max(-1.0, min(score, 1.0)), nearest, method)
