import re

import yaml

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
    label = "|".join(re.escape(item) for item in labels)
    return (
        re.search(
            r"(" + label + r")[：:\s]+" + escaped + r"/?([^A-Za-z0-9_-]|$)",
            text,
        )
        is not None
    )


def module_present(text, token):
    escaped = re.escape(token)
    if re.search(r"模块[：:\s]+" + escaped + r"([^A-Za-z0-9_-]|$)", text):
        return True
    for match in re.finditer(r"当前启用(.*?)(?:。|$)", text, re.S):
        if token_present(match.group(1), token):
            return True
    return False


def _nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def _check_rules(value, errors):
    if not isinstance(value, dict) or not value:
        errors.append("rules")
        return
    for name, items in value.items():
        path = "rules.%s" % name
        if not isinstance(items, list) or not items:
            errors.append(path)
            continue
        for index, item in enumerate(items):
            if not _nonempty_string(item):
                errors.append("%s[%d]" % (path, index))


def _check_operations(value, errors):
    if not isinstance(value, dict) or not value:
        errors.append("operations")
        return
    for name, operation in value.items():
        path = "operations.%s" % name
        if not isinstance(operation, dict) or not operation:
            errors.append(path)
            continue
        if "guidance" not in operation:
            continue
        guidance = operation["guidance"]
        path += ".guidance"
        if not isinstance(guidance, list) or not guidance:
            errors.append(path)
            continue
        for index, item in enumerate(guidance):
            if not _nonempty_string(item):
                errors.append("%s[%d]" % (path, index))


def check_openspec_config(
    text: str,
    *,
    base_package: str,
    backend: str,
    frontend: str,
    modules: list[str],
) -> tuple[list[str], list[str]]:
    errors = []
    missing = []
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        data = None
    if not isinstance(data, dict):
        errors.append("YAML")
        missing.extend(TOP_KEYS)
    else:
        for key in ("schema", "context"):
            if key not in data:
                missing.append(key)
            elif not _nonempty_string(data[key]):
                errors.append(key)
        if "rules" not in data:
            missing.append("rules")
        else:
            _check_rules(data["rules"], errors)
        if "operations" not in data:
            missing.append("operations")
        else:
            _check_operations(data["operations"], errors)
    if base_package not in text:
        missing.append("BASE_PACKAGE")
    for token in RESIDUALS:
        if token in text and token not in missing:
            missing.append(token)
    if not dir_present(text, backend, ("后端",)) and "BACKEND_DIR" not in missing:
        missing.append("BACKEND_DIR")
    if not dir_present(text, frontend, ("前端",)) and "FRONTEND_DIR" not in missing:
        missing.append("FRONTEND_DIR")
    for module in modules:
        if not module_present(text, module) and "MODULE_LIST" not in missing:
            missing.append("MODULE_LIST")
    return errors, missing
