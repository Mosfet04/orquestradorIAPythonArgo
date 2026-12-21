#!/usr/bin/env bash
# Configuração e funções comuns aos scripts de deploy no Azure. Use com `source`, não execute.
#
# Todo nome pode ser trocado por variável de ambiente antes de rodar o script, por exemplo:
#   ORQ_LOCATION=eastus2 ./deploy/azure/20-deploy.sh
#
# Segredos nunca vão na linha de comando (ficariam no `ps` e no log do az em ~/.azure/commands):
# são lidos com `read -s` e gravados só em arquivo temporário 0600, apagado na saída do script.

# shellcheck disable=SC2034  # variáveis usadas pelos scripts que fazem source
set -euo pipefail

AZ_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$AZ_DIR/../.." && pwd)"

: "${ORQ_LOCATION:=brazilsouth}"
: "${ORQ_RG:=rg-orq}"
: "${ORQ_ENV:=env-orq}"
: "${ORQ_APP:=orquestrador}"
: "${ORQ_CPU:=0.25}"
: "${ORQ_MEMORY:=0.5Gi}"
: "${ORQ_IMAGE_REPO:=}"
: "${ORQ_GUARD_RG:=rg-orq-guard}"
: "${ORQ_AUTOMATION:=aa-orq-guard}"
: "${ORQ_RUNBOOK:=delete-orq}"
: "${ORQ_WEBHOOK:=wh-delete-orq}"
: "${ORQ_ACTION_GROUP:=ag-orq-guard}"
: "${ORQ_BUDGET:=orq-primeiro-centavo}"

LAST_IMAGE_FILE="$AZ_DIR/.last-image"

# Versões GA das APIs do ARM usadas via `az rest`.
API_APP=2024-03-01
API_AUTOMATION=2022-08-08
API_WEBHOOK=2015-10-31
API_JOBS=2019-06-01
API_ACTION_GROUP=2023-01-01
API_BUDGET=2019-10-01
API_COST=2023-03-01

info() { printf '\033[1;34m==>\033[0m %s\n' "$*" >&2; }
ok() { printf '\033[1;32mOK:\033[0m %s\n' "$*" >&2; }
warn() { printf '\033[1;33mAVISO:\033[0m %s\n' "$*" >&2; }
die() {
  printf '\033[1;31mERRO:\033[0m %s\n' "$*" >&2
  exit 1
}

require_cmd() {
  local c
  for c in "$@"; do
    command -v "$c" >/dev/null || die "comando '$c' não encontrado no PATH"
  done
}

# Define SUB_ID e os ids dos recursos da trava.
require_login() {
  require_cmd az curl python3
  az account show -o none 2>/dev/null || die "sem sessão no Azure: rode 'az login' e tente de novo"
  SUB_ID="$(az account show --query id -o tsv)"
  AA_ID="$(rg_id "$ORQ_GUARD_RG")/providers/Microsoft.Automation/automationAccounts/$ORQ_AUTOMATION"
  AG_ID="$(rg_id "$ORQ_GUARD_RG")/providers/Microsoft.Insights/actionGroups/$ORQ_ACTION_GROUP"
  BUDGET_ID="/subscriptions/$SUB_ID/providers/Microsoft.Consumption/budgets/$ORQ_BUDGET"
}

rg_id() { printf '/subscriptions/%s/resourceGroups/%s' "$SUB_ID" "$1"; }
arm() { printf 'https://management.azure.com%s' "$1"; }

# Diretório temporário privado (0700) para corpos de request com segredo; some na saída.
make_tmp() {
  TMPD="$(mktemp -d)"
  chmod 700 "$TMPD"
  trap 'rm -rf "$TMPD"' EXIT
}

# read_secret NOME "pergunta": lê sem eco e guarda na variável NOME (nunca em argv).
read_secret() {
  local __name=$1 __prompt=$2 __value
  read -rsp "$__prompt: " __value
  printf '\n' >&2
  [[ -n $__value ]] || die "valor vazio para $__name"
  printf -v "$__name" '%s' "$__value"
}

confirm() {
  local answer
  read -rp "$1 [s/N] " answer
  [[ $answer == [sS] ]]
}

resource_exists() { az resource show --ids "$1" -o none 2>/dev/null; }

# Saída JSON de um `az rest` -> valor do caminho "a.b.c" (vazio se ausente).
json_get() {
  python3 -I -c '
import json, sys
value = json.load(sys.stdin)
for key in sys.argv[1].split("."):
    value = value.get(key) if isinstance(value, dict) else None
print("" if value is None else value)
' "$1"
}

resolve_image() {
  if [[ -n ${1:-} ]]; then
    printf '%s' "$1"
  elif [[ -n ${ORQ_IMAGE:-} ]]; then
    printf '%s' "$ORQ_IMAGE"
  elif [[ -f $LAST_IMAGE_FILE ]]; then
    cat "$LAST_IMAGE_FILE"
  else
    die "sem imagem: rode 05-publish-image.sh ou passe a imagem (ghcr.io/<usuario>/orquestrador:<tag>)"
  fi
}

# Falha se a imagem do GHCR não puder ser baixada sem login (o app puxaria sem credencial).
check_public_image() {
  local ref=$1 path repo tag token code
  if [[ $ref != ghcr.io/* ]]; then
    warn "imagem fora do GHCR ($ref): não confiro se é pública"
    return 0
  fi
  path=${ref#ghcr.io/}
  [[ $path == *:* ]] || die "imagem sem tag: $ref"
  repo=${path%:*}
  tag=${path##*:}
  token="$(curl -fsS "https://ghcr.io/token?scope=repository:${repo}:pull" 2>/dev/null | json_get token || true)"
  code="$(curl -sS -o /dev/null -w '%{http_code}' \
    -H "Authorization: Bearer ${token}" \
    -H 'Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json' \
    "https://ghcr.io/v2/${repo}/manifests/${tag}" || true)"
  [[ $code == 200 ]] && return 0
  die "a imagem $ref não está pública (HTTP $code). Em github.com > Packages > $(basename "$repo") > Package settings > Change visibility > Public. Com ela privada o Container Apps precisaria de credencial do registry."
}

# Identidade da Automation Account (trava) com Contributor só no resource group do app.
ensure_guard_role() {
  local principal scope attempt
  principal="$(az resource show --ids "$AA_ID" --query identity.principalId -o tsv)"
  [[ -n $principal ]] || die "a Automation Account $ORQ_AUTOMATION está sem identidade gerenciada"
  scope="$(rg_id "$ORQ_RG")"
  if [[ -n "$(az role assignment list --assignee "$principal" --scope "$scope" --role Contributor --query '[0].id' -o tsv 2>/dev/null)" ]]; then
    return 0
  fi
  # Identidade recém-criada leva alguns segundos para replicar no Entra ID.
  for attempt in 1 2 3 4 5 6; do
    if az role assignment create --assignee-object-id "$principal" --assignee-principal-type ServicePrincipal \
      --role Contributor --scope "$scope" -o none 2>/dev/null; then
      ok "trava autorizada a apagar o resource group $ORQ_RG"
      return 0
    fi
    info "aguardando a identidade da trava replicar (tentativa $attempt/6)"
    sleep 10
  done
  die "não consegui dar Contributor em $ORQ_RG à identidade da trava (precisa ser Owner da assinatura)"
}

# Recursos que cobram só por existir ou por ingestão: nenhum deles faz parte deste deploy.
# Grupos gerenciados pela plataforma (ME_/MC_) ficam de fora: não são cobrados à parte.
audit_paid_resources() {
  local found
  found="$(az resource list -o json | python3 -I -c '
import json, sys
paid = {
    "microsoft.containerregistry/registries",
    "microsoft.operationalinsights/workspaces",
    "microsoft.insights/components",
    "microsoft.keyvault/vaults",
    "microsoft.network/publicipaddresses",
    "microsoft.network/natgateways",
    "microsoft.network/loadbalancers",
    "microsoft.compute/virtualmachines",
    "microsoft.storage/storageaccounts",
}
for r in json.load(sys.stdin):
    group = r.get("resourceGroup") or ""
    if r["type"].lower() in paid and not group.upper().startswith(("ME_", "MC_")):
        print("\t".join((r["type"], r["name"], group)))
')"
  if [[ -n $found ]]; then
    warn "recursos que podem gerar custo nesta assinatura (o deploy não cria nenhum deles):"
    printf '%s\n' "$found" >&2
    return 1
  fi
  ok "nenhum recurso pago conhecido (ACR, Log Analytics, App Insights, Key Vault, IP público, VM, storage) na assinatura"
}

app_url() {
  local fqdn
  fqdn="$(az containerapp show -n "$ORQ_APP" -g "$ORQ_RG" --query properties.configuration.ingress.fqdn -o tsv 2>/dev/null || true)"
  [[ -n $fqdn ]] || die "o app $ORQ_APP não existe em $ORQ_RG: rode 20-deploy.sh"
  printf 'https://%s' "$fqdn"
}

# curl com a chave no header vindo de um pipe (--config /dev/fd/N): fora do argv e do disco;
# o stdin fica livre para o corpo (--data-binary @-).
curl_with_key() {
  local key=$1
  shift
  curl --config <(printf 'header = "X-API-Key: %s"\n' "$key") "$@"
}
