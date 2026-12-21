#!/usr/bin/env bash
# Trava de custo: no PRIMEIRO CENTAVO cobrado na assinatura, apaga o resource group do app.
#
#   Budget mensal de 1 (moeda da assinatura) com alerta em 1% (= 0,01)
#     -> Action Group (seu e-mail + webhook)
#       -> runbook da Automation Account (SKU Free: 500 min/mês, e ao esgotar o job falha, sem cobrar)
#         -> DELETE no resource group do app (identidade gerenciada com Contributor só nele)
#
# Rode antes do 20-deploy.sh e de novo uma vez por ano (o webhook expira em 1 ano; o status.sh avisa).
# Rodar de novo é seguro: atualiza tudo no lugar e gera um webhook novo.
# Uso: ./deploy/azure/10-cost-guard.sh
# shellcheck source=deploy/azure/lib.sh
source "$(dirname "$0")/lib.sh"
require_login
make_tmp

default_email="$(az account show --query user.name -o tsv)"
read -rp "E-mail para os alertas de custo [$default_email]: " email
email="${email:-$default_email}"
[[ $email == *@*.* ]] || die "e-mail inválido: $email"

info "Resource groups ($ORQ_GUARD_RG para a trava, $ORQ_RG para o app; grupo vazio não custa)"
az group create -n "$ORQ_GUARD_RG" -l "$ORQ_LOCATION" -o none
az group create -n "$ORQ_RG" -l "$ORQ_LOCATION" -o none

info "Automation Account $ORQ_AUTOMATION (SKU Free, identidade gerenciada)"
if ! resource_exists "$AA_ID"; then
  write_account() {
    ORQ_SKU=$1 python3 -I -c '
import json, os
print(json.dumps({
    "location": os.environ["ORQ_LOCATION"],
    "identity": {"type": "SystemAssigned"},
    "properties": {"sku": {"name": os.environ["ORQ_SKU"]}, "publicNetworkAccess": True},
}))' >"$TMPD/account.json"
  }
  export ORQ_LOCATION
  write_account Free
  if ! az rest --method put --url "$(arm "$AA_ID")?api-version=$API_AUTOMATION" --body @"$TMPD/account.json" -o none; then
    warn "SKU Free recusado; usando Basic (as primeiras 500 min/mês continuam grátis; o runbook roda ~1 min só quando o alerta dispara)"
    write_account Basic
    az rest --method put --url "$(arm "$AA_ID")?api-version=$API_AUTOMATION" --body @"$TMPD/account.json" -o none
  fi
fi
for _ in $(seq 1 12); do
  [[ -n "$(az resource show --ids "$AA_ID" --query identity.principalId -o tsv 2>/dev/null)" ]] && break
  sleep 5
done
ok "Automation Account pronta"

info "Permissão da trava: Contributor só em $ORQ_RG"
ensure_guard_role

info "Runbook $ORQ_RUNBOOK"
RB_URL="$(arm "$AA_ID/runbooks/$ORQ_RUNBOOK")"
python3 -I -c '
import json, os
print(json.dumps({
    "location": os.environ["ORQ_LOCATION"],
    "properties": {
        "runbookType": "PowerShell",
        "logProgress": False,
        "logVerbose": False,
        "description": "Trava de custo: apaga o resource group do orquestrador.",
    },
}))' >"$TMPD/runbook.json"
az rest --method put --url "$RB_URL?api-version=$API_AUTOMATION" --body @"$TMPD/runbook.json" -o none
az rest --method put --url "$RB_URL/draft/content?api-version=$API_AUTOMATION" \
  --headers "Content-Type=text/powershell" --body @"$AZ_DIR/runbook/delete-orq.ps1" -o none
az rest --method post --url "$RB_URL/publish?api-version=$API_AUTOMATION" -o none
ok "runbook publicado"

info "Webhook do runbook (a URL é segredo: só vai para o Action Group, nunca para a tela)"
WH_URL="$(arm "$AA_ID/webhooks/$ORQ_WEBHOOK")?api-version=$API_WEBHOOK"
az rest --method delete --url "$WH_URL" -o none 2>/dev/null || true
WEBHOOK_URI="$(az rest --method post --url "$(arm "$AA_ID/webhooks/generateUri")?api-version=$API_WEBHOOK" |
  python3 -I -c 'import json, sys; print(json.load(sys.stdin))')"
[[ $WEBHOOK_URI == https://* ]] || die "não consegui gerar a URL do webhook"
export WEBHOOK_URI SUB_ID ORQ_RG ORQ_RUNBOOK ORQ_WEBHOOK
python3 -I -c '
import datetime, json, os
expiry = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=365)
print(json.dumps({
    "name": os.environ["ORQ_WEBHOOK"],
    "properties": {
        "isEnabled": True,
        "uri": os.environ["WEBHOOK_URI"],
        "expiryTime": expiry.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runbook": {"name": os.environ["ORQ_RUNBOOK"]},
        "parameters": {"SubscriptionId": os.environ["SUB_ID"], "ResourceGroupName": os.environ["ORQ_RG"]},
    },
}))' >"$TMPD/webhook.json"
az rest --method put --url "$WH_URL" --body @"$TMPD/webhook.json" -o none
ok "webhook criado (expira em 365 dias)"

info "Action Group $ORQ_ACTION_GROUP (e-mail + webhook)"
export ORQ_EMAIL="$email"
python3 -I -c '
import json, os
print(json.dumps({
    "location": "Global",
    "properties": {
        "groupShortName": "orqguard",
        "enabled": True,
        "emailReceivers": [
            {"name": "dono", "emailAddress": os.environ["ORQ_EMAIL"], "useCommonAlertSchema": True}
        ],
        "webhookReceivers": [
            {"name": "apagar-orq", "serviceUri": os.environ["WEBHOOK_URI"], "useCommonAlertSchema": True}
        ],
    },
}))' >"$TMPD/action-group.json"
az rest --method put --url "$(arm "$AG_ID")?api-version=$API_ACTION_GROUP" --body @"$TMPD/action-group.json" -o none
unset WEBHOOK_URI
ok "Action Group pronto"

info "Budget $ORQ_BUDGET: 1 por mês, alerta em 1% (0,01) do custo real"
export AG_ID
# Budget já existente: o PUT de atualização leva o eTag atual.
ORQ_BUDGET_ETAG="$(az rest --method get --url "$(arm "$BUDGET_ID")?api-version=$API_BUDGET" 2>/dev/null | json_get eTag || true)"
export ORQ_BUDGET_ETAG
python3 -I -c '
import datetime, json, os
today = datetime.date.today()
start = today.replace(day=1)
etag = {"eTag": os.environ["ORQ_BUDGET_ETAG"]} if os.environ.get("ORQ_BUDGET_ETAG") else {}
print(json.dumps({
    **etag,
    "properties": {
        "category": "Cost",
        "amount": 1,
        "timeGrain": "Monthly",
        "timePeriod": {
            "startDate": start.strftime("%Y-%m-%dT00:00:00Z"),
            "endDate": start.replace(year=start.year + 5).strftime("%Y-%m-%dT00:00:00Z"),
        },
        "notifications": {
            "primeiro-centavo": {
                "enabled": True,
                "operator": "GreaterThan",
                "threshold": 1,
                "contactEmails": [os.environ["ORQ_EMAIL"]],
                "contactGroups": [os.environ["AG_ID"]],
            }
        },
    }
}))' >"$TMPD/budget.json"
az rest --method put --url "$(arm "$BUDGET_ID")?api-version=$API_BUDGET" --body @"$TMPD/budget.json" -o none
ok "budget criado"

cat >&2 <<EOF

Trava instalada. Ao primeiro centavo cobrado, o Azure manda e-mail para $email e apaga o
resource group $ORQ_RG (o app). O $ORQ_GUARD_RG fica, para a trava continuar valendo.

Limite honesto: o Azure apura o custo com 8 a 24 h de atraso e avalia o budget algumas vezes ao dia.
A trava corta o gasto cedo, mas não impede os primeiros centavos. Quem mantém o custo em zero é ficar
na cota grátis do Container Apps (min 0 réplicas, max 1, 0,25 vCPU).

Próximo passo: ./deploy/azure/test-cost-guard.sh (opcional, confirma que a trava apaga mesmo) e
./deploy/azure/20-deploy.sh
EOF
