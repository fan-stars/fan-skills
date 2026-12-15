#!/usr/bin/env bash
# 用固定的 Eclipse JDT 3.41.0 格式化 Java 改动，import 由 impsort 1.13.0 处理。
# 新开发的文件全量格式化并整理 import；上游文件只格式化改动的语句，import 不动。
# 工作区：resolve-workspace（D13）；JDT/impsort：scripts/lib/ensure-*；禁止仓内 .env / scripts/fmt。
set -euo pipefail

script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$script_dir/lib/task-worktree.sh"

# 同目录探测脚本：以子进程调用（它们成功时 exit，不能 source）。
"$script_dir/resolve-skill-root.sh" >/dev/null
workspace=$("$script_dir/resolve-workspace.sh")


workspace_profile="$workspace/.fan-skills/f-boot/profile.yaml"
backendRoot=$(python3 -c '
import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
try:
    import yaml
    data = yaml.safe_load(text) or {}
    print(((data.get("paths") or {}).get("backendRoot") or "").strip())
except Exception:
    in_paths = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if line == "paths:":
            in_paths = True
            continue
        if in_paths and line and not line.startswith((" ", "\t")):
            break
        if in_paths and "backendRoot:" in line:
            print(line.split(":", 1)[1].strip().strip("\"'\''"))
            break
' "$workspace_profile")
if [[ -z "$backendRoot" ]]; then
  echo "paths.backendRoot missing in profile" >&2
  exit 2
fi

backend="$workspace/$backendRoot"

# 任务检出内只处理该 slug 的检出；工作区主检出仍按原规则选一个 Java 仓。
repos=()
tw_rc=0
slug_repos=$(task_worktree_repos "$workspace") || tw_rc=$?
if [[ "$tw_rc" -eq 0 ]]; then
  while IFS= read -r line; do
    [[ -n "$line" ]] && repos+=("$line")
  done <<< "$slug_repos"
elif [[ "$tw_rc" -eq 2 ]]; then
  echo "task worktree has no git checkout" >&2
  exit 2
else
  here=$(git rev-parse --show-toplevel 2>/dev/null || true)
  if [[ -n "$here" ]] && git -C "$here" rev-parse --verify --quiet yudao/master >/dev/null 2>&1; then
    repo=$here
  elif git -C "$backend" rev-parse --verify --quiet yudao/master >/dev/null 2>&1; then
    repo=$(git -C "$backend" rev-parse --show-toplevel)
  elif repo=$(git -C "$backend" rev-parse --show-toplevel 2>/dev/null); then
    :
  else
    echo "no git repository for Java changes" >&2
    exit 2
  fi
  repos=("$repo")
fi

format_repo() {
  local repo=$1
  cd "$repo"

  # 文件枚举（bash 3.2 兼容，不用 mapfile）
  changed=()
  while IFS= read -r line; do [[ -n "$line" ]] && changed+=("$line"); done \
    < <(git -c core.quotePath=false diff HEAD -M --name-status --diff-filter=ACMR -- '*.java')
  untracked=()
  while IFS= read -r line; do [[ -n "$line" ]] && untracked+=("$line"); done \
    < <(git -c core.quotePath=false ls-files --others --exclude-standard -- '*.java')
  [[ ${#changed[@]} -eq 0 && ${#untracked[@]} -eq 0 ]] && return 0

  classpath=$("$script_dir/lib/ensure-eclipse.sh"):$("$script_dir/lib/ensure-impsort.sh")
  FORMATTER="${FAN_BASE_FORMATTER_DIR:-$HOME/.cache/fan-base/format-driver}"
  javac_version=$(javac -version 2>&1 || true)
  driver_hash=$( { printf '%s\n' "$javac_version"; cat "$script_dir"/lib/format/*.java; } | shasum -a 256 | awk '{print $1}')
  driver_dir="$FORMATTER/$driver_hash"
  if [[ ! -f "$driver_dir/.ok" ]]; then
    # 原子编译：先写临时目录，成功后再替换并写 .ok 标记，避免半成品被当作已编译。
    tmp_dir="$driver_dir.tmp.$$"
    rm -rf "$tmp_dir"
    mkdir -p "$tmp_dir"
    if ! javac -cp "$classpath" -d "$tmp_dir" "$script_dir"/lib/format/*.java; then
      rm -rf "$tmp_dir"
      exit 2
    fi
    rm -rf "$driver_dir"
    mv "$tmp_dir" "$driver_dir" || { rm -rf "$tmp_dir"; exit 2; }
    : >"$driver_dir/.ok" || exit 2
  fi
  formatter_profile="$(cd "$script_dir/.." && pwd)/references/eclipse-formatter-profile.xml"
  # D3：yudao/master 缺失时没有 B 档，已跟踪文件按 upstream（C）处理
  upstream_ref=0
  if git rev-parse --verify --quiet yudao/master >/dev/null 2>&1; then upstream_ref=1; fi
  local status=0
  # bash 3.2 下空数组不能直接展开（set -u 报 unbound variable）
  for entry in ${changed[@]+"${changed[@]}"}; do
    IFS=$'\t' read -r st old new <<< "$entry"
    file="${new:-$old}"
    ranges=""
    case "$st" in
      A|C*) mode=new ;;
      *)
        # D3：yudao/master 缺失时没有 B 档，已跟踪文件按 upstream（C）处理；
        # ref 存在但该旧路径不在其中时，才是本地新文件（modified）。
        if [[ "$upstream_ref" == "1" ]]; then
          if git cat-file -e "yudao/master:$old" 2>/dev/null; then
            mode=upstream
          else
            mode=modified
          fi
        else
          mode=upstream
        fi
        if [[ "$st" == R* ]]; then
          ranges=$(git -c core.quotePath=false diff HEAD -M -U0 --no-color -- "$old" "$new" | python3 "$script_dir/lib/hunks.py")
        else
          ranges=$(git -c core.quotePath=false diff HEAD -M -U0 --no-color -- "$file" | python3 "$script_dir/lib/hunks.py")
        fi
        ;;
    esac
    args=(--mode "$mode" --profile "$formatter_profile")
    [[ -n "$ranges" ]] && args+=(--ranges "$ranges")
    java -cp "$driver_dir:$classpath" FormatDriver "${args[@]}" "$file" || status=2
  done
  for file in ${untracked[@]+"${untracked[@]}"}; do
    java -cp "$driver_dir:$classpath" FormatDriver --mode new --profile "$formatter_profile" "$file" || status=2
  done
  return $status
}

status=0
for repo in ${repos[@]+"${repos[@]}"}; do
  format_repo "$repo" || status=2
done
[[ $status -eq 0 ]] && echo format-ok
exit $status
