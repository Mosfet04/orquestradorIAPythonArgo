"""Spans saem sem conteúdo de conversa e os tokens das chamadas ao modelo viram métrica."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Iterator
from types import SimpleNamespace
from typing import Any

import pytest
from agno.agent import Agent
from agno.models.google import Gemini
from google.genai import types as genai
from openinference.instrumentation.agno import AgnoInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from src.infrastructure.runtime.agno.gemini_model import StreamErrorGemini
from src.infrastructure.telemetry import metrics as metrics_module
from src.infrastructure.telemetry.spans import EXPORTED_ATTRIBUTES, ContentFreeSpanExporter, TokenUsageProcessor

INSTRUCTIONS, QUESTION, ARGUMENT, TOOL_RESULT, ANSWER = (
    "marca-instrucao", "marca-pergunta", "marca-argumento", "marca-retorno", "marca-resposta"
)
USER, SESSION = "marca-usuario", "marca-sessao"
CONTENT = (INSTRUCTIONS, QUESTION, ARGUMENT, TOOL_RESULT, ANSWER, USER, SESSION)


class _ScriptedGeminiApi:
    """Primeira chamada pede a tool; a segunda responde ou falha com o texto da pergunta no erro."""

    def __init__(self, *, fails: bool) -> None:
        self._fails = fails
        self._calls = 0

    async def generate_content(self, **_: Any) -> genai.GenerateContentResponse:
        self._calls += 1
        if self._calls == 1:
            part = genai.Part(function_call=genai.FunctionCall(name="buscar", args={"consulta": ARGUMENT}))
        elif self._fails:
            raise RuntimeError(f"recusado: {QUESTION}")
        else:
            part = genai.Part(text=ANSWER)
        return genai.GenerateContentResponse(
            candidates=[genai.Candidate(content=genai.Content(role="model", parts=[part]), finish_reason="STOP")],
            usage_metadata=genai.GenerateContentResponseUsageMetadata(prompt_token_count=11, candidates_token_count=7),
        )


async def buscar(consulta: str) -> str:
    """Busca."""
    return TOOL_RESULT


@pytest.fixture
def tracing() -> Iterator[tuple[TracerProvider, InMemorySpanExporter]]:
    exported = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(TokenUsageProcessor())
    provider.add_span_processor(SimpleSpanProcessor(ContentFreeSpanExporter(exported)))
    yield provider, exported
    provider.shutdown()


@pytest.fixture
def token_reader(monkeypatch: pytest.MonkeyPatch) -> InMemoryMetricReader:
    reader = InMemoryMetricReader()
    counter = MeterProvider(metric_readers=[reader]).get_meter("teste").create_counter("llm_tokens_total")
    monkeypatch.setattr(metrics_module, "llm_tokens_total", counter)
    return reader


def _tokens(reader: InMemoryMetricReader) -> dict[tuple[str, str], int]:
    data = reader.get_metrics_data()
    if data is None:
        return {}
    points = data.resource_metrics[0].scope_metrics[0].metrics[0].data.data_points
    return {(p.attributes["model"], p.attributes["direction"]): p.value for p in points}


@pytest.mark.parametrize("fails", [False, True])
async def test_run_real_do_agno_exporta_spans_sem_conteudo_e_conta_tokens(monkeypatch, tracing, token_reader, fails):
    provider, exported = tracing
    instrumentor = AgnoInstrumentor()
    instrumentor.instrument(tracer_provider=provider)
    try:
        model = Gemini(id="gemini-teste", api_key="x")
        client = SimpleNamespace(aio=SimpleNamespace(models=_ScriptedGeminiApi(fails=fails)))
        monkeypatch.setattr(model, "get_client", lambda: client)
        agent = Agent(id="copiloto", model=model, tools=[buscar], instructions=INSTRUCTIONS, telemetry=False)
        await agent.arun(QUESTION, user_id=USER, session_id=SESSION)
    finally:
        instrumentor.uninstrument()

    spans = exported.get_finished_spans()
    assert {span.attributes["openinference.span.kind"] for span in spans} == {"AGENT", "LLM", "TOOL"}
    dump = json.dumps([json.loads(span.to_json()) for span in spans])
    assert [mark for mark in CONTENT if mark in dump] == []
    calls = 1 if fails else 2
    assert _tokens(token_reader) == {("gemini-teste", "input"): 11 * calls, ("gemini-teste", "output"): 7 * calls}


async def test_stream_do_gemini_do_registry_gera_um_span_llm_e_conta_tokens_uma_vez(monkeypatch, tracing, token_reader):
    """A subclasse chama o ``ainvoke_stream`` instrumentado do agno: a chamada não pode contar em dobro."""

    async def chunks() -> AsyncIterator[genai.GenerateContentResponse]:
        content = genai.Content(role="model", parts=[genai.Part(text=ANSWER)])
        yield genai.GenerateContentResponse(
            candidates=[genai.Candidate(content=content, finish_reason="STOP")],
            usage_metadata=genai.GenerateContentResponseUsageMetadata(prompt_token_count=11, candidates_token_count=7),
        )

    async def generate_content_stream(**_: Any) -> AsyncIterator[genai.GenerateContentResponse]:
        return chunks()

    provider, exported = tracing
    instrumentor = AgnoInstrumentor()
    instrumentor.instrument(tracer_provider=provider)
    try:
        model = StreamErrorGemini(id="gemini-teste", api_key="x")
        api = SimpleNamespace(generate_content_stream=generate_content_stream)
        monkeypatch.setattr(model, "get_client", lambda: SimpleNamespace(aio=SimpleNamespace(models=api)))
        agent = Agent(id="copiloto", model=model, telemetry=False)
        events = [event async for event in agent.arun(QUESTION, stream=True)]
    finally:
        instrumentor.uninstrument()

    assert "".join(event.content or "" for event in events) == ANSWER
    kinds = [span.attributes["openinference.span.kind"] for span in exported.get_finished_spans()]
    assert sorted(kinds) == ["AGENT", "LLM"]
    assert _tokens(token_reader) == {("gemini-teste", "input"): 11, ("gemini-teste", "output"): 7}


def test_exporter_preserva_identidade_do_span_e_so_atributos_permitidos(tracing):
    provider, exported = tracing
    tracer = provider.get_tracer("teste")
    attributes = {"http.route": "/agents/{agent_id}/runs", "http.url": f"http://x/sessions/{SESSION}"}
    with tracer.start_as_current_span("pai"), tracer.start_as_current_span("filho", attributes=attributes) as child:
        child.record_exception(ValueError(QUESTION))

    child_out, parent_out = exported.get_finished_spans()
    assert child_out.context == child.get_span_context()
    assert child_out.parent.span_id == parent_out.context.span_id
    assert child_out.end_time >= child_out.start_time
    assert dict(child_out.attributes) == {"http.route": "/agents/{agent_id}/runs"}
    assert child_out.events == ()


def test_span_sem_modelo_nao_conta_tokens(tracing, token_reader):
    provider, _ = tracing
    with provider.get_tracer("teste").start_as_current_span("GET", attributes={"llm.token_count.prompt": 5}):
        pass

    assert _tokens(token_reader) == {}


def test_lista_de_permissao_nao_inclui_campos_de_conteudo_ou_identidade():
    assert EXPORTED_ATTRIBUTES.isdisjoint(
        {"input.value", "output.value", "tool.parameters", "user.id", "session.id", "http.url", "url.full", "url.path"}
    )
