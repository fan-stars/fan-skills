#!/usr/bin/env python3
import argparse, re, sys
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]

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
    if out.exists():
        if not out.is_file():
            print("target is not a file", file=sys.stderr); raise SystemExit(2)
        print("已存在"); return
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
    table = {**facts, **{key: str(d[key]) for key in DIALECT_KEYS}}
    text = TOKEN.sub(lambda m: table[m.group(1) or m.group(0)],
                     (ROOT / "references/openspec.yaml").read_text())
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
    except OSError as exc:
        print(f"cannot write {out}: {exc}", file=sys.stderr); raise SystemExit(2)
    print("wrote")

if __name__ == "__main__":
    main()
