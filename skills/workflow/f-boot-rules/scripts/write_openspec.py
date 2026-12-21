#!/usr/bin/env python3
import argparse, re, sys
from pathlib import Path
import yaml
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
TOP_KEYS = ("schema", "context", "rules", "operations")
RESIDUALS = (
    "PROJECT_NAME",
    "BACKEND_DIR",
    "FRONTEND_DIR",
    "MAVEN_GROUP_ID",
    "MODULE_LIST",
    "BASE_PACKAGE",
    "${名}",
    "${scope}",
    "{server}",
    "{dependencies}",
    "{common}",
    "{frameworkGlob}",
    "{mqModule}",
)

def token_present(text, token):
    pattern = r"(^|[^A-Za-z0-9_-])" + re.escape(token) + r"([^A-Za-z0-9_-]|$)"
    return re.search(pattern, text) is not None


def dir_present(text, token, labels):
    escaped = re.escape(token)
    if re.search(r"(^|[^A-Za-z0-9_-])" + escaped + r"/", text):
        return True
    label = "|".join(re.escape(item) for item in labels)
    return re.search(
        r"(" + label + r")[：:\s]+" + escaped + r"([^A-Za-z0-9_-]|$)",
        text,
    ) is not None


def module_present(text, token):
    escaped = re.escape(token)
    if re.search(r"模块[：:\s]+" + escaped + r"([^A-Za-z0-9_-]|$)", text):
        return True
    for match in re.finditer(r"当前启用([^\n]*)", text):
        if token_present(match.group(1), token):
            return True
    return False

def missing_keys(text, base_package, backend, frontend, modules):
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        data = None
    missing = []
    if not isinstance(data, dict):
        missing.extend(TOP_KEYS)
    else:
        for key in TOP_KEYS:
            value = data.get(key)
            if value is None or value == "" or value == {} or value == []:
                missing.append(key)
    if base_package not in text and "BASE_PACKAGE" not in missing:
        missing.append("BASE_PACKAGE")
    for token in RESIDUALS:
        if token in text and token not in missing:
            missing.append(token)
    if not dir_present(text, backend, ("后端",)) and "BACKEND_DIR" not in missing:
        missing.append("BACKEND_DIR")
    if not dir_present(text, frontend, ("前端",)) and "FRONTEND_DIR" not in missing:
        missing.append("FRONTEND_DIR")
    for module in modules.split(","):
        if not module_present(text, module) and "MODULE_LIST" not in missing:
            missing.append("MODULE_LIST")
    return missing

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
    missing = missing_keys(text, facts["BASE_PACKAGE"], facts["BACKEND_DIR"], facts["FRONTEND_DIR"], facts["MODULE_LIST"])
    if missing:
        print("缺键：" + ",".join(missing))
    else:
        print("没有缺键")

if __name__ == "__main__":
    main()
