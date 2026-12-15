#!/usr/bin/env bash
# 定位已安装的 f-boot-format 根目录。stdout 仅一行绝对路径；失败 exit 2。
# 顺序：本脚本所在 skill 目录 → FAN_BASE_WORKFLOW_ROOT → DEFAULT_ROOTS（跳过默认 disabled 的 dsh）。
set -euo pipefail

fail() {
  echo "resolve-skill-root: $*" >&2
  exit 2
}

emit() {
  printf '%s\n' "$(cd "$1" && pwd)"
  exit 0
}

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
candidate=$here
while true; do
  if [[ "$(basename "$candidate")" == "f-boot-format" && -f "$candidate/SKILL.md" ]]; then
    emit "$candidate"
  fi
  parent=$(dirname "$candidate")
  [[ "$parent" == "$candidate" ]] && break
  candidate=$parent
done

if [[ -n "${FAN_BASE_WORKFLOW_ROOT:-}" ]]; then
  root=${FAN_BASE_WORKFLOW_ROOT/#\~/$HOME}
  if [[ -f "$root/SKILL.md" ]]; then
    emit "$root"
  fi
  fail "FAN_BASE_WORKFLOW_ROOT is not a f-boot-format root: $FAN_BASE_WORKFLOW_ROOT"
fi

# 与 f-skills-sync workspace.py DEFAULT_ROOTS 一致；dsh 默认 enabled=False，跳过。
roots=(
  "$HOME/.agents/skills"
  "$HOME/.cursor/skills"
  "$HOME/.codex/skills"
  "$HOME/.claude/skills"
  "$HOME/.qoder/skills"
  "$HOME/.qoder-cn/skills"
)

for base in "${roots[@]}"; do
  skill="$base/f-boot-format"
  if [[ -f "$skill/SKILL.md" ]]; then
    emit "$skill"
  fi
done

fail "f-boot-format not found under DEFAULT_ROOTS (set FAN_BASE_WORKFLOW_ROOT or install via f-skills-sync apply)"
