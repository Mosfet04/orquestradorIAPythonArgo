# Exemplo de deploy no Azure (custo zero)

Receita opcional de referência para subir o orquestrador no **Azure Container Apps** dentro da cota grátis,
com uma **trava** que apaga o app no primeiro centavo cobrado. O orquestrador em si segue agnóstico a cloud e
LLM (a base continua sendo o `Dockerfile` e o `docker-compose.yml`). Qualquer frontend compatível (AgentOS UI
ou playground separado) só aponta para a URL HTTPS gerada.

| Peça | Onde | Por que não custa |
|---|---|---|
| App | Azure Container Apps (Consumption), 0 a 1 réplica, 0,25 vCPU / 0,5 GiB | Cota mensal grátis: 180.000 vCPU-s, 360.000 GiB-s, 2 milhões de requests. Dormindo (0 réplicas) não cobra |
| Imagem | GHCR público | O Azure Container Registry cobra por dia |
| Logs | Nenhum (`--logs-destination none`, `OTEL_ENABLED=false`) | Log Analytics cobra por GB |
| MongoDB | Atlas M0 | Grátis (512 MB, até 3 índices de search/vector). O Cosmos DB não serve: o RAG usa `$vectorSearch` e search index do Atlas |
| LLM | Gemini (plano grátis, sem billing no Google Cloud) | O Azure OpenAI é pago |
| Trava | Budget + Action Group + runbook (Automation, SKU Free) | Budget e Action Group (e-mail/webhook) são grátis; a Automation Free para nos 500 min/mês em vez de cobrar |

## Leia antes: o limite do "custo zero"

- **A cota dá ~200 h de réplica acordada por mês** (0,25 vCPU). Ligado 24/7 estoura. O app dorme alguns
  minutos depois da última requisição; o primeiro acesso depois disso espera o cold start.
- **Só a Azure for Students tem teto de verdade** (sem cartão; acabou o crédito, desliga). A Free Account tem
  teto só nos 30 primeiros dias. Em pay-as-you-go não existe teto: o budget avisa e a trava apaga o app, mas o
  Azure apura custo com **8 a 24 h de atraso**, então no pior caso alguns centavos passam antes do corte.
- **O endereço do app é público** (o Vercel não tem IP fixo de saída no plano grátis, então não dá para
  restringir por IP). Requisição sem chave recebe 401, mas acorda o container. Quem segura isso é a trava.

## Pré-requisitos

Ferramentas: `az` (Azure CLI), `docker`, `gh` (GitHub CLI), `python3`, `curl`. Instalar o az no Ubuntu:
`curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash`.

### 1. MongoDB Atlas (M0)

1. Crie a conta em [cloud.mongodb.com](https://cloud.mongodb.com) (sem cartão).
2. **Create** → **M0 (Free)** → provider **Azure** → a região mais próxima liberada para o M0. Não escolha Flex/M10 (pagos).
3. **Database Access → Add New Database User**: `orq-app`, **Autogenerate Secure Password** (só letras e
   números, segura dentro da URL), papel *Read and write to any database*.
4. **Network Access → Add IP Address → Allow access from anywhere** (`0.0.0.0/0`): o Container Apps não tem IP
   de saída fixo. A proteção é a senha forte.
5. **Connect → Drivers → Python**: copie a connection string e troque `<db_password>` pela senha. Sem `/<banco>`
   no caminho (o app usa `agno`; o TLS liga sozinho para `*.mongodb.net`).

### 2. Chave do Gemini

[aistudio.google.com](https://aistudio.google.com) → **Get API key** → **Create API key**. Não ative billing no
projeto do Google Cloud: sem ele a chave fica no plano grátis (passou da cota, o Google limita, não cobra). No
plano grátis o Google pode usar os prompts para treinar modelos.

### 3. Chaves da API do orquestrador

Gere duas, diferentes, e guarde num gerenciador de senhas (o Vercel usa as mesmas):

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"   # API_KEY_RUN
python3 -c "import secrets; print(secrets.token_urlsafe(32))"   # API_KEY_ADMIN
```

### 4. Conta no Azure

Estudante: [azure.microsoft.com/free/students](https://azure.microsoft.com/free/students) (e-mail da
instituição). Senão, a Free Account (pede cartão). Depois: `az login`.

## Passo a passo

Rode da raiz do repositório. Todo script é seguro para rodar de novo.

```bash
./deploy/azure/00-preflight.sh       # tipo da assinatura, providers, auditoria de recursos pagos
./deploy/azure/05-publish-image.sh   # build linux/amd64 + push no GHCR (tag = commit; ORQ_WITH_MCP=true inclui extra mcp)
```

Na **primeira** publicação o pacote nasce privado: em github.com → seu perfil → **Packages** → `orquestrador` →
**Package settings** → **Change visibility** → **Public**. Se o token do gh não tiver `write:packages`, o script
diz o comando (`gh auth refresh -h github.com -s write:packages,read:packages`).

```bash
./deploy/azure/10-cost-guard.sh      # a trava (pede o e-mail dos alertas)
./deploy/azure/test-cost-guard.sh    # recomendado: dispara a trava de verdade com o rg-orq ainda vazio
./deploy/azure/20-deploy.sh          # pede os 4 segredos sem eco e sobe o app
./deploy/azure/30-smoke.sh           # acorda, /livez, 401 sem chave, /admin/health (MongoDB)
./deploy/azure/40-create-agent.sh    # primeiro agente (Gemini); o banco nasce vazio
```

O `20-deploy.sh` recusa subir sem a trava instalada. Os segredos nunca vão para a linha de comando (nem para o
log do az em `~/.azure/commands`): ficam num arquivo temporário 0600, apagado no fim.

Para criar o agente com outro modelo: `./deploy/azure/40-create-agent.sh assistente <modelo>` (confira no AI
Studio qual modelo está no plano grátis). Os demais agentes, teams e tools você cria pelo playground.

## Dia a dia

| Quero... | Comando |
|---|---|
| Publicar código novo | `./deploy/azure/05-publish-image.sh && ./deploy/azure/20-deploy.sh` (só troca a imagem) |
| Trocar um segredo | `./deploy/azure/20-deploy.sh --secrets` (pede os 4 de novo) |
| Acordar antes de abrir o playground | `./deploy/azure/wake.sh` |
| Ver estado, réplicas, custo do mês, validade da trava | `./deploy/azure/status.sh` |
| Ver o log ao vivo | `az containerapp logs show -n orquestrador -g rg-orq --follow` |
| Desligar o app (a trava fica) | `./deploy/azure/down.sh` |
| Apagar tudo, inclusive a trava | `./deploy/azure/down.sh --all` |

## Como a trava funciona

```
Budget "orq-primeiro-centavo": 1/mês, alerta em 1% (0,01 na moeda da assinatura), custo real
  └─> Action Group "ag-orq-guard": e-mail + webhook
        └─> runbook "delete-orq" (Automation "aa-orq-guard", SKU Free)
              └─> DELETE no resource group "rg-orq" (identidade gerenciada, Contributor só nele)
```

- A trava fica em outro resource group (`rg-orq-guard`) para sobreviver à exclusão do app.
- O webhook expira em **1 ano**: o `status.sh` avisa a partir de 30 dias antes; rode o `10-cost-guard.sh` de
  novo para renovar.
- O alerta pega custo de **qualquer** recurso da assinatura, mas só apaga o `rg-orq`. Se o custo vier de outro
  lugar, o `status.sh` lista os recursos pagos conhecidos.
- Depois que a trava disparar, descubra a causa (`status.sh`, Cost analysis no portal) antes de subir de novo.

**Nunca crie** nesta assinatura: Container Registry, Log Analytics, Application Insights, Key Vault, IP público,
VNet ou workload profile Dedicated.

## Problemas comuns

| Sintoma | Causa e solução |
|---|---|
| Réplica reinicia em loop (OOM no log) | 0,5 GiB não bastou: `ORQ_CPU=0.5 ORQ_MEMORY=1.0Gi ./deploy/azure/20-deploy.sh --secrets`. A cota cai para ~100 h/mês |
| `a imagem ... não está pública` | Mude a visibilidade do pacote no GitHub (acima) |
| `/admin/health: 503` | Connection string errada ou Network Access do Atlas sem `0.0.0.0/0` |
| Playground mostra o orquestrador indisponível na primeira chamada | Cold start acima dos 10 s do BFF: `./deploy/azure/wake.sh` ou recarregue em alguns segundos |
| `trava não instalada` no deploy | Rode `./deploy/azure/10-cost-guard.sh` |

## Variáveis dos scripts

Todas opcionais, para trocar nomes e tamanhos: `ORQ_LOCATION` (`brazilsouth`), `ORQ_RG` (`rg-orq`), `ORQ_ENV`,
`ORQ_APP` (`orquestrador`), `ORQ_CPU` (`0.25`), `ORQ_MEMORY` (`0.5Gi`), `ORQ_IMAGE_REPO`
(`ghcr.io/<usuario-gh>/orquestrador`, derivado do `gh`), `ORQ_IMAGE` (imagem exata do deploy),
`ORQ_WITH_MCP` (`false`; `true` instala o extra `mcp`), `ORQ_GEMINI_MODEL`, e os nomes da
trava (`ORQ_GUARD_RG`, `ORQ_AUTOMATION`, `ORQ_RUNBOOK`, `ORQ_WEBHOOK`, `ORQ_ACTION_GROUP`, `ORQ_BUDGET`). São
lidas só pelos scripts, nunca pelo app.
