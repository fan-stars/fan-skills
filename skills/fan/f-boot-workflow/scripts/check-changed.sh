#!/usr/bin/env bash
# 只读检查。祖先仓检查文档；Java 子仓存在时同时检查 paths.backendRoot。
# Java 的 import 校验起一次 FormatDriver（JDT + impsort）；其余检查在 shell/Python 里做。
# 工作区：resolve-workspace（D13）；backendRoot 来自 profile，禁止字面仓名 / script_dir/../..。

set -uo pipefail

script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$script_dir/lib/task-worktree.sh"
workspace=$("$script_dir/resolve-workspace.sh")

profile="$workspace/.fan-skills/f-boot/profile.yaml"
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

ancestor=$(git -C "$workspace" rev-parse --show-toplevel 2>/dev/null) || {
  echo "no git repository for checks: $workspace" >&2
  exit 2
}
if [[ -z "$ancestor" ]]; then
  echo "no git repository for checks: $workspace" >&2
  exit 2
fi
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
  repos=("$ancestor")
  child="$workspace/$backendRoot"
  if git -C "$child" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    child_top=$(git -C "$child" rev-parse --show-toplevel)
    if [[ "$child_top" != "$ancestor" ]]; then
      repos+=("$child_top")
    fi
  fi
fi

status=0
old_dir_owned=0
old_dir_override=${FAN_CHECK_OLD_DIR:-}
for repo in "${repos[@]}"; do
  # 有 Java 改动时才准备驱动；无改动不触碰缓存、不下载（设计 §4.8）
  if [[ -n "$(git -C "$repo" -c core.quotePath=false diff HEAD -M --name-status --diff-filter=ACMR -- '*.java')" ]] \
      || [[ -n "$(git -C "$repo" -c core.quotePath=false ls-files --others --exclude-standard -- '*.java')" ]]; then
    classpath=$("$script_dir/lib/ensure-eclipse.sh"):$("$script_dir/lib/ensure-impsort.sh")
    export FAN_CHECK_CLASSPATH="$classpath"
    javac_version=$(javac -version 2>&1 || true)
    driver_hash=$( { printf '%s\n' "$javac_version"; cat "$script_dir"/lib/format/*.java; } | shasum -a 256 | awk '{print $1}')
    export FAN_FORMATTER_DIR="${FAN_BASE_FORMATTER_DIR:-$HOME/.cache/fan-base/format-driver}/$driver_hash"
    export FAN_FORMATTER_PROFILE="$(cd "$script_dir/.." && pwd)/references/eclipse-formatter-profile.xml"
    if [[ ! -f "$FAN_FORMATTER_DIR/.ok" ]]; then
      tmp_dir="$FAN_FORMATTER_DIR.tmp.$$"
      rm -rf "$tmp_dir"
      mkdir -p "$tmp_dir"
      if ! javac -cp "$classpath" -d "$tmp_dir" "$script_dir"/lib/format/*.java; then
        rm -rf "$tmp_dir"
        exit 2
      fi
      rm -rf "$FAN_FORMATTER_DIR"
      mv "$tmp_dir" "$FAN_FORMATTER_DIR" || { rm -rf "$tmp_dir"; exit 2; }
      : >"$FAN_FORMATTER_DIR/.ok" || exit 2
    fi
    # C/B 档的 HEAD 版本镜像：路径用相对仓库根的真实层级（设计 §4.7）
    if [[ -n "$old_dir_override" ]]; then
      old_dir=$old_dir_override
    else
      old_dir=$(mktemp -d) || { echo "cannot create old-dir for import check" >&2; exit 2; }
      old_dir_owned=1
    fi
    if [[ -z "$old_dir" || ! -d "$old_dir" ]]; then
      echo "old-dir missing for import check: $old_dir" >&2
      exit 2
    fi
    while IFS=$'\t' read -r st old new; do
      src_path="$old"; dst="${new:-$old}"
      [[ -z "$dst" ]] && continue
      mkdir -p "$old_dir/$(dirname "$dst")"
      git -C "$repo" show "HEAD:$src_path" > "$old_dir/$dst" 2>/dev/null || rm -f "$old_dir/$dst"
    done < <(git -C "$repo" -c core.quotePath=false diff HEAD -M --name-status --diff-filter=MR)
    export FAN_CHECK_OLD_DIR="$old_dir"
  else
    unset FAN_CHECK_CLASSPATH FAN_FORMATTER_DIR FAN_FORMATTER_PROFILE FAN_CHECK_OLD_DIR
    old_dir_owned=0
  fi

( cd "$repo" && python3 - <<'PY'
from __future__ import annotations
import os, re, subprocess, sys
from pathlib import Path

root = Path(".").resolve()

def git(*args: str) -> str:
    return subprocess.check_output(["git", "-c", "core.quotePath=false", *args], text=True, errors="replace")

def has_upstream_ref() -> bool:
    try:
        git("rev-parse", "--verify", "--quiet", "yudao/master")
        return True
    except subprocess.CalledProcessError:
        return False

upstream_ref = has_upstream_ref()

def is_upstream_file(path: str) -> bool:
    if not upstream_ref:
        return True
    return subprocess.run(
        ["git", "-c", "core.quotePath=false", "cat-file", "-e", f"yudao/master:{path}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ).returncode == 0

status = {}
renames = {}
for line in git("diff", "HEAD", "-M", "--name-status", "--diff-filter=ACMR").splitlines():
    if not line.strip():
        continue
    parts = line.split("\t")
    if parts[0].startswith("R") and len(parts) >= 3:
        renames[parts[2]] = parts[1]
    status[parts[-1]] = parts[0][0]
for line in git("ls-files", "--others", "--exclude-standard").splitlines():
    if line.strip():
        status[line.strip()] = "?"

text_suffixes = {".java", ".md", ".xml", ".yml", ".yaml", ".ts", ".vue", ".json", ".sh", ".py", ".properties"}

def changed_lines(path: str) -> set[int] | None:
    if status[path] in {"A", "?"}:
        return None
    old = renames.get(path)
    diff = git("diff", "HEAD", "-M", "-U0", "--no-color", "--", old, path) if old else git("diff", "HEAD", "-U0", "--no-color", "--", path)
    lines: set[int] = set()
    for match in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", diff, re.M):
        start = int(match.group(1))
        count = int(match.group(2) or "1")
        if count == 0:
            continue
        lines.update(range(start, start + count))
    return lines

def import_violations(path, kind):
    tier = "a" if kind in {"A", "?"} else ("c" if is_upstream_file(renames.get(path, path)) else "b")
    cp = os.environ["FAN_CHECK_CLASSPATH"]
    driver = os.environ["FAN_FORMATTER_DIR"]
    cmd = ["java", "-cp", f"{driver}:{cp}", "FormatDriver", "--mode", "check", "--tier", tier]
    if tier in {"b", "c"}:
        cmd += ["--old-dir", os.environ["FAN_CHECK_OLD_DIR"]]
    cmd.append(path)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode == 2:
        print(f"{path}::import-check: driver failed", file=sys.stderr)
        sys.exit(2)
    return [line for line in proc.stdout.splitlines() if line.strip()]

problems = []
for path, kind in sorted(status.items()):
    file = root / path
    if not file.is_file():
        continue
    if file.suffix not in text_suffixes and file.name != ".gitignore":
        continue
    raw = file.read_bytes()
    if b"\0" in raw:
        continue
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        problems.append(f"{path}::utf8: not utf-8")
        continue
    rows = text.splitlines()
    touched = changed_lines(path)
    targets = range(1, len(rows) + 1) if touched is None else sorted(touched)
    for number in targets:
        if number < 1 or number > len(rows):
            continue
        row = rows[number - 1]
        if b"\r" in raw.splitlines(keepends=True)[number - 1]:
            problems.append(f"{path}:{number}:crlf: CR line ending")
        if "\t" in row:
            problems.append(f"{path}:{number}:tab: tab character")
        if row.endswith(" ") or row.endswith("\t"):
            problems.append(f"{path}:{number}:trailing-space: trailing whitespace")
        if row.strip() == "" and number < len(rows) and rows[number].strip() == "":
            problems.append(f"{path}:{number}:blank-lines: consecutive blank lines")
    if kind in {"A", "?"} and not text.endswith("\n"):
        problems.append(f"{path}::eof-newline: missing final newline")
    if file.suffix == ".java":
        problems.extend(import_violations(path, kind))

if problems:
    print("\n".join(problems))
    sys.exit(1)
PY
  )
  py_status=$?
  if [[ "$py_status" -eq 2 ]]; then
    [[ "$old_dir_owned" == "1" ]] && rm -rf "$old_dir"
    exit 2
  fi
  if [[ "$py_status" -ne 0 ]]; then
    status=1
  fi
  [[ "$old_dir_owned" == "1" ]] && rm -rf "$old_dir"
done
if [[ "$status" -ne 0 ]]; then
  exit "$status"
fi
echo check-ok
