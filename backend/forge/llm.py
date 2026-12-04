import hashlib
import json
import logging
import os
import random
import re
import threading
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from pydantic import BaseModel, ValidationError

from .config import data_dir
from .db import record_call


for _logger in ("LiteLLM", "litellm"):
    logging.getLogger(_logger).setLevel(logging.WARNING)


def _load_litellm():
    import litellm

    litellm.suppress_debug_info = True
    return litellm


def replacement_hint(message):
    match = re.search(
        r"(?i)\b(?:use|try|switch to|replacement(?: model)?(?: is)?|recommend(?:ed)?(?: model)?(?: is)?)"
        r"\s*[:=]?\s*[`\x22\x27]?(?:(models|gemini|groq)/)?"
        r"((?:gemini[-.]|[a-z0-9_.-]+/)[a-z0-9._/-]+)",
        message,
    )
    if not match:
        return None
    prefix, model = match.groups()
    provider = "gemini" if prefix == "models" or (prefix is None and model.startswith("gemini-")) else prefix
    return f"{provider}/{model.rstrip('.')}" if provider else model.rstrip(".")


PROVIDERS = {
    "gemini": ("GEMINI_API_KEY", 10, "https://generativelanguage.googleapis.com/v1beta/models"),
    "groq": ("GROQ_API_KEY", 30, "https://api.groq.com/openai/v1/models"),
}


_mode = ContextVar("forge_fake_mode", default=None)
_usage = ContextVar("forge_model_usage", default=None)


@contextmanager
def model_usage(models):
    token = _usage.set(models)
    try:
        yield
    finally:
        _usage.reset(token)


def _with_fallback(role, request):
    primary = model_for(role)
    usage = _usage.get()
    fallbacks = os.getenv(f"FORGE_MODEL_{role.upper()}_FALLBACK", "").split(",") if not fake_mode() else []
    models = dict.fromkeys([primary, *(name.strip() for name in fallbacks if name.strip())])
    errors = []
    for model in models:
        provider, _, name = model.partition("/")
        if not fake_mode() and (provider not in PROVIDERS or not name):
            errors.append(ProviderConfigurationError(f"Invalid model in {role} fallback chain"))
            continue
        if role == "tester" and usage and usage.get("developer"):
            if model_family(model) == model_family(usage["developer"]):
                continue
        try:
            result = request(model)
        except ProviderError as error:
            errors.append(error)
        else:
            if usage is not None:
                usage[role] = model
            return result
    if errors:
        raise errors[-1]
    raise ProviderConfigurationError("Tester requires a different model family from the developer actually used")


def fake_mode():
    override = _mode.get()
    return override if override is not None else os.getenv("FORGE_FAKE_LLM") == "1"


@contextmanager
def model_mode(fake):
    token = _mode.set(fake)
    try:
        yield
    finally:
        _mode.reset(token)


def model_family(model):
    provider, _, identifier = model.partition("/")
    if provider in {"gemini", "fake-gemini", "fake-groq", "fake-qwen"}:
        return provider
    name = identifier.lower()
    for family in ("llama", "qwen", "gpt-oss", "gemma", "mistral", "deepseek", "kimi"):
        if family in name:
            return family
    return name.split("/")[0]


def _save_failure(task_id, role, content):
    root = data_dir() / "llm_failures"
    root.mkdir(parents=True, exist_ok=True)
    identifier = re.sub(r"[^A-Za-z0-9_-]", "_", task_id or "unscoped")
    attempt = 1
    while True:
        path = root / f"{identifier}-{role}-{attempt}.txt"
        try:
            with path.open("x", encoding="utf-8", newline="") as output:
                output.write(content if isinstance(content, str) else repr(content))
        except FileExistsError:
            attempt += 1
        else:
            return path.name


class ProviderError(RuntimeError):
    """A provider request or configuration cannot complete."""


class ProviderConfigurationError(ProviderError, ValueError):
    pass


def redact_secrets(message):
    for key_name, _, _ in PROVIDERS.values():
        secret = os.getenv(key_name)
        if secret:
            message = message.replace(secret, "[redacted]")
    message = re.sub(r"(?i)(Bearer\s+)[^\s,;\x22\x27]+", r"\1[redacted]", message)
    return re.sub(
        r"(?i)((?:api[-_ ]?key|x-goog-api-key|authorization)[\x22\x27]?\s*[:=]\s*[\x22\x27]?)[^\s,;\x22\x27}]+",
        r"\1[redacted]", message,
    )


def _provider_failure(provider, error, task_id, role):
    detail = redact_secrets(str(error))[:300]
    status = getattr(error, "status_code", None) or type(error).__name__
    message = f"{provider} model request failed ({status}): {detail}"
    identifier = re.sub(r"[^A-Za-z0-9_-]", "_", task_id or "unscoped")
    try:
        root = data_dir() / "llm_failures"
        root.mkdir(parents=True, exist_ok=True)
        with (root / f"{identifier}-{role}-request.txt").open("a", encoding="utf-8") as report:
            report.write(message + "\n")
    except OSError:
        pass
    return ProviderError(message)


def model_for(role):
    if fake_mode():
        family = {"tester": "groq", "solver": "qwen"}.get(role, "gemini")
        return f"fake-{family}/{role}"
    model = os.getenv(f"FORGE_MODEL_{role.upper()}", "")
    provider, _, name = model.partition("/")
    if provider not in PROVIDERS or not name:
        raise ProviderConfigurationError(f"Configure FORGE_MODEL_{role.upper()} with a Gemini or Groq model")
    return model


class Bucket:
    def __init__(self, per_minute):
        self.limit = per_minute
        self.balance = per_minute
        self.updated = time.monotonic()
        self.lock = threading.Lock()

    def acquire(self, amount):
        if amount > self.limit:
            raise ValueError("Request exceeds configured provider quota")
        while True:
            with self.lock:
                now = time.monotonic()
                self.balance = min(self.limit, self.balance + (now - self.updated) * self.limit / 60)
                self.updated = now
                if self.balance >= amount:
                    self.balance -= amount
                    return
                wait = (amount - self.balance) * 60 / self.limit
            time.sleep(wait)


@lru_cache
def _bucket(provider, unit, limit):
    return Bucket(limit)


def _throttle(provider, messages):
    prefix = provider.upper()
    rpm = int(os.getenv(f"FORGE_RPM_{prefix}") or PROVIDERS[provider][1])
    tpm = int(os.getenv(f"FORGE_TPM_{prefix}") or 0)
    if rpm <= 0 or tpm < 0:
        raise ValueError("Invalid provider quota")
    if tpm:
        estimate = sum((len(message["content"]) + 3) // 4 for message in messages)
        _bucket(provider, "tokens", tpm).acquire(estimate)
    _bucket(provider, "requests", rpm).acquire(1)


class ModelListingError(OSError):
    """The provider model catalogue could not be read."""


def list_models(provider):
    key_name, _, url = PROVIDERS[provider]
    key = os.getenv(key_name)
    if fake_mode() or not key:
        return None
    headers = {"Accept": "application/json", "User-Agent": "Mozilla/5.0 (compatible; FORGE/1.0)"}
    if provider == "gemini":
        headers["x-goog-api-key"] = key
    else:
        headers["Authorization"] = f"Bearer {key}"
    models = []
    while url:
        try:
            with urlopen(Request(url, headers=headers), timeout=20) as response:
                page = json.load(response)
        except HTTPError as error:
            try:
                body = error.read(4096).decode("utf-8", errors="replace")
            except OSError:
                body = ""
            finally:
                error.close()
            detail = " ".join(redact_secrets(body).split())[:200]
            raise ModelListingError(f"HTTP {error.code}" + (f": {detail}" if detail else "")) from None
        if provider == "groq":
            return sorted(f"groq/{model['id']}" for model in page["data"] if model.get("active", True))
        models.extend(f"gemini/{model['name'].removeprefix('models/')}" for model in page["models"]
                      if "generateContent" in model.get("supportedGenerationMethods", []))
        from urllib.parse import urlencode
        token = page.get("nextPageToken")
        url = PROVIDERS[provider][2] + "?" + urlencode({"pageToken": token}) if token else None
    return sorted(set(models))


def _timeout(role):
    value = float(os.getenv(f"FORGE_TIMEOUT_S_{role.upper()}") or os.getenv("FORGE_TIMEOUT_S") or 180)
    if not 0 < value < float("inf"):
        raise ValueError("Provider timeout must be a positive finite number")
    return value


def _retry_delay(error, attempt):
    response = getattr(error, "response", None)
    for headers in (getattr(error, "headers", None), getattr(response, "headers", None)):
        if not headers:
            continue
        retry_after = next((value for key, value in headers.items() if key.lower() == "retry-after"), None)
        if retry_after is None:
            continue
        try:
            try:
                delay = float(retry_after)
            except ValueError:
                date = parsedate_to_datetime(retry_after)
                delay = (date - datetime.now(timezone.utc)).total_seconds()
            if 0 <= delay < float("inf"):
                return delay
        except (TypeError, ValueError, OverflowError):
            pass
    return 2 ** attempt + random.random()


def _request(model, messages, *, task_id=None, role="unscoped"):
    provider = model.split("/", 1)[0]
    try:
        litellm = _load_litellm()
    except ImportError as error:
        raise _provider_failure(provider, error, task_id, role) from None

    options = {"response_format": {"type": "json_object"}}
    effort = os.getenv("FORGE_REASONING_EFFORT", "low")
    estimate = sum((len(message["content"].encode("utf-8")) + 2) // 3 for message in messages)
    if role in {"creator", "developer"} and estimate > 12000:
        raise ValueError(f"{role.capitalize()} prompt exceeds the estimated 12,000-token context budget")
    try:
        timeout = _timeout(role)
    except ValueError as error:
        raise _provider_failure(provider, error, task_id, role) from None
    transient = 0
    while True:
        try:
            _throttle(provider, messages)
        except ValueError as error:
            raise _provider_failure(provider, error, task_id, role) from None
        try:
            response = litellm.completion(model=model, messages=messages, timeout=timeout, num_retries=0,
                                          reasoning_effort=effort, drop_params=True, **options)
        except Exception as error:
            record_call(model, 0.0, False, prompt_tokens=estimate)
            status = getattr(error, "status_code", 0) or 0
            if options and (status in {400, 404} or type(error).__name__ == "UnsupportedParamsError"):
                _provider_failure(provider, error, task_id, role)
                options = {}
                continue
            retryable = (status in {408, 429} or 500 <= status < 600 or isinstance(error, (TimeoutError, ConnectionError))
                         or type(error).__name__ in {"RateLimitError", "Timeout", "APIConnectionError"})
            if transient >= 4 or not retryable:
                raise _provider_failure(provider, error, task_id, role) from None
            time.sleep(_retry_delay(error, transient))
            transient += 1
            continue
        try:
            cost = litellm.completion_cost(completion_response=response) or 0.0
        except Exception:
            cost = 0.0
        usage = getattr(response, "usage", None)
        return response.choices[0].message.content, cost, getattr(usage, "prompt_tokens", None) or estimate, getattr(usage, "completion_tokens", 0) or 0


def _unfence(content):
    if not isinstance(content, str):
        return content
    fenced = re.fullmatch(r"\s*```(?:json)?\s*\n?(.*?)\n?```\s*", content, re.DOTALL | re.IGNORECASE)
    return fenced[1].strip() if fenced else content


def _coerce_envelope(text, schema):
    """Models often return the right items in the wrong wrapper ([...], {"features": [...]}).
    If the schema has exactly one list field, re-wrap a bare list or a lone differently-named list."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return text
    list_fields = [name for name, field in schema.model_fields.items()
                   if getattr(field.annotation, "__origin__", None) is list]
    if len(list_fields) != 1:
        return text
    key = list_fields[0]
    if isinstance(data, list):
        return json.dumps({key: data})
    if isinstance(data, dict) and key not in data:
        lists = [value for value in data.values() if isinstance(value, list)]
        if len(lists) == 1:
            rest = {k: v for k, v in data.items() if not isinstance(v, list)}
            return json.dumps({**rest, key: lists[0]})
    return text


def probe_role(role):
    model = model_for(role)
    if role == "embed":
        provider = model.split("/", 1)[0]
        if provider != "gemini":
            raise ProviderConfigurationError("FORGE_MODEL_EMBED requires a Gemini model")
        try:
            litellm = _load_litellm()

            _throttle(provider, [{"content": "FORGE health check"}])
            response = litellm.embedding(model=model, input=["FORGE health check"], timeout=20, num_retries=0)
            if not response.data[0]["embedding"]:
                raise ValueError("Empty embedding")
        except Exception as error:
            raise _provider_failure(provider, error, "doctor", role) from None
    else:
        content, _, _, _ = _request(
            model, [{"role": "user", "content": 'Return only {"ok": true} as JSON.'}],
            task_id="doctor", role=role,
        )
        if not isinstance(json.loads(_unfence(content)), dict):
            raise ValueError("Health check returned no JSON object")
    return model


def generate_json(role: str, messages: list[dict[str, str]], schema: type[BaseModel], *,
                  task_id=None, validate_response=None) -> BaseModel:
    return _with_fallback(
        role, lambda model: _generate_with_model(model, role, messages, schema, task_id, validate_response)
    )


def _generate_with_model(model, role, messages, schema, task_id, validate_response):
    if fake_mode():
        from .fake_llm import respond
        result = schema.model_validate(respond(schema.__name__, json.loads(messages[1]["content"]), role=role))
        if validate_response:
            validate_response(result)
        record_call(model, 0.0, True, simulated=True)
        return result
    payload = json.dumps([model, messages, schema.model_json_schema()], sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(payload.encode()).hexdigest()
    cache = data_dir() / "llm_cache" / f"{digest}.json"
    enabled = os.getenv("FORGE_CACHE", "1") == "1"
    if enabled and cache.is_file():
        try:
            result = schema.model_validate_json(cache.read_text(encoding="utf-8"))
            if validate_response:
                validate_response(result)
        except (ValueError, OSError):
            pass
        else:
            record_call(model, 0.0, True, cached=True)
            return result
    messages = list(messages)
    for attempt in range(2):
        content, cost, prompt_tokens, completion_tokens = _request(model, messages, task_id=task_id, role=role)
        try:
            result = schema.model_validate_json(_coerce_envelope(_unfence(content), schema))
            if validate_response:
                validate_response(result)
        except ValueError as error:
            record_call(model, cost, False, prompt_tokens, completion_tokens)
            category = "invalid JSON or schema" if isinstance(error, ValidationError) else "unusable output"
            saved = _save_failure(task_id, role, content)
            if isinstance(error, ValidationError):
                details = ", ".join(
                    f"{'.'.join(map(str, issue['loc'])) or 'response'}: {issue['type']}"
                    for issue in error.errors(include_input=False, include_context=False)
                )
            else:
                details = str(error)
            if attempt:
                raise ValueError(f"{role.capitalize()} returned {category} after repair ({details}); raw response saved to llm_failures/{saved}") from error
            messages.append({"role": "user", "content": f"Repair the {category} and return valid JSON. Issues: {details}. Return ONE JSON object whose top-level keys are exactly: {sorted(schema.model_fields)}."})
            continue
        record_call(model, cost, True, prompt_tokens, completion_tokens)
        if enabled:
            cache.parent.mkdir(parents=True, exist_ok=True)
            temporary = cache.with_suffix(f".{uuid4().hex}.tmp")
            try:
                temporary.write_text(result.model_dump_json(), encoding="utf-8")
                temporary.replace(cache)
            finally:
                temporary.unlink(missing_ok=True)
        return result
    raise RuntimeError("Model JSON repair exhausted")
