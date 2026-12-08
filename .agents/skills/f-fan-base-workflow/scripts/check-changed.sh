#!/usr/bin/env bash
# 只读检查。祖先仓检查文档；Java 子仓存在时同时检查 paths.backendRoot。不启动 jar，不格式化。
# 工作区：resolve-workspace（D13）；backendRoot 来自 profile，禁止字面仓名 / script_dir/../..。
set -euo pipefail

script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
workspace=$("$script_dir/resolve-workspace.sh")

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

ancestor=$(git -C "$workspace" rev-parse --show-toplevel)
repos=("$ancestor")
child="$workspace/$backendRoot"
if git -C "$child" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  child_top=$(git -C "$child" rev-parse --show-toplevel)
  if [[ "$child_top" != "$ancestor" ]]; then
    repos+=("$child_top")
  fi
fi
status=0
for repo in "${repos[@]}"; do
if ! (cd "$repo" && python3 - <<'PY'
from __future__ import annotations
import re, subprocess, sys
from pathlib import Path

root = Path(".").resolve()

def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True, errors="replace")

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
    try:
        git("cat-file", "-e", f"yudao/master:{path}")
        return True
    except subprocess.CalledProcessError:
        return False

status = {}
for line in git("diff", "HEAD", "--name-status", "--diff-filter=ACMR").splitlines():
    if not line.strip():
        continue
    parts = line.split("\t")
    status[parts[-1]] = parts[0][0]
for line in git("ls-files", "--others", "--exclude-standard").splitlines():
    if line.strip():
        status[line.strip()] = "?"

text_suffixes = {".java", ".md", ".xml", ".yml", ".yaml", ".ts", ".vue", ".json", ".sh", ".py", ".properties"}

def changed_lines(path: str) -> set[int] | None:
    if status[path] in {"A", "?"}:
        return None
    diff = git("diff", "HEAD", "-U0", "--", path)
    lines: set[int] = set()
    for match in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", diff, re.M):
        start = int(match.group(1))
        count = int(match.group(2) or "1")
        if count == 0:
            continue
        lines.update(range(start, start + count))
    return lines

def import_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip().startswith("import ")]

def wildcard(item: str) -> bool:
    return item.endswith(".*;")

def new_file_imports_ok(items: list[str]) -> str | None:
    if any(wildcard(item) for item in items):
        return "wildcard import"
    normal = [item for item in items if not item.startswith("import static ")]
    static = [item for item in items if item.startswith("import static ")]
    if items != normal + static or normal != sorted(normal) or static != sorted(static):
        return "imports are not grouped and sorted"
    return None

def old_imports_kept(old: list[str], new: list[str]) -> bool:
    index = 0
    for item in new:
        if index < len(old) and old[index] == item:
            index += 1
    return index == len(old)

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
        problems.append(f"{path}: not utf-8")
        continue
    rows = text.splitlines()
    touched = changed_lines(path)
    targets = range(1, len(rows) + 1) if touched is None else sorted(touched)
    for number in targets:
        if number < 1 or number > len(rows):
            continue
        row = rows[number - 1]
        if b"\r" in raw.splitlines(keepends=True)[number - 1]:
            problems.append(f"{path}:{number}: CR")
        if "\t" in row:
            problems.append(f"{path}:{number}: tab")
        if row.endswith(" ") or row.endswith("\t"):
            problems.append(f"{path}:{number}: trailing whitespace")
        if row.strip() == "" and number < len(rows) and rows[number].strip() == "":
            problems.append(f"{path}:{number}: consecutive blank lines")
    if file.suffix != ".java":
        continue
    current = import_lines(text)
    if kind in {"A", "?"} or not is_upstream_file(path):
        reason = new_file_imports_ok(current)
        if reason:
            problems.append(f"{path}: {reason}")
        continue
    try:
        old_text = git("show", f"HEAD:{path}")
    except subprocess.CalledProcessError:
        problems.append(f"{path}: cannot read HEAD version")
        continue
    old = import_lines(old_text)
    if not old_imports_kept(old, current):
        problems.append(f"{path}: existing imports reordered or removed")
    added = [item for item in current if item not in old]
    if any(wildcard(item) for item in added):
        problems.append(f"{path}: new wildcard import")

if problems:
    print("\n".join(problems))
    sys.exit(1)
PY
); then
  status=1
fi
done
if [[ "$status" -ne 0 ]]; then
  exit "$status"
fi
echo check-ok
