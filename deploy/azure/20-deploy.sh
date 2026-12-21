#!/usr/bin/env bash
# Sobe (ou atualiza) o orquestrador no Azure Container Apps, dentro da cota grátis:
# ambiente Consumption sem Log Analytics, 0 a 1 réplica, 0,25 vCPU / 0,5 GiB, imagem pública do GHCR.
#
# Primeira vez (ou com --secrets): pede os 4 segredos sem eco e grava o app por inteiro.
# Depois: só troca a imagem (os segredos gravados continuam).
#
# Uso: ./deploy/azure/20-deploy.sh [--secrets] [imagem]
#   imagem: default é a última do 05-publish-image.sh (ou ORQ_IMAGE)
# shellcheck source=deploy/azure/lib.sh
source "$(dirname "$0")/lib.sh"

with_secrets=false
image_arg=""
for arg in "$@"; do
  case "$arg" in
    --secrets) with_secrets=true ;;
    -h | --help) sed -n '2,10p' "$0"; exit 0 ;;
    *) image_arg="$arg" ;;
  esac
done

require_login
make_tmp

image="$(resolve_image "$image_arg")"
info "Imagem: $image"
check_public_image "$image"

if ! resource_exists "$AA_ID" && [[ ${ORQ_SKIP_GUARD:-} != 1 ]]; then
  die "a trava de custo não está instalada: rode ./deploy/azure/10-cost-guard.sh antes (ou ORQ_SKIP_GUARD=1, por sua conta)"
fi

info "Resource group $ORQ_RG"
az group create -n "$ORQ_RG" -l "$ORQ_LOCATION" -o none
resource_exists "$AA_ID" && ensure_guard_role

info "Ambiente $ORQ_ENV (Consumption, logs: none)"
env_id="$(rg_id "$ORQ_RG")/providers/Microsoft.App/managedEnvironments/$ORQ_ENV"
if resource_exists "$env_id"; then
  dest="$(az containerapp env show -n "$ORQ_ENV" -g "$ORQ_RG" --query properties.appLogsConfiguration.destination -o tsv 2>/dev/null || true)"
  if [[ -n $dest && $dest != none ]]; then
    die "o ambiente $ORQ_ENV manda log para '$dest' (cobrado por GB). Apague com ./deploy/azure/down.sh e rode de novo."
  fi
else
  # --logs-destination explícito: o default do az passou a ser azure-monitor (pago).
  az containerapp env create -n "$ORQ_ENV" -g "$ORQ_RG" -l "$ORQ_LOCATION" \
    --logs-destination none --enable-workload-profiles false -o none
fi
ok "ambiente pronto"

app_id="$(rg_id "$ORQ_RG")/providers/Microsoft.App/containerApps/$ORQ_APP"

if resource_exists "$app_id" && [[ $with_secrets == false ]]; then
  info "App já existe: trocando só a imagem"
  az containerapp update -n "$ORQ_APP" -g "$ORQ_RG" --image "$image" -o none
else
  cat >&2 <<'EOF'

Cole cada valor e tecle Enter (nada aparece na tela):
  - connection string do MongoDB Atlas (mongodb+srv://...)
  - API_KEY_RUN e API_KEY_ADMIN: diferentes, com 32+ caracteres; gere cada uma com
      python3 -c "import secrets; print(secrets.token_urlsafe(32))"
    e guarde num gerenciador de senhas (o playground no Vercel usa as mesmas)
  - chave do Gemini (aistudio.google.com > Get API key)
EOF
  read_secret ORQ_MONGO "MONGO_CONNECTION_STRING"
  read_secret ORQ_KEY_RUN "API_KEY_RUN"
  read_secret ORQ_KEY_ADMIN "API_KEY_ADMIN"
  read_secret ORQ_GEMINI "GEMINI_API_KEY"

  [[ $ORQ_MONGO == mongodb* ]] || die "a connection string deve começar com mongodb:// ou mongodb+srv://"
  [[ $ORQ_MONGO != *"<db_password>"* ]] || die "troque <db_password> pela senha do usuário do banco"
  ((${#ORQ_KEY_RUN} >= 32 && ${#ORQ_KEY_ADMIN} >= 32)) || die "API_KEY_RUN e API_KEY_ADMIN precisam de 32+ caracteres"
  [[ $ORQ_KEY_RUN != "$ORQ_KEY_ADMIN" ]] || die "API_KEY_RUN e API_KEY_ADMIN precisam ser diferentes"

  info "Gravando o app $ORQ_APP (segredos só no arquivo temporário 0600)"
  export ORQ_MONGO ORQ_KEY_RUN ORQ_KEY_ADMIN ORQ_GEMINI ORQ_LOCATION ORQ_APP ORQ_CPU ORQ_MEMORY
  ORQ_IMAGE_REF="$image" ORQ_ENV_ID="$env_id" python3 -I -c '
import json, os
e = os.environ
secrets = {
    "mongo-url": e["ORQ_MONGO"],
    "api-key-run": e["ORQ_KEY_RUN"],
    "api-key-admin": e["ORQ_KEY_ADMIN"],
    "gemini-api-key": e["ORQ_GEMINI"],
}
env = [
    {"name": "MONGO_CONNECTION_STRING", "secretRef": "mongo-url"},
    {"name": "API_KEY_RUN", "secretRef": "api-key-run"},
    {"name": "API_KEY_ADMIN", "secretRef": "api-key-admin"},
    {"name": "GEMINI_API_KEY", "secretRef": "gemini-api-key"},
    {"name": "ENVIRONMENT", "value": "production"},
    {"name": "OTEL_ENABLED", "value": "false"},
    {"name": "AGNO_TELEMETRY", "value": "false"},
]
probe = {"httpGet": {"path": "/livez", "port": 7777}, "timeoutSeconds": 5}
print(json.dumps({
    "location": e["ORQ_LOCATION"],
    "properties": {
        "environmentId": e["ORQ_ENV_ID"],
        "configuration": {
            "activeRevisionsMode": "Single",
            "ingress": {"external": True, "targetPort": 7777, "transport": "auto", "allowInsecure": False},
            "secrets": [{"name": k, "value": v} for k, v in secrets.items()],
        },
        "template": {
            "containers": [{
                "name": e["ORQ_APP"],
                "image": e["ORQ_IMAGE_REF"],
                "resources": {"cpu": float(e["ORQ_CPU"]), "memory": e["ORQ_MEMORY"]},
                "env": env,
                "probes": [
                    # Limites do Container Apps: failureThreshold <= 10, initialDelaySeconds <= 60.
                    {"type": "Startup", **probe, "initialDelaySeconds": 5, "periodSeconds": 10, "failureThreshold": 10},
                    {"type": "Liveness", **probe, "periodSeconds": 30, "failureThreshold": 3},
                ],
            }],
            "scale": {"minReplicas": 0, "maxReplicas": 1},
        },
    },
}))' >"$TMPD/app.json"
  unset ORQ_MONGO ORQ_KEY_RUN ORQ_KEY_ADMIN ORQ_GEMINI
  az rest --method put --url "$(arm "$app_id")?api-version=$API_APP" --body @"$TMPD/app.json" -o none
  rm -f "$TMPD/app.json"
fi

info "Aguardando o provisionamento"
for _ in $(seq 1 60); do
  state="$(az containerapp show -n "$ORQ_APP" -g "$ORQ_RG" --query properties.provisioningState -o tsv)"
  case "$state" in
    Succeeded) break ;;
    Failed | Canceled) die "provisionamento $state. Log: az containerapp logs show -n $ORQ_APP -g $ORQ_RG --type system" ;;
  esac
  sleep 5
done
[[ $state == Succeeded ]] || die "o provisionamento não terminou em 5 min (estado: $state)"

scale="$(az containerapp show -n "$ORQ_APP" -g "$ORQ_RG" --query "properties.template.scale.[minReplicas, maxReplicas]" -o tsv | tr '\t\n' '  ')"
[[ $scale == "0 1 " ]] || warn "escala diferente de min 0 / max 1: $scale"

url="$(app_url)"
ok "app no ar: $url"
cat >&2 <<EOF

Próximos passos:
  ./deploy/azure/30-smoke.sh          acorda o app e confere /livez e /admin/health
  ./deploy/azure/40-create-agent.sh   cria o primeiro agente (Gemini)
  No Vercel, ORCHESTRATOR_URL=$url
EOF
