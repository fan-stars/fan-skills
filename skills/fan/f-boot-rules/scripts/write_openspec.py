#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

import yaml

from openspec_config import check_openspec_config

ROOT = Path(__file__).resolve().parents[1]
FACTS = {
    "PROJECT_NAME": "project",
    "BACKEND_DIR": "backend",
    "FRONTEND_DIR": "frontend",
    "MAVEN_GROUP_ID": "group",
    "MODULE_LIST": "modules",
    "BASE_PACKAGE": "base_package",
}
DIALECT_KEYS = ("server", "dependencies", "common", "frameworkGlob", "mqModule", "localProfile", "devProfile")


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
        print("先由 `f-workspace-rules` 写出骨架"); raise SystemExit(2)
    if not out.is_file():
        print("target is not a file", file=sys.stderr); raise SystemExit(2)
    data = yaml.safe_load((ROOT / "references/dialects.yaml").read_text(encoding="utf-8"))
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
    text = out.read_text(encoding="utf-8")
    errors, missing = check_openspec_config(
        text,
        base_package=facts["BASE_PACKAGE"],
        backend=facts["BACKEND_DIR"],
        frontend=facts["FRONTEND_DIR"],
        modules=facts["MODULE_LIST"].split(","),
    )
    if errors:
        print("结构错误：" + ",".join(errors))
        return 1
    if missing:
        print("缺键：" + ",".join(missing))
    else:
        print("没有缺键")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
