#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=lib.sh
source "$(cd "$(dirname "$0")" && pwd)/lib.sh"

WORKSPACE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace) WORKSPACE="$2"; shift 2 ;;
    --workspace=*) WORKSPACE="${1#*=}"; shift ;;
    --help|-h) echo "usage: preview-merge.sh [--workspace DIR]"; exit 0 ;;
    *) die "unknown arg $1" ;;
  esac
done
[[ -n "$WORKSPACE" ]] || WORKSPACE="$(resolve_workspace)"
WORKSPACE="$(cd "$WORKSPACE" && pwd -P)"
require_cmd git
require_cmd jq

MAN="$WORKSPACE/.fan-skills/f-yudao-mcp-upgrade/manifest.json"
[[ -f "$MAN" ]] || die "missing $MAN"

for repo in backend frontend; do
  path="$(jq -r ".repos.$repo.path" "$MAN")"
  dir="$WORKSPACE/$path"
  echo "=== $repo ($path) ==="
  if ! git -C "$dir" rev-parse --verify origin/master >/dev/null 2>&1; then
    echo "WARN no origin/master; skip merge-tree"
  else
    base="$(git -C "$dir" merge-base HEAD origin/master)"
    # conflict-ish lines from merge-tree
    tree_out="$(git -C "$dir" merge-tree "$base" HEAD origin/master 2>/dev/null || true)"
    conflicts="$(printf '%s\n' "$tree_out" | rg -c '^(<<<<<<<|changed in both)' || true)"
    echo "merge-base=$base conflict_markers=${conflicts:-0}"
  fi
  yudao="$(jq -r ".repos.$repo.yudaoTip // empty" "$MAN")"
  if [[ "$repo" == backend ]]; then
    paths=( $(jq -r '.codegen.whitelist.backend[]?' "$MAN" 2>/dev/null || true) )
    [[ ${#paths[@]} -gt 0 ]] || paths=("yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen")
  else
    paths=( $(jq -r '.codegen.whitelist.frontend[]?' "$MAN" 2>/dev/null || true) )
    [[ ${#paths[@]} -gt 0 ]] || paths=("src/api/infra/codegen" "src/views/infra/codegen")
  fi
  if [[ -n "$yudao" ]] && git -C "$dir" rev-parse --verify "$yudao" >/dev/null 2>&1; then
    echo "codegen diff vs $yudao:"
    git -C "$dir" diff --stat "HEAD" "$yudao" -- "${paths[@]}" || true
  else
    echo "WARN yudaoTip missing; skip codegen diff"
  fi
done
echo "PREVIEW DONE"
