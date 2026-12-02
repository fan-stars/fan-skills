#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in
  --help|-h) echo "usage: install.sh [--help]"; exit 0 ;;
  "") ;;
  *) echo "ERROR: unknown arg $1" >&2; exit 1 ;;
esac
for c in rsync shasum; do
  command -v "$c" >/dev/null 2>&1 || { echo "ERROR: missing command: $c" >&2; exit 1; }
done
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
case "$SRC" in
  */.agents/skills/f-yudao-mcp-upgrade|*/.cursor/skills/f-yudao-mcp-upgrade) ;;
  *)
    echo "ERROR: run install from ~/.agents or ~/.cursor skill copy (got $SRC)" >&2
    exit 1
    ;;
esac
for dst in "$HOME/.agents/skills/f-yudao-mcp-upgrade" "$HOME/.cursor/skills/f-yudao-mcp-upgrade"; do
  mkdir -p "$dst"
  rsync -a --delete "$SRC/" "$dst/"
  a=$(shasum -a 256 "$SRC/SKILL.md" | awk '{print $1}')
  b=$(shasum -a 256 "$dst/SKILL.md" | awk '{print $1}')
  [[ "$a" == "$b" ]] || { echo "hash mismatch: $dst"; exit 1; }
done
echo "installed to 2 skill dirs"
