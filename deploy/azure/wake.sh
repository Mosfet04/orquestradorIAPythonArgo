#!/usr/bin/env bash
# Acorda o app (cold start depois de ficar em 0 réplicas) e espera o /livez responder.
# Útil antes de abrir o playground: o BFF do playground desiste do orquestrador em 10 s.
# Não pede chave (/livez é público). Uso: ./deploy/azure/wake.sh
# shellcheck source=deploy/azure/lib.sh
source "$(dirname "$0")/lib.sh"
require_login
url="$(app_url)"
info "Acordando $url"
start=$(date +%s)
code="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 120 --retry 5 --retry-delay 3 --retry-all-errors "$url/livez" || true)"
[[ $code == 200 ]] || die "/livez respondeu HTTP $code. Log: az containerapp logs show -n $ORQ_APP -g $ORQ_RG --follow"
ok "acordado em $(($(date +%s) - start)) s. Ele volta a 0 réplicas alguns minutos depois da última requisição."
