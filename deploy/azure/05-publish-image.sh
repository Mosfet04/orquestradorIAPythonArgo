#!/usr/bin/env bash
# Constrói a imagem (linux/amd64), publica no GHCR e confere se ela está pública.
# A tag é o commit atual (com sufixo -mcp se ORQ_WITH_MCP=true e -dirty-<data> se houver mudança não commitada).
# Uso: [ORQ_WITH_MCP=true] ./deploy/azure/05-publish-image.sh
# shellcheck source=deploy/azure/lib.sh
source "$(dirname "$0")/lib.sh"
require_cmd docker gh git python3 curl

with_mcp="${ORQ_WITH_MCP:-false}"
[[ $with_mcp == true || $with_mcp == false ]] || die "ORQ_WITH_MCP deve ser 'true' ou 'false' (recebido: $with_mcp)"

gh auth status -h github.com >/dev/null 2>&1 || die "sem sessão no GitHub CLI: rode 'gh auth login'"
if ! gh auth status -h github.com 2>&1 | grep -q "write:packages"; then
  die "o token do gh não tem write:packages. Rode: gh auth refresh -h github.com -s write:packages,read:packages"
fi

gh_user="$(gh api user --jq .login)"
gh_owner="$(printf '%s' "$gh_user" | tr '[:upper:]' '[:lower:]')"
: "${ORQ_IMAGE_REPO:=ghcr.io/${gh_owner}/orquestrador}"

tag="$(git -C "$REPO_ROOT" rev-parse --short=12 HEAD)"
if [[ $with_mcp == true ]]; then
  tag="$tag-mcp"
fi
if [[ -n "$(git -C "$REPO_ROOT" status --porcelain)" ]]; then
  tag="$tag-dirty-$(date -u +%Y%m%d%H%M%S)"
  warn "há mudanças não commitadas: a imagem leva a tag $tag"
fi
image="$ORQ_IMAGE_REPO:$tag"

info "Login no ghcr.io com o token do gh (stdin; nada no histórico)"
gh auth token | docker login ghcr.io -u "$gh_user" --password-stdin >/dev/null

info "Build de $image (WITH_MCP=$with_mcp)"
docker build --platform linux/amd64 --build-arg "WITH_MCP=$with_mcp" -t "$image" "$REPO_ROOT"

info "Push de $image"
docker push "$image"
docker logout ghcr.io >/dev/null || true
printf '%s\n' "$image" >"$LAST_IMAGE_FILE"
ok "imagem publicada; o 20-deploy.sh usa esta por padrão ($LAST_IMAGE_FILE)"

info "Conferindo se a imagem é pública"
if (check_public_image "$image"); then
  ok "imagem pública: o Container Apps baixa sem credencial"
else
  warn "na primeira publicação o pacote nasce privado. Deixe-o público (link acima) e rode o 20-deploy.sh."
fi
