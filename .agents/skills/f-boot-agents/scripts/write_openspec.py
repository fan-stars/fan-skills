#!/usr/bin/env python3
import argparse, sys
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--dialect", required=True)
    p.add_argument("--project", required=True)
    p.add_argument("--backend", required=True)
    p.add_argument("--frontend", required=True)
    p.add_argument("--group", required=True)
    p.add_argument("--modules", required=True)
    a = p.parse_args()
    out = Path(a.out)
    if out.exists():
        print("已存在"); return
    data = yaml.safe_load((ROOT / "references/dialects.yaml").read_text())
    if a.dialect not in data:
        print("unknown dialect", file=sys.stderr); raise SystemExit(2)
    for value in (a.project, a.backend, a.frontend, a.group, a.modules):
        if not value.strip():
            print("missing fact", file=sys.stderr); raise SystemExit(2)
    d = data[a.dialect]
    text = (ROOT / "references/openspec.yaml").read_text()
    for key in ("server", "dependencies", "common", "frameworkGlob"):
        text = text.replace("{" + key + "}", d[key])
    text = (text.replace("PROJECT_NAME", a.project).replace("BACKEND_DIR", a.backend)
            .replace("FRONTEND_DIR", a.frontend).replace("MAVEN_GROUP_ID", a.group)
            .replace("MODULE_LIST", a.modules))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print("wrote")
if __name__ == "__main__":
    main()
