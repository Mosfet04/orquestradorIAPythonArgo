"""Tratamento dos spans antes de saírem do processo: conteúdo de conversa fora, tokens viram métrica."""

from __future__ import annotations

from collections.abc import Sequence

from opentelemetry.sdk.trace import ReadableSpan, SpanProcessor
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult
from opentelemetry.trace import Status

from src.infrastructure.telemetry.metrics import TelemetryMetrics

_MODEL = "llm.model_name"
_INPUT_TOKENS = "llm.token_count.prompt"
_OUTPUT_TOKENS = "llm.token_count.completion"

# Lista de permissão, e não de bloqueio: atributo novo de uma biblioteca fica fora até ser avaliado. As opções
# ``OPENINFERENCE_HIDE_*`` não bastam: deixam passar ``tool.parameters`` e o texto das exceções.
EXPORTED_ATTRIBUTES = frozenset({
    "openinference.span.kind",
    "agno.agent.id",
    "agno.team.id",
    "agno.run.id",
    "tool.name",
    "llm.provider",
    _MODEL,
    _INPUT_TOKENS,
    _OUTPUT_TOKENS,
    "error.type",
    # HTTP, nas convenções antiga e atual do OTel. URL e path ficam fora: levam ids de sessão e query.
    "http.method",
    "http.request.method",
    "http.route",
    "http.status_code",
    "http.response.status_code",
})


class ContentFreeSpanExporter(SpanExporter):
    """Exporta só ``EXPORTED_ATTRIBUTES``: sem pergunta, resposta, argumento de tool, usuário ou texto de erro."""

    def __init__(self, exporter: SpanExporter) -> None:
        self._exporter = exporter

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        """Exporta cópias dos spans sem conteúdo."""
        return self._exporter.export([_without_content(span) for span in spans])

    def shutdown(self) -> None:
        """Encerra o exporter de destino."""
        self._exporter.shutdown()

    def force_flush(self, timeout_millis: int = 30_000) -> bool:
        """Repassa o flush ao exporter de destino."""
        return self._exporter.force_flush(timeout_millis)


class TokenUsageProcessor(SpanProcessor):
    """Soma em ``llm_tokens_total`` os tokens de cada chamada ao modelo, com ou sem streaming."""

    def on_end(self, span: ReadableSpan) -> None:
        """Registra os tokens se o span for de uma chamada ao modelo."""
        attributes = span.attributes or {}
        model = attributes.get(_MODEL)
        if not isinstance(model, str):
            return
        for direction, key in (("input", _INPUT_TOKENS), ("output", _OUTPUT_TOKENS)):
            count = attributes.get(key)
            if isinstance(count, int):
                TelemetryMetrics.record_llm_tokens(model, direction, count)


def _without_content(span: ReadableSpan) -> ReadableSpan:
    """Cópia só com os atributos permitidos, sem eventos (exceções) nem descrição de status."""
    return ReadableSpan(
        name=span.name,
        context=span.context,
        parent=span.parent,
        resource=span.resource,
        attributes={key: value for key, value in (span.attributes or {}).items() if key in EXPORTED_ATTRIBUTES},
        kind=span.kind,
        status=Status(span.status.status_code),
        start_time=span.start_time,
        end_time=span.end_time,
        instrumentation_scope=span.instrumentation_scope,
    )
