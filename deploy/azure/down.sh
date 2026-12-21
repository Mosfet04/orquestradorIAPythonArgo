#!/usr/bin/env bash
# Desliga o app apagando o resource group dele. A trava continua (custo zero) para o próximo deploy.
#   --all  apaga também a trava (resource group dela e o budget)
# O MongoDB Atlas e a imagem no GHCR não são tocados. Uso: ./deploy/azure/down.sh [--all]
# shellcheck source=deploy/azure/lib.sh
source "$(dirname "$0")/lib.sh"
require_login

all=false
[[ ${1:-} == --all ]] && all=true

if [[ "$(az group exists -n "$ORQ_RG")" == true ]]; then
  confirm "Apagar o resource group $ORQ_RG (app e ambiente)?" || die "cancelado"
  az group delete -n "$ORQ_RG" --yes --no-wait
  ok "exclusão de $ORQ_RG solicitada (leva alguns minutos)"
else
  ok "$ORQ_RG já não existe"
fi

if [[ $all == true ]]; then
  confirm "Apagar também a trava ($ORQ_GUARD_RG e o budget $ORQ_BUDGET)?" || die "cancelado"
  az rest --method delete --url "$(arm "$BUDGET_ID")?api-version=$API_BUDGET" -o none 2>/dev/null || true
  if [[ "$(az group exists -n "$ORQ_GUARD_RG")" == true ]]; then
    az group delete -n "$ORQ_GUARD_RG" --yes --no-wait
  fi
  ok "trava removida"
fi
