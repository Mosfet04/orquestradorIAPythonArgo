#!/usr/bin/env bash
# Painel rápido: estado do app e réplicas, custo do mês, budget, validade da trava e recursos pagos.
# Só leitura. Uso: ./deploy/azure/status.sh
# shellcheck source=deploy/azure/lib.sh
source "$(dirname "$0")/lib.sh"
require_login

info "App"
if [[ "$(az group exists -n "$ORQ_RG")" == true ]] &&
  az containerapp show -n "$ORQ_APP" -g "$ORQ_RG" -o none 2>/dev/null; then
  az containerapp show -n "$ORQ_APP" -g "$ORQ_RG" --query "{estado:properties.runningStatus, provisionamento:properties.provisioningState, imagem:properties.template.containers[0].image, minReplicas:properties.template.scale.minReplicas, maxReplicas:properties.template.scale.maxReplicas, url:properties.configuration.ingress.fqdn}" -o table
  replicas="$(az containerapp replica list -n "$ORQ_APP" -g "$ORQ_RG" --query 'length(@)' -o tsv 2>/dev/null || echo '?')"
  printf 'Réplicas rodando agora: %s (0 = dormindo, sem custo)\n' "$replicas"
else
  warn "o app não existe (nunca subiu, foi apagado pelo down.sh ou pela trava)"
fi

info "Custo do mês até agora (atraso de 8 a 24 h)"
az rest --method post --url "$(arm "/subscriptions/$SUB_ID/providers/Microsoft.CostManagement/query")?api-version=$API_COST" \
  --body '{"type":"ActualCost","timeframe":"MonthToDate","dataset":{"granularity":"None","aggregation":{"total":{"name":"Cost","function":"Sum"}}}}' 2>/dev/null |
  python3 -I -c '
import json, sys
rows = json.load(sys.stdin)["properties"]["rows"]
print("Total: " + (f"{rows[0][0]:.4f} {rows[0][-1]}" if rows else "0 (nenhum custo registrado)"))
' || warn "não consegui consultar o Cost Management"

info "Trava"
if budget_json="$(az rest --method get --url "$(arm "$BUDGET_ID")?api-version=$API_BUDGET" 2>/dev/null)"; then
  printf '%s' "$budget_json" | python3 -I -c '
import json, sys
p = json.load(sys.stdin)["properties"]
spend = p.get("currentSpend") or {}
alerts = ", ".join(str(n.get("threshold")) + "%" for n in (p.get("notifications") or {}).values())
print("Budget: {} | gasto apurado: {} {} | alertas em: {}".format(
    p.get("amount"), spend.get("amount", 0), spend.get("unit", ""), alerts or "nenhum"))
'
else
  warn "budget $ORQ_BUDGET não existe: rode 10-cost-guard.sh"
fi
if resource_exists "$AA_ID"; then
  expiry="$(az rest --method get --url "$(arm "$AA_ID/webhooks/$ORQ_WEBHOOK")?api-version=$API_WEBHOOK" 2>/dev/null | json_get properties.expiryTime || true)"
  if [[ -z $expiry ]]; then
    warn "webhook da trava não existe: rode 10-cost-guard.sh"
  else
    days="$(ORQ_EXPIRY="$expiry" python3 -I -c '
import datetime, os
exp = datetime.datetime.fromisoformat(os.environ["ORQ_EXPIRY"].replace("Z", "+00:00"))
print((exp - datetime.datetime.now(datetime.timezone.utc)).days)')"
    if ((days < 30)); then warn "o webhook da trava expira em $days dias: rode 10-cost-guard.sh"; else ok "webhook da trava válido por mais $days dias"; fi
  fi
else
  warn "Automation Account da trava não existe: rode 10-cost-guard.sh"
fi

info "Recursos pagos"
audit_paid_resources || true
