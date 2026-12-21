#!/usr/bin/env bash
# Fumaça do app no Azure: acorda, confere /livez (público), a recusa sem chave e /admin/health (MongoDB).
# Pede a API_KEY_ADMIN sem eco. Uso: ./deploy/azure/30-smoke.sh
# shellcheck source=deploy/azure/lib.sh
source "$(dirname "$0")/lib.sh"
require_login

"$AZ_DIR/wake.sh"
url="$(app_url)"

code="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 30 "$url/agents")"
[[ $code == 401 ]] || die "GET /agents sem chave deveria dar 401 e deu $code"
ok "sem chave: 401"

read_secret ORQ_KEY_ADMIN "API_KEY_ADMIN"
body="$(curl_with_key "$ORQ_KEY_ADMIN" -sS --max-time 30 -w '\n%{http_code}' "$url/admin/health")"
unset ORQ_KEY_ADMIN
code="${body##*$'\n'}"
printf '%s\n' "${body%$'\n'*}" | python3 -I -m json.tool 2>/dev/null || printf '%s\n' "${body%$'\n'*}"
case "$code" in
  200) ok "/admin/health: 200 (MongoDB acessível)" ;;
  401 | 403) die "/admin/health recusou a chave ($code): confira a API_KEY_ADMIN" ;;
  503) die "/admin/health: 503 (dependência fora). Confira a connection string e o Network Access do Atlas (0.0.0.0/0)" ;;
  *) die "/admin/health respondeu $code" ;;
esac
