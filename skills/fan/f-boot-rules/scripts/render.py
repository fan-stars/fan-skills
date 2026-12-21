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
def die(msg):
    print(msg, file=sys.stderr); raise SystemExit(2)
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dialect", required=True)
    p.add_argument("--categories", required=True)
    p.add_argument("--agents-version", required=True)
    a = p.parse_args()
    data = yaml.safe_load((ROOT / "references/dialects.yaml").read_text())
    if a.dialect not in ("fan", "yudao"):
        die("unknown dialect")
    cats = [c for c in a.categories.split(",") if c]
    if not cats or any(c not in ORDER for c in cats):
        die("unknown category")
    d = data[a.dialect]
    def sub(text):
        for key in ("server", "dependencies", "common", "frameworkGlob", "localProfile", "devProfile"):
            text = text.replace("{" + key + "}", d[key])
        return text.replace("{agentsVersion}", a.agents_version)
    chapters = (ROOT / "references/chapters.md").read_text()
    before_done, rest = chapters.rsplit("## 完成标准", 1)
    section6, section7 = before_done.split("## 阅读与协作", 1)
    red_lines = (ROOT / "references/redlines.md").read_text().splitlines()
    picked = []
    for cat in ORDER:
        if cat not in cats:
            continue
        for ln in red_lines:
            if not ln.startswith("- `RED-"):
                continue
            rid = ln.split("`", 2)[1]
            if any(rid.startswith(pre) for pre in PREFIX[cat]):
                picked.append(ln)
    sys.stdout.write(d["moduleChain"] + "\n---MODULE---\n" + sub(section6) + "## 阅读与协作" + sub(section7) + "---CHAPTERS---\n## 红线\n" + sub("\n".join(picked)) + "\n---REDLINES---\n## 完成标准" + sub(rest) + "---DONE---\n")
if __name__ == "__main__":
    main()
