#!/usr/bin/env python3
import argparse, re, sys
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]
MARKER = "<!-- boot-context -->"

# {server} 等来自 dialects.yaml；PROJECT_NAME 等来自调用方事实。
# 单次替换：替换进来的值不会再被当成占位符扫描。
TOKEN = re.compile(r"\{(server|dependencies|common|frameworkGlob|mqModule)\}"
                   r"|PROJECT_NAME|BACKEND_DIR|FRONTEND_DIR|MAVEN_GROUP_ID|MODULE_LIST|BASE_PACKAGE")
FACTS = {
    "PROJECT_NAME": "project",
    "BACKEND_DIR": "backend",
    "FRONTEND_DIR": "frontend",
    "MAVEN_GROUP_ID": "group",
    "MODULE_LIST": "modules",
    "BASE_PACKAGE": "base_package",
}
DIALECT_KEYS = ("server", "dependencies", "common", "frameworkGlob", "mqModule")

def context_span(lines):
    start = next((i for i, line in enumerate(lines) if re.match(r"^context:\s*[>|]", line)), None)
    if start is None:
        return None
    end = start + 1
    while end < len(lines) and (lines[end].strip() == "" or lines[end][:1].isspace()):
        end += 1
    return start, end

def indent_block(block):
    return ["  " + line if line else "" for line in block]

def append_fragment(text, fragment):
    lines = text.splitlines()
    addition = indent_block([MARKER, ""] + fragment.strip("\n").split("\n"))
    span = context_span(lines)
    if span is None:
        payload = ["context: |"] + addition
        rules_at = next((i for i, line in enumerate(lines) if line.startswith("rules:")), len(lines))
        if rules_at > 0 and lines[rules_at - 1] != "":
            payload = [""] + payload
        lines[rules_at:rules_at] = payload
        return "\n".join(lines) + "\n"
    _, end = span
    insert = end
    while insert > span[0] + 1 and lines[insert - 1].strip() == "":
        insert -= 1
    if insert > span[0] + 1 and lines[insert - 1].strip() != "":
        addition = [""] + addition
    lines[insert:insert] = addition
    return "\n".join(lines) + "\n"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--dialect", required=True)
    p.add_argument("--project", required=True)
    p.add_argument("--backend", required=True)
    p.add_argument("--frontend", required=True)
    p.add_argument("--group", required=True)
    p.add_argument("--modules", required=True)
    p.add_argument("--base-package", required=True)
    a = p.parse_args()
    out = Path(a.out)
    if not out.exists():
        print("先由 `f-workspace-checkout` 写出骨架"); raise SystemExit(2)
    if not out.is_file():
        print("target is not a file", file=sys.stderr); raise SystemExit(2)
    data = yaml.safe_load((ROOT / "references/dialects.yaml").read_text())
    if a.dialect not in data:
        print("unknown dialect", file=sys.stderr); raise SystemExit(2)
    d = data[a.dialect]
    missing = [key for key in DIALECT_KEYS if not str(d.get(key, "")).strip()]
    if missing:
        print("dialect missing " + ",".join(missing), file=sys.stderr); raise SystemExit(2)
    facts = {token: getattr(a, name).strip() for token, name in FACTS.items()}
    blank = [token for token, value in facts.items() if not value]
    if blank:
        print("missing fact " + ",".join(blank), file=sys.stderr); raise SystemExit(2)
    text = out.read_text()
    span = context_span(text.splitlines())
    body = "\n".join(text.splitlines()[span[0] + 1:span[1]]) if span else ""
    if facts["BASE_PACKAGE"] in body:
        print("已有 boot 事实，不追加"); return
    if MARKER in text:
        print("标记已在，不追加"); return
    table = {**facts, **{key: str(d[key]) for key in DIALECT_KEYS}}
    fragment = TOKEN.sub(lambda m: table[m.group(1) or m.group(0)],
                         (ROOT / "references/openspec.yaml").read_text())
    try:
        out.write_text(append_fragment(text, fragment))
    except OSError as exc:
        print(f"cannot write {out}: {exc}", file=sys.stderr); raise SystemExit(2)
    print("已追加")

if __name__ == "__main__":
    main()
