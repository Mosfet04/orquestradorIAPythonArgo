"""Configuração da aplicação."""

from __future__ import annotations

import ipaddress
import math
import os
import re
from dataclasses import dataclass, field
from typing import Literal
from urllib.parse import urlsplit

from src.infrastructure.config.secrets import DEFAULT_SECRETS_DIR
from src.infrastructure.providers.plugins import normalize_distribution_name
from src.infrastructure.security.ssrf import normalize_host

ENVIRONMENTS = ("development", "test", "staging", "production")

# Origens do CORS quando CORS_ALLOWED_ORIGINS não está definida (as de antes do F1-03).
DEFAULT_CORS_ALLOWED_ORIGINS = (
    "https://app.agno.com",
    "https://www.agno.com",
    "http://localhost:3000",
    "http://localhost:7777",
    "https://os.agno.com",
)

# Chaves de API da borda (F1-04): tamanho mínimo e como gerar uma.
API_KEY_MIN_LENGTH = 32
API_KEY_HINT = 'python -c "import secrets; print(secrets.token_urlsafe(32))"'

OTLP_PROTOCOLS = ("grpc", "http/protobuf")

# Consulta à revisão da config (FA-05): uma réplica serve a escrita de outra em até um ciclo.
DEFAULT_CONFIG_REVISION_POLL_SECONDS = 2.0

# Rótulo DNS (RFC 1123): letras, dígitos e hífen, sem hífen nas pontas, até 63 caracteres.
_DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")

# PLUGIN_ALLOWLIST (F2-03): nome de distribuição da PEP 508 e nome de entry point recomendado
# pela especificação de entry points; DYNAMIC_PROVIDER_SPECS: módulo:atributo, só identificadores.
_DIST_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")
_ENTRY_POINT_NAME = re.compile(r"[A-Za-z0-9_.-]+")
_IDENTIFIER_PATH = r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
_IMPORT_TARGET = re.compile(rf"{_IDENTIFIER_PATH}:{_IDENTIFIER_PATH}")

_TRUE = ("true", "1", "yes", "on")
_FALSE = ("false", "0", "no", "off")

# Backend da config de agentes/teams/tools (F2-06).
ConfigStoreName = Literal["mongo", "yaml"]
CONFIG_STORES: tuple[ConfigStoreName, ...] = ("mongo", "yaml")
_YAML_PATH_REQUIRED = "CONFIG_YAML_PATH é obrigatória com CONFIG_STORE=yaml (caminho do arquivo de config)"


@dataclass(frozen=True)
class AppConfig:
    """Configuração imutável da aplicação, carregada a partir de variáveis de ambiente."""

    mongo_connection_string: str
    mongo_database_name: str
    app_title: str
    app_host: str
    app_port: int
    log_level: str
    # None = defaults do cliente ollama/agno (OLLAMA_HOST, localhost ou Ollama Cloud com chave)
    ollama_base_url: str | None
    openai_api_key: str | None = None

    # ── OpenTelemetry / Observabilidade ──────────────────────────────
    otel_enabled: bool = True
    otel_exporter_endpoint: str = "http://localhost:4317"
    otel_exporter_protocol: str = "grpc"
    otel_logs_enabled: bool = True
    otel_service_name: str = "orquestrador-ia"

    # ── Borda HTTP ───────────────────────────────────────────────────
    environment: str = "development"
    # /docs, /redoc e /openapi.json; load() liga por padrão só em development
    enable_docs: bool = False
    cors_allowed_origins: tuple[str, ...] = DEFAULT_CORS_ALLOWED_ORIGINS
    # Chaves de API (F1-04). As duas ou nenhuma; fora do repr para não irem parar em log.
    api_key_run: str | None = field(default=None, repr=False)
    api_key_admin: str | None = field(default=None, repr=False)
    # Raiz dos api_key_ref "file:" (F2-01); repassada ao resolve_secret pelo composition root.
    secrets_dir: str = DEFAULT_SECRETS_DIR
    # Hosts aceitos em base_url de modelo/embedder vinda da config (F2-02), normalizados.
    model_base_url_allowlist: tuple[str, ...] = ()
    # Hosts do operador para a route de tool gravada pela API (FA-06), normalizados: aceitos em IP
    # privado/loopback e os únicos que recebem header por referência.
    tool_route_allowlist: tuple[str, ...] = ()
    # Plugins de provider por entry point (F2-03): "distribuição:nome", distribuição pela PEP 503.
    plugin_allowlist: tuple[str, ...] = ()
    # "módulo:atributo" de ProviderSpec por env: só com o flag e no modo dev local (F2-03).
    allow_dynamic_import: bool = False
    dynamic_provider_specs: tuple[str, ...] = ()
    # Backend da config de agentes/teams/tools (F2-06): "mongo" ou "yaml" (arquivo em config_yaml_path,
    # absoluto, conferido no startup; None com "mongo").
    config_store: ConfigStoreName = "mongo"
    config_yaml_path: str | None = None
    # Segundos entre as consultas à revisão da config no Mongo (FA-05): cada réplica relê e troca o runtime
    # quando outra grava. Sem efeito com "yaml" (a API não grava; o reload é manual).
    config_revision_poll_seconds: float = DEFAULT_CONFIG_REVISION_POLL_SECONDS

    def __post_init__(self) -> None:
        """``config_store`` só ``mongo`` ou ``yaml``; ``yaml`` exige caminho.

        Vale também para ``AppConfig`` montado à mão ou por ``dataclasses.replace``, que não passam
        por ``load``.
        """
        if self.config_store not in CONFIG_STORES:
            raise ValueError("CONFIG_STORE inválido. Use mongo ou yaml")
        if self.config_store == "yaml" and not self.config_yaml_path:
            raise ValueError(_YAML_PATH_REQUIRED)

    @classmethod
    def load(cls) -> AppConfig:
        """Carrega e valida configurações a partir de variáveis de ambiente."""
        environment = _environment()
        config_store, config_yaml_path = _config_store()
        config = cls(
            mongo_connection_string=os.getenv(
                "MONGO_CONNECTION_STRING",
                "mongodb://localhost:62659/?directConnection=true",
            ),
            mongo_database_name=os.getenv("MONGO_DATABASE_NAME", "agno"),
            app_title=os.getenv("APP_TITLE", "Orquestrador IA Otimizado"),
            # Vazio/em branco cai no loopback: host "" faria bind em todas as interfaces.
            app_host=(os.getenv("APP_HOST") or "").strip() or "127.0.0.1",
            app_port=int(os.getenv("APP_PORT", "7777")),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            ollama_base_url=(os.getenv("OLLAMA_BASE_URL") or "").strip() or None,
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            otel_enabled=os.getenv("OTEL_ENABLED", "true").lower() in ("true", "1", "yes"),
            otel_exporter_endpoint=os.getenv(
                "OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"
            ),
            otel_exporter_protocol=_otlp_protocol(),
            otel_logs_enabled=os.getenv("OTEL_LOGS_EXPORTER", "otlp").strip().lower() != "none",
            otel_service_name=os.getenv("OTEL_SERVICE_NAME", "orquestrador-ia"),
            environment=environment,
            enable_docs=_optional_bool(
                "ENABLE_DOCS", os.getenv("ENABLE_DOCS"), default=environment == "development"
            ),
            cors_allowed_origins=_cors_allowed_origins(),
            api_key_run=_api_key("API_KEY_RUN", os.getenv("API_KEY_RUN")),
            api_key_admin=_api_key("API_KEY_ADMIN", os.getenv("API_KEY_ADMIN")),
            secrets_dir=_secrets_dir(),
            model_base_url_allowlist=_host_allowlist(
                "MODEL_BASE_URL_ALLOWLIST", os.getenv("MODEL_BASE_URL_ALLOWLIST")
            ),
            tool_route_allowlist=_host_allowlist("TOOL_ROUTE_ALLOWLIST", os.getenv("TOOL_ROUTE_ALLOWLIST")),
            plugin_allowlist=_plugin_allowlist(),
            allow_dynamic_import=_optional_bool(
                "ALLOW_DYNAMIC_IMPORT", os.getenv("ALLOW_DYNAMIC_IMPORT"), default=False
            ),
            dynamic_provider_specs=_dynamic_provider_specs(),
            config_store=config_store,
            config_yaml_path=config_yaml_path,
            config_revision_poll_seconds=_config_revision_poll_seconds(),
        )
        config._validate()
        return config

    def _validate(self) -> None:
        """Valida campos obrigatórios."""
        if not self.mongo_connection_string:
            raise ValueError("MONGO_CONNECTION_STRING é obrigatória")
        if not self.mongo_database_name:
            raise ValueError("MONGO_DATABASE_NAME é obrigatório")
        self._validate_api_keys()

    def _validate_api_keys(self) -> None:
        """As duas chaves juntas (ou nenhuma) e diferentes entre si. Nunca cita o valor."""
        run, admin = self.api_key_run, self.api_key_admin
        if (run is None) != (admin is None):
            missing = "API_KEY_ADMIN" if admin is None else "API_KEY_RUN"
            raise ValueError(
                f"{missing} ausente: defina API_KEY_RUN e API_KEY_ADMIN juntas "
                f"(gere cada uma com: {API_KEY_HINT})"
            )
        if run is not None and run == admin:
            raise ValueError("API_KEY_RUN e API_KEY_ADMIN precisam ser diferentes")


def _otlp_protocol() -> str:
    """``OTEL_EXPORTER_OTLP_PROTOCOL``: ``grpc`` (padrão) ou ``http/protobuf``."""
    value = (os.getenv("OTEL_EXPORTER_OTLP_PROTOCOL") or "").strip().lower() or "grpc"
    if value not in OTLP_PROTOCOLS:
        raise ValueError(f"OTEL_EXPORTER_OTLP_PROTOCOL inválido. Use um de: {', '.join(OTLP_PROTOCOLS)}")
    return value


def _environment() -> str:
    """``ENVIRONMENT`` normalizado; vazio = development, fora da lista = erro."""
    value = (os.getenv("ENVIRONMENT") or "").strip().lower() or "development"
    if value not in ENVIRONMENTS:
        raise ValueError(
            f"ENVIRONMENT inválido: {value!r}. Use um de: {', '.join(ENVIRONMENTS)}"
        )
    return value


def _api_key(name: str, raw: str | None) -> str | None:
    """Chave de API do ambiente; vazia = ausente. Erros citam só o nome, nunca o valor."""
    value = (raw or "").strip()
    if not value:
        return None
    if len(value) < API_KEY_MIN_LENGTH:
        raise ValueError(
            f"{name} curta demais: use ao menos {API_KEY_MIN_LENGTH} caracteres (gere com: {API_KEY_HINT})"
        )
    # ASCII visível: o valor vai num header HTTP e é comparado byte a byte.
    if not all("!" <= char <= "~" for char in value):
        raise ValueError(
            f"{name} inválida: use só caracteres ASCII visíveis, sem espaços (gere com: {API_KEY_HINT})"
        )
    return value


def _secrets_dir() -> str:
    """``SECRETS_DIR``: vazio = ``/run/secrets``; relativo ou a raiz ``/`` = erro no startup."""
    value = (os.getenv("SECRETS_DIR") or "").strip()
    if not value:
        return DEFAULT_SECRETS_DIR
    if not os.path.isabs(value):
        raise ValueError("SECRETS_DIR deve ser um caminho absoluto")
    if os.path.normpath(value) in ("/", "//"):
        raise ValueError("SECRETS_DIR não pode ser a raiz do sistema de arquivos")
    return value


def _host_allowlist(env_name: str, raw: str | None) -> tuple[str, ...]:
    """``MODEL_BASE_URL_ALLOWLIST``/``TOOL_ROUTE_ALLOWLIST``: hosts separados por vírgula; vazio = nenhum.

    Só o host (nome DNS ou IP literal), sem esquema, porta, caminho nem curinga: a comparação
    é exata com o host da URL. Normaliza caixa, ponto final e a forma do IPv6.
    """
    hosts: dict[str, None] = {}
    for position, entry in enumerate((item.strip() for item in (raw or "").split(",")), start=1):
        if entry:
            hosts[_allowlisted_host(entry, position, env_name)] = None
    return tuple(hosts)


def _allowlisted_host(entry: str, position: int, env_name: str) -> str:
    """Host normalizado; inválido = ``ValueError`` com a posição, nunca a entrada.

    A entrada pode ser uma URL com credencial colada por engano.
    """
    name = normalize_host(entry)
    try:
        ipaddress.ip_address(name)
        return name  # IP literal, já na forma canônica
    except ValueError:
        pass
    if len(name) > 253 or not all(_DNS_LABEL.fullmatch(label) for label in name.split(".")):
        raise ValueError(
            f"{env_name} inválida: entrada {position} (contando da esquerda, separadas por "
            "vírgula) não é um host; use só o host (ex.: llm.interno.example), sem esquema, credencial, "
            "porta, caminho nem '*'"
        )
    return name


def _non_empty_entries(raw: str | None) -> list[tuple[int, str]]:
    """Entradas não vazias de uma env separada por vírgula, com a posição (1 = a primeira não vazia)."""
    entries = (item.strip() for item in (raw or "").split(","))
    return list(enumerate((entry for entry in entries if entry), start=1))


def _plugin_allowlist() -> tuple[str, ...]:
    """``PLUGIN_ALLOWLIST``: ``distribuição:nome`` por vírgula; vazio = nenhum plugin.

    A distribuição é normalizada pela PEP 503 (``Acme_Plugin`` = ``acme-plugin``); o nome do
    entry point é comparado exatamente. Inválida = erro com a posição, nunca o texto.
    """
    allowlist: list[str] = []
    for position, entry in _non_empty_entries(os.getenv("PLUGIN_ALLOWLIST")):
        dist, separator, name = entry.partition(":")
        dist, name = dist.strip(), name.strip()
        if not (separator and _DIST_NAME.fullmatch(dist) and _ENTRY_POINT_NAME.fullmatch(name)):
            raise ValueError(
                f"PLUGIN_ALLOWLIST inválida: entrada {position} (contando da esquerda as não vazias) não é "
                "distribuição:nome; use o nome da distribuição instalada e o nome do entry point do grupo "
                "orquestrador.providers (ex.: minha-dist:meu_provider)"
            )
        allowlist.append(f"{normalize_distribution_name(dist)}:{name}")
    return tuple(allowlist)


def _dynamic_provider_specs() -> tuple[str, ...]:
    """``DYNAMIC_PROVIDER_SPECS``: ``módulo:atributo`` por vírgula (só dev local, ver plugins.py)."""
    targets: list[str] = []
    for position, entry in _non_empty_entries(os.getenv("DYNAMIC_PROVIDER_SPECS")):
        if not _IMPORT_TARGET.fullmatch(entry):
            raise ValueError(
                f"DYNAMIC_PROVIDER_SPECS inválida: entrada {position} (contando da esquerda as não vazias) "
                "não é módulo:atributo (ex.: meu_pacote.provider:PROVIDER)"
            )
        targets.append(entry)
    return tuple(targets)


def _config_revision_poll_seconds() -> float:
    """``CONFIG_REVISION_POLL_SECONDS`` (vazio = 2): número finito maior que zero."""
    raw = (os.getenv("CONFIG_REVISION_POLL_SECONDS") or "").strip()
    if not raw:
        return DEFAULT_CONFIG_REVISION_POLL_SECONDS
    try:
        value = float(raw)
    except ValueError:
        value = math.nan
    if not (math.isfinite(value) and value > 0):
        raise ValueError("CONFIG_REVISION_POLL_SECONDS deve ser um número de segundos maior que zero")
    return value


def _config_store() -> tuple[ConfigStoreName, str | None]:
    """``CONFIG_STORE`` (vazio = mongo) e, com ``yaml``, ``CONFIG_YAML_PATH`` obrigatória.

    O arquivo é do operador (como o ``.env``), então não é confinado a um diretório: basta ser um
    arquivo regular legível (symlink vale, como o ``..data`` de um ConfigMap). Relativo é resolvido
    a partir do diretório de trabalho. Com ``mongo``, ``CONFIG_YAML_PATH`` é ignorada. Erros não
    ecoam o valor da variável.
    """
    store = (os.getenv("CONFIG_STORE") or "").strip().lower() or "mongo"
    if store == "mongo":
        return "mongo", None
    if store != "yaml":
        raise ValueError("CONFIG_STORE inválido. Use mongo ou yaml")
    raw_path = (os.getenv("CONFIG_YAML_PATH") or "").strip()
    if not raw_path:
        raise ValueError(_YAML_PATH_REQUIRED)
    path = os.path.abspath(raw_path)
    if not (os.path.isfile(path) and os.access(path, os.R_OK)):
        raise ValueError("CONFIG_YAML_PATH não aponta para um arquivo regular legível")
    return "yaml", path


def _optional_bool(name: str, raw: str | None, *, default: bool) -> bool:
    """Booleano de env; vazio = ``default``, valor desconhecido = erro (não adivinha nem ecoa o valor)."""
    value = (raw or "").strip().lower()
    if not value:
        return default
    if value in _TRUE:
        return True
    if value in _FALSE:
        return False
    raise ValueError(f"{name} inválido. Use true ou false")


def _cors_allowed_origins() -> tuple[str, ...]:
    """Origens separadas por vírgula; vazio = ``DEFAULT_CORS_ALLOWED_ORIGINS``.

    Cada origem é ``http(s)://host[:porta]``, exatamente como o navegador manda no header
    ``Origin`` (o Starlette compara a string inteira). ``*`` é recusado: com
    ``allow_credentials`` o Starlette ecoaria qualquer origem.
    """
    raw = os.getenv("CORS_ALLOWED_ORIGINS") or ""
    origins = tuple(origin.strip() for origin in raw.split(",") if origin.strip())
    for origin in origins:
        _validate_origin(origin)
    return origins or DEFAULT_CORS_ALLOWED_ORIGINS


def _validate_origin(origin: str) -> None:
    def invalid(reason: str) -> ValueError:
        return ValueError(
            f"CORS_ALLOWED_ORIGINS inválida: {origin!r} ({reason}); "
            "use http(s)://host[:porta], sem path, query, fragment nem '*'"
        )

    if origin == "*":
        raise invalid("'*' não é aceito com credenciais")
    if origin.lower() == "null":
        raise invalid("origem null não é aceita")
    parts = urlsplit(origin)
    if parts.scheme not in ("http", "https"):
        raise invalid("esquema deve ser http ou https")
    if not parts.hostname:
        raise invalid("sem host")
    if parts.username is not None or parts.password is not None:
        raise invalid("credenciais na URL não são aceitas")
    try:
        parts.port  # noqa: B018 - valida a porta (levanta ValueError se não for número)
    except ValueError:
        raise invalid("porta inválida") from None
    if parts.path == "/":
        raise invalid("barra final não faz parte da origem")
    if parts.path:
        raise invalid("path não faz parte da origem")
    if parts.query or "?" in origin:
        raise invalid("query não faz parte da origem")
    if parts.fragment or "#" in origin:
        raise invalid("fragment não faz parte da origem")
