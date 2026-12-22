"""Erro da API do Gemini no meio do stream chega ao ``RunError`` com código e status, não com o repr do SDK."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from agno.agent import Agent
from google.genai import types as genai

from src.domain.entities.model_config import ModelConfig
from src.infrastructure.providers.builtins import BUILTIN_PROVIDERS
from src.infrastructure.providers.registry import ProviderRegistry

PARTS = ("Não ", "posso ", "informar.")
HIGH_DEMAND = "This model is currently experiencing high demand."


def _error(code: int, status: str, message: str) -> dict[str, Any]:
    return {"error": {"code": code, "message": message, "status": status}}


def _chunk(text: str) -> bytes:
    candidate = {"content": {"role": "model", "parts": [{"text": text}]}, "index": 0}
    return f"data: {json.dumps({'candidates': [candidate]})}\r\n\r\n".encode()


class _Stream(httpx.AsyncByteStream):
    """Entrega os trechos e depois ``tail``: bytes a mais ou uma exceção de conexão."""

    def __init__(self, tail: bytes | Exception) -> None:
        self._tail = tail

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for part in PARTS:
            yield _chunk(part)
        if isinstance(self._tail, Exception):
            raise self._tail
        yield self._tail


async def _run(monkeypatch: pytest.MonkeyPatch, response: httpx.Response) -> tuple[str, list[Any]]:
    """Run em stream com o modelo do registry e o SDK real, sobre transporte em memória."""
    monkeypatch.setenv("GEMINI_API_KEY", "chave-de-teste-sem-valor")
    model: Any = ProviderRegistry(BUILTIN_PROVIDERS).create_model(ModelConfig("gemini", "gemini-teste"))
    transport = httpx.MockTransport(lambda _request: response)
    model.client_params = {"http_options": genai.HttpOptions(async_client_args={"transport": transport})}
    agent = Agent(id="copiloto", model=model, telemetry=False)
    events = [event async for event in agent.arun("oi", stream=True, stream_events=True)]
    text = "".join(e.content for e in events if e.event == "RunContent" and e.content)
    return text, [e for e in events if e.event == "RunError"]


@pytest.mark.parametrize("prefix", ["", "data: "], ids=["json-solto", "sse"])
@pytest.mark.parametrize(
    "error",
    [
        _error(503, "UNAVAILABLE", HIGH_DEMAND),
        _error(429, "RESOURCE_EXHAUSTED", "Generate content requests per day limit exceeded"),
        _error(500, "INTERNAL", "Internal error encountered."),
    ],
    ids=["503", "429", "500"],
)
async def test_erro_no_meio_do_stream_leva_o_corpo_do_erro(monkeypatch, error, prefix):
    tail = f"{prefix}{json.dumps(error)}\r\n\r\n".encode()

    text, errors = await _run(monkeypatch, httpx.Response(200, stream=_Stream(tail)))

    assert text == "".join(PARTS)
    assert len(errors) == 1
    assert errors[0].error_type == "model_provider_error"
    assert json.loads(errors[0].content) == error


async def test_erro_antes_do_stream_continua_com_o_corpo_da_resposta(monkeypatch):
    error = _error(400, "INVALID_ARGUMENT", "Request inválido.")

    text, errors = await _run(monkeypatch, httpx.Response(400, json=error))

    assert text == ""
    assert [json.loads(e.content) for e in errors] == [error]


async def test_conexao_cortada_mantem_a_mensagem_da_rede(monkeypatch):
    cut = httpx.RemoteProtocolError("peer closed connection")

    text, errors = await _run(monkeypatch, httpx.Response(200, stream=_Stream(cut)))

    assert text == "".join(PARTS)
    assert [e.content for e in errors] == ["peer closed connection"]


async def test_stream_sem_erro_termina_sem_run_error(monkeypatch):
    text, errors = await _run(monkeypatch, httpx.Response(200, stream=_Stream(_chunk(" Fim."))))

    assert text == "".join(PARTS) + " Fim."
    assert errors == []
