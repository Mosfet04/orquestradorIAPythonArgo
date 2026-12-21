#!/usr/bin/env bash
# Confere a sessão e o tipo da assinatura, registra os providers usados e audita recursos pagos.
# Só leitura, fora o registro de providers (gratuito). Uso: ./deploy/azure/00-preflight.sh
# shellcheck source=deploy/azure/lib.sh
source "$(dirname "$0")/lib.sh"

require_login

info "Assinatura ativa"
az account show --query "{nome:name, id:id, usuario:user.name}" -o table

sub_json="$(az rest --method get --url "$(arm "/subscriptions/$SUB_ID")?api-version=2022-12-01")"
quota="$(printf '%s' "$sub_json" | json_get subscriptionPolicies.quotaId)"
spending="$(printf '%s' "$sub_json" | json_get subscriptionPolicies.spendingLimit)"
printf 'Oferta (quotaId): %s | Limite de gastos: %s\n' "${quota:-?}" "${spending:-?}"

case "$quota" in
  AzureForStudents*)
    ok "Azure for Students: ao acabar o crédito a assinatura é desativada, sem cobrança." ;;
  FreeTrial*)
    warn "Free Account: o limite de gastos vale só até 30 dias ou o fim do crédito. Depois disso a conta vira pay-as-you-go sem teto e só a trava (10-cost-guard.sh) protege." ;;
  *)
    warn "Assinatura sem teto de gastos ($quota). O custo zero depende de ficar na cota grátis do Container Apps e da trava (10-cost-guard.sh)." ;;
esac
[[ $spending == On ]] && ok "spending limit ligado"

info "Registrando providers (sem custo)"
for ns in Microsoft.App Microsoft.Automation Microsoft.Insights Microsoft.Consumption Microsoft.CostManagement; do
  state="$(az provider show -n "$ns" --query registrationState -o tsv 2>/dev/null || true)"
  if [[ $state != Registered ]]; then
    az provider register --namespace "$ns" --wait -o none
  fi
  ok "$ns registrado"
done

az extension add --name containerapp --upgrade -o none --only-show-errors
ok "extensão containerapp do az em dia"

info "Auditoria de recursos pagos"
audit_paid_resources || warn "revise a lista acima antes de seguir"
