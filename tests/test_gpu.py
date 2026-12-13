"""Modèle obligatoirement sur GPU (ADR-15) : client Ollama et diagnostic."""

from __future__ import annotations

import json
import subprocess

import httpx
import pytest

from testmender.doctor import _gpu, _offload
from testmender.llm.client import GPU_ALL_LAYERS, GpuRequired, OllamaClient
from testmender.models import LlmOptions, Message

MODEL = "qwen2.5-coder:3b-instruct-q4_K_M"
CHAT = {"message": {"role": "assistant", "content": '{"verdict":"UNSURE"}'}, "prompt_eval_count": 10, "eval_count": 5}


def _ps(size: int, size_vram: int) -> dict:
    return {"models": [{"name": MODEL, "model": MODEL, "size": size, "size_vram": size_vram}]}


def _client(ps_body: dict, seen: list | None = None) -> OllamaClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/ps":
            return httpx.Response(200, json=ps_body)
        if seen is not None:
            seen.append(json.loads(request.content))
        return httpx.Response(200, json=CHAT)

    http = httpx.Client(base_url="http://localhost:11434", transport=httpx.MockTransport(handler))
    return OllamaClient(client=http, sleeper=lambda _s: None)


def _call(client: OllamaClient):
    return client.chat([Message(role="user", content="cas")], {"type": "object"}, LlmOptions(), MODEL)


def test_requests_all_layers_on_gpu_and_accepts_full_offload() -> None:
    seen: list = []
    result = _call(_client(_ps(2_000, 2_000), seen))
    assert seen[0]["options"]["num_gpu"] == GPU_ALL_LAYERS
    assert result.content.startswith("{")


def test_partial_offload_stops_the_run() -> None:
    with pytest.raises(GpuRequired) as caught:
        _call(_client(_ps(4_000, 3_000)))
    assert "75 %" in str(caught.value)


def test_model_absent_from_ps_is_refused() -> None:
    with pytest.raises(GpuRequired):
        _call(_client({"models": []}))


def test_doctor_reports_missing_nvidia_gpu() -> None:
    result = _gpu(lambda: subprocess.CompletedProcess([], 1, "", "introuvable"))
    assert not result.ok and "GPU" in result.message


def test_doctor_reads_gpu_name_and_memory() -> None:
    result = _gpu(lambda: subprocess.CompletedProcess([], 0, "NVIDIA GeForce RTX 2050, 4096\n", ""))
    assert result.ok and "RTX 2050" in result.message and "4096" in result.message


def test_doctor_offload_check() -> None:
    assert _offload("http://localhost:11434", MODEL, loader=lambda _m: _ps(2_000, 2_000)["models"]).ok
    partial = _offload("http://localhost:11434", MODEL, loader=lambda _m: _ps(4_000, 1_000)["models"])
    assert not partial.ok and "25 %" in partial.message


def test_format_sent_to_ollama_has_no_max_length() -> None:
    from testmender.llm.client import ollama_format
    from testmender.models import Proposal

    schema = Proposal.model_json_schema()
    assert "maxLength" in json.dumps(schema)
    assert "maxLength" not in json.dumps(ollama_format(schema))


def test_ollama_400_is_reported_without_retries() -> None:
    from testmender.llm.client import OllamaRejected

    calls: list = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(400, json={"error": "failed to parse grammar"})

    http = httpx.Client(base_url="http://localhost:11434", transport=httpx.MockTransport(handler))
    with pytest.raises(OllamaRejected) as caught:
        _call(OllamaClient(client=http, sleeper=lambda _s: None))
    assert "400" in str(caught.value) and "grammar" in str(caught.value)
    assert calls == ["/api/chat"]


def test_work_folder_name_is_valid_on_windows() -> None:
    from testmender.pipeline import safe_dirname

    name = safe_dirname("R-1_C01_LLM_qwen2.5-coder:3b-instruct-q4_K_M_fs/v1_1_0")
    assert name == "R-1_C01_LLM_qwen2.5-coder_3b-instruct-q4_K_M_fs_v1_1_0"
