"""Clients Ollama, cache, rejeu et client factice."""

from __future__ import annotations

import gzip
import hashlib
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import httpx

from testmender.models import CacheEntry, LlmOptions, Message
from testmender.store import canonical_json


class LlmUnavailable(Exception):
    """Ollama injoignable, erreur serveur ou modèle hors GPU."""


class ModelMissing(LlmUnavailable):
    def __init__(self, model: str) -> None:
        super().__init__(model)
        self.model = model


class GpuRequired(LlmUnavailable):
    """Le modèle n'est pas chargé entièrement en mémoire GPU (ADR-15)."""

    def __init__(self, model: str, size: int, size_vram: int) -> None:
        share = 0 if size <= 0 else round(100 * size_vram / size)
        super().__init__(f"{model} chargé à {share} % sur le GPU")
        self.model = model
        self.size = size
        self.size_vram = size_vram


class OllamaRejected(LlmUnavailable):
    """Ollama répond mais refuse la requête (code 4xx autre que 404)."""

    def __init__(self, status: int, detail: str) -> None:
        super().__init__(f"Ollama a refusé la requête ({status}) : {detail[:300]}")
        self.status = status


GPU_ALL_LAYERS = 999
"""Valeur `num_gpu` d'Ollama : décharger toutes les couches sur le GPU."""


def ollama_format(schema: object) -> object:
    """Schéma envoyé dans `format`, sans `maxLength`.

    Ollama compile le schéma en grammaire ; `maxLength: 2000` la rend trop grande
    (« failed to parse grammar »). La longueur reste vérifiée par Pydantic à la validation.
    """
    if isinstance(schema, dict):
        return {key: ollama_format(value) for key, value in schema.items() if key != "maxLength"}
    if isinstance(schema, list):
        return [ollama_format(item) for item in schema]
    return schema


class LlmTimeout(Exception):
    pass


class CacheMiss(Exception):
    def __init__(self, keys: list[str]) -> None:
        super().__init__(", ".join(keys[:5]))
        self.keys = keys


@dataclass
class LlmResult:
    content: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    cache_hit: bool
    cache_key: str


def schema_sha256(schema: dict) -> str:
    return hashlib.sha256(canonical_json(schema).encode("utf-8")).hexdigest()


def cache_key(model: str, options: LlmOptions, schema: dict, messages: list[Message]) -> str:
    payload = {
        "model": model,
        "options": {
            "temperature": options.temperature,
            "seed": options.seed,
            "num_ctx": options.num_ctx,
        },
        "schema_hash": schema_sha256(schema),
        "messages": [item.model_dump() for item in messages],
    }
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def _cache_path(cache_dir: Path, key: str) -> Path:
    return cache_dir / key[:2] / f"{key}.json.gz"


def _read_cache(path: Path) -> CacheEntry:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return CacheEntry.model_validate_json(handle.read())


def _write_cache(path: Path, entry: CacheEntry) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with gzip.open(temporary, "wt", encoding="utf-8") as handle:
        handle.write(entry.model_dump_json())
    temporary.replace(path)


class OllamaClient:
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        timeout_s: int = 300,
        client: httpx.Client | None = None,
        sleeper=time.sleep,
        require_gpu: bool = True,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s
        self._client = client or httpx.Client(base_url=self.base_url, timeout=timeout_s)
        self._sleep = sleeper
        self.require_gpu = require_gpu
        self._on_gpu: set[str] = set()

    def chat(self, messages: list[Message], schema: dict, options: LlmOptions, model: str) -> LlmResult:
        key = cache_key(model, options, schema, messages)
        started = time.perf_counter()
        try:
            payload = self._post_with_retries(model, messages, schema, options)
        except httpx.TimeoutException:
            try:
                payload = self._post_once(model, messages, schema, options)
            except httpx.TimeoutException as second:
                raise LlmTimeout("délai LLM dépassé") from second
            except httpx.HTTPError as second:
                raise LlmUnavailable("Ollama ne répond pas") from second
        except httpx.HTTPError as exc:
            raise LlmUnavailable("Ollama ne répond pas") from exc
        if self.require_gpu and model not in self._on_gpu:
            self.ensure_on_gpu(model)
        content = payload.get("message", {}).get("content", "")
        if isinstance(content, dict):
            content = canonical_json(content)
        latency = int((time.perf_counter() - started) * 1000)
        return LlmResult(
            content=content or "",
            prompt_tokens=int(payload.get("prompt_eval_count") or 0),
            completion_tokens=int(payload.get("eval_count") or 0),
            latency_ms=latency,
            cache_hit=False,
            cache_key=key,
        )

    def _post_with_retries(self, model: str, messages: list[Message], schema: dict, options: LlmOptions) -> dict:
        delays = (2, 4, 8)
        last: Exception | None = None
        for attempt in range(3):
            try:
                return self._post_once(model, messages, schema, options)
            except httpx.TimeoutException:
                raise
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                if 400 <= status < 500:
                    raise OllamaRejected(status, exc.response.text) from exc
                last = exc
                if attempt == 2:
                    break
                self._sleep(delays[attempt])
            except httpx.HTTPError as exc:
                last = exc
                if attempt == 2:
                    break
                self._sleep(delays[attempt])
        raise LlmUnavailable("Ollama ne répond pas sur " + self.base_url) from last

    def _post_once(self, model: str, messages: list[Message], schema: dict, options: LlmOptions) -> dict:
        response = self._client.post(
            "/api/chat",
            json={
                "model": model,
                "messages": [item.model_dump() for item in messages],
                "format": ollama_format(schema),
                "options": {
                    "temperature": options.temperature,
                    "seed": options.seed,
                    "num_ctx": options.num_ctx,
                    **({"num_gpu": GPU_ALL_LAYERS} if self.require_gpu else {}),
                },
                "stream": False,
            },
        )
        if response.status_code == 404:
            raise ModelMissing(model)
        response.raise_for_status()
        return response.json()

    def ensure_on_gpu(self, model: str) -> None:
        """Vérifie par `GET /api/ps` que tout le modèle est en mémoire GPU, sinon lève `GpuRequired`."""
        try:
            response = self._client.get("/api/ps")
            response.raise_for_status()
            loaded = response.json().get("models", [])
        except (httpx.HTTPError, ValueError) as exc:
            raise LlmUnavailable("Ollama ne répond pas sur /api/ps") from exc
        size, size_vram = gpu_share(loaded, model)
        if size <= 0 or size_vram < size:
            raise GpuRequired(model, size, size_vram)
        self._on_gpu.add(model)


def gpu_share(loaded: list[dict], model: str) -> tuple[int, int]:
    """Taille totale et taille en VRAM du modèle dans la réponse de `/api/ps` (0, 0 s'il n'est pas chargé)."""
    for item in loaded:
        names = {item.get("name", ""), item.get("model", "")}
        if model in names or any(name.startswith(model + ":") for name in names):
            return int(item.get("size") or 0), int(item.get("size_vram") or 0)
    return 0, 0


class CachedClient:
    def __init__(self, inner, cache_dir: Path, clock) -> None:
        self.inner = inner
        self.cache_dir = cache_dir
        self.clock = clock

    def chat(self, messages: list[Message], schema: dict, options: LlmOptions, model: str) -> LlmResult:
        key = cache_key(model, options, schema, messages)
        path = _cache_path(self.cache_dir, key)
        if path.exists():
            entry = _read_cache(path)
            return LlmResult(
                content=entry.response,
                prompt_tokens=entry.prompt_tokens,
                completion_tokens=entry.completion_tokens,
                latency_ms=entry.latency_ms_original,
                cache_hit=True,
                cache_key=key,
            )
        result = self.inner.chat(messages, schema, options, model)
        now = self.clock() if callable(self.clock) else datetime.now()
        entry = CacheEntry(
            key=key,
            model=model,
            options=options,
            schema_sha256=schema_sha256(schema),
            messages_sha256=hashlib.sha256(
                canonical_json([item.model_dump() for item in messages]).encode("utf-8")
            ).hexdigest(),
            response=result.content,
            prompt_tokens=result.prompt_tokens,
            completion_tokens=result.completion_tokens,
            latency_ms_original=result.latency_ms,
            created_at=now,
        )
        _write_cache(path, entry)
        return LlmResult(
            content=result.content,
            prompt_tokens=result.prompt_tokens,
            completion_tokens=result.completion_tokens,
            latency_ms=result.latency_ms,
            cache_hit=False,
            cache_key=key,
        )


class ReplayClient:
    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = cache_dir

    def contains(self, messages: list[Message], schema: dict, options: LlmOptions, model: str) -> bool:
        return _cache_path(self.cache_dir, cache_key(model, options, schema, messages)).exists()

    def chat(self, messages: list[Message], schema: dict, options: LlmOptions, model: str) -> LlmResult:
        key = cache_key(model, options, schema, messages)
        path = _cache_path(self.cache_dir, key)
        if not path.exists():
            raise CacheMiss([key])
        entry = _read_cache(path)
        return LlmResult(
            content=entry.response,
            prompt_tokens=entry.prompt_tokens,
            completion_tokens=entry.completion_tokens,
            latency_ms=entry.latency_ms_original,
            cache_hit=True,
            cache_key=key,
        )


class FakeLlmClient:
    """Réponses scriptées. Le handler ne reçoit jamais la vérité terrain."""

    def __init__(self, handler) -> None:
        self.handler = handler
        self.calls: list[list[Message]] = []

    def chat(self, messages: list[Message], schema: dict, options: LlmOptions, model: str) -> LlmResult:
        self.calls.append(messages)
        content = self.handler(messages, schema, options, model)
        text = "\n".join(item.content for item in messages)
        return LlmResult(
            content=content,
            prompt_tokens=max(1, len(text) // 4),
            completion_tokens=max(1, len(content) // 4),
            latency_ms=5,
            cache_hit=False,
            cache_key=cache_key(model, options, schema, messages),
        )
