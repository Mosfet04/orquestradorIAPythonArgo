#!/usr/bin/env bash
# Testa a trava de ponta a ponta: dispara uma notificação de teste "budget" no Action Group, que chama o
# webhook, que roda o runbook, que APAGA o resource group do app ($ORQ_RG).
#
# Melhor rodar logo depois do 10-cost-guard.sh, com o $ORQ_RG ainda vazio. Com o app no ar ele é apagado
# e você recria com o 20-deploy.sh. Se o teste pelo Action Group falhar, o script roda o runbook direto
# (confere permissão e runbook, mas não a ligação com o webhook).
# Uso: ./deploy/azure/test-cost-guard.sh
# shellcheck source=deploy/azure/lib.sh
source "$(dirname "$0")/lib.sh"
require_login
make_tmp

resource_exists "$AA_ID" || die "trava não instalada: rode 10-cost-guard.sh"
if [[ "$(az group exists -n "$ORQ_RG")" != true ]]; then
  info "criando $ORQ_RG vazio para o teste"
  az group create -n "$ORQ_RG" -l "$ORQ_LOCATION" -o none
  ensure_guard_role
fi
if [[ -n "$(az resource list -g "$ORQ_RG" --query '[0].id' -o tsv)" ]]; then
  warn "$ORQ_RG tem recursos (o app está no ar). O teste vai APAGAR tudo nele."
fi
confirm "Disparar a trava agora e apagar o resource group $ORQ_RG?" || die "cancelado"

started_at="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
info "Notificação de teste no Action Group (mesmos receptores do grupo; a URL do webhook não sai do arquivo temporário)"
az rest --method get --url "$(arm "$AG_ID")?api-version=$API_ACTION_GROUP" >"$TMPD/ag.json"
python3 -I -c '
import json, sys
group = json.load(open(sys.argv[1]))["properties"]
print(json.dumps({
    "alertType": "budget",
    "emailReceivers": group.get("emailReceivers", []),
    "webhookReceivers": group.get("webhookReceivers", []),
}))' "$TMPD/ag.json" >"$TMPD/notify.json"

if ! az rest --method post --url "$(arm "$AG_ID/createNotifications")?api-version=$API_ACTION_GROUP" \
  --body @"$TMPD/notify.json" -o none; then
  warn "o teste pelo Action Group falhou; rodando o runbook direto"
  export SUB_ID ORQ_RG ORQ_RUNBOOK
  python3 -I -c '
import json, os
print(json.dumps({"properties": {
    "runbook": {"name": os.environ["ORQ_RUNBOOK"]},
    "parameters": {"SubscriptionId": os.environ["SUB_ID"], "ResourceGroupName": os.environ["ORQ_RG"]},
}}))' >"$TMPD/job.json"
  job="$(python3 -I -c 'import uuid; print(uuid.uuid4())')"
  az rest --method put --url "$(arm "$AA_ID/jobs/$job")?api-version=$API_JOBS" --body @"$TMPD/job.json" -o none
fi

info "Aguardando o resource group $ORQ_RG sumir (até 10 min)"
for _ in $(seq 1 60); do
  if [[ "$(az group exists -n "$ORQ_RG")" != true ]]; then
    ok "a trava funcionou: $ORQ_RG foi apagado"
    break
  fi
  sleep 10
done

info "Último job do runbook desde $started_at"
az rest --method get --url "$(arm "$AA_ID/jobs")?api-version=$API_JOBS" >"$TMPD/jobs.json"
last_job="$(python3 -I -c '
import json, sys
jobs = [j for j in json.load(open(sys.argv[1])).get("value", [])
        if j["properties"].get("runbook", {}).get("name") == sys.argv[2]
        and j["properties"].get("creationTime", "") >= sys.argv[3]]
jobs.sort(key=lambda j: j["properties"]["creationTime"])
if jobs:
    p = jobs[-1]["properties"]
    print(jobs[-1]["name"], p.get("status"))
' "$TMPD/jobs.json" "$ORQ_RUNBOOK" "$started_at")"
if [[ -z $last_job ]]; then
  die "nenhum job do runbook rodou. Veja no portal: Automation Account $ORQ_AUTOMATION > Jobs, e Monitor > Alerts > Action groups"
fi
printf 'job %s\n' "$last_job"
az rest --method get --url "$(arm "$AA_ID/jobs/${last_job%% *}/output")?api-version=$API_JOBS" 2>/dev/null || true

if [[ "$(az group exists -n "$ORQ_RG")" == true ]]; then
  die "o resource group $ORQ_RG ainda existe. Veja o job acima (status e saída) no portal da Automation Account."
fi
ok "teste concluído. Recrie o app com ./deploy/azure/20-deploy.sh"
