#!/usr/bin/env bash
# shellcheck shell=bash
set -euo pipefail

die() { echo "ERROR: $*" >&2; exit 1; }

require_cmd() { command -v "$1" >/dev/null 2>&1 || die "missing $1"; }

# true for normal clones and linked worktrees (.git may be a file)
is_git_repo() {
  git -C "$1" rev-parse --is-inside-work-tree >/dev/null 2>&1
}

# resolve_workspace [--workspace DIR] → prints absolute workspace path
resolve_workspace() {
  local ws="${PWD}"
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --workspace)
        [[ $# -ge 2 ]] || die "--workspace needs a value"
        ws="$2"
        shift 2
        ;;
      --workspace=*)
        ws="${1#*=}"
        shift
        ;;
      *)
        shift
        ;;
    esac
  done
  ws="$(cd "$ws" && pwd -P)"
  [[ -f "$ws/AGENTS.md" || -f "$ws/.fan-skills/f-git-origin-doc/README.md" ]] ||
    die "not an MCP workspace (need AGENTS.md or .fan-skills/f-git-origin-doc/README.md): $ws"
  printf '%s\n' "$ws"
}

skill_root() {
  # scripts/ -> skill root
  cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)" && pwd -P
}
