"""Configuração centralizada do OpenTelemetry SDK.

Inicializa TracerProvider, MeterProvider e LoggerProvider com exporters OTLP para qualquer backend
compatível, por gRPC (ex.: Grafana LGTM local) ou HTTP (ex.: Grafana Cloud). Headers de autenticação vêm de
``OTEL_EXPORTER_OTLP_HEADERS``, lida pelo próprio SDK. Os spans saem sem conteúdo de conversa (``spans.py``).
"""

from __future__ import annotations

import logging
import os
import socket
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter as GrpcMetricExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter as GrpcSpanExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter as HttpMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter as HttpSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import SERVICE_NAME, SERVICE_VERSION, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from src.infrastructure.telemetry.spans import ContentFreeSpanExporter, TokenUsageProcessor

if TYPE_CHECKING:
    from src.infrastructure.config.app_config import AppConfig

logger = logging.getLogger(__name__)

_OTLP_DEFAULT_GRPC_PORT = 4317
_HTTPS_PORT = 443
_CONNECTIVITY_TIMEOUT_S = 3

# ── Globals para shutdown controlado ────────────────────────────────
_tracer_provider: TracerProvider | None = None
_meter_provider: MeterProvider | None = None


def _build_resource(config: AppConfig) -> Resource:
    """Cria o Resource OTel com atributos do serviço."""
    return Resource.create(
        {
            SERVICE_NAME: config.otel_service_name,
            SERVICE_VERSION: "2.0.0",
            "deployment.environment": os.getenv("ENVIRONMENT", "development"),
            "service.namespace": "orquestrador-ia",
            "host.name": os.getenv("HOSTNAME", "localhost"),
        }
    )


def _uses_http(config: AppConfig) -> bool:
    return config.otel_exporter_protocol == "http/protobuf"


def _exporter_options(config: AppConfig, signal: str) -> dict[str, Any]:
    """Destino do sinal: em HTTP cada um tem o seu path; em gRPC, ``https://`` prevalece sobre ``insecure``."""
    endpoint = config.otel_exporter_endpoint
    if _uses_http(config):
        return {"endpoint": f"{endpoint.rstrip('/')}/v1/{signal}"}
    return {"endpoint": endpoint, "insecure": True}


def _setup_tracing(resource: Resource, config: AppConfig) -> TracerProvider:
    """Configura TracerProvider: tokens viram métrica e os spans saem sem conteúdo."""
    exporter_class = HttpSpanExporter if _uses_http(config) else GrpcSpanExporter
    exporter = exporter_class(**_exporter_options(config, "traces"))
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(TokenUsageProcessor())
    provider.add_span_processor(
        BatchSpanProcessor(
            ContentFreeSpanExporter(exporter),
            max_queue_size=2048,
            max_export_batch_size=512,
            schedule_delay_millis=5000,
        )
    )
    trace.set_tracer_provider(provider)
    return provider


def _setup_metrics(resource: Resource, config: AppConfig) -> MeterProvider:
    """Configura MeterProvider + PeriodicExportingMetricReader."""
    exporter_class = HttpMetricExporter if _uses_http(config) else GrpcMetricExporter
    exporter = exporter_class(**_exporter_options(config, "metrics"))
    reader = PeriodicExportingMetricReader(
        exporter,
        export_interval_millis=30_000,
    )
    provider = MeterProvider(resource=resource, metric_readers=[reader])
    metrics.set_meter_provider(provider)
    return provider


def _instrument_frameworks() -> None:
    """Aplica auto-instrumentação em frameworks usados pela app.

    O FastAPI não entra aqui: é instrumentado por app em ``AppFactory.create_app``
    (``instrument_app``, antes da pilha de middleware ser montada), nunca globalmente.

    - HTTPX: rastreia chamadas HTTP saintes (tools, APIs externas)
    - Agno: captura spans de execução de agentes/teams
    """
    try:
        from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

        HTTPXClientInstrumentor().instrument()
        logger.info("HTTPX instrumentado com sucesso")
    except Exception as exc:  # noqa: BLE001 - telemetria é opcional: o app sobe sem ela; logado
        logger.warning("Falha ao instrumentar HTTPX: %s", exc)

    try:
        from openinference.instrumentation.agno import AgnoInstrumentor

        AgnoInstrumentor().instrument()
        logger.info("Agno instrumentado com sucesso")
    except Exception as exc:  # noqa: BLE001 - telemetria é opcional: o app sobe sem ela; logado
        logger.warning("Falha ao instrumentar Agno: %s", exc)


def _setup_log_export(resource: Resource, config: AppConfig) -> None:
    """Configura exportação de logs via OTLP para Loki.

    Usa o LoggingHandler do OTel SDK para capturar logs do stdlib
    (structlog faz output via stdlib) e enviá-los via OTLP.
    """
    try:
        from opentelemetry._logs import set_logger_provider
        from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter as GrpcLogExporter
        from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter as HttpLogExporter
        from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
        from opentelemetry.sdk._logs.export import BatchLogRecordProcessor

        exporter_class = HttpLogExporter if _uses_http(config) else GrpcLogExporter
        log_exporter = exporter_class(**_exporter_options(config, "logs"))
        log_provider = LoggerProvider(resource=resource)
        log_provider.add_log_record_processor(BatchLogRecordProcessor(log_exporter))
        set_logger_provider(log_provider)

        # Adiciona handler ao root logger — captura tudo do stdlib/structlog
        handler = LoggingHandler(
            level=logging.INFO,
            logger_provider=log_provider,
        )
        logging.getLogger().addHandler(handler)
        logger.info("Log export OTLP configurado com sucesso")
    except Exception as exc:  # noqa: BLE001 - telemetria é opcional: o app sobe sem ela; logado
        logger.warning("Falha ao configurar log export OTLP: %s", exc)


def _check_otlp_connectivity(endpoint: str) -> bool:
    """Verifica se o endpoint OTLP está acessível via TCP.

    Teste rápido e não-bloqueante para diagnóstico no startup.
    Não impede a inicialização — apenas emite warning se falhar.
    """
    try:
        parsed = urlparse(endpoint)
        host = parsed.hostname or "localhost"
        port = parsed.port or (_HTTPS_PORT if parsed.scheme == "https" else _OTLP_DEFAULT_GRPC_PORT)
        sock = socket.create_connection((host, port), timeout=_CONNECTIVITY_TIMEOUT_S)
        sock.close()
        return True
    except OSError:
        return False


def setup_telemetry(config: AppConfig) -> None:
    """Inicializa toda a stack de telemetria OpenTelemetry.

    Deve ser chamada **antes** da criação de agentes e do mount do AgentOS,
    para que todos os spans gerados pelo agno/FastAPI sejam capturados.

    Args:
        config: Configuração da aplicação com endpoint OTLP.
    """
    global _tracer_provider, _meter_provider

    if not config.otel_enabled:
        logger.info("Telemetria OpenTelemetry desabilitada (OTEL_ENABLED=false)")
        return

    endpoint = config.otel_exporter_endpoint
    logger.info("Inicializando OpenTelemetry → endpoint=%s", endpoint)

    if not _check_otlp_connectivity(endpoint):
        logger.warning(
            "Endpoint OTLP %s não está acessível. "
            "Traces/métricas/logs NÃO serão exportados. "
            "Verifique se o Grafana LGTM está rodando (docker compose up grafana-lgtm).",
            endpoint,
        )

    resource = _build_resource(config)

    _tracer_provider = _setup_tracing(resource, config)
    logger.info("TracerProvider configurado")

    _meter_provider = _setup_metrics(resource, config)
    logger.info("MeterProvider configurado")

    if config.otel_logs_enabled:
        _setup_log_export(resource, config)

    _instrument_frameworks()
    logger.info("OpenTelemetry inicializado com sucesso")


def shutdown_telemetry() -> None:
    """Faz flush e shutdown dos providers para garantir envio pendente."""
    global _tracer_provider, _meter_provider

    if _tracer_provider:
        try:
            _tracer_provider.force_flush(timeout_millis=5000)
            _tracer_provider.shutdown()
            logger.info("TracerProvider encerrado")
        except Exception as exc:  # noqa: BLE001 - não impede o encerramento do app; logado
            logger.warning("Erro no shutdown do TracerProvider: %s", exc)
        _tracer_provider = None

    if _meter_provider:
        try:
            _meter_provider.force_flush(timeout_millis=5000)
            _meter_provider.shutdown()
            logger.info("MeterProvider encerrado")
        except Exception as exc:  # noqa: BLE001 - não impede o encerramento do app; logado
            logger.warning("Erro no shutdown do MeterProvider: %s", exc)
        _meter_provider = None
