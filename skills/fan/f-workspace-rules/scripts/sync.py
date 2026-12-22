#!/usr/bin/env python3
"""按需补充工作区 AGENTS.md 与 openspec/config.yaml。默认只打印，--apply 才写。"""

import argparse
import datetime
import importlib.util
import json
import ntpath
import os
import posixpath
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
AGENTS_TEMPLATE = (ROOT / "references" / "AGENTS.md").read_text(encoding="utf-8")
OPENSPEC_TEMPLATE = (ROOT / "references" / "openspec.yaml").read_text(encoding="utf-8")

MARKERS = (
    "AGENTS.md",
    "openspec/config.yaml",
    ".fan-skills/f-boot/project.yaml",
)
VERSION_LINE = re.compile(r"^(- 规范版本：v)(\d+)\.(\d+)\.(\d+)\s*$")
RED_BULLET = re.compile(r"^- `(RED-CO-0[1-5])` (.+)$")
TITLE_CONTRACT = re.compile(r"结构标题.{0,80}保持英文", re.S)
SLOT_PATTERN = re.compile(r"\$\{([^{}]+)\}")


def _load_shared_checker():
    path = ROOT.parent / "f-boot-rules" / "scripts" / "openspec_config.py"
    spec = importlib.util.spec_from_file_location("_f_boot_openspec_config", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.check_openspec_config


_SHARED_CHECK_OPENSPEC_CONFIG = None


def check_openspec_config(*args, **kwargs):
    """延迟加载共享纯校验器：只有 Boot 配置校验/骨架路径需要 f-boot-rules。"""
    global _SHARED_CHECK_OPENSPEC_CONFIG
    if _SHARED_CHECK_OPENSPEC_CONFIG is None:
        _SHARED_CHECK_OPENSPEC_CONFIG = _load_shared_checker()
    return _SHARED_CHECK_OPENSPEC_CONFIG(*args, **kwargs)


@dataclass(frozen=True)
class ScaffoldFacts:
    version: str
    project_name: str
    dialect: str
    readonly: str
    project_sentence: str
    directory_table: str
    branch: str
    test_branch: str
    ancestor_scope: str
    today: str
    database_name: str
    executable_module: str
    base_package: str
    backend_dir: str
    frontend_dir: str
    module_chain: str
    package_map: str
    reading: str
    redlines: str
    completion: str
    boundaries: str
    children: tuple[str, ...]
    module_list: tuple[str, ...]
    command_rows: tuple[tuple[str, str], ...]
    group_id: str = ""


def checkout_section():
    start = AGENTS_TEMPLATE.index("## 检出与提交\n")
    end = AGENTS_TEMPLATE.index("\n## 阅读与协作", start)
    return AGENTS_TEMPLATE[start:end].rstrip() + "\n"


def list_item(line):
    text = line.strip()
    if text.startswith("- "):
        text = text[2:].strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        if text[0] == "'":
            text = text[1:-1].replace("''", "'")
        else:
            text = text[1:-1]
    return text


def block_from(template, first, last):
    lines = template.splitlines()
    try:
        start = next(index for index, line in enumerate(lines) if first in line)
        end = next(index for index, line in enumerate(lines) if last in line)
    except StopIteration:
        return []
    if end < start:
        return []
    return [lines[index].strip() for index in range(start, end + 1)]


CHECKOUT_SECTION = checkout_section()
CONTRACT_LINES = block_from(OPENSPEC_TEMPLATE, "结构标题保持英文", "标题下的正文用中文")
CHECKOUT_SENTENCES = block_from(
    OPENSPEC_TEMPLATE,
    "检出与提交遵守本工作区 AGENTS.md 的 RED-CO-01",
    "子仓主检出被占用时",
)
SKIP_ITEM = next(
    list_item(line)
    for line in OPENSPEC_TEMPLATE.splitlines()
    if "skip_specs: true" in line and line.strip().startswith("-")
)
MUST_ITEM = next(
    list_item(line)
    for line in OPENSPEC_TEMPLATE.splitlines()
    if "MUST 或 SHALL" in line and line.strip().startswith("-")
)
TEMPLATE_REDS = {}
for _line in AGENTS_TEMPLATE.splitlines():
    _match = RED_BULLET.match(_line.strip())
    if _match and _match.group(1) not in TEMPLATE_REDS:
        TEMPLATE_REDS[_match.group(1)] = _match.group(2).strip()


def outermost_git(start):
    found = None
    current = start if start.is_dir() else start.parent
    while True:
        if (current / ".git").exists():
            found = current
        parent = current.parent
        if parent == current:
            return found
        current = parent


def has_marker(path):
    return any((path / marker).is_file() for marker in MARKERS)


def under_reference(ancestor, path):
    try:
        relative = path.resolve().relative_to(ancestor.resolve())
    except ValueError:
        return False
    return "reference" in relative.parts


def inside_nested_git(ancestor, path):
    current = path if path.is_dir() else path.parent
    while current != ancestor:
        if (current / ".git").exists():
            return True
        parent = current.parent
        if parent == current:
            return False
        current = parent
    return False


def find_workspace(start):
    """工作区根是祖先仓里、不在嵌套仓内、含标记文件的最深目录。不把 reference/ 当成工作区。"""
    start = start.resolve()
    if start.is_file():
        start = start.parent
    if not start.exists():
        return start
    ancestor = outermost_git(start)
    if ancestor is None:
        return start

    def acceptable(path):
        if under_reference(ancestor, path):
            return False
        if inside_nested_git(ancestor, path):
            return False
        return has_marker(path)

    current = start
    while True:
        if acceptable(current):
            return current
        if current == ancestor:
            break
        current = current.parent
    current = start
    while True:
        if not under_reference(ancestor, current) and not inside_nested_git(ancestor, current):
            return current
        if current == ancestor:
            return ancestor
        current = current.parent


def planning_root_is_not_openspec(workspace):
    return not (Path(workspace) / "openspec").is_dir()


def has_title_contract(text):
    if "结构标题保持英文" in text:
        return True
    if TITLE_CONTRACT.search(text):
        return True
    return re.search(r"structure headings", text, re.I) is not None


def version_pair(text):
    for line in text.splitlines():
        match = VERSION_LINE.match(line)
        if match:
            old = f"v{match.group(2)}.{match.group(3)}.{match.group(4)}"
            new = f"v{match.group(2)}.{int(match.group(3)) + 1}.0"
            return old, new
    return None


def keep_local_ids(text):
    kept = []
    for line in text.splitlines():
        match = RED_BULLET.match(line.strip())
        if not match:
            continue
        rid = match.group(1)
        if rid in kept:
            continue
        expected = TEMPLATE_REDS.get(rid)
        if expected is not None and match.group(2).strip() != expected:
            kept.append(rid)
    return kept


SECTION7_TITLES = {
    "阅读与协作",
    "阅读路由",
    "阅读路由与协作",
    "规范地图",
    "协作关系",
    "使用方式",
}


def route_needs_row(text):
    in_section = False
    found = False
    for line in text.splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
            if title in SECTION7_TITLES:
                in_section = True
                found = False
                continue
            if in_section:
                break
        if not in_section or not line.startswith("|"):
            continue
        found = True
        if "f-workspace-git" in line:
            return False
    return found


def config_additions(text):
    additions = []
    if text is None:
        additions.append(CONTRACT_LINES[0])
        additions.extend(CHECKOUT_SENTENCES)
        additions.append(SKIP_ITEM)
        additions.append(MUST_ITEM)
        return additions
    if not has_title_contract(text):
        additions.append(CONTRACT_LINES[0])
    if "RED-CO-01" not in text:
        additions.extend(CHECKOUT_SENTENCES)
    if "skip_specs: true" not in text:
        additions.append(SKIP_ITEM)
    if "MUST" not in text and "SHALL" not in text:
        additions.append(MUST_ITEM)
    return additions


def agents_additions(text):
    if text is None:
        return [line for line in AGENTS_TEMPLATE.splitlines() if line.startswith("## ")], []
    would = []
    kept = []
    if "RED-CO-01" not in text:
        would.append("## 检出与提交")
        pair = version_pair(text)
        if pair:
            would.append(f"规范版本：{pair[1]}")
    else:
        kept = keep_local_ids(text)
    if route_needs_row(text):
        would.append("检出和祖仓提交")
    return would, kept


def with_newline(text):
    return text if text.endswith("\n") else text + "\n"


def indent_block(block):
    return ["  " + line if line else "" for line in block]


def insert_context(text, blocks):
    lines = text.splitlines()
    start = next(
        (index for index, line in enumerate(lines) if re.match(r"^context:\s*[>|]", line)),
        None,
    )
    addition = []
    for block in blocks:
        if addition and addition[-1] != "":
            addition.append("")
        addition.extend(indent_block(block))
    if start is None:
        payload = ["context: |"] + addition
        rules_at = next((index for index, line in enumerate(lines) if line.startswith("rules:")), len(lines))
        if rules_at > 0 and lines[rules_at - 1] != "":
            payload = [""] + payload
        lines[rules_at:rules_at] = payload + [""]
        return with_newline("\n".join(lines))
    end = start + 1
    while end < len(lines) and (lines[end].strip() == "" or lines[end][:1].isspace()):
        end += 1
    insert = end
    while insert > start + 1 and lines[insert - 1].strip() == "":
        insert -= 1
    if insert > start + 1 and lines[insert - 1].strip() != "":
        addition = [""] + addition
    lines[insert:insert] = addition
    return with_newline("\n".join(lines))


def format_item(item, indent):
    return " " * indent + "- '" + item.replace("'", "''") + "'"


def next_sibling(lines, key_at, indent):
    index = key_at + 1
    while index < len(lines):
        line = lines[index]
        if line.strip() == "":
            index += 1
            continue
        current = len(line) - len(line.lstrip(" "))
        stripped = line.strip()
        if current <= indent and stripped.endswith(":") and not stripped.startswith("-"):
            return index
        if current == 0 and not stripped.startswith("#"):
            return index
        index += 1
    return len(lines)


def append_rule(text, key, item):
    lines = text.splitlines()
    rules_at = next((index for index, line in enumerate(lines) if line.startswith("rules:")), None)
    key_at = None
    search_from = 0 if rules_at is None else rules_at + 1
    limit = len(lines)
    if rules_at is not None:
        limit = next_sibling(lines, rules_at, 0)
    for index in range(search_from, limit):
        if re.match(rf"^  {key}:\s*$", lines[index]):
            key_at = index
            break
    if key_at is None:
        block = [f"  {key}:", format_item(item, 4)]
        if rules_at is None:
            if lines and lines[-1] != "":
                lines.append("")
            lines.extend(["rules:"] + block)
        else:
            lines[limit:limit] = block
        return with_newline("\n".join(lines))
    sibling = next_sibling(lines, key_at, 2)
    item_indent = 4
    for line in lines[key_at + 1 : sibling]:
        if line.strip().startswith("-"):
            item_indent = len(line) - len(line.lstrip(" "))
            break
    insert = sibling
    while insert > key_at + 1 and lines[insert - 1].strip() == "":
        insert -= 1
    lines[insert:insert] = [format_item(item, item_indent)]
    return with_newline("\n".join(lines))


def render_config(text):
    blocks = []
    if not has_title_contract(text):
        blocks.append(CONTRACT_LINES)
    if "RED-CO-01" not in text:
        blocks.append(CHECKOUT_SENTENCES)
    updated = insert_context(text, blocks) if blocks else text
    if "skip_specs: true" not in text:
        updated = append_rule(updated, "proposal", SKIP_ITEM)
    if "MUST" not in text and "SHALL" not in text:
        updated = append_rule(updated, "specs", MUST_ITEM)
    return updated


def read_if_file(path):
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return None


NINE_TITLES = [
    "## 版本与优先级",
    "## 工作区与仓库边界",
    "## 项目概览与目录",
    "## 命令与分支",
    "## 检出与提交",
    "## 阅读与协作",
    "## 红线",
    "## 完成标准",
    "## 修订记录",
]
H3_NAMES = ("模板来源", "数据库安全边界", "运行与编码期配置")
PARENT_TITLE = "模板、数据库与运行边界"
SLOTS = (
    "规范版本",
    "线名",
    "子仓目录",
    "只读目录",
    "项目一句话",
    "目录表",
    "分支公式",
    "测试所在分支",
    "祖先仓scope",
    "项目红线",
    "额外阅读行",
    "修订日期",
    "库名",
    "可执行模块",
)
META = SLOTS + (
    "YYYYMM",
    "DD",
    "NNN",
    "slug",
    "business",
    "module",
    "os",
    "resource",
    "action",
    "change-name",
    "名",
    "scope",
)


def brace(name):
    return "${" + name + "}"


def to_braces(text):
    for name in sorted(META, key=len, reverse=True):
        text = text.replace(f"`<{name}>`", brace(name))
        text = text.replace(f"<{name}>", brace(name))
    return text


def code_span(text):
    return to_braces(str(text).strip())


def init_revision(version, today):
    return (
        "\n\n改红线句子升 minor。只改说明升 patch。版本号不跟别的工作区对齐。\n\n"
        "| 版本 | 日期 | 说明 |\n"
        "|---|---|---|\n"
        f"| {version} | {today} | 由 f-boot-init 生成 |\n"
    )


def force_init_revision(text, version=None, today=None):
    version = version or version_of(text) or "v1.0.0"
    today = today or datetime.date.today().isoformat()
    heading = "## 修订记录"
    start = text.find(heading)
    if start < 0:
        return text
    rest = text[start + len(heading):]
    next_heading = re.search(r"\n## ", rest)
    end = start + len(heading) + (next_heading.start() if next_heading else len(rest))
    return text[:start] + heading + init_revision(version, today) + text[end:]


def fill_database_name(text, database_name):
    return text.replace(brace("库名"), database_name)


def normalize_agents(text, database_name):
    text = to_braces(text)
    if database_name:
        text = fill_database_name(text, database_name)
        text = force_init_revision(text)
    return text


BOOT_PREFIXES = (
    "RED-GIT",
    "RED-TEST",
    "RED-READ",
    "RED-SPEC",
    "RED-MOD",
    "RED-DEP",
    "RED-FW",
    "RED-REST",
    "RED-TENANT",
    "RED-DB",
    "RED-EXC",
    "RED-RET",
    "RED-ERR",
    "RED-SEC",
    "RED-LOG",
    "RED-CODEGEN",
    "RED-FE",
    "RED-CO-",
)
OVERVIEW_TITLES = {"项目概览与目录", "技术栈快照", "项目概览", "模块依赖"}
REDLINE_TITLES = {"红线", "红线与完成标准"}
FIXED_OVERVIEW = {
    "技术栈以仓库为准，此处不抄版本号。",
    "模块链以仓库里的模块目录为准。",
}
SERVER_NAMES = {"fan": "fan-server", "yudao": "yudao-server"}
SKIP_WALK = {".git", "node_modules", ".worktrees", "target", "dist", "reference"}
PREPARE_BYTE_LIMIT = 100_000
RENDER = ROOT.parent / "f-boot-rules" / "scripts" / "render.py"
BOUNDARIES = ROOT.parent / "f-boot-rules" / "references" / "boundaries.md"
BOOT_OPENSPEC = ROOT.parent / "f-boot-rules" / "references" / "openspec.yaml"
BOOT_DIALECTS = ROOT.parent / "f-boot-rules" / "references" / "dialects.yaml"
DIALECT_PLACEHOLDERS = ("server", "dependencies", "common", "frameworkGlob", "mqModule")
BOOT_TOKEN = re.compile(
    r"\{(server|dependencies|common|frameworkGlob|mqModule)\}"
    r"|PROJECT_NAME|BACKEND_DIR|FRONTEND_DIR|MAVEN_GROUP_ID|MODULE_LIST|BASE_PACKAGE"
)
MODEL_RE = re.compile(
    r"\A<<<AGENTS>>>\n(?P<agents>.*?)\n<<<END>>>\n"
    r"<<<CONFIG>>>\n(?P<config>.*?)\n<<<END>>>\n"
    r"<<<REPORT>>>\n(?P<report>.*?)\n<<<END>>>\s*\Z",
    re.S,
)


class PrepareRejected(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


def section_titles(boot):
    if not boot:
        return list(NINE_TITLES)
    return (
        NINE_TITLES[:5]
        + ["## 包结构地图"]
        + NINE_TITLES[5:8]
        + ["## 模板、数据库与运行边界"]
        + NINE_TITLES[8:]
    )


def section_body(text, heading):
    start = text.find(heading)
    if start < 0:
        return ""
    rest = text[start + len(heading):]
    next_heading = re.search(r"\n## ", rest)
    if next_heading:
        rest = rest[:next_heading.start()]
    return rest


def h2_lines(text):
    if not text:
        return []
    found = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## ") and not stripped.startswith("###"):
            found.append(stripped)
    return found


def version_of(text):
    if not text:
        return None
    for line in text.splitlines():
        match = VERSION_LINE.match(line.strip())
        if match:
            return f"v{match.group(2)}.{match.group(3)}.{match.group(4)}"
    return None


def git_toplevel(path):
    proc = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        return None
    text = proc.stdout.strip()
    if not text:
        return None
    return Path(text).resolve()


def child_repos(workspace):
    workspace = Path(workspace).resolve()
    found = []
    if not workspace.is_dir():
        return found
    for child in sorted(workspace.iterdir(), key=lambda item: item.name):
        if not child.is_dir() or child.name.startswith("."):
            continue
        if git_toplevel(child) == child.resolve():
            found.append(child.name)
    return found


def load_project(workspace):
    path = Path(workspace) / ".fan-skills" / "f-boot" / "project.yaml"
    if not path.is_file():
        return None
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return None
    return data


def dig(data, *keys):
    current = data
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]
    return current


def dialect_of(project):
    dialect = dig(project, "project", "dialect") if project else None
    if dialect in ("fan", "yudao"):
        return dialect
    return None


def boot_enabled(project):
    return dialect_of(project) is not None and BOUNDARIES.is_file()


def orphan_h3_message(text):
    if not text:
        return None
    places = {}
    parent_found = False
    parent = f"## {PARENT_TITLE}"
    for index, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped == parent:
            parent_found = True
        for name in H3_NAMES:
            if stripped == f"### {name}" and name not in places:
                places[name] = index
    if parent_found or any(name not in places for name in H3_NAMES):
        return None
    detail = "；".join(f"{name} 在第 {places[name]} 行" for name in H3_NAMES)
    return f"父标题不在：{PARENT_TITLE}。{detail}"


def section5_bodies():
    text = CHECKOUT_SECTION
    single_at = text.index("<!-- single -->")
    multi_at = text.index("<!-- multi -->")
    single = text[single_at + len("<!-- single -->") : multi_at].strip()
    multi = text[multi_at + len("<!-- multi -->") :].strip()
    return single, multi


def blank_database(database_name):
    if database_name is None:
        return None
    text = str(database_name).strip()
    return text or None


def lines_under(text, titles):
    if not text:
        return []
    collected = []
    active = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## ") and not stripped.startswith("###"):
            active = stripped[3:].strip() in titles
            continue
        if active:
            collected.append(line)
    return collected


def usable_sentence(text):
    stripped = text.strip()
    if not stripped or stripped == "无":
        return None
    if "。" in stripped:
        first = stripped.split("。", 1)[0] + "。"
        if first == "无。":
            rest = stripped.split("。", 1)[1].strip()
            return usable_sentence(rest) if rest else None
        return first
    return stripped


def project_sentence(existing, workspace):
    for line in lines_under(existing, OVERVIEW_TITLES):
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "|", "-", "<", "${")):
            continue
        if stripped in FIXED_OVERVIEW:
            continue
        sentence = usable_sentence(stripped)
        if not sentence:
            continue
        return sentence
    readme = Path(workspace) / "README.md"
    if readme.is_file():
        for line in readme.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            sentence = usable_sentence(stripped)
            if sentence:
                return sentence
    project = load_project(workspace)
    name = dig(project, "project", "name") if project else None
    label = str(name).strip() if name and str(name).strip() else Path(workspace).name
    return f"本工作区是 {label} 的 Boot 后端与 Vue3 管理端。"


def existing_fact(existing, prefixes):
    if not existing:
        return None
    slots = {f"<{name}>" for name in SLOTS}
    for line in existing.splitlines():
        stripped = line.strip()
        for prefix in prefixes:
            if stripped.startswith(prefix):
                value = stripped[len(prefix) :].strip().strip("。")
                if value and value not in slots and value != "无":
                    return value
    return None


def catalog_red(line):
    match = re.search(r"RED-[A-Z]+-\d+", line)
    if not match:
        return False
    rid = match.group(0)
    return any(rid.startswith(prefix) for prefix in BOOT_PREFIXES)


def project_red_lines(existing):
    found = []
    for line in lines_under(existing, REDLINE_TITLES):
        stripped = line.strip()
        if not stripped.startswith("- ") or brace("项目红线") in stripped or "<项目红线>" in stripped or catalog_red(stripped):
            continue
        if stripped not in found:
            found.append(stripped)
    return found


def extra_route_rows(existing):
    if not existing:
        return []
    known = set()
    active = False
    for line in AGENTS_TEMPLATE.splitlines():
        if line.startswith("## "):
            active = line[3:].strip() == "阅读与协作"
            continue
        if active and line.startswith("|"):
            known.add(line.strip())
    found = []
    active = False
    for line in existing.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            active = stripped[3:].strip() in SECTION7_TITLES
            continue
        if not active or not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and all(cell and set(cell) <= set("-:") for cell in cells):
            continue
        if stripped in known or brace("额外阅读行") in stripped or "<额外阅读行>" in stripped:
            continue
        if stripped not in found:
            found.append(stripped)
    return found


def walked_files(workspace, predicate, roots=None):
    workspace = Path(workspace)
    found = []
    starts = [workspace] if roots is None else [Path(root) for root in roots]
    for start in starts:
        if not start.is_dir():
            continue
        for current, dirnames, filenames in os.walk(start):
            dirnames[:] = [name for name in dirnames if name not in SKIP_WALK]
            for filename in filenames:
                path = Path(current) / filename
                if predicate(path):
                    found.append(path.relative_to(workspace).as_posix())
    return sorted(set(found), key=lambda item: (len(item), item))


def install_scripts(workspace, project=None):
    workspace = Path(workspace)
    roots = []
    for rel in (
        backend_rel(workspace, project),
        frontend_rel(workspace, project),
        "scripts",
    ):
        if not rel:
            continue
        roots.append(workspace if rel in {".", ""} else workspace / rel)

    def predicate(path):
        if "install" not in path.name.lower():
            return False
        if path.suffix.lower() in {".sh", ".ps1", ".bat", ".cmd"}:
            return True
        return "scripts" in path.relative_to(workspace).parts

    return walked_files(workspace, predicate, roots)


def is_start_script(path):
    pieces = [piece for piece in re.split(r"[^a-z0-9]+", path.stem.lower()) if piece]
    return "start" in pieces and "restart" not in pieces


def start_scripts(workspace):
    root = Path(workspace) / "scripts" / "runtime"
    if not root.is_dir():
        return []
    found = []
    for path in root.rglob("*"):
        if not path.is_file() or not is_start_script(path):
            continue
        if path.suffix.lower() not in {".sh", ".ps1", ".bat", ".cmd"}:
            continue
        found.append(path.relative_to(workspace).as_posix())
    found.sort(key=lambda item: (len(item), item))
    os_name = {"linux": "linux", "darwin": "macos", "win32": "windows"}.get(sys.platform, "linux")
    preferred = [item for item in found if f"/{os_name}/" in f"/{item}"]
    return preferred or found


def frontend_rel(workspace, project):
    rel = dig(project, "repositories", "frontend", "path") if project else None
    if rel:
        return str(rel).strip()
    locks = ("pnpm-lock.yaml", "package-lock.json", "yarn.lock")
    workspace = Path(workspace)
    for child in sorted(workspace.iterdir(), key=lambda item: item.name):
        if child.is_dir() and not child.name.startswith(".") and any((child / name).is_file() for name in locks):
            return child.name
    if any((workspace / name).is_file() for name in locks):
        return "."
    return None


def backend_rel(workspace, project):
    rel = dig(project, "repositories", "backend", "path") if project else None
    if rel:
        return str(rel).strip()
    workspace = Path(workspace)
    if (workspace / "pom.xml").is_file():
        return "."
    for child in sorted(workspace.iterdir(), key=lambda item: item.name):
        if child.is_dir() and not child.name.startswith(".") and (child / "pom.xml").is_file():
            return child.name
    return None


def package_tool(directory):
    directory = Path(directory)
    tools = []
    if (directory / "pnpm-lock.yaml").is_file():
        tools.append("pnpm")
    if (directory / "package-lock.json").is_file():
        tools.append("npm")
    if (directory / "yarn.lock").is_file():
        tools.append("yarn")
    if len(tools) == 1:
        return tools[0]
    return None


def frontend_build_script(package_json):
    path = Path(package_json)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    scripts = data.get("scripts") if isinstance(data, dict) else None
    if not isinstance(scripts, dict):
        return None
    if "build:prod" in scripts:
        return "build:prod"
    if "build" in scripts:
        return "build"
    return None


def frontend_command(workspace, rel, kind):
    if not rel:
        return "无"
    directory = Path(workspace) if rel in {".", ""} else Path(workspace) / rel
    tool = package_tool(directory)
    if tool is None:
        return "无"
    if kind == "build":
        script = frontend_build_script(directory / "package.json")
        if script is None:
            return "无"
        command = f"npm run {script}" if tool == "npm" else f"{tool} {script}"
    else:
        command = {
            "pnpm": "pnpm install",
            "npm": "npm install",
            "yarn": "yarn install",
        }[tool]
    where = "工作区根" if rel in {".", ""} else rel
    return f"在 {where} 执行 {command}"


def pom_file(rel):
    if rel in {None, "", "."}:
        return "pom.xml"
    return f"{str(rel).rstrip('/')}/pom.xml"


def backend_pom_exists(workspace, rel):
    if not rel:
        return False
    path = Path(workspace) / "pom.xml" if rel in {".", ""} else Path(workspace) / rel / "pom.xml"
    return path.is_file()


def filled(value):
    text = "" if value is None else str(value).strip()
    return text or "无"


def command_rows(workspace, project, boot):
    server = SERVER_NAMES.get(dialect_of(project) or "")
    front = frontend_rel(workspace, project)
    back = backend_rel(workspace, project)
    scripts = install_scripts(workspace, project)
    extra = "、".join(scripts[1:]) if len(scripts) > 1 else ""
    install_back = scripts[0] if scripts else "无"
    if boot:
        start = "scripts/runtime/${os}/start-all.sh"
    else:
        starts = start_scripts(workspace)
        start = starts[0] if starts else "无"
    front_install = frontend_command(workspace, front, "install")
    front_build = frontend_command(workspace, front, "build")
    if backend_pom_exists(workspace, back) and server:
        test = f"mvn -f {pom_file(back)} -pl {server} test -Dtest=类名"
        back_build = f"mvn -f {pom_file(back)} -DskipTests package"
    elif backend_pom_exists(workspace, back):
        test = "无"
        back_build = f"mvn -f {pom_file(back)} -DskipTests package"
    else:
        test = "无"
        back_build = ""
    if boot and not scripts and backend_pom_exists(workspace, back) and back_build:
        install_back = back_build
    if back_build and front_build != "无":
        build = back_build + "; " + front_build
    elif back_build:
        build = back_build
    else:
        build = front_build
    if boot:
        rows = [
            ("安装后端", install_back),
            ("安装前端", front_install),
            ("启动", start),
            ("单个测试", test),
            ("构建", build),
        ]
    else:
        rows = [
            ("安装", front_install),
            ("启动", start),
            ("测试", test),
            ("构建", build),
        ]
    return [(name, filled(command)) for name, command in rows], extra


DIRECTORY_PURPOSE = {
    ".fan-skills": "项目事实",
    "docs": "规划与证据",
    "openspec": "规划",
    "scripts": "运行脚本",
}


def directory_table(workspace, children):
    names = set(children)
    lines = ["| 目录 | 用途 | 可写或只读 |", "|---|---|---|"]
    found = False
    for child in sorted(Path(workspace).iterdir(), key=lambda item: item.name):
        if not child.is_dir() or child.name == ".git":
            continue
        found = True
        if child.name in names:
            purpose = "独立 Git 仓"
        else:
            purpose = DIRECTORY_PURPOSE.get(child.name, "目录")
        access = "只读" if child.name == "reference" else "可写"
        lines.append(f"| {child.name} | {purpose} | {access} |")
    return "\n".join(lines) if found else "无"


def enabled_modules(text):
    stripped = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    match = re.search(r"<modules>(.*?)</modules>", stripped, re.S)
    if not match:
        return []
    return [
        item.strip()
        for item in re.findall(r"<module>\s*([^<]+?)\s*</module>", match.group(1))
        if item.strip()
    ]


def modules_of(workspace, backend):
    if not backend or backend == "无":
        return []
    pom = Path(workspace) / "pom.xml" if backend in {".", ""} else Path(workspace) / backend / "pom.xml"
    if not pom.is_file():
        return []
    return enabled_modules(pom.read_text(encoding="utf-8"))


def module_list_of(workspace, backend):
    names = modules_of(workspace, backend)
    return "、".join(names) if names else "无"


def _boot_context_text(
    dialect,
    project_name,
    backend_dir,
    frontend_dir,
    group_id,
    module_list,
    base_package,
):
    data = yaml.safe_load(BOOT_DIALECTS.read_text(encoding="utf-8"))
    row = data.get(dialect) if isinstance(data, dict) else None
    if not isinstance(row, dict):
        raise PrepareRejected("unknown dialect")
    missing = [key for key in DIALECT_PLACEHOLDERS if not str(row.get(key, "")).strip()]
    if missing:
        raise PrepareRejected("dialect missing " + ",".join(missing))
    facts = {
        "PROJECT_NAME": project_name,
        "BACKEND_DIR": backend_dir,
        "FRONTEND_DIR": frontend_dir,
        "MAVEN_GROUP_ID": group_id,
        "MODULE_LIST": module_list,
        "BASE_PACKAGE": base_package,
    }
    table = {**facts, **{key: str(row[key]) for key in DIALECT_PLACEHOLDERS}}
    # 单次替换：替换进来的值不再扫描。
    fragment = BOOT_TOKEN.sub(
        lambda match: table[match.group(1) or match.group(0)],
        BOOT_OPENSPEC.read_text(encoding="utf-8"),
    )
    return "<!-- boot-context -->\n" + fragment.strip() + "\n"


def boot_config_context(workspace, project):
    dialect = dialect_of(project)
    name = dig(project, "project", "name")
    backend = dig(project, "repositories", "backend", "path")
    frontend = dig(project, "repositories", "frontend", "path")
    backend_dir = str(backend).strip() if backend else (backend_rel(workspace, project) or "无")
    frontend_dir = str(frontend).strip() if frontend else (frontend_rel(workspace, project) or "无")
    return _boot_context_text(
        dialect,
        filled(str(name).strip() if name else Path(workspace).name),
        filled(backend_dir),
        filled(frontend_dir),
        filled(dig(project, "java", "groupId")),
        module_list_of(workspace, backend_dir),
        filled(dig(project, "java", "basePackage")),
    )


def boot_fragments(dialect, version):
    proc = subprocess.run(
        [
            "python3",
            str(RENDER),
            "--dialect",
            dialect,
            "--categories",
            "workspace,backend,admin-vue3",
            "--agents-version",
            version,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "render.py 失败").strip()
        raise PrepareRejected(detail)
    try:
        module, rest = proc.stdout.split("---MODULE---\n", 1)
        chapters, rest = rest.split("---CHAPTERS---\n", 1)
        redlines, rest = rest.split("---REDLINES---\n", 1)
        done, _rest = rest.split("---DONE---\n", 1)
    except ValueError as exc:
        raise PrepareRejected("render.py 输出无法切开") from exc
    boundaries = BOUNDARIES.read_text(encoding="utf-8").strip()
    return (
        "模块链：\n"
        + module.strip()
        + "\n\n"
        + chapters.strip()
        + "\n\n"
        + redlines.strip()
        + "\n\n"
        + done.strip()
        + "\n\n"
        + boundaries
        + "\n"
    )


def _boot_parts(dialect, version):
    combined = boot_fragments(dialect, version)
    prefix = "模块链：\n"
    if not combined.startswith(prefix):
        raise PrepareRejected("render.py 输出缺少模块链")
    body = combined[len(prefix):]
    if "\n\n" not in body:
        raise PrepareRejected("render.py 输出无法切开模块链")
    module_chain, rest = body.split("\n\n", 1)
    sections = {}
    current = None
    buffer = []
    for line in rest.splitlines():
        if line.startswith("## "):
            if current is not None:
                sections[current] = "\n".join(buffer).rstrip()
            current = line[3:].strip()
            buffer = [line]
        elif current is not None:
            buffer.append(line)
    if current is not None:
        sections[current] = "\n".join(buffer).rstrip()
    names = ("包结构地图", "阅读与协作", "红线", "完成标准", "模板、数据库与运行边界")
    missing = [name for name in names if name not in sections]
    if missing:
        raise PrepareRejected("render.py 缺少章节：" + "、".join(missing))
    return (
        module_chain.strip(),
        sections["包结构地图"],
        sections["阅读与协作"],
        sections["红线"],
        sections["完成标准"],
        sections["模板、数据库与运行边界"],
    )


RUNTIME_DIRS = ("macos", "linux", "windows")
START_SCRIPTS = ("start-all.sh", "start-all.ps1")


def _has_runtime_start(workspace):
    root = Path(workspace) / "scripts" / "runtime"
    return any(
        (root / name / script).is_file()
        for name in RUNTIME_DIRS
        for script in START_SCRIPTS
    )


def _require_runtime_starts(workspace):
    if not _has_runtime_start(workspace):
        raise PrepareRejected(
            "缺少 runtime 启动脚本：scripts/runtime/{macos,linux,windows}/start-all.{sh,ps1}"
        )


def _observe_scaffold(
    workspace,
    project,
    existing,
    children,
    database_name,
    *,
    boot,
    include_boot,
):
    workspace = Path(workspace)
    name = dig(project, "project", "name") if project else None
    project_name = str(name).strip() if name else workspace.name
    readonly_flag = dig(project, "repositories", "reference", "readOnly") if project else None
    readonly_path = dig(project, "repositories", "reference", "path") if project else None
    if readonly_flag is True and readonly_path:
        readonly = str(readonly_path).strip()
    elif (workspace / "reference").is_dir():
        readonly = "reference"
    else:
        readonly = "无"
    branch_value = dig(project, "git", "branches", "feature") if project else None
    test_value = dig(project, "git", "branches", "featureTest") if project else None
    scope_value = dig(project, "git", "commit", "ancestorScope") if project else None
    branch = (
        str(branch_value).strip()
        if branch_value
        else existing_fact(existing, ("分支公式：", "分支公式:")) or "无"
    )
    test_branch = (
        str(test_value).strip()
        if test_value
        else existing_fact(existing, ("测试写在 ", "测试所在分支：", "测试所在分支:")) or "无"
    )
    ancestor_scope = (
        str(scope_value).strip()
        if scope_value
        else existing_fact(existing, ("祖先仓 scope：", "祖先仓 scope:", "祖先仓scope：")) or "无"
    )
    backend_value = dig(project, "repositories", "backend", "path") if project else None
    frontend_value = dig(project, "repositories", "frontend", "path") if project else None
    backend_dir = (
        str(backend_value).strip()
        if backend_value
        else (backend_rel(workspace, project) or "")
    )
    frontend_dir = (
        str(frontend_value).strip()
        if frontend_value
        else (frontend_rel(workspace, project) or "")
    )
    base_value = dig(project, "java", "basePackage") if project else None
    group_value = dig(project, "java", "groupId") if project else None
    development_value = dig(project, "git", "branches", "development") if project else None
    base_package = str(base_value).strip() if base_value else ""
    group_id = str(group_value).strip() if group_value else ""
    development_branch = str(development_value).strip() if development_value else ""
    dialect = dialect_of(project) or ""
    executable_module = SERVER_NAMES.get(dialect, "无")
    rows, extra_install = command_rows(workspace, project, boot)
    command_pairs = tuple((label, command) for label, command in rows)
    module_list = tuple(modules_of(workspace, backend_dir)) if backend_dir else ()
    module_chain = ""
    package_map = ""
    reading = ""
    redlines = ""
    completion = ""
    boundaries = ""
    if boot and include_boot:
        module_chain, package_map, reading, redlines, completion, boundaries = _boot_parts(
            dialect, "v1.0.0"
        )
    facts = ScaffoldFacts(
        version="v1.0.0",
        project_name=project_name,
        dialect=dialect,
        readonly=readonly,
        project_sentence=project_sentence(existing, workspace),
        directory_table=directory_table(workspace, children),
        branch=branch,
        test_branch=test_branch,
        ancestor_scope=ancestor_scope,
        today=datetime.date.today().isoformat(),
        database_name=blank_database(database_name) or "",
        executable_module=executable_module,
        base_package=base_package,
        backend_dir=backend_dir,
        frontend_dir=frontend_dir,
        module_chain=module_chain,
        package_map=package_map,
        reading=reading,
        redlines=redlines,
        completion=completion,
        boundaries=boundaries,
        children=tuple(children),
        module_list=module_list,
        command_rows=command_pairs,
        group_id=group_id,
    )
    return facts, extra_install, development_branch


def collect_scaffold_facts(workspace, database_name):
    workspace = Path(workspace)
    project = load_project(workspace)
    if not boot_enabled(project):
        raise PrepareRejected("不是 Boot 工作区：缺少有效 project.yaml")
    _require_runtime_starts(workspace)
    facts, _extra, _development = _observe_scaffold(
        workspace,
        project,
        None,
        tuple(child_repos(workspace)),
        database_name,
        boot=True,
        include_boot=True,
    )
    return facts


def _substitute_slots(text, values):
    return SLOT_PATTERN.sub(
        lambda match: values.get(match.group(1), match.group(0)),
        text,
    )


def _split_agents_sections(text):
    lines = text.splitlines()
    first = next((index for index, line in enumerate(lines) if line.startswith("## ")), None)
    if first is None:
        raise PrepareRejected("AGENTS 模板缺少章节")
    preamble = "\n".join(lines[:first]).rstrip()
    blocks = {}
    title = None
    buffer = []
    for line in lines[first:]:
        if line.startswith("## "):
            if title is not None:
                blocks[title] = "\n".join(buffer).rstrip()
            title = line[3:].strip()
            buffer = [line]
        else:
            buffer.append(line)
    if title is not None:
        blocks[title] = "\n".join(buffer).rstrip()
    return preamble, blocks


WINDOWS_START_NOTE = "Windows 当前系统使用 scripts/runtime/${os}/start-all.ps1。"


def _command_section(block, rows, note=None):
    lines = block.splitlines()
    start = next(
        (index for index, line in enumerate(lines) if line.strip() == "| 事项 | 命令 |"),
        None,
    )
    if start is None:
        raise PrepareRejected("AGENTS 模板缺少命令表")
    end = start
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1
    table = ["| 事项 | 命令 |", "|---|---|"]
    table.extend(f"| {name} | {command} |" for name, command in rows)
    if note:
        table.extend(["", note])
    return "\n".join(lines[:start] + table + lines[end:])


def render_scaffold_agents(facts):
    single, multi = section5_bodies()
    values = {
        "规范版本": facts.version,
        "线名": facts.project_name,
        "子仓目录": "、".join(facts.children) if facts.children else "无",
        "只读目录": facts.readonly,
        "项目一句话": facts.project_sentence,
        "目录表": facts.directory_table,
        "分支公式": facts.branch,
        "测试所在分支": facts.test_branch,
        "祖先仓scope": facts.ancestor_scope,
        "修订日期": facts.today,
    }
    filled = _substitute_slots(AGENTS_TEMPLATE, values)
    preamble, blocks = _split_agents_sections(filled)
    anchor = "模块链以仓库里的模块目录为准。"
    if anchor not in blocks.get("项目概览与目录", ""):
        raise PrepareRejected("AGENTS 模板缺少模块链说明")
    overview = blocks["项目概览与目录"].replace(
        anchor,
        anchor + "\n模块链：\n" + facts.module_chain.strip() + "\n",
        1,
    )
    commands = _command_section(
        blocks.get("命令与分支", ""), facts.command_rows, WINDOWS_START_NOTE
    )
    checkout = "## 检出与提交\n\n" + (multi if facts.children else single)
    boundaries = _substitute_slots(
        facts.boundaries.strip(),
        {"库名": facts.database_name},
    )
    revision = "## 修订记录" + init_revision(facts.version, facts.today).rstrip()
    elements = [
        blocks.get("版本与优先级", ""),
        blocks.get("工作区与仓库边界", ""),
        overview,
        commands,
        checkout,
        facts.package_map.strip(),
        facts.reading.strip(),
        facts.redlines.strip(),
        facts.completion.strip(),
        boundaries,
        revision,
    ]
    if any(not element for element in elements):
        raise PrepareRejected("AGENTS 骨架缺少章节正文")
    return preamble + "\n\n" + "\n\n".join(elements) + "\n"


def render_scaffold_config(facts):
    required = (
        ("project_name", facts.project_name),
        ("dialect", facts.dialect),
        ("base_package", facts.base_package),
        ("group_id", facts.group_id),
        ("backend_dir", facts.backend_dir),
        ("frontend_dir", facts.frontend_dir),
    )
    missing = [
        name
        for name, value in required
        if not str(value).strip() or str(value).strip() == "无"
    ]
    if not facts.module_list:
        missing.append("module_list")
    if missing:
        raise PrepareRejected("缺少项目事实：" + ",".join(missing))
    context = _boot_context_text(
        facts.dialect,
        facts.project_name,
        facts.backend_dir,
        facts.frontend_dir,
        facts.group_id,
        "、".join(facts.module_list),
        facts.base_package,
    )
    text = _substitute_slots(
        OPENSPEC_TEMPLATE,
        {"名": facts.project_name, "scope": facts.ancestor_scope},
    )
    marker = "  <!-- project-context -->"
    if marker not in text:
        raise PrepareRejected("OpenSpec 模板缺少 project-context 标记")
    block = "\n".join(
        ("  " + line) if line else ""
        for line in context.rstrip("\n").splitlines()
    )
    text = text.replace(marker, block, 1)
    errors, missing_keys = check_openspec_config(
        text,
        base_package=facts.base_package,
        backend=facts.backend_dir,
        frontend=facts.frontend_dir,
        modules=list(facts.module_list),
    )
    if errors or missing_keys:
        details = []
        if errors:
            details.append("结构错误：" + ",".join(errors))
        if missing_keys:
            details.append("缺键：" + ",".join(missing_keys))
        raise PrepareRejected("config 校验失败：" + "；".join(details))
    return with_newline(text)


def show_text(text):
    if text is None:
        return "无"
    return text.rstrip("\n")


def fact_block(workspace, project, existing, children, database_name):
    boot = boot_enabled(project)
    single, multi = section5_bodies()
    facts, extra_install, development_branch = _observe_scaffold(
        workspace,
        project,
        existing,
        children,
        database_name,
        boot=boot,
        include_boot=False,
    )
    if facts.database_name:
        database_line = f"{brace('库名')}：{facts.database_name}"
    else:
        database_line = f"{brace('库名')} 无值"
    lines = [
        f"{brace('线名')}：{facts.project_name}",
        f"{brace('子仓目录')}：" + ("、".join(facts.children) if facts.children else "无"),
        f"子仓个数：{len(facts.children)}",
        f"{brace('只读目录')}：{facts.readonly}",
        f"{brace('项目一句话')}：{facts.project_sentence}",
        f"{brace('目录表')}：",
        facts.directory_table,
        f"{brace('分支公式')}：{code_span(facts.branch)}",
        f"{brace('测试所在分支')}：{code_span(facts.test_branch)}",
        f"{brace('祖先仓scope')}：{facts.ancestor_scope}",
        f"{brace('可执行模块')}：{facts.executable_module}",
        f"<修订日期>：{facts.today}",
        database_line,
        "第 5 节正文：",
        multi if facts.children else single,
        "命令：",
        "| 事项 | 命令 |",
        "|---|---|",
    ]
    lines.extend(f"| {name} | {command} |" for name, command in facts.command_rows)
    if extra_install:
        lines.append(f"安装脚本其余：{extra_install}")
    if facts.base_package:
        lines.append(f"java.basePackage：{facts.base_package}")
    if facts.group_id:
        lines.append(f"java.groupId：{facts.group_id}")
    if development_branch:
        lines.append(f"开发线：{development_branch}")
    reds = project_red_lines(existing)
    if reds:
        lines.append(f"{brace('项目红线')}：")
        lines.extend(reds)
    extras = extra_route_rows(existing)
    if extras:
        lines.append(f"{brace('额外阅读行')}：")
        lines.extend(extras)
    if planning_root_is_not_openspec(workspace):
        lines.append("不写 config")
    return "\n".join(lines)


def prepare(workspace, database_name=None):
    workspace = Path(workspace)
    if not workspace.is_dir():
        raise PrepareRejected(f"工作区不存在：{workspace}")
    database_name = blank_database(database_name)
    existing = read_if_file(workspace / "AGENTS.md")
    orphan = orphan_h3_message(existing)
    if orphan:
        raise PrepareRejected(orphan)
    project = load_project(workspace)
    boot = boot_enabled(project)
    children = child_repos(workspace)
    facts = fact_block(workspace, project, existing, children, database_name)
    template = AGENTS_TEMPLATE.rstrip() + "\n\n" + OPENSPEC_TEMPLATE.rstrip() + "\n"
    boot_note = "无\n"
    config_context = ""
    if boot:
        fragments = boot_fragments(dialect_of(project), version_of(existing) or "v1.0.0")
        template = template.rstrip() + "\n\n" + fragments
        boot_note = "见模板末尾\n"
        config_context = "config context：\n" + boot_config_context(workspace, project)
    config_text = read_if_file(workspace / "openspec" / "config.yaml")
    head = (
        "<sections>\n"
        + "\n".join(section_titles(boot))
        + "\n</sections>\n"
        + "<template>\n"
        + template.rstrip()
        + "\n</template>\n"
    )
    tail = "<facts>\n" + facts + "\n</facts>\n" + config_context + "<boot>\n" + boot_note + "</boot>\n"
    existing_block = (
        "<existing>\nAGENTS.md：\n"
        + show_text(existing)
        + "\nopenspec/config.yaml：\n"
        + show_text(config_text)
        + "\n</existing>\n"
    )
    body = head + existing_block + tail
    if existing and len(body.encode("utf-8")) > PREPARE_BYTE_LIMIT:
        return segmented_materials(head, tail, existing, config_text)
    return body


def segmented_materials(head, tail, existing, config_text):
    prompt = (ROOT / "references" / "merge-prompt.md").read_text(encoding="utf-8").rstrip()
    blocks = []
    title = "（文件头）"
    current = []
    for line in existing.splitlines():
        if line.startswith("## "):
            blocks.append((title, "\n".join(current).strip()))
            title = line.strip()
            current = []
            continue
        current.append(line)
    blocks.append((title, "\n".join(current).strip()))
    pieces = []
    total = len(blocks)
    config_shown = show_text(config_text)
    for index, (heading, chunk) in enumerate(blocks, 1):
        pieces.append(
            f"分段边界：{index}/{total} {heading}\n"
            + head
            + "<existing>\nAGENTS.md 本段："
            + heading
            + "\n"
            + chunk
            + "\nopenspec/config.yaml：\n"
            + config_shown
            + "\n</existing>\n"
            + tail
            + "<rules>\n"
            + prompt
            + "\n</rules>\n"
        )
    return "".join(pieces)


def parse_model(text):
    if "<<<AGENTS>>>" not in text:
        return None, "校验失败：缺少 <<<AGENTS>>>"
    match = MODEL_RE.match(text)
    if not match:
        return None, "校验失败：三段标记不完整，或三段之外有文字"
    return match.groupdict(), None


def slot_error(text):
    for name in SLOTS:
        if f"＜{name}＞" in text:
            return f"校验失败：槽位 <{name}> 出现第三种拼法"
        if re.search(rf"<\s+{re.escape(name)}\s*>", text) or re.search(rf"<{re.escape(name)}\s+>", text):
            return f"校验失败：槽位 <{name}> 出现第三种拼法"
    return None


def command_table_error(agents):
    lines = agents.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.strip() == "## 命令与分支":
            start = index + 1
            break
    if start is None:
        return "校验失败：第 4 节命令表的格子为空"
    rows = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and all(cell and set(cell) <= set("-:") for cell in cells):
            continue
        rows.append(cells)
    if len(rows) < 2:
        return "校验失败：第 4 节命令表的格子为空"
    for cells in rows[1:]:
        if not cells or any(cell == "" for cell in cells):
            return "校验失败：第 4 节命令表的格子为空"
    return None


def validate_agents(agents, config, workspace, existing, boot, database_name):
    got = h2_lines(agents)
    want = section_titles(boot)
    if got != want:
        return "校验失败：二级标题与节清单不一致。期望 " + "、".join(want) + "。实际 " + ("、".join(got) if got else "（无）")
    counts = {}
    for line in agents.splitlines():
        stripped = line.strip()
        if not stripped.startswith("- `RED-"):
            continue
        rid = stripped.split("`", 2)[1]
        counts[rid] = counts.get(rid, 0) + 1
    dupes = [rid for rid, count in counts.items() if count > 1]
    if dupes:
        return "校验失败：" + "、".join(dupes) + " 重复"
    new_version = version_of(agents)
    old_version = version_of(existing)
    if new_version is None:
        return "校验失败：缺少规范版本行"
    if old_version and new_version != old_version:
        return f"校验失败：规范版本必须与已有文件相同（已有 {old_version}，输出 {new_version}）"
    if not old_version and new_version != "v1.0.0":
        return f"校验失败：没有已有版本时规范版本必须是 v1.0.0（输出 {new_version}）"
    leftover = fill_slot_error(agents) or fill_slot_error(config)
    if leftover:
        return leftover
    overview = section_body(agents, "## 项目概览与目录")
    for line in overview.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if usable_sentence(stripped) is None:
            return "校验失败：项目一句话不能为无"
        break
    if planning_root_is_not_openspec(workspace) and config.strip() != "无":
        return "校验失败：不写 config 时 CONFIG 只能是无"
    count = len(child_repos(workspace))
    if count == 0:
        if "RED-CO-03" in agents:
            return "校验失败：子仓个数为 0 时不得含 RED-CO-03"
    else:
        for index in range(1, 6):
            if agents.count(f"RED-CO-0{index}") != 1:
                return "校验失败：子仓个数大于 0 时必须含 RED-CO-01 至 RED-CO-05 各一次"
    bad_slot = slot_error(agents) or slot_error(config)
    if bad_slot:
        return bad_slot
    if boot:
        if database_name:
            if brace("库名") in agents or "<库名>" in agents or database_name not in agents:
                return "校验失败：${库名} 必须替换为传入的库名"
        elif brace("库名") not in agents and "<库名>" not in agents:
            return "校验失败：未传入库名时必须保留 ${库名}"
    for line in agents.splitlines():
        if not line.startswith("分支公式："):
            continue
        bare = [token for token in re.findall(r"<([^<>]+)>", line) if token not in SLOTS]
        if bare:
            return "校验失败：分支公式里的占位必须写成 ${...}"
    if brace("目录表") not in agents and "<目录表>" not in agents and "## 项目概览与目录" in agents:
        overview = section_body(agents, "## 项目概览与目录")
        if "| 目录 |" not in overview or "| 用途 |" not in overview or "| 可写或只读 |" not in overview:
            return "校验失败：目录必须是三列表"
    if database_name:
        revision = section_body(agents, "## 修订记录")
        data_rows = [
            line for line in revision.splitlines()
            if line.startswith("|") and "版本" not in line and "---" not in line
        ]
        if data_rows != [f"| {version_of(agents)} | {datetime.date.today().isoformat()} | 由 f-boot-init 生成 |"]:
            return "校验失败：传入库名时修订记录只能有一行，说明为由 f-boot-init 生成"
    table_error = command_table_error(agents)
    if table_error:
        return table_error
    return command_script_error(agents, workspace, boot)


FILL_SLOTS = (
    "项目一句话",
    "线名",
    "子仓目录",
    "只读目录",
    "目录表",
    "分支公式",
    "测试所在分支",
    "祖先仓scope",
    "规范版本",
    "修订日期",
    "项目红线",
    "额外阅读行",
)


def fill_slot_error(text):
    for name in FILL_SLOTS:
        if brace(name) in text or f"<{name}>" in text:
            return f"校验失败：{name} 仍是槽"
    return None


def command_rows_of(agents):
    lines = agents.splitlines()
    start = next((index for index, line in enumerate(lines) if line.strip() == "## 命令与分支"), None)
    if start is None:
        return []
    rows = []
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and all(cell and set(cell) <= set("-:") for cell in cells):
            continue
        rows.append(cells)
    return rows[1:]


def path_token_error(token, workspace, boot):
    raw = token.strip("`").strip("，。；")
    if not raw or raw == "无":
        return None
    if ntpath.isabs(raw) or re.match(r"^[A-Za-z]:", raw) or raw.startswith(("\\\\", "//")):
        return "校验失败：安装路径越出工作区"
    if not ("/" in raw or raw.endswith((".sh", ".py", ".ps1", ".bat", ".cmd"))):
        return None
    normalized = posixpath.normpath(raw.replace("\\", "/"))
    if posixpath.isabs(normalized) or normalized == ".." or normalized.startswith("../"):
        return "校验失败：安装路径越出工作区"
    first = normalized.split("/", 1)[0]
    if first == "reference":
        return "校验失败：安装路径不得位于 reference"
    if boot and "${os}" in raw:
        allowed = {
            "scripts/runtime/${os}/start-all.sh",
            "scripts/runtime/${os}/start-all.ps1",
        }
        if normalized not in allowed:
            return (
                "校验失败：${os} 路径只能是 scripts/runtime/${os}/start-all.sh"
                " 或 scripts/runtime/${os}/start-all.ps1"
            )
        if not _has_runtime_start(workspace):
            return "校验失败：缺少 runtime 启动脚本"
        return None
    if not (Path(workspace) / normalized).is_file():
        return "校验失败：安装路径不存在"
    return None


def command_script_error(agents, workspace, boot):
    workspace = Path(workspace)
    for line in agents.splitlines():
        if line.startswith("安装脚本其余："):
            for token in line.split("：", 1)[1].replace("`", "").replace("、", " ").split():
                problem = path_token_error(token, workspace, boot)
                if problem:
                    return problem
    for cells in command_rows_of(agents):
        command = cells[-1]
        if command == "无":
            continue
        for token in command.replace("`", "").split():
            problem = path_token_error(token, workspace, boot)
            if problem:
                return problem
        match = re.search(r"在 (\S+) 执行 (pnpm|npm|yarn) (.+)$", command)
        if not match:
            continue
        where, tool, rest = match.group(1), match.group(2), match.group(3).strip()
        if rest == "install" or rest.startswith("install "):
            continue
        parts = rest.split()
        if tool == "npm" and parts and parts[0] == "run":
            parts = parts[1:]
        if not parts:
            return "校验失败：构建脚本无法识别"
        script = parts[0]
        directory = workspace if where == "工作区根" else workspace / where
        package = directory / "package.json"
        scripts = {}
        if package.is_file():
            data = json.loads(package.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("scripts"), dict):
                scripts = data["scripts"]
        if script not in scripts:
            return f"校验失败：构建脚本 {script} 不存在"
    return None


def deleted_lines(old, new):
    if not old:
        return []
    kept = {line.strip() for line in new.splitlines() if line.strip()}
    missing = []
    for index, line in enumerate(old.splitlines(), 1):
        stripped = line.strip()
        if stripped and stripped not in kept:
            missing.append((index, stripped))
    return missing


def write_report(old, new):
    old_h2 = h2_lines(old or "")
    new_h2 = h2_lines(new)
    old_count = 0 if not old else len(old.splitlines())
    print("旧二级标题：" + ("、".join(old_h2) if old_h2 else "（无）"))
    print("新二级标题：" + ("、".join(new_h2) if new_h2 else "（无）"))
    print(f"行数差：{len(new.splitlines()) - old_count}")
    missing = deleted_lines(old, new)
    if not missing:
        print("删除位置：无")
        return
    for index, text in missing:
        print(f"删除位置：{index}：{text}")


def atomic_write(path, text):
    path = Path(path)
    payload = text if text.endswith("\n") else text + "\n"
    fd, name = tempfile.mkstemp(prefix="." + path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
        os.replace(name, path)
    except Exception:
        try:
            os.unlink(name)
        except OSError:
            pass
        raise


def apply(workspace, model_text, database_name=None):
    workspace = Path(workspace)
    if not workspace.is_dir():
        print(f"校验失败：工作区不存在：{workspace}")
        return 2
    database_name = blank_database(database_name)
    parsed, error = parse_model(model_text)
    if error:
        print(error)
        return 2
    existing = read_if_file(workspace / "AGENTS.md")
    project = load_project(workspace)
    boot = boot_enabled(project)
    agents = normalize_agents(parsed["agents"], database_name)
    config = parsed["config"] if parsed["config"].strip() == "无" else to_braces(parsed["config"])
    error = validate_agents(agents, config, workspace, existing, boot, database_name)
    if error:
        print(error)
        return 2
    write_report(existing, agents)
    atomic_write(workspace / "AGENTS.md", agents)
    if config.strip() != "无" and (workspace / "openspec").is_dir():
        atomic_write(workspace / "openspec" / "config.yaml", config)
    return 0


def _missing_scaffold_facts(facts):
    missing = []
    for name in (
        "project_name",
        "dialect",
        "base_package",
        "group_id",
        "backend_dir",
        "frontend_dir",
        "branch",
        "test_branch",
        "ancestor_scope",
        "database_name",
        "executable_module",
    ):
        value = getattr(facts, name)
        text = "" if value is None else str(value).strip()
        if not text or text == "无":
            missing.append(name)
    if not facts.module_list:
        missing.append("module_list")
    return missing


def _scaffold_slot_error(text):
    if brace("库名") in text or "<库名>" in text:
        return "校验失败：${库名} 仍是槽"
    return None


def _write_scaffold_files(workspace, agents_text, config_text):
    agents_path = Path(workspace) / "AGENTS.md"
    config_path = Path(workspace) / "openspec" / "config.yaml"
    entries = ((agents_path, agents_text), (config_path, config_text))
    originals = {path: path.read_bytes() for path, _ in entries}
    prepared = []
    replaced = []
    try:
        for path, text in entries:
            payload = text if text.endswith("\n") else text + "\n"
            fd, name = tempfile.mkstemp(prefix="." + path.name + ".", dir=str(path.parent))
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    handle.write(payload)
            except Exception:
                try:
                    os.unlink(name)
                except OSError:
                    pass
                raise
            prepared.append((path, name))
        for path, name in prepared:
            os.replace(name, path)
            replaced.append(path)
    except Exception:
        for _, name in prepared:
            try:
                os.unlink(name)
            except OSError:
                pass
        for path in reversed(replaced):
            try:
                path.write_bytes(originals[path])
            except OSError:
                pass
        raise


def scaffold(workspace, database_name):
    workspace = Path(workspace)
    if not workspace.is_dir():
        print(f"校验失败：工作区不存在：{workspace}")
        return 1
    database_name = blank_database(database_name)
    if not database_name:
        print("缺少项目事实：database_name 必须非空")
        return 1
    try:
        project = load_project(workspace)
    except Exception as exc:
        print(f"校验失败：project.yaml 无法解析：{exc}")
        return 1
    if not boot_enabled(project):
        print("校验失败：不是 Boot 工作区：project.yaml 缺失、dialect 无效或缺少规则边界")
        return 1
    try:
        templates = (
            (workspace / "AGENTS.md", (ROOT / "references" / "AGENTS.md").read_bytes()),
            (
                workspace / "openspec" / "config.yaml",
                (ROOT / "references" / "openspec.yaml").read_bytes(),
            ),
        )
    except OSError as exc:
        print(f"校验失败：原始模板不可读：{exc}")
        return 1
    existing_agents = ""
    for path, expected in templates:
        if path.is_symlink() or not path.is_file():
            print(
                "目标不是原始模板：缺失或为符号链接；"
                "先由 f-workspace-git 写出原始模板，不覆盖"
            )
            return 3
        try:
            actual = path.read_bytes()
        except OSError:
            actual = None
        if actual != expected:
            print("目标不是原始模板；先由 f-workspace-git 写出原始模板，不覆盖")
            return 3
        if path.name == "AGENTS.md":
            existing_agents = actual.decode("utf-8")
    try:
        facts = collect_scaffold_facts(workspace, database_name)
        missing = _missing_scaffold_facts(facts)
        if missing:
            raise PrepareRejected("缺少项目事实：" + ",".join(missing))
        agents_text = render_scaffold_agents(facts)
        config_text = render_scaffold_config(facts)
        error = validate_agents(
            agents_text, config_text, workspace, existing_agents, True, database_name
        )
        if error:
            raise PrepareRejected(error)
        slot_problem = _scaffold_slot_error(agents_text) or _scaffold_slot_error(config_text)
        if slot_problem:
            raise PrepareRejected(slot_problem)
        errors, missing_keys = check_openspec_config(
            config_text,
            base_package=facts.base_package,
            backend=facts.backend_dir,
            frontend=facts.frontend_dir,
            modules=list(facts.module_list),
        )
        if errors or missing_keys:
            details = []
            if errors:
                details.append("结构错误：" + ",".join(errors))
            if missing_keys:
                details.append("缺键：" + ",".join(missing_keys))
            raise PrepareRejected("config 校验失败：" + "；".join(details))
    except PrepareRejected as exc:
        print(exc.message)
        return 1
    except Exception as exc:
        print(f"校验失败：骨架渲染失败：{exc}")
        return 1
    try:
        _write_scaffold_files(workspace, agents_text, config_text)
    except Exception as exc:
        print(f"校验失败：骨架写入失败：{exc}")
        return 1
    print(
        f"骨架已生成：{facts.project_name}（{facts.dialect}），"
        "AGENTS.md、openspec/config.yaml 已写入"
    )
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--scaffold", action="store_true")
    parser.add_argument("--database-name", default=None)
    args = parser.parse_args()
    given = Path(args.workspace)
    if args.prepare and args.apply:
        print("校验失败：--prepare 与 --apply 不能同时使用")
        return 2
    if args.scaffold and (args.prepare or args.apply):
        print("校验失败：--scaffold 不能与 --prepare 或 --apply 同时使用")
        return 2
    if not given.is_dir() and not args.scaffold:
        print(f"workspace not found: {given}", file=sys.stderr)
        return 2
    workspace = given.resolve()
    if args.scaffold:
        return scaffold(workspace, args.database_name)
    if args.prepare:
        try:
            text = prepare(workspace, database_name=args.database_name)
        except PrepareRejected as exc:
            print(exc.message)
            return 2
        sys.stdout.write(text if text.endswith("\n") else text + "\n")
        return 0
    if args.apply:
        return apply(workspace, sys.stdin.read(), database_name=args.database_name)

    agents_text = read_if_file(workspace / "AGENTS.md")
    config_text = read_if_file(workspace / "openspec" / "config.yaml")
    forbid_config = planning_root_is_not_openspec(workspace)
    would, kept = agents_additions(agents_text)
    if config_text is None:
        if not forbid_config:
            would.extend(config_additions(None))
    else:
        would.extend(config_additions(config_text))
    if not would and not kept:
        print("unchanged")
    else:
        for item in would:
            print(f"would-add: {item}")
        for rid in kept:
            print(f"keep-local: {rid}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
