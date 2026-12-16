#!/usr/bin/env python3
"""按需补充工作区 AGENTS.md 与 openspec/config.yaml。默认只打印，--apply 才写。"""

import argparse
import datetime
import re
import sys
from pathlib import Path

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


def checkout_section():
    start = AGENTS_TEMPLATE.index("## 检出与提交\n")
    end = AGENTS_TEMPLATE.index("\n## 项目概览与目录", start)
    return AGENTS_TEMPLATE[start:end].rstrip() + "\n"


def list_item(line):
    text = line.strip()
    if text.startswith("- "):
        text = text[2:].strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        text = text[1:-1]
    return text


def block_from(template, first, last):
    lines = template.splitlines()
    start = next(index for index, line in enumerate(lines) if first in line)
    end = next(index for index, line in enumerate(lines) if last in line)
    return [lines[index].strip() for index in range(start, end + 1)]


CHECKOUT_SECTION = checkout_section()
ROUTE_ROW = next(
    line.strip()
    for line in AGENTS_TEMPLATE.splitlines()
    if line.strip().startswith("|") and "f-workspace-git" in line
)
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
    path = workspace / "AGENTS.md"
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    if "规划根不是" in text and "openspec/config.yaml" in text:
        return True
    uses_spec = "`spec/`" in text and ("规范提案" in text or "spec/changes/" in text)
    return uses_spec and "openspec/config.yaml" not in text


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


def route_needs_row(text):
    in_section = False
    found = False
    for line in text.splitlines():
        if line.startswith("## ") and "阅读路由" in line:
            in_section = True
            found = False
            continue
        if in_section and line.startswith("## "):
            break
        if not in_section or not line.startswith("|"):
            continue
        found = True
        if "f-workspace-git" in line or "f-workspace-checkout" in line:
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


def bump_lines(lines, old, new):
    today = datetime.date.today().isoformat()
    replaced = False
    seen_heading = False
    updated = []
    for line in lines:
        if line.startswith("## "):
            seen_heading = True
        if VERSION_LINE.match(line):
            updated.append(f"- 规范版本：{new}")
            continue
        if not seen_heading and not replaced and line.startswith("- 修订："):
            updated.append(f"- 修订：{today} 升至 {new}；追加检出与提交。")
            replaced = True
            continue
        if "已遵循" in line and old in line:
            updated.append(line.replace(old, new))
            continue
        updated.append(line)
    return updated


def insert_revision_row(lines, new):
    today = datetime.date.today().isoformat()
    row = f"| {new} | {today} | 追加检出与提交。 |"
    start = next(
        (index for index, line in enumerate(lines) if line.startswith("## ") and "修订记录" in line),
        None,
    )
    if start is None:
        return lines + ["", "## 修订记录", "", "| 版本 | 日期 | 说明 |", "|---|---|---|", row]
    last = None
    for index in range(start + 1, len(lines)):
        if lines[index].startswith("## "):
            break
        if lines[index].startswith("|"):
            last = index
    if last is None:
        return lines[: start + 1] + ["", "| 版本 | 日期 | 说明 |", "|---|---|---|", row] + lines[start + 1 :]
    return lines[: last + 1] + [row] + lines[last + 1 :]


def insert_route(lines):
    start = next(
        (index for index, line in enumerate(lines) if line.startswith("## ") and "阅读路由" in line),
        None,
    )
    if start is None:
        return lines
    last = None
    for index in range(start + 1, len(lines)):
        if lines[index].startswith("## "):
            break
        if lines[index].startswith("|"):
            if "f-workspace-git" in lines[index] or "f-workspace-checkout" in lines[index]:
                return lines
            last = index
        elif last is not None and lines[index].strip():
            break
    if last is None:
        return lines
    return lines[: last + 1] + [ROUTE_ROW] + lines[last + 1 :]


def append_checkout(lines):
    section = CHECKOUT_SECTION.rstrip("\n").split("\n")
    if lines and lines[-1] != "":
        lines = lines + [""]
    return lines + section


def render_agents(text):
    append_section = "RED-CO-01" not in text
    add_route = route_needs_row(text)
    if not append_section and not add_route:
        return text
    lines = text.splitlines()
    if append_section:
        pair = version_pair(text)
        if pair:
            lines = bump_lines(lines, pair[0], pair[1])
            lines = insert_revision_row(lines, pair[1])
    if add_route:
        lines = insert_route(lines)
    if append_section:
        lines = append_checkout(lines)
    return with_newline("\n".join(lines))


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
    prefix = " " * indent + "- "
    if ": " in item or "#" in item:
        return prefix + "'" + item.replace("'", "''") + "'"
    return prefix + item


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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    given = Path(args.workspace)
    if not given.exists():
        print(f"workspace not found: {given}", file=sys.stderr)
        return 2
    workspace = find_workspace(given)
    agents_path = workspace / "AGENTS.md"
    config_path = workspace / "openspec" / "config.yaml"
    agents_text = read_if_file(agents_path)
    config_text = read_if_file(config_path)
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

    if not args.apply:
        return 0
    if agents_text is None:
        agents_path.write_text(AGENTS_TEMPLATE, encoding="utf-8")
    else:
        updated = render_agents(agents_text)
        if updated != agents_text:
            agents_path.write_text(updated, encoding="utf-8")
    if config_text is None:
        if not forbid_config:
            config_path.parent.mkdir(parents=True, exist_ok=True)
            config_path.write_text(OPENSPEC_TEMPLATE, encoding="utf-8")
    else:
        updated = render_config(config_text)
        if updated != config_text:
            config_path.write_text(updated, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
