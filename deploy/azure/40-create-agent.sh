#!/usr/bin/env bash
# Cria um agente Gemini pela API admin (POST /admin/config/agents), já servido sem reiniciar.
# O banco do Atlas nasce vazio e o seed do mongo-init usa Ollama, que não existe no Azure.
#
# Uso: ./deploy/azure/40-create-agent.sh [id] [modelo]
#   id: default "assistente"; modelo: default ORQ_GEMINI_MODEL ou gemini-3-flash-preview
#   (confira no AI Studio qual modelo está no plano grátis)
# shellcheck source=deploy/azure/lib.sh
source "$(dirname "$0")/lib.sh"
require_login

agent_id="${1:-assistente}"
model="${2:-${ORQ_GEMINI_MODEL:-gemini-3-flash-preview}}"

"$AZ_DIR/wake.sh"
url="$(app_url)"
read_secret ORQ_KEY_ADMIN "API_KEY_ADMIN"

payload="$(ORQ_AGENT_ID="$agent_id" ORQ_AGENT_MODEL="$model" python3 -I -c '
import json, os
print(json.dumps({
    "id": os.environ["ORQ_AGENT_ID"],
    "nome": "Assistente",
    "factory_ia_model": "gemini",
    "model": os.environ["ORQ_AGENT_MODEL"],
    "descricao": "Assistente geral",
    "prompt": "Você é um assistente útil e objetivo. Responda em português.",
    "tools_ids": [],
    "active": True,
}))')"

info "Criando o agente $agent_id ($model)"
response="$(printf '%s' "$payload" | curl_with_key "$ORQ_KEY_ADMIN" -sS --max-time 60 -w '\n%{http_code}' \
  -X POST -H 'Content-Type: application/json' --data-binary @- "$url/admin/config/agents")"
unset ORQ_KEY_ADMIN
code="${response##*$'\n'}"
printf '%s\n' "${response%$'\n'*}" | python3 -I -m json.tool 2>/dev/null || printf '%s\n' "${response%$'\n'*}"
case "$code" in
  201) ok "agente $agent_id criado" ;;
  409) die "já existe um agente com id $agent_id (use outro id ou edite pelo playground)" ;;
  422) die "configuração recusada (veja 'field'/'error_type' acima)" ;;
  *) die "POST /admin/config/agents respondeu $code" ;;
esac
