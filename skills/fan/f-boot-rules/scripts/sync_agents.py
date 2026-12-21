#!/usr/bin/env python3
import argparse, sys
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]
ORDER = ["workspace", "backend", "admin-vue3"]
PREFIX = {
    "workspace": ("RED-GIT", "RED-TEST", "RED-READ", "RED-SPEC"),
    "backend": ("RED-MOD", "RED-DEP", "RED-FW", "RED-REST", "RED-TENANT", "RED-DB", "RED-EXC", "RED-RET", "RED-ERR", "RED-SEC", "RED-LOG", "RED-CODEGEN"),
    "admin-vue3": ("RED-FE-",),
}
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--agents", required=True)
    p.add_argument("--dialect", required=True)
    p.add_argument("--categories", required=True)
    a = p.parse_args()
    cats = [c for c in a.categories.split(",") if c]
    if not cats or any(c not in ORDER for c in cats):
        print("unknown category", file=sys.stderr); raise SystemExit(2)
    path = Path(a.agents)
    if not path.is_file():
        print("no redlines heading", file=sys.stderr); raise SystemExit(2)
    text = path.read_text()
    lines = text.splitlines(keepends=True)
    exact = next((i for i, ln in enumerate(lines) if ln.rstrip("\r\n") == "## 红线"), None)
    if exact is None:
        print("退回子串匹配")
        if "## 红线" not in text:
            print("no redlines heading", file=sys.stderr); raise SystemExit(2)
        head, tail = text.split("## 红线", 1)
    else:
        head = "".join(lines[:exact])
        tail = "".join(lines[exact:])[len("## 红线"):]
    version = next(ln for ln in text.splitlines() if ln.startswith("- 规范版本："))
    have = [ln.split("`", 2)[1] for ln in text.splitlines() if ln.startswith("- `RED-")]
    data = yaml.safe_load((ROOT / "references/dialects.yaml").read_text())
    if a.dialect not in data:
        print("unknown dialect", file=sys.stderr); raise SystemExit(2)
    def sub(ln):
        for key in ("server", "dependencies", "common", "frameworkGlob", "localProfile", "devProfile"):
            ln = ln.replace("{" + key + "}", data[a.dialect][key])
        return ln
    wanted = []
    for cat in ORDER:
        if cat not in cats:
            continue
        for ln in (ROOT / "references/redlines.md").read_text().splitlines():
            if not ln.startswith("- `RED-"):
                continue
            rid = ln.split("`", 2)[1]
            if any(rid.startswith(pre) for pre in PREFIX[cat]):
                wanted.append((rid, sub(ln)))
    missing = [(rid, ln) for rid, ln in wanted if rid not in have]
    kept = [rid for rid, ln in wanted if rid in have and ln not in text.splitlines()]
    if not missing:
        print("未改" + (" " + ",".join(kept) if kept else ""))
        return
    body, rest = tail.split("\n## ", 1)
    extra = "\n" + "\n".join(ln for _, ln in missing) + "\n"
    path.write_text(head + "## 红线" + body + extra + "## " + rest)
    after = next(ln for ln in path.read_text().splitlines() if ln.startswith("- 规范版本："))
    if after != version:
        raise SystemExit("version changed")
    print("appended " + ",".join(rid for rid, _ in missing))
    if kept:
        print("kept " + ",".join(kept))
if __name__ == "__main__":
    main()
