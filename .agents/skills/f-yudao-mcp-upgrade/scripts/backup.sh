#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=lib.sh
source "$(cd "$(dirname "$0")" && pwd)/lib.sh"

WORKSPACE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace) WORKSPACE="$2"; shift 2 ;;
    --workspace=*) WORKSPACE="${1#*=}"; shift ;;
    --help|-h) echo "usage: backup.sh [--workspace DIR]"; exit 0 ;;
    *) die "unknown arg $1" ;;
  esac
done
[[ -n "$WORKSPACE" ]] || WORKSPACE="$(resolve_workspace)"
WORKSPACE="$(cd "$WORKSPACE" && pwd -P)"
require_cmd git
require_cmd jq

MAN="$WORKSPACE/.fan-skills/f-yudao-mcp-upgrade/manifest.json"
[[ -f "$MAN" ]] || die "missing $MAN"
stamp="$(date -u +%Y%m%d-%H%M%S)"
name="backup/${stamp}-pre-mcp-upgrade"

for repo in backend frontend; do
  path="$(jq -r ".repos.$repo.path" "$MAN")"
  dir="$WORKSPACE/$path"
  is_git_repo "$dir" || die "not a repo: $dir"
  git -C "$dir" branch "$name" HEAD
  echo "$repo: created $name -> $(git -C "$dir" rev-parse --short HEAD) on $(git -C "$dir" branch --show-current)"
done
echo "BACKUP OK $name"
