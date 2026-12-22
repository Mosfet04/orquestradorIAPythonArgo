# 🤖 Orquestrador de Agentes IA

<div align="center">

![Python](https://img.shields.io/badge/python-v3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=FastAPI&labelColor=555&logoColor=white)
![MongoDB](https://img.shields.io/badge/-MongoDB-4DB33D?style=flat&logo=mongodb&logoColor=FFFFFF)
![agno](https://img.shields.io/badge/agno_v3.1-AI_Framework-purple)
![Grafana](https://img.shields.io/badge/-Grafana-000?&logo=Grafana)
[![Codacy Badge](https://app.codacy.com/project/badge/Grade/f3eb9c4f1d5e4960a5168e611dba7976)](https://app.codacy.com/gh/Mosfet04/orquestradorIAPythonArgo/dashboard?utm_source=gh&utm_medium=referral&utm_content=&utm_campaign=Badge_grade)
[![Codacy Badge](https://app.codacy.com/project/badge/Coverage/f3eb9c4f1d5e4960a5168e611dba7976)](https://app.codacy.com/gh/Mosfet04/orquestradorIAPythonArgo/dashboard?utm_source=gh&utm_medium=referral&utm_content=&utm_campaign=Badge_coverage)
![License](https://img.shields.io/badge/license-MIT-green.svg)

*Orquestrador de agentes de IA construído com arquitetura Onion (Clean Architecture), princípios SOLID e o framework **[agno v3.1](https://github.com/agno-agi/agno)***

[🇺🇸 English](README.en.md) | [🚀 Início Rápido](#-início-rápido) | [📚 Arquitetura](#-arquitetura)

</div>

---

## 📋 Índice

- [Visão Geral](#-visão-geral)
- [Início Rápido](#-início-rápido)
- [Exemplos de deploy](#️-exemplos-de-deploy)
- [Arquitetura](#-arquitetura)
- [Funcionalidades](#-funcionalidades)
- [Configuração](#-configuração)
- [Autenticação](#-autenticação)
- [Endpoints da API](#-endpoints-da-api)
- [Frontend (os.agno.com)](#-frontend-osagnocom)
- [Banco de Dados (MongoDB)](#-banco-de-dados-mongodb)
- [Sistema de Memória e RAG](#-sistema-de-memória-e-rag)
- [Testes](#-testes)
- [Guia para Desenvolvedores](#-guia-para-desenvolvedores)
- [Troubleshooting](#-troubleshooting)
- [Contribuição](#-contribuição)

---

## 🎯 Visão Geral

O **Orquestrador de Agentes IA** é uma aplicação que gerencia e orquestra múltiplos agentes de inteligência artificial. Cada agente, suas ferramentas (tools) e configurações são definidos **exclusivamente no MongoDB** — sem alterar código para adicionar agentes, trocar modelos ou vincular ferramentas.

### Principais Características

| Característica | Descrição |
|---|---|
| **Configuração Zero-Code** | Agentes, teams, tools e RAG configuráveis apenas no MongoDB |
| **Multi-Agent Teams** | Teams multi-agente com modos route, coordinate, broadcast e tasks |
| **Multi-Provider** | Ollama, OpenAI, Anthropic, Gemini, Groq e Azure |
| **RAG integrado** | Retrieval-Augmented Generation com embeddings persistidos no MongoDB |
| **RAG Hierárquico** | Árvore de documentos com busca semântica + hierárquica (Strategy Pattern) |
| **Memória inteligente** | Memória de longo prazo com sumários automáticos e perfil de usuário |
| **Observabilidade via Grafana LGTM** | Traces, métricas e logs agora são enviados ao Grafana (Tempo, Loki, Prometheus) usando OpenTelemetry. O MongoDB não é mais utilizado para observabilidade.|
| **AgentOS + AG-UI** | Interface web via [os.agno.com](https://os.agno.com) com streaming SSE |
| **Arquitetura limpa** | Camadas Domain → Application → Infrastructure → Presentation |
| **Testes unitários, de contrato e golden** | Cobertura ~93% (branch) de todas as camadas |

---

## 🚀 Início Rápido

### Pré-requisitos

- **Python 3.11+** (recomendado; 3.9+ com limitações)
- **MongoDB 4.4+** (local ou Atlas); o RAG semântico exige Atlas Vector Search: MongoDB Atlas ou o Atlas Local do `docker-compose.dev.yml` (ver [Rodar localmente](#rodar-localmente-passo-a-passo))
- **Git**

### Instalação Local

```bash
# 1. Clone o repositório
git clone https://github.com/Mosfet04/orquestradorIAPythonArgo.git
cd orquestradorIAPythonArgo

# 2. Crie e ative o ambiente virtual
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate

# 3. Instale as dependências (versões fixas, com verificação de hash)
pip install --require-hashes -r requirements.lock
# para desenvolvimento (testes, ruff, mypy, import-linter...):
# pip install --require-hashes -r requirements.lock -r requirements-dev.lock

# 4. Configure as variáveis de ambiente
cp .env.example .env   # ou crie manualmente (veja seção Configuração)

# 5. Inicie a aplicação
python app.py
```

#### Dependências e arquivos de lock

| Arquivo | Papel |
|---|---|
| `requirements.in` | Dependências diretas de runtime (`agno==3.1.12` exato) |
| `requirements.lock` | Gerado por `pip-compile --generate-hashes`; versões exatas + hashes |
| `requirements-mcp.in` / `requirements-mcp.lock` | Extra opcional `mcp` (tools de servidor MCP), com `-c requirements.lock` |
| `requirements-dev.in` / `requirements-dev.lock` | Testes e ferramentas de qualidade (pytest, pytest-randomly, pytest-xdist, ruff, mypy, import-linter, bandit, pip-audit, diff-cover, respx, pip-tools) e o extra `mcp` |
| `requirements.txt` | Só compatibilidade: `-r requirements.lock` |

- O lock é gerado em Linux/CPython 3.12 e validado para Linux CPython 3.11/3.12 (Docker e CI). No Windows nativo, se o `--require-hashes` falhar, use WSL/Docker ou regenere o lock localmente.
- `uvloop` só é instalado fora do Windows (`sys_platform != "win32"`); o `app.py` o importa com guarda e só o usa fora do Windows (no Windows, loop padrão).
- Extras opcionais, **não instalados por padrão** (fora do lock): `PyJWT` (auth JWT do AgentOS), `anthropic` e `groq` (providers de modelo). Para adotar um deles, acrescente-o ao `requirements.in` e regenere o lock. Sem o pacote, agente/team com aquele provider não carrega e o log diz qual pacote instalar (ex.: `pip install groq`).
- Extra `mcp` (tools de servidor MCP, F4-02): lock próprio com hash, `requirements-mcp.in`/`requirements-mcp.lock` (`mcp<2`), fora do lock de runtime: `pip install --require-hashes -r requirements.lock -r requirements-mcp.lock` (imagem: `docker build --build-arg WITH_MCP=true .`). Sem ele o app sobe e a tool MCP é recusada com log que diz o que instalar. O lock de dev já o inclui (a suíte testa o cliente MCP).
- Nunca edite um `.lock` à mão. Comandos de regeneração: [CONTRIBUTING.md](CONTRIBUTING.md#dependencies-and-lock-files).

### Com Docker Compose

Nenhuma credencial fica nos arquivos compose: tudo vem do `.env`, e as variáveis obrigatórias (`${VAR:?}`) fazem o compose recusar subir se estiverem vazias.

```bash
git clone https://github.com/Mosfet04/orquestradorIAPythonArgo.git
cd orquestradorIAPythonArgo
cp .env.example .env   # preencha MONGO_CONNECTION_STRING, API_KEY_RUN e API_KEY_ADMIN (e MONGO_ROOT_*/MONGO_EXPRESS_* para o modo dev)

# Só a aplicação (porta 7777), com MongoDB/Ollama externos definidos no .env.
# Exige MONGO_CONNECTION_STRING, API_KEY_RUN e API_KEY_ADMIN (o container faz bind em 0.0.0.0).
docker compose up -d

# Desenvolvimento: aplicação + MongoDB Atlas Local + Ollama + mongo-express locais
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```

- O app no container recebe do `.env` as chaves de provider, `ENVIRONMENT`, `USE_TLS` etc. (repasse puro: variável ausente no `.env` fica ausente no container); `APP_HOST`/`APP_PORT` ficam com o Dockerfile.
- `docker-compose.yml` só tem o app, endurecido (`no-new-privileges`, `cap_drop: ALL`, `read_only` com `/tmp` em tmpfs, sem bind mount) e sem porta de banco.
- `docker-compose.dev.yml` acrescenta MongoDB Atlas Local (27017; com vector search), Ollama (11434) e mongo-express (8081), com porta publicada só em `127.0.0.1`, e aponta o app do container para eles (`mongodb://...@mongodb:27017/...&directConnection=true`, `OLLAMA_BASE_URL=http://ollama:11434`), independente do que o `.env` usa para rodar o app no host. `MONGO_ROOT_USERNAME`/`MONGO_ROOT_PASSWORD` entram numa URL: use valores URL-safe. Passo a passo em [Rodar localmente](#rodar-localmente-passo-a-passo).
- `OLLAMA_BASE_URL` vazio deixa o cliente ollama/agno decidir (`OLLAMA_HOST`, `http://localhost:11434` ou Ollama Cloud com só a `OLLAMA_API_KEY`).
- A imagem (Python 3.12) instala só pelo `requirements.lock` com hash, roda como UID/GID 10001 sem privilégios, faz bind em `0.0.0.0` (`APP_HOST` do Dockerfile) e tem HEALTHCHECK em `/livez` (público, sem dependências). Fora do container o default de `APP_HOST` é `127.0.0.1`.
- O `.dockerignore` é uma allowlist: só `app.py`, `src/`, `docs/` (sem `docs/roadmap` e `docs/qa`) e `requirements.lock` entram no contexto de build (sem `.env*`, `*.env`, `.envrc`, `*.log` e `__pycache__`, inclusive em subpastas). Arquivo novo que a imagem precise tem de ser reincluído lá.
- O Grafana LGTM não faz parte deste compose: aponte `OTEL_EXPORTER_OTLP_ENDPOINT` para o seu coletor (ou `OTEL_ENABLED=false`).

### Rodar localmente (passo a passo)

O `docker-compose.dev.yml` sobe o MongoDB como **MongoDB Atlas Local** (`mongodb/mongodb-atlas-local`, tag datada): MongoDB 8.0 num replica set de um nó com o `mongot`, o processo do Atlas Search/Vector Search. O RAG semântico precisa dele: o vector store `MongoDb` do agno cria um índice `vectorSearch` (`vector_index_1`, `numDimensions` = `dimensions` do embedder) na collection `rag_<agent_id>` e consulta com `$vectorSearch`, que o `mongod` comum não tem (nele o agente sobe sem RAG).

**Pré-requisitos:** Docker ≥ 27 com Compose v2, ~2 GB de RAM livres para a infra (o Atlas Local ocupa ~650 MB parado; modelos do Ollama são à parte) e, para o modo (a), Python 3.11+.

**1. `.env`** (nunca versionado):

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(32))"   # rode duas vezes: API_KEY_RUN e API_KEY_ADMIN
```

Preencha no `.env`:

| Variável | Valor |
|---|---|
| `MONGO_ROOT_USERNAME`, `MONGO_ROOT_PASSWORD` | usuário root criado no primeiro start do Atlas Local; só letras, dígitos, `-`, `_`, `.` (entram numa URL) |
| `MONGO_EXPRESS_USERNAME`, `MONGO_EXPRESS_PASSWORD` | login do mongo-express |
| `API_KEY_RUN`, `API_KEY_ADMIN` | as duas chaves geradas acima (diferentes entre si) |
| `MONGO_CONNECTION_STRING` | modo (a): `mongodb://<MONGO_ROOT_USERNAME>:<MONGO_ROOT_PASSWORD>@localhost:27017/?directConnection=true`. Modo (b): qualquer valor não vazio (o arquivo base exige; o override monta a URL do container) |
| `OTEL_ENABLED` | `false` se não houver coletor OTLP rodando |

- `directConnection=true` é obrigatório: o replica set anuncia o host interno do container, e sem ele o driver tenta esse host e dá `ServerSelectionTimeoutError`. Sem `/<banco>` no caminho a autenticação já é no `admin`; com `/<banco>` (como na URL do container), acrescente `authSource=admin`.
- O compose exige todas essas variáveis mesmo quando você sobe só parte dos serviços.
- Mantenha `MONGO_DATABASE_NAME=agno` para usar o seed: o `mongo-init/init-db.js` grava no banco `agno`.

**2. Infra no Docker.** No primeiro start (volumes vazios) o Atlas Local cria o usuário root e roda `mongo-init/init-db.js` (agentes, tools e team de exemplo no banco `agno`); nas próximas subidas, o init não roda de novo. Fica `healthy` em ~15 s.

```bash
COMPOSE="docker compose -f docker-compose.yml -f docker-compose.dev.yml"
$COMPOSE up -d mongodb mongo-express   # + ollama, se não houver Ollama instalado no host
$COMPOSE ps                            # mongodb: (healthy)
```

**3a. Modo (a): infra no Docker, app no host** (debug, reload rápido):

```bash
python -m venv .venv
source .venv/bin/activate                       # Windows: .\.venv\Scripts\Activate.ps1
pip install --require-hashes -r requirements.lock
python app.py                                   # lê o .env; http://127.0.0.1:7777
```

`OLLAMA_BASE_URL` vazio usa o Ollama em `http://localhost:11434` (o do host ou o serviço `ollama` do compose, publicado em `127.0.0.1:11434`; não suba os dois). Config em arquivo em vez das coleções: `CONFIG_STORE=yaml` e `CONFIG_YAML_PATH=config.example.yaml` (mesmo conteúdo do seed; o Mongo continua obrigatório).

**3b. Modo (b): tudo no Docker:**

```bash
$COMPOSE up -d --build    # app (build da imagem), mongodb, ollama, mongo-express
$COMPOSE logs -f app
```

O app espera o `mongodb` ficar `healthy` (`depends_on: service_healthy`) e roda com `ENVIRONMENT=development`, mas exige as chaves da API (o container faz bind em `0.0.0.0`).

**4. Ollama: modelos para rodar sem chave de provider.** Os agentes do seed usam `factoryIaModel: "ollama"` e `model: "qwen3"`; para RAG, um modelo de embedding:

```bash
ollama pull qwen3 && ollama pull nomic-embed-text                       # Ollama no host
$COMPOSE exec ollama ollama pull qwen3 && $COMPOSE exec ollama ollama pull nomic-embed-text   # serviço do compose
```

O seed não tem agente com RAG. Crie um (pelo `POST /admin/config/agents`, ou no mongo-express/`mongosh` seguido de `POST /admin/config/reload`; ver [Rotas Administrativas](#rotas-administrativas-customizadas)):

```javascript
// $COMPOSE exec mongodb mongosh -u <MONGO_ROOT_USERNAME> -p --authenticationDatabase admin agno
// (o -p pede a senha no terminal; depois cole o comando abaixo no prompt do mongosh)
db.agents_config.insertOne({
  "id": "rag-assistant",
  "nome": "RAG Assistant",
  "factoryIaModel": "ollama",
  "model": "qwen3",
  "descricao": "Responde com base em docs/basic-prog.txt",
  "prompt": ["Responda usando a base de conhecimento."],
  "tools_ids": [],
  "rag_config": {
    "active": true,
    "doc_name": "basic-prog.txt",
    "factoryIaModel": "ollama",
    "model": "nomic-embed-text"
  },
  "user_memory_active": false,
  "summary_active": false,
  "active": true
});
```

- O embedder é referenciado no `rag_config` (`factoryIaModel` + `model`) e o servidor é o `OLLAMA_BASE_URL` do processo.
- `model_params.dimensions` é opcional (F2-11): sem ele, o app descobre a dimensão real do modelo no startup com uma embedding curta (sonda, uma vez por embedder; 768 no `nomic-embed-text`) e cria o índice com ela. Com ele (ex.: `"model_params": {"dimensions": 768}`), vale o valor escrito e não há sonda.
- **Puxe o modelo de embedding antes do primeiro start do agente.** Sem ele, a sonda falha (prazo de 15 s, ou o `model_params.timeout`) e o agente sobe sem RAG (log de erro `Sonda de dimensão do embedder falhou`, com `error_type`); depois do `pull`, reinicie o app. Se a `rag_<agent_id>` já tiver índice vetorial de um startup anterior, o agente sobe com RAG usando a dimensão desse índice, sem reindexar, e a busca volta quando o Ollama voltar. Embedding vazio nunca é gravado, e uma `rag_<agent_id>` gravada antes do F2-11 com embedding vazio ou índice de outra dimensão é corrigida no startup (índice recriado, chunks reindexados no lugar): não precisa mais de `drop()` manual. O índice declara também `user_id` como filtro (o agno 3.x filtra a busca por usuário): índice antigo sem o filtro é recriado uma vez no startup, e chunk gravado sem `user_id` passa a `user_id: null` (compartilhado; log `Chunks do RAG sem user_id marcados como compartilhados`).

**5. Fumaça** (as chaves são lidas sem eco, para não irem ao histórico do shell):

```bash
read -rs API_KEY_RUN; export API_KEY_RUN         # cole a API_KEY_RUN do .env
read -rs API_KEY_ADMIN; export API_KEY_ADMIN     # cole a API_KEY_ADMIN do .env
curl -s http://localhost:7777/livez                                             # {"status":"ok"}
curl -s -H "Authorization: Bearer $API_KEY_ADMIN" http://localhost:7777/admin/health   # mongodb healthy
curl -s -H "Authorization: Bearer $API_KEY_RUN" http://localhost:7777/agents      # ids do seed (+ rag-assistant)
curl -s -H "Authorization: Bearer $API_KEY_RUN" -X POST http://localhost:7777/agents/rag-assistant/runs \
  -F message="Segundo a base de conhecimento, o que é uma variável?" -F stream=false
```

No startup do `rag-assistant` o log mostra `Dimensão do embedder obtida pela sonda` (`dimensions=768`), `Search index 'vector_index_1' created successfully` e `Documento RAG inserido`; no Mongo, `rag_rag-assistant` tem os chunks com `embedding` de 768 posições.

**6. mongo-express:** http://127.0.0.1:8081, com `MONGO_EXPRESS_USERNAME`/`MONGO_EXPRESS_PASSWORD`.

**7. Testes live** contra o Atlas Local (cada teste cria e apaga um banco `orq_live_<id>`; não toca no `agno`):

```bash
pip install --require-hashes -r requirements.lock -r requirements-dev.lock   # pytest vem do lock de dev
read -r MONGO_USER                               # MONGO_ROOT_USERNAME do .env
read -rs MONGO_PW                                # MONGO_ROOT_PASSWORD do .env (sem eco)
MONGO_LIVE_URL="mongodb://${MONGO_USER}:${MONGO_PW}@localhost:27017/?directConnection=true" pytest -m live -rs
```

**8. Parar e limpar:** `$COMPOSE down` mantém os dados (volumes `mongodb_atlas_db`, `mongodb_atlas_configdb`, `mongodb_atlas_mongot`); `$COMPOSE down -v` apaga todos os volumes do projeto, inclusive o `ollama_data` (modelos baixados). Para zerar só o Mongo (o próximo start roda o init de novo): `$COMPOSE down` e `docker volume rm <projeto>_mongodb_atlas_db <projeto>_mongodb_atlas_configdb <projeto>_mongodb_atlas_mongot` (`<projeto>` = nome do diretório em minúsculas; confira com `docker volume ls --filter name=mongodb_atlas`). O `hostname: mongodb` fixo do serviço é necessário: o replica set guarda o hostname em `/data/db`, e com outro hostname o nó não volta a ser primário.

#### Atualizar do agno 2.5.8 para o 3.1.12

O agno 3.1.12 guarda cada run num documento de `agno_runs` (no 2.5.8 ficavam no campo `runs` da sessão). A migração é explícita, não roda no startup e não apaga o campo legado: `python -m src.infrastructure.runtime.agno.session_migration` (migra e confere), com `--check` (só confere) e `--down` (desfaz); saída 0 ok, 1 pendência, 2 falha. Faça backup (`mongodump`), deploy, migração e verificação **antes de liberar tráfego**. Passo a passo, rollback e mudanças de contrato REST/AG-UI: [runbook da virada para o agno 3.1.12](docs/runbooks/f3-agno-3.md).

#### Migrar os dados do MongoDB 7 antigo

Até o F2-10 o `docker-compose.dev.yml` usava `mongo:7` com o volume `mongodb_data`. O Atlas Local usa volumes novos (o volume antigo não é tocado nem apagado). Para levar sessões, memórias e configs:

```bash
docker volume ls --filter name=mongodb_data      # ex.: orquestradoriapythonargo_mongodb_data
$COMPOSE up -d mongodb                           # Atlas Local healthy (volumes novos)

# mongo:7 sobre o volume antigo, sem rede (o dump sai pelo docker exec)
docker run -d --name orq-mongo7-migracao --network none -v <volume antigo>:/data/db mongo:7.0.43-jammy
docker exec orq-mongo7-migracao mongodump --archive --db agno \
  | $COMPOSE exec -T mongodb sh -c 'mongorestore --archive --drop --nsInclude "agno.*" \
      --username "$MONGODB_INITDB_ROOT_USERNAME" --password "$MONGODB_INITDB_ROOT_PASSWORD" \
      --authenticationDatabase admin'
docker rm -f -v orq-mongo7-migracao
```

- Nenhum segredo passa pelo seu shell nem pelo argv do `docker compose`: o `mongorestore` roda dentro do container do Atlas Local e lê usuário e senha das `MONGODB_INITDB_ROOT_*` que o compose já passou a ele. A senha aparece, sim, no argv do `mongorestore` dentro do container enquanto o restore roda (no Docker Engine nativo do Linux, visível no `ps` do host); rode a migração numa máquina sem outros usuários. Se `MONGO_DATABASE_NAME` não for `agno`, ajuste `--db` e `--nsInclude`.
- `--drop` troca cada coleção do dump pela versão antiga (inclusive as do seed); coleções que só existem no Atlas Local ficam.
- O dump não leva índices de busca vetorial (o `mongod` 7 não tem); o agno os recria em `rag_<agent_id>` no próximo startup do agente.
- Confira os dados antes de apagar o volume antigo (`docker volume rm <volume antigo>`).

### Verificação

Após iniciar, acesse (com chaves configuradas, todas exceto `/livez` pedem `Authorization: Bearer <chave>`; ver [Autenticação](#-autenticação)):

| URL | Descrição |
|---|---|
| http://localhost:7777/health | Health check (AgentOS nativo) |
| http://localhost:7777/docs | Documentação OpenAPI / Swagger (por padrão só com `ENVIRONMENT=development`; ver `ENABLE_DOCS`) |
| http://localhost:7777/config | Configuração do AgentOS (agentes, databases) |
| http://localhost:7777/agents | Lista de agentes ativos |
| http://localhost:3000 | UI Grafana (dashboards, traces, métricas, logs) |

---


## ☁️ Exemplos de deploy

O orquestrador é agnóstico a cloud e provedores (base em `Dockerfile` e `docker-compose.yml`). A pasta `deploy/` reúne receitas opcionais de referência:

- **Azure Container Apps (custo zero)** — [deploy/azure/](deploy/azure/README.md): ambiente Consumption dentro da cota grátis (0 a 1 réplica, sem Log Analytics), imagem pública no GHCR, MongoDB Atlas M0 e Gemini no plano grátis, com uma trava que apaga o app no primeiro centavo cobrado (budget + Action Group + runbook). O guia cobre os limites do "custo zero" (só a Azure for Students tem teto real) e o passo a passo completo.

---

## 📊 Observabilidade (Grafana LGTM)

Toda a observabilidade (traces, métricas, logs) agora é feita pela stack Grafana LGTM:

- **Grafana Tempo**: Traces
- **Grafana Loki**: Logs
- **Prometheus/Mimir**: Métricas
- **Grafana**: Dashboards (inclui Datadog-style)

O SDK OpenTelemetry é usado para exportar todos os dados de telemetria. O MongoDB não é mais utilizado para armazenar traces ou logs.

Métricas de run (`MetricsMiddleware`, só `POST /agents/{id}/runs` e `POST /teams/{id}/runs`; cada request conta no máximo um erro):

- `agent_errors_total{agent_id}` / `team_errors_total{team_id}`: run com falha. O Agno captura a exceção do run e o AgentOS responde 200, então o middleware também lê a resposta: evento SSE `RunError` (agente) ou `TeamRunError` (team; `RunError` de membro dentro do stream do team não conta), ou JSON (`stream=false`) com `status == "ERROR"` no topo. Exceção que escapa da rota e status >= 400 também contam. Cancelamento pelo cliente não é erro.
- `agent_requests_total{agent_id}` / `team_requests_total{team_id}`: requests de run, com `status="error"` quando o run falhou (senão `"success"`); resposta 4xx (ex.: id inexistente ou form inválido) é registrada como `unknown`.
- `agents_active{agent_id}`: runs de agente em andamento; sempre liberado ao fim do request, inclusive com exceção ou cancelamento.
- `tool_calls_total{tool_id, source, result}` e `tool_call_duration_seconds{tool_id, source}`: chamadas de tool; `source` é `http` ou `mcp` e `result` é `ok`, `error`, `refused` ou `cancelled` (os do log de auditoria).
- `llm_tokens_total{model, direction}`: tokens de entrada (`input`) e saída (`output`) por modelo. No Gemini, os tokens de raciocínio não entram em `output`.

**Privacidade**: os spans saem só com os atributos de `EXPORTED_ATTRIBUTES` (`src/infrastructure/telemetry/spans.py`). Pergunta, resposta, prompt, argumentos e retorno de tool, `user_id`, `session_id` e texto de exceção nunca são exportados.

**Backend por HTTP (ex.: Grafana Cloud)**: `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf`, `OTEL_EXPORTER_OTLP_ENDPOINT` com a URL base e `OTEL_EXPORTER_OTLP_HEADERS` com a autenticação (segredo). `OTEL_LOGS_EXPORTER=none` desliga só os logs. Exemplo no `.env.example`.

Falha ao carregar agentes/teams do config store fica no log, não nessas métricas.

---

## 🏗️ Arquitetura

A aplicação segue a **Arquitetura Onion** (também chamada Clean Architecture / Hexagonal). A regra de ouro é: **dependências apontam para dentro** — camadas externas dependem das internas, nunca o contrário.

```mermaid
graph TB
    subgraph "🎯 Domain - Núcleo"
        E["Entities<br/>(AgentConfig, TeamConfig, Tool, RagConfig)"]
        RP["Ports<br/>(ILogger, IModelFactory, IEmbedderFactory,<br/>IToolFactory, AgentRuntime)"]
        RI["Repository Interfaces<br/>(IAgentConfigRepository,<br/>ITeamConfigRepository, IToolRepository)"]
    end

    subgraph "📋 Application"
        UC["Use Cases<br/>(GetActiveAgentsUseCase,<br/>GetActiveTeamsUseCase)"]
        AS["Services<br/>(DocumentIndexingService,<br/>KnowledgeSearchFactory)"]
    end

    subgraph "🔧 Infrastructure"
        DB["Repositories MongoDB"]
        WEB["Web - AppFactory + Middleware"]
        HTTP["HttpToolFactory"]
        PROV["ProviderRegistry<br/>(modelos e embedders)"]
        RT["AgnoRuntime<br/>(AgentFactoryService, TeamFactoryService,<br/>guardrail de user_id, tool hierárquica)"]
        LOG["Logging Structlog"]
        DI["DependencyContainer"]
    end

    subgraph "🌐 Presentation"
        CTRL["OrquestradorController"]
    end

    subgraph "🤖 Framework Externo"
        AGNO["agno v2.5<br/>(Agent, AgentOS, Knowledge, MongoDb)"]
        FAST["FastAPI"]
    end

    CTRL --> UC
    UC --> RP
    UC --> RI
    AS --> E
    AS --> RI
    AS --> RP
    DB -.->|implementa| RI
    HTTP -.->|implementa| RP
    PROV -.->|implementa| RP
    RT -.->|implementa| RP
    RT --> AS
    RT --> AGNO
    DI --> PROV
    DI --> RT
    DI --> CTRL
    DI --> AS
    DI --> DB
    WEB --> DI
    WEB --> FAST
    WEB --> AGNO

    style E fill:#e1f5fe
    style RP fill:#e1f5fe
    style RI fill:#e1f5fe
    style UC fill:#f3e5f5
    style AS fill:#f3e5f5
    style CTRL fill:#e8f5e9
    style AGNO fill:#fff3e0
```

### Estrutura de Pastas

```
orquestradorIAPythonArgo/
├── app.py                          # Ponto de entrada — cria o FastAPI app
├── pyproject.toml                  # Config. das ferramentas (ruff, mypy, pytest, coverage, import-linter, bandit)
├── requirements.in / .lock         # Dependências de runtime (lock com hashes)
├── requirements-dev.in / .lock     # Dependências de desenvolvimento (lock com hashes)
├── docker-compose.yml              # MongoDB + Ollama + Grafana LGTM + App
├── Dockerfile                      # Build da imagem Docker
├── .env                            # Variáveis de ambiente (NÃO commitado)
├── docs/                           # Documentos para RAG (ex: basic-prog.txt)
├── mongo-init/                     # Scripts de inicialização do MongoDB
│   └── init-db.js
├── logs/                           # Logs da aplicação
│
├── src/
│   ├── domain/                     # 🎯 CAMADA DE DOMÍNIO (sem dependências externas)
│   │   ├── entities/
│   │   │   ├── agent_config.py     #   Entidade: configuração de um agente
│   │   │   ├── team_config.py      #   Entidade: configuração de um team multi-agente
│   │   │   ├── tool.py             #   Entidade: ferramenta HTTP (Tool, ToolParameter)
│   │   │   ├── rag_config.py       #   Entidade: configuração de RAG + SearchStrategy
│   │   │   ├── document_node.py    #   Entidade: nó hierárquico (Document/Section/Chunk)
│   │   │   └── search_result.py    #   Entidade: resultado de busca RAG
│   │   ├── ports/                  #   Contratos (interfaces) para adaptadores
│   │   │   ├── logger_port.py      #     ILogger
│   │   │   ├── model_factory_port.py #   IModelFactory
│   │   │   ├── embedder_factory_port.py # IEmbedderFactory
│   │   │   ├── tool_factory_port.py #    IToolFactory
│   │   │   ├── agent_runtime_port.py #   AgentRuntime + handles opacos (AgentHandle, TeamHandle)
│   │   │   ├── document_parser_port.py # IDocumentParser
│   │   │   ├── knowledge_search_port.py # IKnowledgeSearchStrategy
│   │   │   └── document_tree_repository_port.py # IDocumentTreeRepository
│   │   └── repositories/          #   Contratos de repositórios
│   │       ├── agent_config_repository.py  # IAgentConfigRepository
│   │       ├── team_config_repository.py   # ITeamConfigRepository
│   │       └── tool_repository.py          # IToolRepository
│   │
│   ├── application/                # 📋 CAMADA DE APLICAÇÃO (orquestração)
│   │   ├── services/
│   │   │   ├── knowledge_search_factory.py    # Factory de estratégias de busca RAG
│   │   │   ├── document_indexing_service.py   # Indexação de documentos hierárquicos
│   │   │   └── search_strategies/             # Strategy Pattern para busca RAG
│   │   │       ├── semantic_search_strategy.py    # Busca semântica (agno nativo)
│   │   │       └── hierarchical_search_strategy.py # Busca hierárquica (document tree)
│   │   └── use_cases/
│   │       ├── get_active_agents_use_case.py  # Busca configs ativas e monta agentes pelo AgentRuntime
│   │       └── get_active_teams_use_case.py   # Busca configs ativas e monta teams pelo AgentRuntime
│   │
│   ├── infrastructure/             # 🔧 CAMADA DE INFRAESTRUTURA (implementações)
│   │   ├── config/
│   │   │   └── app_config.py       #   AppConfig — carrega variáveis de ambiente
│   │   ├── database/               #   (reservado para futuras conexões)
│   │   ├── providers/
│   │   │   ├── registry.py         #   ProviderRegistry: modelos e embedders por spec (IModelFactory/IEmbedderFactory)
│   │   │   └── builtins.py         #   Specs built-in: ollama, openai, anthropic, gemini, groq, azure, openai_compatible
│   │   ├── security/
│   │   │   ├── ssrf.py             #   Guarda de destino: metadata/link-local sempre recusados
│   │   │   └── guarded_http.py     #   Transporte httpx guardado: destino conferido na conexão, TCP no IP conferido
│   │   ├── logging/
│   │   │   ├── structlog_logger.py #   Configuração única do logging (structlog) + sanitização
│   │   │   ├── logger_adapter.py   #   Adapter: structlog → ILogger
│   │   │   └── decorators.py       #   Decorators de logging
│   │   ├── repositories/
│   │   │   ├── mongo_base.py       #   Classe base para repos MongoDB
│   │   │   ├── mongo_agent_config_repository.py  # IAgentConfigRepository → MongoDB
│   │   │   ├── mongo_team_config_repository.py   # ITeamConfigRepository → MongoDB
│   │   │   ├── mongo_tool_repository.py          # IToolRepository → MongoDB
│   │   │   └── mongo_document_tree_repository.py # IDocumentTreeRepository → MongoDB
│   │   ├── parsers/
│   │   │   └── text_document_parser.py #  Parser de documentos de texto → árvore
│   │   ├── runtime/agno/           #   Único lugar com import estático do agno (contrato agno-so-no-runtime do lint-imports);
│   │   │                           #   exceção: as specs de providers/ citam classes do agno por nome e o registry as carrega
│   │   │   ├── runtime.py          #     AgnoRuntime: implementação da porta AgentRuntime
│   │   │   ├── agent_factory_service.py #  Cria Agent do agno a partir de AgentConfig (tools, RAG)
│   │   │   ├── team_factory_service.py #   Cria Team do agno a partir de TeamConfig
│   │   │   ├── user_id_guardrail.py #    Recusa run sem user_id de entidade com memória de usuário
│   │   │   ├── hierarchical_search_tool.py # Tool de busca hierárquica (agno Toolkit)
│   │   │   ├── http_tool_factory.py #    Cria Functions agno a partir de configs HTTP (IToolFactory)
│   │   │   ├── llm_summary_generator.py # Gerador de sumários de seção via LLM (ISummaryGenerator)
│   │   │   ├── agui_router.py      #     Rotas AG-UI por entidade (POST /agui/{entity_id})
│   │   │   └── run_cancellation.py #     Cancelamento de run só para run registrado
│   │   ├── web/
│   │   │   └── app_factory.py      #   AppFactory — cria FastAPI + AgentOS + AG-UI por entidade
│   │   └── dependency_injection.py #   DependencyContainer — Composition Root
│   │
│   └── presentation/               # 🌐 CAMADA DE APRESENTAÇÃO
│       └── controllers/
│       └── orquestrador_controller.py # Cache inteligente de agentes/teams + warm-up
│
└── tests/
    ├── conftest.py                 # Fixtures compartilhadas; markers por diretório; --update-golden
    ├── fakes/                      # FakeChatModel, FakeEmbedder, repositórios em memória, FakeAgentRuntime
    ├── golden/                     # Snapshot dos kwargs de Agent/Team (atualiza só com --update-golden)
    ├── contract/                   # Mesma suíte para toda implementação de uma porta
    └── unit/                       # Testes unitários
        ├── test_agent_config.py
        ├── test_agent_factory_service.py
        ├── test_agent_factory_extended.py
        ├── test_agno_runtime.py
        ├── test_app_config.py
        ├── test_app_factory.py
        ├── test_app_factory_extended.py
        ├── test_app_integration.py
        ├── test_dependency_injection.py
        ├── test_document_indexing_service.py
        ├── test_document_node.py
        ├── test_builtin_providers.py
        ├── test_get_active_agents_use_case.py
        ├── test_get_active_teams_use_case.py
        ├── test_hierarchical_integration.py
        ├── test_hierarchical_search_strategy.py
        ├── test_hierarchical_search_tool.py
        ├── test_http_tool_factory.py
        ├── test_http_tool_factory_extended.py
        ├── test_knowledge_search_factory.py
        ├── test_logger_adapter.py
        ├── test_logging_decorators.py
        ├── test_logging_decorators_extended.py
        ├── test_metrics_middleware.py
        ├── test_provider_matrix.py
        ├── test_provider_registry.py
        ├── test_mongo_agent_config_repository.py
        ├── test_mongo_base.py
        ├── test_mongo_team_config_repository.py
        ├── test_mongo_team_config_repository_extended.py
        ├── test_mongo_tool_repository_extended.py
        ├── test_orquestrador_controller.py
        ├── test_orquestrador_controller_extended.py
        ├── test_otel_setup.py
        ├── test_rag_config_strategy.py
        ├── test_search_result.py
        ├── test_structlog_logger.py
        ├── test_structlog_logger_extended.py
        ├── test_team_config.py
        ├── test_team_factory_service.py
        ├── test_telemetry.py
        ├── test_text_document_parser.py
        └── test_tool.py
```

### Fluxo de Inicialização

```mermaid
sequenceDiagram
    participant U as uvicorn
    participant A as app.py
    participant F as AppFactory
    participant DI as DependencyContainer
    participant UC as GetActiveAgentsUseCase
    participant AF as AgnoRuntime
    participant MDB as MongoDB
    participant OS as AgentOS

    U->>A: import app
    A->>A: load_dotenv()
    A->>F: create_app() — síncrono
    F->>F: Cria FastAPI + CORS + admin endpoints
    U->>F: lifespan start (async)
    F->>DI: create_async(config)
    DI->>MDB: Conecta (motor)
    DI->>DI: Wiring completo
    F->>UC: warm_up_cache → execute()
    UC->>MDB: agents_config.find({active: true})
    MDB-->>UC: [AgentConfig, ...]
    UC->>AF: build_agent(config) para cada agente (em paralelo)
    AF->>MDB: tools.find({id: {$in: tools_ids}})
    AF->>AF: model_factory → cria modelo IA
    AF->>AF: embedder_factory → cria embedder RAG
    AF->>AF: Monta Agent agno v2.5
    UC-->>F: [handle de agente (Agent agno), ...]
    F->>MDB: teams_config.find({active: true})
    MDB-->>F: [TeamConfig, ...]
    F->>AF: build_team(config, agentes) por team (GetActiveTeamsUseCase, fora do event loop)
    F->>AF: runtime.mount(app, agents, teams): AgentOS(agents, teams, base_app) + router AG-UI /agui/{id}
    F->>AF: runtime.start(): lifespans do AgentOS (fechados por runtime.close() no shutdown)
    OS->>OS: Registra ~75 rotas + setup OpenTelemetry tracing
    Note over U,OS: Servidor pronto na porta 7777
```

---

## ⚡ Funcionalidades

### Funcionalidades Principais

- ✅ **Multi-Agent** — Vários agentes IA rodando simultaneamente, cada um com modelo, tools e RAG próprios
- ✅ **Multi-Agent Teams** — Teams com modos `route` (roteamento inteligente), `coordinate` (coordenação), `broadcast` (envio a todos) e `tasks` (tarefas atribuídas)
- ✅ **Configuração Zero-Code** — Adicione agentes, teams, tools e bases RAG apenas no MongoDB
- ✅ **Multi-Provider** — Ollama, OpenAI, Anthropic, Gemini, Groq e Azure OpenAI
- ✅ **RAG (Retrieval-Augmented Generation)** — Documentos na pasta `docs/` são embedados e persistidos no MongoDB
- ✅ **Memória Inteligente** — Memória de usuário e sumários de sessão (configurável por agente/team)
- ✅ **Observabilidade via Grafana LGTM** — Traces, métricas e logs exportados ao Grafana (Tempo, Loki, Prometheus) via OpenTelemetry
- ✅ **Custom HTTP Tools** — Integre qualquer API HTTP como ferramenta do agente
- ✅ **AgentOS + AG-UI** — Interface web via [os.agno.com](https://os.agno.com) com streaming SSE em tempo real
- ✅ **Cache de Agentes** — TTL de 5 minutos com fallback para cache expirado em caso de erro
- ✅ **Health Check Detalhado** — Verifica MongoDB, memória do sistema, tempo de resposta
- ✅ **Logging Estruturado** — Structlog com sanitização de dados sensíveis
- ✅ **Docker Compose** — MongoDB + Ollama + Grafana LGTM + App em um comando

### Capacidades Dinâmicas

```mermaid
graph LR
    A["📝 Inserir Config<br/>no MongoDB"] --> B["🔄 Reiniciar a aplicação"]
    B --> C["🤖 Agente/Team Ativo<br/>com Tools e RAG"]
    C --> D["💬 Disponível em<br/>os.agno.com"]
    C --> E["📡 Traces & Métricas<br/>no Grafana LGTM"]

    style A fill:#e1f5fe
    style C fill:#f3e5f5
    style D fill:#e8f5e9
```

---

## ⚙️ Configuração

### Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto:

```bash
# ═══ Obrigatório ═══
MONGO_CONNECTION_STRING=mongodb://<usuário>:<senha>@localhost:27017/?directConnection=true   # sem usuário/senha só num Mongo sem auth
MONGO_DATABASE_NAME=agno

# ═══ Aplicação ═══
APP_TITLE="Orquestrador de Agentes IA"
APP_HOST=127.0.0.1
APP_PORT=7777
LOG_LEVEL=INFO

# ═══ Providers de Modelo (configure conforme necessário) ═══
OLLAMA_BASE_URL=http://localhost:11434

# Apenas se usar OpenAI:
# OPENAI_API_KEY=sk-...

# Apenas se usar Gemini:
# GEMINI_API_KEY=AI...

# Apenas se usar Anthropic:
# ANTHROPIC_API_KEY=sk-ant-...

# Apenas se usar Groq:
# GROQ_API_KEY=gsk_...

# Apenas se usar Azure OpenAI:
# AZURE_API_KEY=...
# AZURE_ENDPOINT=https://xxx.openai.azure.com/
# AZURE_VERSION=2024-02-01
# SECRETS_DIR=/run/secrets   # raiz dos api_key_ref "file:/..." (arquivo fora dela é recusado); relativo ou "/" impede o app de iniciar
# MODEL_BASE_URL_ALLOWLIST=llm.interno.example,10.0.0.5   # hosts aceitos em base_url dos documentos (só host); liste só hosts confiáveis para receber as chaves de provider do processo
# TOOL_ROUTE_ALLOWLIST=api.interna.example,10.0.0.5   # hosts do operador na route de tool gravada pela API (aceita IP privado); os únicos que recebem header por referência
# CONFIG_STORE=mongo   # mongo (padrão) ou yaml: de onde vêm agentes, teams e tools (ver "Config em arquivo YAML"); outro valor: o app não inicia
# CONFIG_YAML_PATH=/app/config.yaml   # obrigatória com CONFIG_STORE=yaml; arquivo regular legível
# CONFIG_REVISION_POLL_SECONDS=2   # com mongo: segundos entre as consultas de cada réplica à revisão da config (escrita de outra réplica servida em até um ciclo); número > 0
# PLUGIN_ALLOWLIST=orquestrador-provider-deepseek:deepseek   # plugins de provider liberados (distribuição:nome); fora da lista, nunca importados (ver "Plugins de provider")
# ALLOW_DYNAMIC_IMPORT=false   # com DYNAMIC_PROVIDER_SPECS=modulo:ATRIBUTO, só no modo dev local; fora dele o app não inicia

# ═══ OpenTelemetry (opcional) ═══
OTEL_ENABLED=true
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317   # Docker: http://grafana-lgtm:4317
OTEL_SERVICE_NAME=orquestrador-ia

# ═══ Borda HTTP ═══
# API_KEY_RUN=...              # chaves da borda (ver Autenticação); sem elas, só modo dev local (loopback + development/test)
# API_KEY_ADMIN=...
# ENVIRONMENT=development      # development | test | staging | production (outro valor: o app não inicia); ausente = development no host, production na imagem Docker
# ENABLE_DOCS=true             # /docs, /redoc, /openapi.json; vazio = ligado só em development
# CORS_ALLOWED_ORIGINS=https://os.agno.com,http://localhost:3000   # vírgula; vazio = default; cada item é http(s)://host[:porta] (sem barra final/path); "*" e null são recusados
# AGNO_TELEMETRY=false         # o app assume false se ausente (Agent/Team/AgentOS já usam telemetry=False)
```

> **CORS**: métodos `GET, POST, PUT, PATCH, DELETE, OPTIONS` e headers `Authorization, Content-Type, X-API-Key` (mais os CORS-safelisted); headers de resposta expostos: `Deprecation`, `Link`, `ETag` e `Runtime-Revision`. O AgentOS recebe a mesma lista de origens; o CORS do app é reaplicado depois da montagem (inclusive se ela falhar) e é sempre o middleware mais externo, então as origens padrão do Agno não entram.

> **Telemetria do Agno**: `AGNO_TELEMETRY=true` explícito religa a telemetria de Agent/Team (o Agno 3.1.12 deixa a variável sobrepor o `telemetry=False`); o AgentOS continua desligado. As rotas `/eval-runs*` do AgentOS respondem 404 até a F8 (F3-08): os evals do Agno 3.1.12 (`agno/os/routers/evals/utils.py`) usam o default `telemetry=True` e ignorariam `AGNO_TELEMETRY`.

> **Convenção de API Keys**: o orquestrador busca automaticamente `{PROVIDER}_API_KEY` no ambiente. Exemplo: para `factoryIaModel: "gemini"`, busca `GEMINI_API_KEY`.

---

## 🔐 Autenticação

Toda rota exige chave de API, exceto `GET /livez` e o preflight CORS (`OPTIONS` com `Origin` e `Access-Control-Request-Method`). A regra é default-deny: rota que não está na lista de admin (inclusive rota que não existe, que só vira 404 depois da chave) exige a chave **run**.

- **Chaves**: `API_KEY_RUN` (uso dos agentes) e `API_KEY_ADMIN` (operação; vale também onde a run vale). As duas juntas, diferentes entre si, com ao menos 32 caracteres ASCII visíveis. Gere cada uma com `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
- **Credencial**: `Authorization: Bearer <chave>` ou `X-API-Key: <chave>`. Com os dois headers vale o Bearer.
- **Rotas admin** (só `API_KEY_ADMIN`): `/admin/*`, `/metrics` e `/metrics/*`, `/databases/*`, `/eval-runs*`, `/components*`, `/schedules*`, `/registry*`, `/approvals*`, `POST /optimize-memories` (reescreve memórias de qualquer `user_id` com o modelo que o request escolher); `/queue*`, `/service-accounts*`, `/filesystem*` e `/learnings*` (só existem no Agno 3.x: fila durável, contas de serviço, arquivos dos agentes e learnings de qualquer usuário); `DELETE` em `/sessions*` e `/memories*`; `POST|PUT|PATCH|DELETE` em `/knowledge*` (inclusive `POST /knowledge/search`, que devolve o texto dos chunks de toda a base e gera custo de embedding); `/docs`, `/redoc` e `/openapi.json` fora de `ENVIRONMENT=development`.
- **`/schedules*`, `/approvals*` e `/components*`**: o AgentOS recebe o db de sessões (`db=`), então `/schedules*` e `/approvals*` são as rotas reais dele (não mais um stub genérico), todas só com a chave admin. Com MongoDB, o agno 3.1.12 implementa a agenda (`/schedules` responde `200`), mas não as aprovações: `/approvals*` responde `503` (`... not supported by the configured database`); método ou caminho que a rota real não tem responde `405`/`404`. `/components*` continua `503`: o db é assíncrono e, por isso, o AgentOS não grava nem carrega do banco agente ou team que não esteja na configuração.
- **Rotas run**: todo o resto (runs de agente/team, `/agui` e `/agui/{id}`, `/agents`, `/teams`, `/sessions`, `/memories` exceto `DELETE`, `/config`, `/health`, WebSocket `/workflows/ws`...).
- **Respostas**: `401 {"detail":"unauthorized"}` + `WWW-Authenticate: Bearer` sem credencial ou com chave inválida; `403 {"detail":"forbidden"}` com a chave run em rota admin. WebSocket sem chave válida é recusado no handshake (`websocket.close` 1008 antes do accept; o servidor responde 403). O WebSocket só autentica por header (`Authorization`/`X-API-Key`): navegador não manda header customizado no handshake, então com chaves configuradas o `/workflows/ws` só é usável por cliente não-navegador. O 401 de uma origem permitida leva os headers CORS.
- **Fail-closed**: sem nenhuma chave o app só inicia com `APP_HOST` em loopback (`127.0.0.0/8`, `::1`, `localhost`) **e** `ENVIRONMENT` `development` ou `test`; nesse modo dev local não há chave (aviso no log), mas cada request só passa se o cliente, o endereço local do servidor e o header `Host` (`localhost`, `127.x`, `[::1]`, porta opcional) forem loopback (socket UNIX não é suportado nesse modo) e se não vier de outro site no navegador: `Origin` presente precisa estar em `CORS_ALLOWED_ORIGINS` (origem permitida passa mesmo `cross-site`, como os.agno.com → localhost) e, sem `Origin`, `Sec-Fetch-Site: cross-site` é recusado. O resto recebe 401 (WebSocket: 1008). `/livez` segue público. Em qualquer outro caso (ex.: `0.0.0.0`, ou `production` no loopback) o app recusa iniciar com erro claro. Só uma das chaves também é erro.
- O `APP_HOST` decide se o app sobe sem chaves: rode por `python app.py` (que faz o bind nele). Se ele subir com `uvicorn app:app --host 0.0.0.0` direto, a guarda por request recusa quem vem de fora do loopback. **Atenção (risco residual do modo dev local):** um proxy reverso ou túnel (ngrok, `ssh -R`, port-forward) rodando no próprio host conecta pelo loopback e continua expondo o app sem chave; qualquer processo local também acessa tudo, e uma origem listada em `CORS_ALLOWED_ORIGINS` (ex.: os.agno.com) pode chamar o app pelo navegador do dev. Para expor ou restringir, configure as chaves.
- As chaves nunca são logadas (nem o header) e ficam fora do `repr` da configuração. Identidade por usuário e escopo por agente ficam para fases seguintes.

```bash
curl -H "Authorization: Bearer $API_KEY_RUN" http://localhost:7777/agents
curl -X POST -H "X-API-Key: $API_KEY_ADMIN" http://localhost:7777/admin/config/reload
```

---

## 🔗 Endpoints da API

Após o AgentOS montar as rotas, a aplicação expõe ~75 endpoints. Os principais:

### Rotas Nativas do AgentOS

| Método | Rota | Descrição |
|--------|------|-----------|
| `GET` | `/` | Info da API (nome, ID, versão) |
| `GET` | `/health` | Health check AgentOS (`{"status":"ok","instantiated_at":"..."}`) |
| `GET` | `/config` | Configuração do AgentOS (agentes, teams, databases) |
| `GET` | `/agents` | Lista todos os agentes ativos |
| `GET` | `/agents/{agent_id}` | Detalhes de um agente |
| `POST` | `/agents/{agent_id}/runs` | **Executa o agente** (resposta SSE streaming) |
| `GET` | `/teams` | Lista todos os teams ativos |
| `GET` | `/teams/{team_id}` | Detalhes de um team |
| `POST` | `/teams/{team_id}/runs` | **Executa o team** (resposta SSE streaming) |
| `POST` | `/agents/{agent_id}/runs/{run_id}/cancel` | Cancela um run de agente **em andamento**: 200 `{}`; run inexistente ou já encerrado = 404 (nada é guardado) |
| `POST` | `/teams/{team_id}/runs/{run_id}/cancel` | Idem para run de team |
| `GET` | `/sessions` | Lista sessões |
| `GET` | `/sessions/{session_id}` | Detalhes de uma sessão (histórico de mensagens) |
| `GET` | `/knowledge/content` | Lista conteúdos RAG indexados |
| `POST` | `/knowledge/search` | Busca semântica na base de conhecimento |
| `GET` | `/memories` | Lista memórias de usuário |
| `GET` | `/models` | Lista modelos disponíveis |

### Interface AG-UI (para os.agno.com)

| Método | Rota | Descrição |
|--------|------|-----------|
| `GET` | `/status` | Status da interface (`{"status":"available"}`) |
| `POST` | `/agui/{id}` | Executa o agente ou team `{id}` via protocolo AG-UI (SSE streaming); id inexistente = 404 |
| `POST` | `/agui` | **Deprecated** (sai no próximo release): alias da primeira entidade carregada (agentes antes de teams); a resposta traz `Deprecation: true` e `Link: </agui/{id}>; rel="successor-version"`. Use `/agui/{id}` |

Detalhes do AG-UI (F1-08):

- A resposta SSE não carrega header CORS próprio: vale o `CORS_ALLOWED_ORIGINS` do app (origem fora da lista não recebe `Access-Control-Allow-Origin`).
- **Entrada (contrato novo, F3-04)**: o run recebe só o texto da última mensagem `user` de `messages` (partes `text` juntadas por quebra de linha; sem mensagem `user`, texto vazio) e `forwardedProps.user_id`. O histórico da conversa vem da sessão gravada no servidor para o `threadId` (entidade com histórico ligado, `add_history_to_context`), não das mensagens anteriores que o cliente manda: mensagens `assistant`, `system`, `tool` e `user` anteriores são ignoradas. `state`, `tools` (client tools), `context` e mídia (imagem, áudio, vídeo, documento) também são ignorados. Até o F3-04 o histórico enviado pelo cliente ia ao modelo e `state` virava `session_state`; o AG-UI do Agno 3.x segue a mesma regra do histórico.
- **Saída**: só os tipos de evento `RUN_STARTED`, `RUN_FINISHED`, `RUN_ERROR`, `TEXT_MESSAGE_START`/`CONTENT`/`END`, `TOOL_CALL_START`/`ARGS`/`END`/`RESULT` e `STEP_STARTED`/`STEP_FINISHED` (raciocínio, sem conteúdo). `RAW`, `CUSTOM`, estado (`STATE_*`) e raciocínio com conteúdo (`REASONING_*`, do Agno 3.x) são descartados. Com `reasoning: true`, o texto do raciocínio chega por default: as tools `think`/`analyze` saem como `TOOL_CALL_*` e o texto vai nos argumentos (`TOOL_CALL_ARGS`) e no `TOOL_CALL_RESULT`. Com `expose_reasoning: false` no agente, os `TOOL_CALL_*` dessas tools não são emitidos (o run, a sessão e as rotas REST seguem com o raciocínio); as tools de raciocínio são as da toolkit do agno, não qualquer tool chamada `think`/`analyze`, e num team vale o campo de cada membro.
- Falha do run (erro do modelo/SDK, run recusado por guardrail, ex.: falta de `user_id`, ou run cancelado) termina com o evento `RUN_ERROR` no lugar do `RUN_FINISHED`. `code`: `input_check_error`/`output_check_error` (a `message` é a do guardrail, até 300 caracteres), `run_cancelled` ou `run_error` (mensagem genérica; o texto da exceção só vai para o log, pelo tipo).
- `runId` do cliente só é aceito com 1 a 64 caracteres em `[A-Za-z0-9_-]` (cabe um UUID). Vazio ou fora disso, o servidor gera um UUID4 e devolve no `RUN_STARTED`/`RUN_FINISHED`: use o `runId` dos eventos, não o enviado. `runId` ausente do corpo segue sendo 422 (o campo é obrigatório no protocolo).
- `user_id` continua vindo de `forwardedProps.user_id` (ver [Memória Inteligente](#memória-inteligente)); valor que não seja string é descartado (o run segue sem `user_id`; entidade com memória de usuário o recusa).
- `GET /config` não lista o AG-UI (a lista `interfaces` vem vazia): use `POST /agui/{id}` com os ids de `GET /agents` e `GET /teams`.
- Cancelar um run AG-UI: `POST /agents/{id}/runs/{runId}/cancel` (ou `/teams/...`) enquanto ele está em andamento. Antes de começar ou depois de terminar, a resposta é 404 e o pedido não fica guardado: cancelar antes do início não pré-cancela um run futuro com aquele `runId`. Um `runId` que já é o de um run em andamento ou de um run já gravado (de qualquer sessão ou usuário; desde o Agno 3.x o `run_id` é a chave do run gravado) é trocado por um UUID do servidor (use o `runId` dos eventos); dois pedidos simultâneos com o mesmo `runId` ainda podem colidir. Ainda não há dono do run: qualquer chave run cancela um run em andamento cujo `runId` conheça (amarrar à credencial fica para a F5).
- No navegador, os headers de resposta expostos pelo CORS são `Deprecation` e `Link` (aliases deprecated) e `ETag` e `Runtime-Revision` (escrita de config, lidos pelo playground).

### Rotas Administrativas (customizadas)

Exceto `/livez` (público), exigem a chave admin.

| Método | Rota | Descrição |
|--------|------|-----------|
| `GET` | `/livez` | Liveness público (sem chave) e mínimo (`{"status":"ok"}`), sem dependências; alvo do HEALTHCHECK |
| `GET` | `/admin/health` | Health check detalhado (MongoDB + memória + OTLP): 200 se `healthy`, **503** se algo está `unhealthy`/`error`; o corpo nunca traz texto de exceção (o detalhe fica no log, pelo tipo). Traz `runtime_revision`: a revisão das entidades servidas (0 = as do startup; cada troca a quente soma 1) |
| `GET` | `/metrics/cache` | Estatísticas do cache de agentes |
| `POST` | `/admin/config/reload` | Relê a config (MongoDB ou arquivo YAML, ver `CONFIG_STORE`), monta todos os agentes e teams ativos e troca o que o AgentOS, o AG-UI e o cancel servem, sem reiniciar: `{"runtime_revision": N}`. É o caminho do store YAML (arquivo editado) e da recuperação manual (documento gravado direto no Mongo). Documento inválido vira log de erro e fica de fora, como no startup; se a leitura falhar (Mongo fora, YAML quebrado), o runtime anterior segue, o erro vai ao log (só o tipo) e a rota responde 500 |
| `POST` | `/admin/refresh-cache` | **Deprecated**: alias do `POST /admin/config/reload` (mesma resposta, com `Deprecation: true` e `Link` para a rota nova). Não recarrega mais o cache de `/metrics/cache`, que fica o do startup |
| `GET` | `/admin/config/{agents,teams,tools}` | Lista paginada (`?offset=0&limit=50`, máx. 200) de todos os documentos, inativos inclusive: `{"items": [...], "total", "offset", "limit"}`; cada item traz a `version` e o `updated_at` (hora da última gravação, ISO 8601 UTC em segundos com `Z`, ex.: `2026-11-26T14:03:00Z`; `null` no store YAML e em documento sem o campo, como o legado do seed) |
| `GET` | `/admin/config/{tipo}/{id}` | Documento do id (snake_case) com `version` e `updated_at` (como na lista); header `ETag: "<version>"`. Valores de header de tool em texto saem como `***`; os por referência (`env:`/`file:`) saem como estão |
| `POST` | `/admin/config/{tipo}` | Cria (201, versão 1). Validação pelas entidades, mais estrita que a leitura: tipo errado, provider (`factory_ia_model`) ausente, item não texto em `tools_ids`/`member_ids`, `http_method` ou tipo de parâmetro desconhecido são recusados em vez de corrigidos; chave que o documento não tem (erro de digitação como `promt`, ou o camelCase `apiKeyRef`/`baseUrl`/`modelParams`, na raiz ou em `rag_config`) também, com a chave em `field` (ou `unknown_key`, se ela não for um identificador de até 64 caracteres). 422 com `field` (e `indexes`, posições no corpo), sem eco do valor; `tools_ids` e `member_ids` precisam existir (422); id existente ou store YAML: 409; corpo acima de 1 MiB: 413 |
| `PUT` | `/admin/config/{tipo}/{id}` | Substitui o documento do id na versão do `If-Match` (com id repetido, é ela que escolhe o documento): ausente 428, nenhum documento nessa versão 412. O `version` e o `updated_at` do documento lido podem voltar no corpo (são ignorados: vale o `If-Match`, e o servidor grava a hora dele). As respostas de `POST`, `PUT`, `DELETE` lógico e restauração trazem o documento gravado, com o `updated_at` dessa gravação. Header de tool com `***` mantém o valor gravado, desde que a `route` siga no mesmo esquema, host e porta (senão 422 `headers`) |
| `DELETE` | `/admin/config/{tipo}/{id}` | Desativa (`active: false`); `?hard=true` remove. Exige `If-Match`. Tool ou agente em uso: 409 com `used_by` |
| `GET` | `/admin/config/{tipo}/{id}/history` | Escritas do id pela API, da mais nova à mais antiga, paginadas como a lista: cada item com `version` (a gravada; na remoção, a removida), `actor` (id da chave: `admin`, ou `local-dev` no modo dev local; nunca a chave), `at` (UTC), `diff` (campos de topo que mudaram, `{"before", "after"}`) e `document` (como o `GET` o mostra; `null` na remoção). Valores de header de tool em texto sempre `***` (referência como está), também no `diff` (trocar só o valor aparece com os dois lados mascarados). Id sem escrita pela API: lista vazia. Store YAML: sempre vazia |
| `POST` | `/admin/config/{tipo}/{id}/history/{version}/restore` | Volta o id ao `document` da escrita mais nova com essa `version`, numa versão nova: é um `PUT` (mesmo `If-Match` da versão atual, validação, montagem, gravação, troca e auditoria). Header `***` mantém o valor gravado só se a `route` seguir na mesma origem (senão 422 `headers`). Versão fora do histórico (ou só a remoção): 404; id removido (`?hard=true`): 404 (recrie pelo `POST`). Store YAML: 409 |
| `GET` | `/admin/schema` | O que a UI pode oferecer, a partir do código em vigor: `providers.chat`/`providers.embedder` (ids e aliases do registry, plugins da `PLUGIN_ALLOWLIST` inclusive, cada um com os `model_params` aceitos e `requires_base_url`), `team.mode`, os campos de execução de `agent` (`markdown`, `add_history_to_context`, `num_history_runs`, `add_datetime_to_context`, `reasoning`, `expose_reasoning`) e de `team` (`markdown`, `add_history_to_context`) com `type`, `default` e, no inteiro, `minimum`/`maximum`, `tool.http_method`, `tool.parameter_type`, `rag_config.search_strategy`, `api_key_ref.formats` (`env:<PROVEDOR>_API_KEY`, `file:<caminho em SECRETS_DIR>`) e `config_store.writable` (`false` com o store YAML). Nenhum valor de ambiente nem segredo |

As escritas de `/admin/config` são servidas sem restart (troca a quente, FA-04): a escrita de agente ou team monta todos os agentes e teams ativos com a mudança aplicada e só então grava e troca o que o AgentOS (`/agents/{id}`, `/teams/{id}`, runs), o AG-UI (`/agui/{id}`) e o cancel servem. Se a entidade alterada não monta (ex.: provider recusado pela fábrica), nada é gravado, o runtime anterior segue e a resposta é 422 `{"detail": "Configuração não monta no runtime", "error_type": "<tipo do erro>"}` (o texto do erro fica só no log). Tool é gravada antes e depois monta tudo (a montagem do agente lê as tools do store, e tool que falha não derruba o agente). A resposta da escrita (`POST`, `PUT`, `DELETE`) leva o header `Runtime-Revision` com a revisão que já serve a mudança (o corpo segue o documento). Entidade criada depois do startup responde no AgentOS e no AG-UI; desativada ou removida, 404 nos dois. Run em andamento (em stream inclusive) termina com a instância de antes da troca; a instância antiga é liberada quando os runs dela terminam. O AgentOS é montado mesmo sem nenhuma entidade ativa no startup, para servir as criadas depois. O store YAML responde 409 a toda escrita, antes de validar o corpo ou montar qualquer entidade: edite o arquivo e chame `POST /admin/config/reload`. Chave começando com `$` em qualquer nível do corpo, aninhamento acima de 32 níveis, número não finito (`NaN`, `Infinity`, `1e999`) ou texto com surrogate solitário (`"\ud800"`) é recusado (422). As escritas e o reload são serializados no processo (cada montagem vê o que as anteriores gravaram); entre réplicas, a escrita concorrente é decidida pelo `If-Match`. Cada recusa vira um aviso no log com o tipo de config e o tipo da recusa, sem id nem valor.

Auditoria e réplicas (FA-05, store Mongo): cada escrita pela API, logo depois de gravar, registra uma entrada na coleção `config_audit` (ver o `GET .../history`) e incrementa o contador da coleção `config_revision`. Cada réplica consulta esse contador a cada `CONFIG_REVISION_POLL_SECONDS` (padrão 2) e, se outra réplica escreveu, relê o store e troca o runtime (como o `reload`): a mudança chega às outras réplicas em até um ciclo. Sem change streams (vale em Mongo sem replica set). Falha da consulta (Mongo fora) loga um aviso só pelo tipo e o runtime anterior segue servindo até a volta seguinte. Documento gravado direto no banco não incrementa o contador: chame o `reload` em cada réplica. Se a gravação der certo e o registro falhar, a resposta é 500 e nenhuma réplica troca até a próxima escrita ou um `reload`. Com o store YAML não há auditoria nem consulta. Limitações conhecidas: cada escrita remonta todos os agentes RAG em cada réplica, e cada um abre um cliente Mongo do vector db que não é fechado (a instância substituída pode estar atendendo um run, e o vector db do agno (3.1.12) não tem `close`); reinicie as réplicas depois de muitas escritas; no Mongo, a montagem de um agente RAG antes da gravação já mexe na coleção dele (reparo do índice, reembedding, inserção do documento), mesmo se a gravação falhar depois, então um `PUT` que troca o embedder ou o `doc_name` altera a coleção do agente que ainda serve; o `/knowledge` do AgentOS lista só as bases de conhecimento do startup (agente RAG criado depois não aparece, o removido continua).

### Documentação Interativa

Acesse **http://localhost:7777/docs** para a documentação Swagger completa com todas as rotas. `/docs`, `/redoc` e `/openapi.json` só existem com `ENABLE_DOCS` ligado (default: só em `ENVIRONMENT=development`); fora de development exigem a chave admin.

---

## 🌐 Frontend (os.agno.com)

A aplicação é projetada para funcionar com o frontend **[os.agno.com](https://os.agno.com)** da Agno.

### Como configurar

1. Inicie o servidor local (`python app.py`)
2. Acesse [os.agno.com](https://os.agno.com)
3. Em **Settings**, configure:
   - **AgentOS Name**: nome livre (ex: `coding_agent`)
   - **Endpoint URL**: `http://localhost:7777`
4. O frontend se conecta automaticamente e mostra os agentes disponíveis

Com `API_KEY_RUN`/`API_KEY_ADMIN` configuradas, o frontend precisa mandar a chave run em `Authorization: Bearer`; no modo dev local (host em loopback, sem chaves) nada muda.

### Como funciona

- O frontend chama `GET /health` e `GET /status` para verificar se o servidor está ativo
- Lista os agentes via `GET /config` e `GET /agents`
- Envia mensagens via `POST /agents/{agent_id}/runs` (SSE streaming nativo) ou `POST /agui/{id}` (protocolo AG-UI; `POST /agui` é alias deprecated da primeira entidade)
- Gerencia sessões via `GET/DELETE /sessions/{session_id}` (o `DELETE` exige a chave admin)

---

## 🗄️ Banco de Dados (MongoDB)

O MongoDB é o coração da configuração. Todas as collections estão no database definido por `MONGO_DATABASE_NAME` (padrão: `agno`).

### Collections

| Collection | Gerenciada por | Descrição |
|---|---|---|
| `agents_config` | **Você** (manual) | Configuração de cada agente |
| `teams_config` | **Você** (manual) | Configuração de cada team multi-agente |
| `tools` | **Você** (manual) | Definição de ferramentas HTTP |
| `rag_<agent_id>` | **agno** (automático) | Chunks embedados dos documentos do RAG semântico, uma collection por agente (ver [RAG](#rag-retrieval-augmented-generation)) |
| `document_tree` | **Aplicação** (automático) | Árvore hierárquica de documentos para RAG hierárquico |
| `agno_sessions` | **agno** (automático) | Sessões (no 2.5.8 o histórico de runs ficava no campo `runs` delas; no 3.x fica em `agno_runs`, e o campo legado segue sendo lido) |
| `agno_runs` | **agno** (automático) | Runs do agno 3.x: um documento por run, chave `run_id` (índice único) |
| `agno_schema_versions` | **agno** (automático) | Versão do esquema de cada coleção (carimbo do `MigrationManager`) |
| `agno_memories` | **agno** (automático) | Memórias de longo prazo por usuário |
| `agno_traces` | **agno** (automático) | Traces de execução do agente (interno agno, não OTel) |
| `agno_spans` | **agno** (automático) | Spans de operações do agente (interno agno, não OTel) |

**Db de sessões compartilhado:** `agno_sessions` e `agno_memories` são lidas e gravadas por um único db assíncrono (`SessionDb`, em `src/infrastructure/runtime/agno/session_db.py`: o `AsyncMongoDb` do agno sobre o `AsyncMongoClient` nativo do pymongo; motor até o F3-09), o mesmo para todos os agentes, teams e para o AgentOS. O I/O de sessão e memória é assíncrono e nunca bloqueia o event loop, há um cliente Mongo só para elas (antes, um por agente/team) e ele é fechado uma vez no shutdown (o `close` é aguardado). Coleções, documentos e índices são os mesmos de antes: dados existentes continuam legíveis, e um `session_id` usado com um agente e depois com um team (ou o contrário) continua a mesma conversa. Timeouts e pool desse cliente são os do driver; ajuste pela própria `MONGO_CONNECTION_STRING` (ex.: `serverSelectionTimeoutMS`). No shutdown, um run que ainda esteja em andamento quando o prazo gracioso do servidor (`timeout_graceful_shutdown` do uvicorn) vence é cortado e o cliente recebe `500`.

### Collection: `agents_config`

Esta é a collection que você gerencia. Cada documento define um agente:

```json
{
  "id": "coding_agent",
  "nome": "Coding Agent",
  "factoryIaModel": "gemini",
  "model": "gemini-3-flash-preview",
  "descricao": "Assistente de programação de agentes de IA com o Agno.",
  "prompt": [
    "Você deve agir como um assistente de remoção de dúvidas sobre Agentes de IA e Agno."
  ],
  "tools_ids": ["get-python-package-info"],
  "rag_config": {
    "active": true,
    "doc_name": "basic-prog.txt",
    "model": "gemini-embedding-001",
    "factoryIaModel": "gemini",
    "search_strategy": "hierarchical"
  },
  "user_memory_active": false,
  "summary_active": false,
  "active": true
}
```

**Campos:**

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | string | ✅ | Identificador único do agente. Os ids reservados do agno 3.x (`os-manager-internal`, `platform-builder-internal`, `platform-manager-internal`, `company-manager-internal`, `product-manager-internal`) são recusados na validação (documento inválido) |
| `nome` | string | ✅ | Nome de exibição |
| `factoryIaModel` | string | ✅ | Provider do modelo: `ollama`, `openai`, `anthropic`, `gemini`, `groq`, `azure`, `openai_compatible` |
| `model` | string | ✅ | ID do modelo (ex: `gpt-4`, `llama3.2:latest`, `gemini-3-flash-preview`) |
| `descricao` | string | ✅ | Descrição do agente (visível no frontend) |
| `prompt` | string[] | ✅ | Instruções do sistema (aceita array de strings) |
| `tools_ids` | string[] | ❌ | IDs das tools vinculadas (da collection `tools`) |
| `rag_config` | object | ❌ | Configuração de RAG (veja abaixo) |
| `user_memory_active` | bool | ❌ | Ativa memória de longo prazo do usuário (o run passa a exigir `user_id`; ver [Memória Inteligente](#memória-inteligente)) |
| `summary_active` | bool | ❌ | Ativa sumários automáticos de sessão |
| `active` | bool | ✅ | Se `false`, o agente é ignorado na inicialização |
| `model_params` | object | ❌ | Parâmetros do modelo, chave texto → texto/número/booleano (ex.: `{"temperature": 0.2}`) |
| `base_url` | string | ❌ | Endpoint do provider: `http(s)://host[:porta][/caminho]`, até 2048 caracteres, sem credencial, query, fragmento, espaço ou `\`; host só em ASCII (IDN em punycode) e sem `%`; porta, se houver, de 1 a 65535 |
| `api_key_ref` | string | ❌ | Referência da chave: `env:<PROVEDOR>_API_KEY` (só variáveis em maiúsculas terminadas em `_API_KEY`, ex.: `env:OPENAI_API_KEY`; `API_KEY_RUN`, `API_KEY_ADMIN`, `MONGO_*` e qualquer outra são recusadas: quem grava a config não escolhe que segredo do processo ler) ou `file:/caminho/absoluto` (dentro de `SECRETS_DIR`, default `/run/secrets`; só em Linux, que confere o arquivo aberto em `/proc/self/fd`: em outro sistema, use `env:`). Nunca a chave em si |
| `markdown` | bool | ❌ | Resposta formatada em markdown (default `true`) |
| `add_history_to_context` | bool | ❌ | Envia ao modelo as últimas execuções da sessão (default `true`) |
| `num_history_runs` | int | ❌ | Quantas execuções anteriores entram no contexto: inteiro de 1 a 50 (default `5`); para não enviar histórico, use `add_history_to_context: false` |
| `add_datetime_to_context` | bool | ❌ | Inclui a data e a hora atuais no contexto (default `true`) |
| `reasoning` | bool | ❌ | Raciocínio passo a passo (default `false`): o agente ganha as tools `think`/`analyze` do agno (`ReasoningTools`) e as usa no próprio run. Desde o agno 3.x não há fase separada de raciocínio nem teto de passos (o `reasoning_max_steps` saiu). Faz mais chamadas ao modelo por resposta. O texto do raciocínio é argumento dessas tools: no AG-UI chega ao cliente em `TOOL_CALL_ARGS` e, no run REST, nas tools do run (ver `expose_reasoning`) |
| `expose_reasoning` | bool | ❌ | Se o texto do raciocínio chega ao cliente AG-UI (default `true`). Com `false`, o AG-UI não emite os `TOOL_CALL_*` de `think`/`analyze` desse agente (também quando ele é membro de um team); a resposta final, as demais tools, o run e a sessão não mudam. Não filtra as rotas REST do AgentOS nem `GET /sessions/{id}/runs` (F5). Sem efeito com `reasoning: false` |

`model_params`, `base_url` e `api_key_ref` (também em `rag_config` e em `teams_config`, sempre em snake_case; a grafia camelCase `modelParams`/`baseUrl`/`apiKeyRef` é ignorada com um aviso no log que cita só o id e os nomes das chaves; na escrita por `/admin/config`, é recusada com 422) são opcionais: documento sem eles continua igual (chave `{PROVIDER}_API_KEY` do ambiente, `OLLAMA_BASE_URL` no Ollama). Valor fora do formato torna o documento inválido (ver [Documento inválido](#documento-inválido)) e a mensagem nunca traz o valor. Na criação do modelo (registry de providers, F2-02):

- `model_params`: só as chaves permitidas para o provider/classe (ex.: `temperature`, `top_p`, `max_tokens`, `seed`; no Ollama `temperature`/`top_k`/`num_ctx`/`num_predict`... vão para `options`), números finitos; outra chave recusa o modelo e o erro lista as permitidas.
- `base_url`: aceita só o host do próprio provider (ex.: `api.openai.com`), um host de `MODEL_BASE_URL_ALLOWLIST` ou, no modo dev local (sem `API_KEY_*`, `APP_HOST` em loopback, `ENVIRONMENT` development/test), loopback literal (`localhost`, `127.x`, `::1`; esses dois aceitam `http`; nome ou IP com ponto final, como `localhost.` ou `127.0.0.1.`, é nome DNS e não conta). O host padrão de qualquer provider (`api.openai.com`, `api.groq.com`, `ollama.com`) só com `https`, mesmo na allowlist e qualquer que seja o provider do documento. Vale com ou sem `api_key_ref` (os SDKs leem chave do ambiente sozinhos). A allowlist vale para todos os providers: o documento escolhe o provider e o `api_key_ref`, então um host listado pode receber qualquer `<PROVEDOR>_API_KEY` do processo; liste só hosts confiáveis para receber as chaves de provider do processo. Metadata de nuvem e link-local (`169.254.0.0/16`, `fe80::/10`, inclusive formas como `2852039166` ou `[::ffff:169.254.169.254]`, ou um nome que resolva para eles) são sempre recusados. Com `base_url` do documento, o SDK recebe o cliente HTTP guardado do app: redirect não é seguido, o proxy do ambiente não é usado e o destino é conferido de novo a cada conexão, com o TCP aberto no IP conferido (um nome que passa na montagem e depois resolve para metadata é recusado). No chat (`openai`, `openai_compatible`, `groq`) o cliente guardado é o assíncrono, o caminho do app; o síncrono (`Agent.run`) falha fechado. `anthropic`, `gemini` e `azure` não aceitam `base_url` (no Azure o endpoint vem só de `AZURE_ENDPOINT`: a chave vai no header `api-key`, que o cliente HTTP não remove num redirect para outra origem).
- `api_key_ref`: lida só depois de destino, `model_params` e SDK conferidos; substitui a `{PROVIDER}_API_KEY`.
- `factoryIaModel: openai_compatible` (servidor compatível com a API da OpenAI: vLLM, LM Studio, gateways): exige `base_url`; a chave vem só do `api_key_ref` (sem ele, nenhuma chave é enviada; nunca a `OPENAI_API_KEY`).

Modelo recusado vira `Agente não carregado`/`Team não carregado` com `reason` (ver [Documento inválido](#documento-inválido)); os outros sobem.

**`rag_config`:**

| Campo | Descrição |
|---|---|
| `active` | `true` para ativar RAG |
| `doc_name` | Caminho relativo de um arquivo regular dentro da pasta `docs/` (ex: `basic-prog.txt`). Caminho absoluto, `..`, diretório e symlink para fora de `docs/` são recusados: o agente sobe sem RAG e um erro é logado |
| `model` | Modelo de embedding (ex: `gemini-embedding-001`, `text-embedding-3-small`) |
| `factoryIaModel` | Provider do embedder: `gemini`, `openai`, `ollama`, `azure`, `openai_compatible` |
| `search_strategy` | Estratégia de busca: `semantic` (padrão, agno nativo) ou `hierarchical` (árvore de documentos) |
| `model_params`, `base_url`, `api_key_ref` | Opcionais do embedder, como no agente. Com algum deles, `model` e `factoryIaModel` precisam estar no documento, não vazios (os defaults `ollama`/`nomic-embed-text:latest` valem só para `rag_config` sem campos novos). `model_params.dimensions` é opcional: sem ele, a dimensão vem de uma sonda no startup (F2-11); com ele, vale o valor escrito |

### Collection: `tools`

Cada documento define uma ferramenta HTTP que agentes podem usar:

```json
{
  "id": "get-python-package-info",
  "name": "Get Python Package Info",
  "description": "Busca informações de um pacote Python no PyPI",
  "route": "https://pypi.org/pypi/{package_name}/json",
  "http_method": "GET",
  "parameters": [
    {
      "name": "package_name",
      "type": "string",
      "description": "Nome do pacote Python",
      "required": true
    }
  ],
  "instructions": "Use esta ferramenta para consultar informações de pacotes Python.",
  "headers": {},
  "active": true
}
```

- O modelo recebe um JSON Schema gerado de `parameters`: `name`, `type` (`string`, `integer`, `float` → `number`, `boolean`, `object`, `array`), `description` e `required` (com `additionalProperties: false`). Antes do request a tool confere os argumentos do modelo: só os declarados, obrigatórios presentes (`null` em opcional conta como ausente) e tipo básico pelo `type` (booleano não vale como `integer`/`float`). Em violação nada é enviado e o modelo recebe um erro curto, ex.: `argumento não declarado: admin`, `argumento obrigatório ausente: cep`, `tipo inválido para pagina: esperado integer`. Não é validação completa de JSON Schema (sem `enum`, formato ou itens de array). O agno (3.1.12) converte antes da tool as strings `"true"`/`"false"` em booleano e `"null"`/`"none"` em `null` (e tira espaços das pontas): em parâmetro `string`, `true`/`false` voltam como `"true"`/`"false"` (minúsculas), mas `"null"`/`"none"` literais são indistinguíveis de `null`.
- `{nome}` na `route` é trocado pelo argumento `nome` (valor percent-encoded; `.` e `..` são recusados); todo `{nome}` da rota precisa ser parâmetro declarado com `required: true`, senão a tool é recusada na carga (log de erro com `tool_id` e os placeholders). Os demais argumentos vão na query (`GET`/`DELETE`) ou no corpo JSON (`POST`/`PUT`/`PATCH`).
- `instructions` vão para o system message do agente (prefixadas pelo `id` da tool); a `route` não vai para o prompt.
- Só tools com `active: true` são carregadas. Tool listada em `tools_ids` e ausente, inativa ou inválida não derruba o agente, mas gera log de erro com `agent_id` e `tool_id`.
- Nunca declare API key/token como parâmetro (o LLM veria e repassaria o segredo). Segredo em `headers` vai por referência: `env:<NOME>_API_KEY` ou `file:<caminho em SECRETS_DIR>` (mesmo formato do `api_key_ref`), resolvida a cada chamada (`file:` lido fora do event loop) e nunca em log, trace ou resposta; referência que não resolve não chama o upstream (o modelo recebe `header por referência não resolvido (<nome>)` e o log leva só o nome do header e o tipo do erro). Redirect do upstream nunca é seguido.
- Na chamada (todo store, inclusive documento gravado antes e YAML): um cliente HTTP para todas as tools, com o destino conferido a cada conexão nova pela mesma regra da escrita (host público, de `TOOL_ROUTE_ALLOWLIST` ou loopback no modo dev; metadata nunca) e o TCP aberto no IP conferido (fecha DNS rebinding; sem proxy do ambiente). Destino recusado: o modelo recebe `Erro na tool <id>: destino recusado pela guarda de rede`. Limites: 30 s por request (por operação do httpx e como prazo total de cada tentativa), corpo da resposta até 1 MiB depois de descomprimido (acima, `resposta acima do limite de ... bytes`; gzip/deflate são descomprimidos com saída limitada, outro `Content-Encoding` é recusado); o cliente compartilhado não guarda cookie (o `Set-Cookie` de uma tool não vai na chamada de outra); retry com backoff exponencial e jitter (até 2 repetições) em falha transiente ou 502/503/504, só em GET/PUT/DELETE ou quando a conexão nem abriu. Falha de rede volta ao modelo só com o tipo do erro. Placeholder `{x}` no esquema ou no host recusa a tool na carga; parâmetro de rota vazio, `.` ou `..` é recusado sem chamar o upstream; a query fixa da `route` é mantida junto dos argumentos de GET/DELETE.
- Escrita pela API admin (`POST`/`PUT`/restauração de tool; documento gravado antes segue lido como está): a `route` tem de ser `http(s)://host[:porta]/...` com host fixo (`{x}` só no caminho e na query), sem credencial, espaço nem `\`; o host tem de ser público (IP literal ou nome que resolve só para IP público, conferido uma vez na escrita), de `TOOL_ROUTE_ALLOWLIST` (aceita IP privado) ou, no modo dev local, loopback; metadata de nuvem e link-local nunca (senão 422 `route`). Header: nome token HTTP e valor sem quebra de linha ou caractere de controle; referência só para host da `TOOL_ROUTE_ALLOWLIST` (ou loopback no modo dev), para quem tem a chave admin não mandar as chaves do processo para um host seu; nome sensível (`Authorization`, `Proxy-Authorization`, `Cookie`, terminado em `-Key`/`_Key`/`-Token`/`_Token`) não aceita valor novo em texto, só referência ou o `***` que mantém o gravado (senão 422 `headers`). O `GET` mostra a referência (não é segredo, como o `api_key_ref`) e mascara o texto.
- A função da tool é assíncrona: use `Agent.arun` (o AgentOS já usa). No `Agent.run` síncrono o agno recusa o run com erro explícito.

#### Tool de servidor MCP (`mcp_tools`, F4-02)

Um documento de `tools` com `mcp_tools` aponta para um servidor MCP por **streamable HTTP** (só `http(s)`: nada de stdio nem processo local) e diz quais tools dele o agente pode usar, cada uma com o hash do schema fixado:

```json
{
  "id": "github",
  "name": "GitHub MCP",
  "description": "Servidor MCP do GitHub",
  "route": "https://mcp.example.com/mcp",
  "headers": {"Authorization": "env:GITHUB_API_KEY"},
  "mcp_tools": {
    "search_issues": "<sha256 hex do schema>",
    "get_issue": "<sha256 hex do schema>"
  },
  "active": true
}
```

- Exige o extra `mcp` (ver "Dependências"); sem ele, o agente sobe sem a tool e o log diz o que instalar. `parameters` não é declarado (vem do servidor) e `http_method` é ignorado.
- Allowlist: só as tools de `mcp_tools` chegam ao agente (nome `<id>__<nome no servidor>`, ex.: `github__search_issues`; nome na allowlist com letras, dígitos, `_` e `-`, até 64; o nome exposto também tem de caber em 64, senão a tool é recusada com log; nome de função repetido no agente, inclusive contra uma tool HTTP, recusa com log a que vem depois); o resto do servidor nunca é exposto nem chamado.
- Hash fixado: SHA-256 (hex minúsculo) do JSON canônico (chaves ordenadas, sem espaço, UTF-8) de `{"name", "description", "inputSchema"}` da tool como o servidor a lista: é o que o modelo vê. Schema divergente (ex.: descrição trocada para injetar instrução) recusa a tool, inclusive a de um agente já montado; o log leva `tool_id`, `mcp_tool`, `expected_hash` e `observed_hash` (nunca o schema). Para obter o hash: `python -c "from src.infrastructure.mcp_client.sessions import schema_hash; print(schema_hash(nome, descricao, input_schema))"` com o que o servidor lista, ou o `observed_hash` do log depois de revisar a tool. Nome repetido no servidor também recusa.
- Destino: a `route` passa pela mesma guarda das tools HTTP, na escrita pela API (422 `route`) e na conexão (host público, de `TOOL_ROUTE_ALLOWLIST` ou loopback no modo dev; metadata nunca; TCP no IP conferido; sem proxy do ambiente nem cookie). O SDK só segue redirect na mesma origem. Headers por referência (`env:`/`file:`), com as mesmas regras da escrita, são resolvidos ao abrir a sessão (rotação vale na reconexão).
- Ciclo de vida: uma sessão por servidor, aberta na montagem do primeiro agente que o usa (startup, dentro do lifespan) e encerrada no shutdown (com o `DELETE` da sessão, se o servidor deu id). Falha numa chamada fecha a sessão e a chamada seguinte reabre, conferindo os hashes de novo; mudar `route`/`headers` fecha a sessão antiga. Cada montagem (startup, reload) lista as tools de novo.
- Limites: 30 s para abrir a sessão e por chamada; cada resposta HTTP do servidor até 4 MiB, sem compressão (o cliente pede `identity`; resposta comprimida ou acima do teto vira erro curto e a sessão reabre na chamada seguinte); o stream GET de notificações do servidor não é aberto; resultado até 1 Mi caracteres (acima, erro curto). Texto do resultado vai ao modelo; outro conteúdo (imagem, áudio, recurso) vira `[conteúdo <tipo> omitido]`. Erro da tool (`isError`) chega como `Erro na tool MCP <id>/<nome>: <texto do servidor>`; falha de rede ou de protocolo, só com o tipo do erro. As `instructions` que o servidor manda no `initialize` não vão ao modelo; as `instructions` do documento vão uma vez ao system message.

### Collection: `teams_config`

Cada documento define um team multi-agente:

```json
{
  "id": "doubt_router",
  "nome": "Roteador de Dúvidas",
  "factoryIaModel": "ollama",
  "model": "qwen3",
  "descricao": "Team que roteia perguntas para o agente especialista mais adequado.",
  "prompt": "Analise a pergunta do usuário e delegue para o membro mais adequado. Use member_id com hífens (ex: coding-agent).",
  "member_ids": ["coding_agent", "general_assistant"],
  "mode": "route",
  "user_memory_active": true,
  "summary_active": false,
  "active": true
}
```

**Campos:**

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | string | ✅ | Identificador único do team. Os ids reservados do agno 3.x (os mesmos do `id` do agente) são recusados na validação |
| `nome` | string | ✅ | Nome de exibição |
| `factoryIaModel` | string | ✅ | Provider do modelo líder: `ollama`, `openai`, `gemini`, etc. |
| `model` | string | ✅ | ID do modelo líder (ex: `qwen3`, `gpt-4`) |
| `descricao` | string | ✅ | Descrição do team (visível no frontend) |
| `prompt` | string | ❌ | Instruções do sistema para o líder do team |
| `member_ids` | string[] | ✅ | IDs dos agentes membros (da collection `agents_config`) |
| `mode` | string | ✅ | Modo de operação: `route`, `coordinate`, `broadcast`, `tasks` |
| `user_memory_active` | bool | ❌ | Ativa memória de longo prazo (o run passa a exigir `user_id`; ver [Memória Inteligente](#memória-inteligente)) |
| `summary_active` | bool | ❌ | Ativa sumários automáticos de sessão |
| `active` | bool | ✅ | Se `false`, o team é ignorado na inicialização |
| `model_params`, `base_url`, `api_key_ref` | | ❌ | Opcionais do modelo líder, como no agente |
| `markdown`, `add_history_to_context` | bool | ❌ | Como no agente (default `true`). No team, o histórico efetivo é de 3 execuções (default do agno), não 5, e não é configurável |

Formato canônico: o do exemplo (`factoryIaModel` e o resto em snake_case), o mesmo dos agentes e do seed (`mongo-init/init-db.js`). Documentos antigos com `memberIds`, `userMemoryActive` e `summaryActive` (camelCase) continuam sendo lidos; com as duas grafias no mesmo documento vale a snake_case. Use o canônico em documento novo.

**Modos de Team:**

| Modo | Descrição |
|---|---|
| `route` | O líder analisa a pergunta e delega para o membro mais adequado |
| `coordinate` | O líder coordena múltiplos membros para resolver a tarefa |
| `broadcast` | A mensagem é enviada para todos os membros simultaneamente |
| `tasks` | Cada membro recebe uma tarefa específica definida pelo líder |

> **⚠️ Nota sobre IDs**: O agno converte underscores para hífens nos IDs internamente. Se um agente tem `id: "coding_agent"`, no prompt do team use `coding-agent` ao delegar.

### Documento inválido

Um documento inválido em `agents_config` ou `teams_config` não derruba o startup: ele é ignorado com log de erro (`Documento de agente inválido ignorado` / `Documento de team inválido ignorado`, com `agent_id`/`team_id` quando o `id` é texto, `mongo_id` quando o `_id` é ObjectId e `error_type`; nunca o conteúdo do documento) e os demais carregam. Inválido = `id`, `nome`, `model` ou `factoryIaModel` ausente, vazio ou que não seja texto; `descricao` que não seja texto (pode faltar ou ser `null`); `rag_config` que não seja objeto; `search_strategy` ou `mode` fora dos valores aceitos; team sem membros; `model_params`, `base_url` ou `api_key_ref` fora do formato descrito nos campos (no `rag_config`, também presentes sem `model`/`factoryIaModel`). Dois documentos ativos com o mesmo `id` (dois agentes ou dois teams): vale o mais antigo (menor `_id`; a leitura é ordenada por `_id`) e o outro vira log de erro (`Agente com id repetido ignorado` / `Team com id repetido ignorado`). Agente ou team válido que falha na criação (ex.: modelo recusado pela factory, team sem nenhum membro carregado) também vira log de erro (`Agente não carregado` / `Team não carregado`, com o id e `error_type`; modelo recusado pelo registry de providers traz também `reason`, texto nosso sem valor de segredo, ex.: `Tipo 'xyz' não suportado para modelo. Suportados: ...` ou `modelo do provider 'openai_compatible': host da base_url não é do provider nem está em MODEL_BASE_URL_ALLOWLIST`) sem afetar os outros.

Vale também para o arquivo YAML (`CONFIG_STORE=yaml`), com `position` (posição do item na seção, a partir de 1) no lugar de `mongo_id` e a ordem do arquivo no lugar da ordem por `_id`. Tool inválida (em `tools` ou na seção `tools`) também é ignorada com log (`Documento de tool inválido ignorado`), e duas tools ativas com o mesmo `id` ficam com a primeira (`Tool com id repetido ignorada`). Também é inválido (nos dois backends): `route` da tool que não seja texto e `headers` que não seja mapa de texto para texto. Já `tools_ids` ou `member_ids` sujo não invalida o documento (os que já existiam continuam carregando, degradados): se não for lista, é tratado como lista vazia e o agente sobe sem tools (`Lista de ids que não é lista ignorada`, com `agent_id`/`team_id`, `field` e `value_type`); item que não é texto é descartado e os demais ids valem (um log só por campo, `Itens que não são texto ignorados na lista de ids`, com `agent_id`/`team_id`, `field`, `dropped_count` e `item_positions`, as 10 primeiras posições descartadas, a partir de 1); nunca o valor. `field` é a chave lida no documento (`tools_ids`, `member_ids` ou o legado `memberIds`). `tools_ids` pode faltar ou ser `null`. O team que ficar sem nenhum membro continua inválido.

### Adicionando um Novo Agente (sem alterar código)

```javascript
// No MongoDB Shell ou Compass
db.agents_config.insertOne({
  "id": "python-expert",
  "nome": "Python Expert",
  "factoryIaModel": "openai",
  "model": "gpt-4",
  "descricao": "Especialista em Python com 10+ anos de experiência",
  "prompt": ["Você é um expert em Python. Responda de forma clara e com exemplos de código."],
  "tools_ids": [],
  "active": true,
  "user_memory_active": true,
  "summary_active": true
});
```

Depois, chame `POST /admin/config/reload` em cada réplica (ou reinicie a aplicação) para servir o documento gravado direto no banco. O mesmo vale para alterar ou desativar um agente/team. Pela API (`/admin/config`), a troca é feita na própria escrita.

### Config em arquivo YAML (`CONFIG_STORE=yaml`)

Agentes, teams e tools podem vir de um arquivo em vez das coleções `agents_config`, `teams_config` e `tools`:

```bash
CONFIG_STORE=yaml
CONFIG_YAML_PATH=config.example.yaml   # relativo = a partir do diretório de trabalho
```

- **Formato**: o mapeamento com as seções `agents`, `teams` e `tools` (todas opcionais; outra chave no topo impede o app de iniciar), cada uma uma lista de documentos **no mesmo formato das coleções** (mesmo mapper e mesma validação). [`config.example.yaml`](config.example.yaml) tem o mesmo conteúdo do seed `mongo-init/init-db.js` (teste de equivalência em `tests/integration/test_config_store_equivalence.py`).
- **Mesma semântica do Mongo**: só `active: true` (booleano) entra; documento inválido é ignorado com log (ver [Documento inválido](#documento-inválido)); id repetido: vale o primeiro na ordem do arquivo; agentes referenciam tools por `tools_ids` e teams referenciam agentes por `member_ids`. Segredo nunca no arquivo: chave de modelo só por `api_key_ref`.
- **Leitura**: loader seguro do PyYAML (`CSafeLoader` com a libyaml; sem tags de objeto Python), fora do event loop. A config é consultada no startup e no `POST /admin/config/reload` (sem recarga automática), e o arquivo só é relido quando muda (inode, tamanho e data de modificação; trocar o symlink de um ConfigMap também conta); consultas simultâneas esperam uma leitura só.
- **Recusados** (o app não sobe; no reload, o runtime anterior segue), com mensagem que cita só linha/coluna, nunca o conteúdo: YAML inválido; âncoras e aliases (`&`/`*`, inclusive merge key `<<: *x`: não são suportados, o que também fecha a expansão exponencial do "billion laughs"); chave repetida num mapeamento (duas seções `agents`, um campo duas vezes: o PyYAML ficaria com a última em silêncio); aninhamento acima de 64 níveis; valor que o YAML não consegue construir (ex.: data impossível sem aspas, `2024-13-45`). Item da seção que não é objeto vira documento inválido (log uma vez por leitura do arquivo).
- **Validação no startup**: `CONFIG_STORE` só `mongo` ou `yaml`; com `yaml`, `CONFIG_YAML_PATH` obrigatória e apontando para um arquivo regular legível (symlink vale, como o de um ConfigMap do Kubernetes). O arquivo é do operador, como o `.env`: não é confinado a um diretório.
- **MongoDB continua obrigatório**: sessões, memória de usuário, chunks do RAG e a árvore de documentos ficam nele; só as coleções de config deixam de ser lidas.
- **Docker**: a raiz do container é somente leitura; monte o arquivo, ex.: `volumes: ["./config.yaml:/app/config.yaml:ro"]` com `CONFIG_YAML_PATH=/app/config.yaml` (o `docker-compose.yml` repassa `CONFIG_STORE` e `CONFIG_YAML_PATH`).

---

## 🧠 Sistema de Memória e RAG

### RAG (Retrieval-Augmented Generation)

O RAG permite que agentes consultem uma base de conhecimento antes de responder. O sistema suporta duas estratégias de busca, selecionáveis via `search_strategy` no `rag_config`.

#### Estratégia Semântica (padrão)

Utiliza o knowledge base nativo do agno com busca vetorial direta. Requer Atlas Vector Search (índice `vectorSearch` + `$vectorSearch`): MongoDB Atlas ou o Atlas Local do `docker-compose.dev.yml` ([Rodar localmente](#rodar-localmente-passo-a-passo)).

**Como funciona:**

1. Coloque um arquivo de texto na pasta `docs/` (ex: `docs/basic-prog.txt`)
2. No `agents_config`, configure `rag_config` com `active: true` e `doc_name: "basic-prog.txt"`
3. Na inicialização, o documento é embedado e persistido na collection do próprio agente no MongoDB, `rag_<agent_id>` (um agente nunca busca nos documentos de outro, e embedders de dimensões diferentes nunca dividem um índice). `id` em `[a-z0-9-]` (até 64 caracteres) é usado como está (`rag_suporte-n1`); qualquer outro `id` vira `rag_<slug>_<12 hex do sha256(id)>`, então ids diferentes nunca dividem collection
4. A cada mensagem, o agente busca trechos relevantes para compor a resposta

**Dimensão do embedding (F2-11):** o índice `vectorSearch` usa a dimensão real do embedder (`model_params.dimensions` ou, sem ele, a sonda do startup: uma embedding curta por config, com prazo de 15 s ou o `model_params.timeout`). A sonda não muda o que o app pede ao provider (no Azure, por exemplo, `dimensions` continua sem ir no pedido do `text-embedding-ada-002`); só o embedder do Ollama recebe a dimensão real, porque o do agno (3.1.12) descarta vetor de outro tamanho. Se a sonda falha e a collection já tem índice vetorial, o agente sobe com RAG na dimensão desse índice, sem reindexar nem inserir nesta subida; sem índice, sobe sem RAG. `model_params.dimensions` aceita `768` ou `768.0` (double do Mongo); zero, negativo ou fracionário deixa o agente sem RAG com `error_type=EmbeddingDimensionError`. Chunk com embedding vazio ou de tamanho diferente do índice nunca é gravado: o documento inteiro fica de fora e o agente sobe sem RAG (log de erro com a contagem e `error_type=EmbeddingDimensionError`), e o próximo startup tenta de novo. No startup, `rag_<agent_id>` com índice ausente ou de outra dimensão tem o índice recriado, e chunks com embedding vazio ou de outro tamanho são reindexados no lugar a partir do texto gravado (nada é apagado; só a collection do próprio agente); se algum continuar inválido, o agente sobe sem RAG até o próximo startup. O RAG hierárquico tem a mesma guarda: nó sem embedding válido recusa o documento (nada gravado em `document_tree`), e árvore gravada antes com `embedding: []` é refeita.

**Nota de operação (atualização para o F1-07):** antes do F1-07 todos os agentes dividiam a collection `rag`. No primeiro startup depois da atualização cada agente reembeda o seu documento em `rag_<agent_id>` (o `skip_if_exists` é checado por collection), o que custa uma passada de embedding por agente. A collection legada `rag` deixa de ser lida e escrita e não é apagada automaticamente; remova-a (`db.rag.drop()`) depois que as novas collections estiverem populadas. No MongoDB Atlas, cada collection nova precisa do próprio índice de busca vetorial (criado pelo agno como o antigo).

#### Estratégia Hierárquica

Constrói uma árvore de documentos (Document → Section → Chunk) e realiza busca em múltiplos níveis, retornando resultados com contexto hierárquico preservado.

**Como funciona:**

1. Coloque um arquivo de texto na pasta `docs/`
2. Configure `rag_config` com `search_strategy: "hierarchical"`
3. Na inicialização, o documento é parseado em nós hierárquicos (Document → Section → Chunk), cada nó é embedado e persistido na collection `document_tree`. Cada nó interno (documento/seção) recebe um sumário gerado pelo modelo de sumário (padrão `ollama` / `llama3.2:latest`, ligado em `dependency_injection.py`), uma chamada por nó com timeout de 60 s; em erro, timeout ou resposta vazia o sumário cai para os primeiros 200 caracteres do nó (warning no log só com o tipo do erro); depois do primeiro timeout, os demais nós daquele documento nem chamam o modelo. A árvore é indexada uma vez por `doc_name`, mesmo quando vários agentes com o mesmo arquivo sobem ao mesmo tempo
4. O agente recebe uma tool `search_knowledge` que faz busca vetorial nos chunks e retorna os resultados com o contexto da seção pai; resultados com similaridade cosseno abaixo de 0.3 são descartados (um log `debug` registra quantos foram descartados, o melhor score e o limiar)

**Vantagens:**

- Preserva a estrutura do documento (seções, subseções)
- Resultados incluem o caminho hierárquico (ex: `Document > Introdução > Chunk 3`)
- Melhor relevância para documentos longos e estruturados

```mermaid
graph TB
    subgraph "Indexação"
        DOC["📄 Documento"] --> PARSER["DocumentTreeParser"]
        PARSER --> TREE["🌳 Árvore"]
        TREE --> D["Document Node"]
        D --> S1["Section 1"]
        D --> S2["Section 2"]
        S1 --> C1["Chunk 1.1"]
        S1 --> C2["Chunk 1.2"]
        S2 --> C3["Chunk 2.1"]
    end

    subgraph "Busca"
        Q["Query do usuário"] --> EMB["Embedder"]
        EMB --> VS["Busca Vetorial<br/>(collection document_tree)"]
        VS --> RANK["Top-K Chunks"]
        RANK --> CTX["Contexto Hierárquico<br/>(Section + Document)"]
        CTX --> LLM["LLM gera resposta"]
    end

    style DOC fill:#e1f5fe
    style Q fill:#f3e5f5
    style LLM fill:#e8f5e9
```

**Embedders suportados:** Ollama, OpenAI, Gemini, Azure

### Memória Inteligente

Quando ativada (`user_memory_active: true`), a memória:

- **Extrai**: Informações relevantes do usuário mencionadas nas conversas (nome, profissão, preferências)
- **Persiste**: Na collection `agno_memories`, associada ao `user_id`
- **Recupera**: A cada nova conversa, o contexto acumulado é injetado nas instruções do agente

**`user_id` é obrigatório** em agente ou team com memória de usuário (`user_memory_active: true`; no team, também quando algum membro a tem): envie no campo `user_id` do form de `POST /agents/{id}/runs` / `POST /teams/{id}/runs`, ou em `forwardedProps.user_id` no AG-UI. O `user_id` deve ser string não vazia, com ao menos um caractere visível, e diferente de `default` (o usuário de fallback do Agno para memória sem `user_id`); não é normalizado (`" ana "` e `ana` são usuários diferentes). Não há usuário fixo nem default: sem `user_id` válido (ausente, vazio, em branco ou só invisível, `default`, ou não-string, ex.: número em `forwardedProps`) o run é recusado antes de ler memória ou chamar o modelo, então chamadores anônimos nunca compartilham memórias. O AgentOS responde 200 com `status: "ERROR"` e mensagem citando `user_id` (`stream=false`) ou evento SSE `RunError` (`stream=true`); no AG-UI o run recusado termina com o evento `RUN_ERROR` (`code: input_check_error`) e a mesma mensagem. Entidades sem memória de usuário continuam aceitando run sem `user_id`.

**Nota de operação (atualização para o F1-06):** antes do F1-06 todo agente e team rodava com `user_id: "ava"` fixo, então memórias e sessões gravadas com `user_id: "ava"` são um pool legado compartilhado por todos os chamadores. Revise e apague: liste com `GET /memories?user_id=ava` e apague com `DELETE /memories` (chave admin; corpo `{"memory_ids": [...], "user_id": "ava"}`) ou direto no MongoDB: `db.agno_memories.deleteMany({user_id: "ava"})` (e `db.agno_sessions.deleteMany({user_id: "ava"})`, se não quiser manter esse histórico).

Quando ativado (`summary_active: true`), sumários:

- **Resumem**: Cada sessão é sumarizada automaticamente ao final
- **Persistem**: Na collection `storage`, dentro do campo `memory.summaries`
- **Contextualizam**: Sessões futuras recebem o contexto das anteriores

### Fluxo de Memória

```mermaid
sequenceDiagram
    participant U as Usuário
    participant A as Agente
    participant K as Knowledge (RAG)
    participant M as Memory System
    participant DB as MongoDB

    U->>A: "Como criar um agent no agno?"
    A->>K: Busca semântica no RAG
    K->>DB: Query vetorial (collection rag_<agent_id>)
    DB-->>K: Chunks relevantes
    A->>M: Busca memórias do usuário
    M->>DB: Query (collection user_memories)
    DB-->>M: Memórias anteriores
    A->>A: LLM gera resposta com contexto completo
    A->>U: Resposta contextualizada
    A->>M: Salva novas memórias (se houver)
    M->>DB: Upsert em user_memories
```

---

## 🧪 Testes

### Executando Testes

```bash
# Todos os testes
pytest

# Suíte padrão em paralelo, como na CI (um worker por núcleo físico, pytest-xdist)
pytest -m "not live" -n auto

# Testes live contra um MongoDB real (nunca na CI; sem MONGO_LIVE_URL são pulados).
# Use um Mongo descartável: cada teste cria um banco orq_live_<id> e o apaga no fim.
# Ex.: o Atlas Local do docker-compose.dev.yml (ver "Rodar localmente", passo 7). Senha lida sem eco:
read -rs MONGO_PW
MONGO_LIVE_URL="mongodb://<usuário>:${MONGO_PW}@localhost:27017/?directConnection=true" pytest -m live

# Com output verboso
pytest -v

# Apenas testes unitários
pytest tests/unit/ -v

# Teste específico
pytest tests/unit/test_agent_factory_service.py -v

# Com cobertura
pytest --cov=src --cov-report=html
# Relatório em htmlcov/index.html
```

### Estrutura de Testes

Os testes estão organizados espelhando a estrutura do `src/`:

```
tests/
├── conftest.py                            # Fixtures compartilhadas
└── unit/
    ├── test_agent_config.py               # Domain: validação de AgentConfig
    ├── test_team_config.py                # Domain: validação de TeamConfig
    ├── test_tool.py                       # Domain: validação de Tool/ToolParameter
    ├── test_document_node.py              # Domain: DocumentNode hierárquico
    ├── test_search_result.py              # Domain: SearchResult
    ├── test_rag_config_strategy.py        # Domain: RagConfig + SearchStrategy enum
    ├── test_agent_factory_service.py      # Infrastructure (runtime agno): criação de agentes
    ├── test_agent_factory_extended.py     # Infrastructure (runtime agno): criação de agentes (extended)
    ├── test_team_factory_service.py       # Infrastructure (runtime agno): criação de teams
    ├── test_agno_runtime.py               # Infrastructure: AgnoRuntime (handles são Agent/Team do agno)
    ├── test_knowledge_search_factory.py   # Application: factory de estratégias de busca
    ├── test_document_indexing_service.py  # Application: indexação de documentos
    ├── test_hierarchical_search_strategy.py # Application: busca hierárquica
    ├── test_hierarchical_integration.py   # Application: integração hierárquica
    ├── test_get_active_agents_use_case.py # Application: use case de agentes (runtime fake)
    ├── test_get_active_teams_use_case.py  # Application: use case de teams (runtime fake)
    ├── test_app_config.py                 # Infrastructure: configuração
    ├── test_app_factory.py                # Infrastructure: AppFactory
    ├── test_app_factory_extended.py       # Infrastructure: AppFactory (extended)
    ├── test_app_integration.py            # Infrastructure: integração FastAPI
    ├── test_dependency_injection.py       # Infrastructure: container DI
    ├── test_provider_registry.py          # Infrastructure: registry de providers (specs fake)
    ├── test_provider_matrix.py            # Infrastructure: matriz de providers built-in
    ├── test_builtin_providers.py          # Infrastructure: comportamento dos built-ins
    ├── test_ssrf.py                       # Infrastructure: guarda de destino (SSRF)
    ├── test_http_tool_factory.py          # Infrastructure: HTTP tools
    ├── test_http_tool_factory_extended.py  # Infrastructure: HTTP tools (extended)
    ├── test_hierarchical_search_tool.py   # Infrastructure: tool de busca hierárquica
    ├── test_text_document_parser.py       # Infrastructure: parser de documentos
    ├── test_mongo_agent_config_repository.py # Infrastructure: repo agentes
    ├── test_mongo_team_config_repository.py  # Infrastructure: repo teams
    ├── test_mongo_team_config_repository_extended.py # Infrastructure: repo teams (extended)
    ├── test_mongo_tool_repository_extended.py # Infrastructure: repo tools
    ├── test_mongo_base.py                 # Infrastructure: repo base MongoDB
    ├── test_logging_decorators.py         # Infrastructure: logging decorators
    ├── test_logging_decorators_extended.py # Infrastructure: logging (extended)
    ├── test_logger_adapter.py             # Infrastructure: logger adapter
    ├── test_structlog_logger.py           # Infrastructure: structlog
    ├── test_structlog_logger_extended.py   # Infrastructure: structlog (extended)
    ├── test_metrics_middleware.py          # Infrastructure: middleware de métricas
    ├── test_otel_setup.py                 # Infrastructure: OpenTelemetry setup
    ├── test_telemetry.py                  # Infrastructure: telemetria
    └── test_orquestrador_controller.py    # Presentation: controller
```

---

## 👨‍💻 Guia para Desenvolvedores

### Como a Aplicação Funciona (Resumo)

1. **`app.py`** carrega `.env` e chama `create_app(routers=[...])` (síncrono), passando as rotas de `src/presentation` (ex.: `/admin/config`, `/admin/schema`)
2. **`AppFactory.create_app()`** cria o FastAPI com CORS, endpoints admin e esses routers, sob a mesma auth
3. No **lifespan** (async), o `DependencyContainer` é criado — ele conecta ao MongoDB e faz o wiring de todas as dependências
4. O `OrquestradorController.warm_up_cache()` executa o `GetActiveAgentsUseCase`, que:
   - Busca no MongoDB as configs de agentes ativos
   - Para cada config, o `AgentFactoryService` cria um `agno.Agent` com modelo, tools, knowledge e memória
   - Em seguida, o `GetActiveTeamsUseCase` busca configs de teams ativos e o `TeamFactoryService` cria `agno.Team` com os agentes como membros
5. Os agentes criados são passados junto com os teams ao `AgnoRuntime.mount` (`src/infrastructure/runtime/agno/runtime.py`), que cria o `AgentOS(agents, teams, base_app)` (rotas REST + SSE no FastAPI) e monta o router AG-UI próprio (`POST /agui/{id}` por entidade, `src/infrastructure/runtime/agno/agui_router.py`); o `AppFactory` reinstala CORS e auth por fora e o `runtime.start()` abre os lifespans do AgentOS (fechados por `runtime.close()` no shutdown, antes do container). Depois, cada escrita por `/admin/config` e cada `POST /admin/config/reload` monta as entidades de novo e chama o `AgnoRuntime.swap`, que troca as servidas (FA-04)
6. O servidor fica pronto na porta 7777

### Padrões Implementados

| Padrão | Onde | Propósito |
|---|---|---|
| **Onion Architecture** | Toda a aplicação | Separação de responsabilidades por camadas |
| **Dependency Injection** | `dependency_injection.py` | Composition Root — todas as dependências são criadas e injetadas em um único ponto |
| **Repository Pattern** | `domain/repositories/` → `infrastructure/repositories/` | Abstração de acesso a dados (interface → implementação MongoDB) |
| **Factory Pattern** | `ProviderRegistry`, `AgentFactoryService`, `TeamFactoryService` | Criação de objetos complexos sem expor a lógica de construção |
| **Registry / Strategy** | `ProviderSpec` em `infrastructure/providers/`, `search_strategies/` | Cada provider de modelo é uma spec registrada; cada estratégia de busca RAG é intercambiável |
| **Ports & Adapters** | `domain/ports/` | Interfaces que a infraestrutura implementa |
| **Cache-Aside** | `OrquestradorController` | Cache de agentes com TTL + fallback |

### Adicionando um Novo Provider de Modelo

Provider é uma `ProviderSpec` registrada no `ProviderRegistry` (`src/infrastructure/providers/`); `domain` e `application` não mudam. Para um built-in, acrescente a spec em `builtins.py` e em `BUILTIN_PROVIDERS`:

```python
NOVO = ProviderSpec(
    id="novo",                         # valor de factoryIaModel (sem caixa)
    sdk_package="novo-sdk",            # citado no erro quando o SDK não está instalado
    aliases=("novo-ai",),
    chat=ClassSpec(
        class_path="agno.models.novo.chat.NovoChat",  # caminho conferido no agno instalado
        params={"temperature": "temperature", "max_tokens": "max_tokens"},  # allowlist de model_params
        base_url_kwarg="base_url",     # None = o provider não aceita base_url
    ),
    embedder=None,                     # ou ClassSpec(...) do embedder
    default_hosts=frozenset({"api.novo.example"}),  # hosts do próprio provider (base_url sem allowlist)
    api_key_env="NOVO_API_KEY",        # chave do ambiente quando o documento não tem api_key_ref
)
```

Teste com a matriz (`tests/unit/test_provider_matrix.py`: instancia a classe real ou falha nomeando o pacote) e documente a variável no `.env.example`. Provider de terceiros, sem mexer no orquestrador: escreva um plugin (abaixo).

### Plugins de provider (entry point)

Um plugin é um pacote Python instalado no mesmo ambiente do orquestrador que declara, no grupo de entry points `orquestrador.providers`, um nome que aponta para uma `ProviderSpec` (a mesma estrutura dos built-ins). Exemplo completo e testado em [`examples/provider_plugin`](examples/provider_plugin) (provider `deepseek` com a classe `DeepSeek` do agno):

```toml
# pyproject.toml do plugin
[project]
name = "orquestrador-provider-deepseek"
version = "0.1.0"
dependencies = []          # agno e o SDK openai já vêm com o orquestrador

[project.entry-points."orquestrador.providers"]
deepseek = "orquestrador_provider_deepseek:SPEC"
```

```python
# orquestrador_provider_deepseek/__init__.py
from src.infrastructure.providers import ClassSpec, ProviderSpec

SPEC = ProviderSpec(
    id="deepseek",
    sdk_package="openai",
    chat=ClassSpec(class_path="agno.models.deepseek.DeepSeek", params={"temperature": "temperature"}, base_url_kwarg="base_url"),
    default_hosts=frozenset({"api.deepseek.com"}),
    api_key_env="DEEPSEEK_API_KEY",
)
```

Para usar: `pip install ./examples/provider_plugin` e `PLUGIN_ALLOWLIST=orquestrador-provider-deepseek:deepseek` (distribuição `name` do `[project]` + nome do entry point; vários separados por vírgula). Regras:

- **Allowlist antes do import**: o orquestrador confere distribuição (campo `Name` dos metadados instalados, comparado sem caixa e com `-`, `_` e `.` equivalentes, PEP 503) e nome do entry point **antes** de importar qualquer código. Plugin instalado fora da lista nunca é importado (só um warning `Plugin de provider ignorado: fora da PLUGIN_ALLOWLIST`); entry point sem `Name` legível nos metadados é recusado; duas distribuições instaladas com o mesmo `Name` e o mesmo entry point liberado, em diretórios `*.dist-info` cujo nome de pacote (a parte antes da versão, normalizada) difere, impedem o app de iniciar (nenhuma é importada); com o mesmo nome de pacote no diretório, mesmo com versões diferentes (ex.: `acme_plugin-9.9.dist-info` e `acme_plugin-1.0.dist-info`), vale a primeira no `sys.path` (sombreamento, como um módulo de mesmo nome; exige gravar no ambiente).
- **Erro de startup** (o app não sobe, antes do MongoDB e do bind): entrada da lista sem plugin instalado (a mensagem cita a posição da entrada, nunca o texto), plugin que falha ao importar ou que não aponta para uma `ProviderSpec`, e id ou alias de provider repetido, sem caixa, com um built-in ou com outro plugin (a mensagem diz com quem: `plugin 'dist:nome': provider 'openai' com id ou alias já registrado (openai: built-in)`).
- **Sem atalho**: a spec entra no mesmo registry dos built-ins; `base_url` e chave passam pelas mesmas regras (host do provider só com `https`, `MODEL_BASE_URL_ALLOWLIST`, loopback só no modo dev local, metadata sempre recusada, `api_key_ref` ou a variável `api_key_env`). Antes de liberar um plugin, revise na spec dele `default_hosts` (hosts aceitos em `base_url` dos documentos sem passar pela `MODEL_BASE_URL_ALLOWLIST`) e `api_key_env` (a variável enviada a esses hosts).
- **Auditoria**: cada plugin carregado gera o log `Plugin de provider carregado` com `distribution`, `version`, `entry_point` e `provider_id`.
- O plugin roda dentro do processo, com os mesmos privilégios: libere só pacotes de origem confiável. Na imagem Docker, instale o plugin numa imagem derivada (`pip install` no build).
- **Desenvolvimento sem empacotar**: `DYNAMIC_PROVIDER_SPECS=meu_modulo:SPEC` (vários por vírgula) com `ALLOW_DYNAMIC_IMPORT=true` carrega a spec direto do módulo, **só** no modo dev local (sem `API_KEY_*`, `APP_HOST` em loopback, `ENVIRONMENT` development/test). Definida fora disso, o app não inicia; nunca é ignorada em silêncio.

### Adicionando uma Nova Tool (sem alterar código)

Basta inserir no MongoDB:

```javascript
db.tools.insertOne({
  "id": "minha-tool",
  "name": "Minha Tool",
  "description": "Faz algo útil",
  "route": "https://api.exemplo.com/endpoint",
  "http_method": "GET",
  "parameters": [
    { "name": "query", "type": "string", "description": "Texto de busca", "required": true }
  ],
  "active": true
});
```

Depois vincule ao agente:
```javascript
db.agents_config.updateOne(
  { "id": "meu-agente" },
  { $push: { "tools_ids": "minha-tool" } }
);
```

### VS Code: Debug Local

O projeto inclui configuração de debug em `.vscode/launch.json`. Pressione **F5** para iniciar o debugger (usa `debugpy` + `uvicorn`).

> **Nota**: O debug não usa `--reload` (incompatível com debugger). Para desenvolvimento com hot-reload, use o terminal: `python app.py`.

---

## 🛠️ Troubleshooting

### Problemas Comuns

#### Porta 7777 ocupada

```powershell
# Windows — encontrar e matar processo na porta
Get-NetTCPConnection -LocalPort 7777 | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
```
```bash
# Linux/macOS
lsof -ti:7777 | xargs kill -9
```

#### MongoDB não conecta

- Atlas Local: a URL precisa de `directConnection=true` (sem ele: `ServerSelectionTimeoutError`); com `/<banco>` no caminho, também `authSource=admin`.
- `mongodb` preso em `starting` depois de recriar o container: o serviço precisa do `hostname: mongodb` fixo (o replica set guarda o hostname no volume). Veja `docker compose ... logs mongodb` (`NodeNotFound`).

```bash
# Verificar se o MongoDB está rodando
mongosh --eval "db.adminCommand('ping')"

# Testar a connection string do .env
python -c "
from pymongo import MongoClient
client = MongoClient('SUA_CONNECTION_STRING')
print(client.admin.command('ping'))
"
```

#### Agente sobe sem RAG

- Log `Sonda de dimensão do embedder falhou`: o embedder não respondeu no prazo (15 s, ou `model_params.timeout`; `error_type=TimeoutError` em host que não responde) ou deu erro (Ollama fora do ar, modelo não baixado: `ollama pull nomic-embed-text`). Agentes com o mesmo embedder não esperam de novo por 60 s (a falha fica em cache por esse tempo). Se a `rag_<agent_id>` já tinha índice, o agente sobe com RAG na dimensão dele (warning `Sonda do embedder falhou; RAG sobe com a dimensão do índice existente...`) e a busca volta quando o provider voltar; senão, sobe sem RAG. Corrija e reinicie o app; não há o que limpar no Mongo. No RAG hierárquico, a falha da sonda deixa o agente sem a tool de busca até o próximo startup.
- Log `Embedding vazio, de tamanho diferente ou com erro; documento não indexado` (RAG hierárquico, com `rejected`/`total`): algum nó do documento ficou sem embedding válido. Causa provável: uma seção grande demais para o limite de entrada do modelo de embedding (o `TextDocumentParser` só divide por heading `#`, `##`...; uma seção sem subtítulo vira um nó inteiro). Remédio: quebre a seção em subseções com headings e reinicie o app (nada foi gravado em `document_tree`).
- Log `Embedding vazio ou de dimensão diferente do índice recusado`: o modelo devolveu vetor vazio ou de outro tamanho que o de `model_params.dimensions`. Remova `dimensions` (a sonda descobre o tamanho) ou corrija o valor.
- `rag_<agent_id>` antiga com embedding vazio, índice de outra dimensão ou índice sem o filtro `user_id` é corrigida sozinha no startup (logs `Índice vetorial do RAG ... recriado`, `Chunks do RAG ... reindexados` e `Chunks do RAG sem user_id marcados como compartilhados`); o `drop()` manual não é mais necessário.

#### Provider de modelo não funciona

- Verifique se a API key está no `.env` com o nome correto (`{PROVIDER}_API_KEY`)
- Para Ollama, verifique se o servidor está rodando: `curl http://localhost:11434/api/tags`
- Verifique os logs em `logs/` ou no terminal para mensagens de erro detalhadas

#### os.agno.com mostra "AgentOS not active"

- Verifique se o servidor está rodando: `curl http://localhost:7777/health`
- A resposta deve ser: `{"status":"ok","instantiated_at":"..."}`
- Verifique se `GET /status` retorna: `{"status":"available"}`
- Confira se o Endpoint URL no os.agno.com está correto (`http://localhost:7777`)

#### Erro 429 (Rate Limit)

- Providers como Gemini/OpenAI têm limites de requisições por minuto
- Aguarde alguns minutos e tente novamente
- Considere usar um modelo local (Ollama) para desenvolvimento

### Logs de Debug

```bash
# Ativar logs detalhados
LOG_LEVEL=DEBUG python app.py
```

---

## 🤝 Contribuição

1. **Fork** o projeto
2. **Crie** uma branch: `git checkout -b feature/minha-feature`
3. **Commit** com conventional commits: `git commit -m 'feat: adiciona suporte a Mistral'`
4. **Push**: `git push origin feature/minha-feature`
5. Abra um **Pull Request**

### Antes de submeter

```bash
# Execute os testes (todos devem passar)
pytest

# Verifique a cobertura
pytest --cov=src --cov-report=term-missing
```

### Guidelines

- Siga a arquitetura Onion — não importe infraestrutura no domínio
- Mantenha cobertura de testes > 80%
- Documente funções públicas com docstrings
- Use conventional commits (`feat:`, `fix:`, `refactor:`, `docs:`)

---

## 📄 Licença

MIT — veja [LICENSE](LICENSE).

---

<div align="center">

Feito com ❤️ por [Mateus Meireles Ribeiro](https://github.com/Mosfet04)

</div>
