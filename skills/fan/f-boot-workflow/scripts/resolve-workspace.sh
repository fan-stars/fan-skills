#!/usr/bin/env bash
# 从 $PWD 向上找最近的含 .fan-skills/f-boot/profile.yaml 的目录。stdout 工作区根；失败 exit 2。
# 禁止假设 script_dir/../.. 或字面仓名。
set -euo pipefail

fail() {
  echo "resolve-workspace: $*" >&2
  exit 2
}

dir=$PWD
while true; do
  if [[ -f "$dir/.fan-skills/f-boot/profile.yaml" && "$dir" != *'/.tmp/.worktree/'* ]]; then
    printf '%s\n' "$dir"
    exit 0
  fi
  parent=$(dirname "$dir")
  [[ "$parent" == "$dir" ]] && break
  dir=$parent
done

fail "no .fan-skills/f-boot/profile.yaml above $PWD"
