#!/usr/bin/env bash
# 用固定的 google-java-format 1.28.0 格式化 Java 改动。
# 新开发的文件整理 import。上游文件只格式化 diff 行，并且不排序、不删除 import。
# 工作区：resolve-workspace（D13）；GJF：ensure-gjf；禁止仓内 .env / scripts/fmt。
set -euo pipefail

script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# 同目录探测脚本：以子进程调用（它们成功时 exit，不能 source）。
"$script_dir/resolve-skill-root.sh" >/dev/null
workspace=$("$script_dir/resolve-workspace.sh")
GJF_JAR=$("$script_dir/ensure-gjf.sh")

profile="$workspace/.fan-skills/f-fan-base/profile.yaml"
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
' "$profile")
if [[ -z "$backendRoot" ]]; then
  echo "paths.backendRoot missing in profile" >&2
  exit 2
fi

backend="$workspace/$backendRoot"
here=$(git rev-parse --show-toplevel 2>/dev/null || true)
if [[ -n "$here" ]] && git -C "$here" rev-parse --verify --quiet yudao/master >/dev/null 2>&1; then
  repo=$here
elif git -C "$backend" rev-parse --verify --quiet yudao/master >/dev/null 2>&1; then
  repo=$(git -C "$backend" rev-parse --show-toplevel)
elif [[ -n "$here" ]]; then
  repo=$here
else
  echo "no git repository for Java changes" >&2
  exit 2
fi
cd "$repo"

files=()
while IFS= read -r file; do
  [[ -n "$file" ]] && files+=("$file")
done < <(git diff HEAD --name-only --diff-filter=ACMR -- '*.java'; git ls-files --others --exclude-standard -- '*.java')
if [[ ${#files[@]} -eq 0 ]]; then
  echo format-ok
  exit 0
fi
for file in "${files[@]}"; do
  [[ -f "$file" ]] || continue
  if git ls-files --error-unmatch -- "$file" >/dev/null 2>&1 \
      && git diff --name-only --diff-filter=A HEAD -- "$file" | grep -q .; then
    kind=A
  elif git ls-files --error-unmatch -- "$file" >/dev/null 2>&1; then
    kind=M
  else
    kind=A
  fi
  if [[ "$kind" == "A" ]]; then
    java -jar "$GJF_JAR" --aosp --replace "$file"
    continue
  fi
  ranges=()
  while IFS= read -r hunk; do
    [[ -n "$hunk" ]] && ranges+=(--lines "$hunk")
  done < <(git diff HEAD -U0 -- "$file" | python3 -c '
import re, sys
for match in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", sys.stdin.read(), re.M):
    start = int(match.group(1))
    count = int(match.group(2) or "1")
    if count:
        print(f"{start}:{start + count - 1}")
')
  if [[ ${#ranges[@]} -eq 0 ]]; then
    continue
  fi
  # 没有 yudao/master 时，已入库文件按上游处理，避免误整理 import。
  upstream=1
  if git rev-parse --verify --quiet yudao/master >/dev/null 2>&1; then
    if ! git cat-file -e "yudao/master:$file" >/dev/null 2>&1; then
      upstream=0
    fi
  fi
  if [[ "$upstream" == "0" ]]; then
    java -jar "$GJF_JAR" --aosp "${ranges[@]}" --replace "$file"
  else
    java -jar "$GJF_JAR" --aosp --skip-sorting-imports --skip-removing-unused-imports "${ranges[@]}" --replace "$file"
  fi
done
echo format-ok
