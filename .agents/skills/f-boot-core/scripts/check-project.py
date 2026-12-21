#!/usr/bin/env python3
"""校验 project.yaml v2。诊断只写到 stderr，不写项目文件。"""

import argparse
import copy
import json
import os
import re
import sys
from pathlib import Path

import yaml

MESSAGES = {
    "SCHEMA_UNSUPPORTED": "不支持的 schemaVersion",
    "UNKNOWN_FIELD": "未知字段",
    "DUPLICATE_KEY": "重复键",
    "TYPE_INVALID": "字段类型或取值无效",
    "REQUIRED_MISSING": "缺少必填字段",
    "PATH_OUTSIDE_ROOT": "路径超出工作区根",
    "SYMLINK_ESCAPE": "符号链接指向工作区根之外",
    "REFERENCE_INVALID": "reference 必须只读",
    "POLICY_INVALID": "策略规则无效",
    "SENSITIVE_VALUE": "拒绝敏感值",
    "POINTER_MISSING": "指针文件不存在",
}

SENSITIVE_KEY = re.compile(
    r"(?i)^(password|passwd|secret|token|api[-_]?key|credential|private[-_]?key|access[-_]?key)$"
)
SENSITIVE_VALUE = re.compile(
    r"(?i)(?:password|passwd|secret|token|api[-_]?key|credential)\s*[:=]"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|mysql://[^/\s:]+:[^/\s@]+@"
)
USER_ID = re.compile(r"^[a-z][a-z0-9-]{0,62}$")
USER_FRAMEWORK = re.compile(r"^[a-z][a-z0-9-]{0,30}$")
FRONTEND_OPERATIONS = ("read-facts", "format", "rules-sync")


def error(code, field, message=None):
    return {
        "error_code": code,
        "field": field,
        "message": message or MESSAGES[code],
    }


def schema_path():
    return Path(__file__).resolve().parents[1] / "references" / "project-schema-v2.yaml"


def load_schema():
    return yaml.safe_load(schema_path().read_text(encoding="utf-8"))


def sensitive_key(name):
    return SENSITIVE_KEY.match(str(name)) is not None


def sensitive_text(value):
    return SENSITIVE_VALUE.search(str(value)) is not None


def machine_path(value):
    text = str(value).strip()
    if text.startswith("/") or text.startswith("\\") or text.startswith("~"):
        return True
    return re.match(r"^[A-Za-z]:[\\/]", text) is not None


def construct_scalar(node):
    loader = yaml.SafeLoader("")
    return loader.construct_object(node, deep=False)


def build_node(node, path):
    if isinstance(node, yaml.ScalarNode):
        return construct_scalar(node), []
    if isinstance(node, yaml.SequenceNode):
        values = []
        errors = []
        for index, child in enumerate(node.value):
            value, child_errors = build_node(child, f"{path}[{index}]")
            values.append(value)
            errors.extend(child_errors)
        return values, errors
    if isinstance(node, yaml.MappingNode):
        mapping = {}
        errors = []
        seen = set()
        for key_node, value_node in node.value:
            if not isinstance(key_node, yaml.ScalarNode):
                errors.append(error("TYPE_INVALID", path or "<root>"))
                continue
            key = str(construct_scalar(key_node))
            field = f"{path}.{key}" if path else key
            if key in seen:
                errors.append(error("DUPLICATE_KEY", field))
                continue
            seen.add(key)
            value, child_errors = build_node(value_node, field)
            mapping[key] = value
            errors.extend(child_errors)
        return mapping, errors
    return None, [error("TYPE_INVALID", path or "<root>")]


def parse_text(text):
    try:
        node = yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError:
        return None, [error("TYPE_INVALID", "<document>")]
    if node is None:
        return None, [error("SCHEMA_UNSUPPORTED", "schemaVersion")]
    if not isinstance(node, yaml.MappingNode):
        return None, [error("TYPE_INVALID", "<root>")]
    data, errors = build_node(node, "")
    duplicates = [item for item in errors if item["error_code"] == "DUPLICATE_KEY"]
    if duplicates:
        return None, duplicates
    return data, errors


def join(path, key):
    return f"{path}.{key}" if path else key


def classify_path(workspace, raw, kind):
    text = str(raw).replace("\\", "/")
    if machine_path(text):
        return "SENSITIVE_VALUE"
    parts = [part for part in text.split("/") if part not in ("", ".")]
    if kind == "pointer":
        if ".." in parts:
            return "PATH_OUTSIDE_ROOT"
        return None
    workspace_path = Path(workspace).resolve()
    current = workspace_path
    for part in parts:
        if part == "..":
            if current.resolve() == workspace_path:
                return "PATH_OUTSIDE_ROOT"
            parent = current.parent
            try:
                parent.resolve().relative_to(workspace_path)
            except ValueError:
                return "PATH_OUTSIDE_ROOT"
            current = parent
            continue
        current = current / part
        if current.is_symlink():
            try:
                target = current.resolve()
                target.relative_to(workspace_path)
            except ValueError:
                return "SYMLINK_ESCAPE"
            current = target
    try:
        current.resolve().relative_to(workspace_path)
    except ValueError:
        return "PATH_OUTSIDE_ROOT"
    return None


def repo_path(workspace, repo):
    workspace_path = Path(workspace).resolve()
    raw = Path(repo)
    if not raw.is_absolute():
        raw = workspace_path / raw
    return raw


def repo_problem(workspace, repo):
    workspace_path = Path(workspace).resolve()
    raw = repo_path(workspace, repo)
    lexical = Path(os.path.normpath(str(raw)))
    try:
        lexical.relative_to(workspace_path)
    except ValueError:
        return "PATH_OUTSIDE_ROOT"
    try:
        raw.resolve().relative_to(workspace_path)
    except ValueError:
        return "SYMLINK_ESCAPE"
    return None


def check_string(value, spec, path, errors, workspace):
    if value is None and not spec.get("required"):
        return
    if not isinstance(value, str):
        errors.append(error(spec.get("enumError", "TYPE_INVALID"), path))
        return
    if value.strip() == "":
        code = spec.get("emptyError")
        if code is None:
            code = "REQUIRED_MISSING" if spec.get("required") or spec.get("nonEmpty") else "TYPE_INVALID"
        errors.append(error(code, path))
        return
    if "enum" in spec and value not in spec["enum"]:
        errors.append(error(spec.get("enumError", "TYPE_INVALID"), path))
        return
    if sensitive_text(value) or machine_path(value):
        errors.append(error("SENSITIVE_VALUE", path))
        return
    if spec.get("pathKind"):
        problem = classify_path(workspace, value, spec["pathKind"])
        if problem and problem != "SENSITIVE_VALUE":
            errors.append(error(problem, path))
        elif problem == "SENSITIVE_VALUE":
            errors.append(error("SENSITIVE_VALUE", path))


def check_array(value, spec, path, errors):
    if not isinstance(value, list):
        errors.append(error("TYPE_INVALID", path))
        return
    if spec.get("nonEmpty") and len(value) == 0:
        errors.append(error(spec.get("emptyError", "POLICY_INVALID"), path))
        return
    enum = spec.get("itemEnum")
    for item in value:
        if not isinstance(item, str):
            errors.append(error("TYPE_INVALID", path))
            return
        if spec.get("itemNonEmpty") and item.strip() == "":
            errors.append(error("TYPE_INVALID", path))
            return
        if sensitive_text(item) or machine_path(item):
            errors.append(error("SENSITIVE_VALUE", path))
            return
        if enum is not None and item not in enum:
            errors.append(error(spec.get("enumError", "TYPE_INVALID"), path))
            return


def walk_value(value, spec, path, errors, workspace, schema):
    kind = spec["type"]
    if kind == "object":
        if not isinstance(value, dict):
            errors.append(error("TYPE_INVALID", path))
            return
        walk_object(value, spec.get("fields", {}), path, errors, workspace, schema)
        return
    if kind == "string":
        check_string(value, spec, path, errors, workspace)
        return
    if kind == "boolean":
        code = spec.get("constError", "TYPE_INVALID")
        if not isinstance(value, bool) or ("const" in spec and value is not spec["const"]):
            errors.append(error(code, path))
        return
    if kind == "array":
        check_array(value, spec, path, errors)
        return
    if kind == "rule-array":
        if not isinstance(value, list):
            errors.append(error("TYPE_INVALID", path))
            return
        if spec.get("nonEmpty") and len(value) == 0:
            errors.append(error(spec.get("emptyError", "POLICY_INVALID"), path))
            return
        for index, item in enumerate(value):
            item_path = f"{path}[{index}]"
            if not isinstance(item, dict):
                errors.append(error("TYPE_INVALID", item_path))
                continue
            walk_object(item, schema["rule"]["fields"], item_path, errors, workspace, schema)
        return
    if kind == "frontend-array":
        if not isinstance(value, list):
            errors.append(error("TYPE_INVALID", path))
            return
        for index, item in enumerate(value):
            item_path = f"{path}[{index}]"
            if not isinstance(item, dict):
                errors.append(error("TYPE_INVALID", item_path))
                continue
            walk_object(item, schema["frontendItem"]["fields"], item_path, errors, workspace, schema)


def walk_object(data, fields, path, errors, workspace, schema):
    if not isinstance(data, dict):
        errors.append(error("TYPE_INVALID", path or "<root>"))
        return
    for key, value in data.items():
        if path == "" and key == "schemaVersion":
            continue
        field = join(path, key)
        if sensitive_key(key):
            errors.append(error("SENSITIVE_VALUE", field))
            continue
        if key not in fields:
            errors.append(error("UNKNOWN_FIELD", field))
            continue
        walk_value(value, fields[key], field, errors, workspace, schema)
    for key, spec in fields.items():
        if spec.get("required") and key not in data:
            errors.append(error("REQUIRED_MISSING", join(path, key)))


def supported_version(data):
    if "schemaVersion" not in data:
        return False
    version = data["schemaVersion"]
    if isinstance(version, bool) or not isinstance(version, int):
        return False
    return version == 2


def check_text(text, workspace):
    data, parse_errors = parse_text(text)
    if data is None:
        return {"ok": False, "errors": parse_errors}
    if not supported_version(data):
        return {"ok": False, "errors": [error("SCHEMA_UNSUPPORTED", "schemaVersion")]}
    schema = load_schema()
    errors = list(parse_errors)
    walk_object(data, schema["nodes"], "", errors, workspace, schema)
    if not errors:
        errors.extend(check_frontends(data))
    errors.extend(reference_directory_errors(data, workspace))
    errors.extend(pointer_file_errors(data, workspace))
    return {"ok": not errors, "errors": errors}


def pointer_is_regular_file(workspace, pointer, repo_path):
    workspace_path = Path(workspace).resolve()
    candidates = [workspace_path / pointer]
    if isinstance(repo_path, str) and repo_path.strip():
        candidates.append(workspace_path / repo_path / pointer)
    for path in candidates:
        if not path.is_file():
            continue
        resolved = path.resolve()
        try:
            resolved.relative_to(workspace_path)
        except ValueError:
            continue
        if resolved.is_file():
            return True
    return False


def pointer_file_errors(data, workspace):
    errors = []
    repositories = data.get("repositories") if isinstance(data.get("repositories"), dict) else {}
    backend = repositories.get("backend") if isinstance(repositories.get("backend"), dict) else {}
    frontend_repo = repositories.get("frontend") if isinstance(repositories.get("frontend"), dict) else {}
    database = data.get("database") if isinstance(data.get("database"), dict) else {}
    frontend = data.get("frontend") if isinstance(data.get("frontend"), dict) else {}

    sql_readme = database.get("sqlReadme")
    if isinstance(sql_readme, str) and sql_readme.strip() and classify_path(workspace, sql_readme, "pointer") is None:
        if not pointer_is_regular_file(workspace, sql_readme, backend.get("path")):
            errors.append(error("POINTER_MISSING", "database.sqlReadme"))

    catalog_file = frontend.get("catalogFile")
    if isinstance(catalog_file, str) and catalog_file.strip() and classify_path(workspace, catalog_file, "pointer") is None:
        if not pointer_is_regular_file(workspace, catalog_file, frontend_repo.get("path")):
            errors.append(error("POINTER_MISSING", "frontend.catalogFile"))
    return errors


def reference_directory_errors(data, workspace):
    if not (Path(workspace) / "reference").is_dir():
        return []
    reference = data.get("repositories", {}).get("reference") if isinstance(data.get("repositories"), dict) else None
    if isinstance(reference, dict) and reference.get("readOnly") is True and str(reference.get("path", "")).strip():
        return []
    return [error("REFERENCE_INVALID", "repositories.reference")]


def directory_segments(value):
    text = str(value).replace("\\", "/")
    segments = []
    for part in text.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not segments:
                return None
            segments.pop()
            continue
        segments.append(part)
    return segments


def segments_overlap(left, right):
    if left == right:
        return True
    if len(left) < len(right):
        return right[: len(left)] == left
    if len(right) < len(left):
        return left[: len(right)] == right
    return False


def check_frontends(data):
    items = data.get("frontends") or []
    errors = []
    occupied = []
    anchors = [data["repositories"]["frontend"]["path"]]
    reference = data.get("repositories", {}).get("reference")
    if isinstance(reference, dict) and reference.get("path"):
        anchors.append(reference["path"])
    for raw in anchors:
        segments = directory_segments(raw)
        if segments is not None:
            occupied.append(segments)
    seen = set()
    for index, item in enumerate(items):
        field = f"frontends[{index}]"
        ident = item.get("id")
        if (
            not isinstance(ident, str)
            or ident == "admin"
            or USER_ID.fullmatch(ident) is None
            or ident in seen
        ):
            errors.append(error("TYPE_INVALID", f"{field}.id"))
        else:
            seen.add(ident)
        framework = item.get("framework")
        if not isinstance(framework, str) or USER_FRAMEWORK.fullmatch(framework) is None:
            errors.append(error("TYPE_INVALID", f"{field}.framework"))
            framework = None
        if "skill" in item and (framework is None or item.get("skill") != f"f-boot-{framework}"):
            errors.append(error("TYPE_INVALID", f"{field}.skill"))
        segments = directory_segments(item.get("path", ""))
        if segments is None or any(segments_overlap(segments, other) for other in occupied):
            errors.append(error("PATH_OUTSIDE_ROOT", f"{field}.path"))
        else:
            occupied.append(segments)
    return errors


def synthesized_frontends(data):
    framework = data["frontend"]["framework"]
    admin = {
        "id": "admin",
        "role": "admin",
        "path": data["repositories"]["frontend"]["path"],
        "framework": framework,
        "catalogFile": data["frontend"]["catalogFile"],
        "skill": f"f-boot-{framework}",
    }
    users = []
    for item in data.get("frontends") or []:
        entry = copy.deepcopy(item)
        entry["skill"] = f"f-boot-{entry['framework']}"
        users.append(entry)
    return [admin, *users]


def apply_defaults(data, fields):
    if not isinstance(data, dict):
        return
    for key, spec in fields.items():
        if key not in data and "default" in spec:
            data[key] = copy.deepcopy(spec["default"])
        if key in data and spec.get("type") == "object" and isinstance(data[key], dict):
            apply_defaults(data[key], spec.get("fields", {}))


def lookup(data, parts):
    current = data
    for part in parts:
        if not isinstance(current, dict) or part not in current or current[part] is None:
            return False, None
        current = current[part]
    return True, current


def assign(result, parts, value):
    current = result
    for part in parts[:-1]:
        current = current.setdefault(part, {})
    current[parts[-1]] = value


def project(data, dotted_paths):
    result = {}
    for dotted in dotted_paths:
        found, value = lookup(data, dotted.split("."))
        if found:
            assign(result, dotted.split("."), copy.deepcopy(value))
    return result


def resolve_text(text, operation, workspace, repo):
    schema = load_schema()
    if operation not in schema["operations"]:
        return {"ok": False, "errors": [error("TYPE_INVALID", "operation")]}
    checked = check_text(text, workspace)
    if not checked["ok"]:
        return {"ok": False, "errors": checked["errors"]}
    problem = repo_problem(workspace, repo)
    if problem:
        return {"ok": False, "errors": [error(problem, "declared_repo_root")]}
    data, parse_errors = parse_text(text)
    if data is None or parse_errors:
        return {"ok": False, "errors": parse_errors or [error("TYPE_INVALID", "<document>")]}
    apply_defaults(data, schema["nodes"])
    facts = project(data, schema["operations"][operation])
    if operation in FRONTEND_OPERATIONS:
        facts["frontends"] = synthesized_frontends(data)
    facts["workspace_root"] = str(Path(workspace).resolve())
    facts["declared_repo_root"] = str(repo_path(workspace, repo).resolve())
    return {"ok": True, "facts": facts}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True)
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args(argv)
    text = Path(args.file).read_text(encoding="utf-8")
    result = check_text(text, args.workspace)
    if result["ok"]:
        return 0
    print(json.dumps(result, ensure_ascii=False), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
