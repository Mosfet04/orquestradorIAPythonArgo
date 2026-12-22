"""Métricas de negócio e sistema do Orquestrador IA.

Instrumentos registrados via OpenTelemetry Meter e exportados
automaticamente via OTLP push para Grafana Mimir.
"""

from __future__ import annotations

import time
from collections.abc import Generator
from contextlib import contextmanager

from opentelemetry import metrics

_meter = metrics.get_meter("orquestrador-ia", version="2.0.0")

# As faixas padrão do OTel (0, 5, 10, 25...) são para milissegundos: em segundos, quase tudo cairia na primeira.
_DURATION_BUCKETS_S = (0.1, 0.25, 0.5, 1, 2, 3, 4, 5, 7.5, 10, 15, 20, 30, 60, 120)

# ── Métricas de negócio ─────────────────────────────────────────────

agent_requests_total = _meter.create_counter(
    name="agent_requests_total",
    description="Total de requisições processadas por agentes",
    unit="1",
)

agent_response_duration = _meter.create_histogram(
    name="agent_response_duration_seconds",
    description="Duração das respostas dos agentes em segundos",
    unit="s",
    explicit_bucket_boundaries_advisory=_DURATION_BUCKETS_S,
)

# Fonte única: MetricsMiddleware (run de agente que falhou: exceção, status >= 400,
# evento SSE ``RunError`` ou JSON com ``status == "ERROR"``).
agent_errors_total = _meter.create_counter(
    name="agent_errors_total",
    description="Total de erros em requisições de agentes",
    unit="1",
)

agents_active = _meter.create_up_down_counter(
    name="agents_active",
    description="Número de requisições de agentes em andamento",
    unit="1",
)

team_requests_total = _meter.create_counter(
    name="team_requests_total",
    description="Total de requisições processadas por teams",
    unit="1",
)

# Fonte única: MetricsMiddleware (mesmos critérios de agent_errors_total, evento ``TeamRunError``).
team_errors_total = _meter.create_counter(
    name="team_errors_total",
    description="Total de erros em requisições de teams",
    unit="1",
)

agents_loaded = _meter.create_up_down_counter(
    name="agents_loaded",
    description="Número de agentes ativos carregados na memória",
    unit="1",
)

teams_loaded = _meter.create_up_down_counter(
    name="teams_loaded",
    description="Número de teams ativos carregados na memória",
    unit="1",
)

# ── Métricas de cache ───────────────────────────────────────────────

cache_hits_total = _meter.create_counter(
    name="cache_hits_total",
    description="Total de cache hits",
    unit="1",
)

cache_misses_total = _meter.create_counter(
    name="cache_misses_total",
    description="Total de cache misses",
    unit="1",
)

# ── Métricas de tools (HTTP e MCP) ──────────────────────────────────

tool_calls_total = _meter.create_counter(
    name="tool_calls_total",
    description="Total de chamadas a tools, por fonte e resultado",
    unit="1",
)

tool_call_duration = _meter.create_histogram(
    name="tool_call_duration_seconds",
    description="Duração das chamadas a tools em segundos",
    unit="s",
    explicit_bucket_boundaries_advisory=_DURATION_BUCKETS_S,
)

# ── Métricas de modelo ──────────────────────────────────────────────

llm_tokens_total = _meter.create_counter(
    name="llm_tokens_total",
    description="Total de tokens consumidos nos modelos, por direção (input/output)",
    unit="1",
)

# ── Métricas de startup ────────────────────────────────────────────

startup_duration = _meter.create_histogram(
    name="startup_duration_seconds",
    description="Duração do startup da aplicação em segundos",
    unit="s",
)


class TelemetryMetrics:
    """Facade para registrar métricas de forma simplificada."""

    @staticmethod
    def record_agent_request(agent_id: str, status: str = "success") -> None:
        """Registra uma requisição a um agente."""
        agent_requests_total.add(1, {"agent_id": agent_id, "status": status})

    @staticmethod
    def record_agent_error(agent_id: str) -> None:
        """Registra um erro em requisição de agente."""
        agent_errors_total.add(1, {"agent_id": agent_id})

    @staticmethod
    def record_agent_active(delta: int, agent_id: str = "") -> None:
        """Incrementa/decrementa o gauge de requests em andamento.

        Args:
            delta: +1 ao iniciar request, -1 ao finalizar.
            agent_id: Identificador do agente.
        """
        attrs = {"agent_id": agent_id} if agent_id else {}
        agents_active.add(delta, attrs)

    @staticmethod
    def record_agent_duration(agent_id: str, duration_s: float) -> None:
        """Registra a duração de uma resposta de agente."""
        agent_response_duration.record(duration_s, {"agent_id": agent_id})

    @staticmethod
    def record_team_request(team_id: str, status: str = "success") -> None:
        """Registra uma requisição a um team."""
        team_requests_total.add(1, {"team_id": team_id, "status": status})

    @staticmethod
    def record_team_error(team_id: str) -> None:
        """Registra um erro em requisição de team."""
        team_errors_total.add(1, {"team_id": team_id})

    @staticmethod
    def record_agents_loaded(count: int) -> None:
        """Define o número de agentes carregados."""
        agents_loaded.add(count)

    @staticmethod
    def record_teams_loaded(count: int) -> None:
        """Define o número de teams carregados."""
        teams_loaded.add(count)

    @staticmethod
    def record_cache_hit(cache_name: str = "agents") -> None:
        """Registra um cache hit."""
        cache_hits_total.add(1, {"cache": cache_name})

    @staticmethod
    def record_cache_miss(cache_name: str = "agents") -> None:
        """Registra um cache miss."""
        cache_misses_total.add(1, {"cache": cache_name})

    @staticmethod
    def record_tool_call(tool_id: str, source: str, result: str, duration_s: float) -> None:
        """Registra uma chamada a tool (``source`` e ``result`` do log de auditoria)."""
        attributes = {"tool_id": tool_id, "source": source}
        tool_calls_total.add(1, {**attributes, "result": result})
        tool_call_duration.record(duration_s, attributes)

    @staticmethod
    def record_llm_tokens(model: str, direction: str, count: int) -> None:
        """Soma tokens de entrada (``input``) ou de saída (``output``) de uma chamada ao modelo."""
        llm_tokens_total.add(count, {"model": model, "direction": direction})

    @staticmethod
    def record_startup_duration(duration_s: float) -> None:
        """Registra a duração do startup."""
        startup_duration.record(duration_s)

    @staticmethod
    @contextmanager
    def measure_duration(
        agent_id: str,
    ) -> Generator[None, None, None]:
        """Context manager para medir duração de uma operação de agente."""
        start = time.perf_counter()
        try:
            yield
        finally:
            elapsed = time.perf_counter() - start
            TelemetryMetrics.record_agent_duration(agent_id, elapsed)
