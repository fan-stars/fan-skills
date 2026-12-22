#!/usr/bin/env python3
"""解析技能 frontmatter requires 的传递闭包。不读取项目配置，不加载规则正文。"""

import argparse
import json
from pathlib import Path

import yaml

COMPOSITION = (
    "f-workspace-git",
    "f-workspace-rules",
    "f-boot-core",
    "f-boot-java",
    "f-boot-vue3",
    "f-boot-git",
    "f-boot-format",
    "f-boot-spec",
    "f-boot-rules",
    "f-boot-init",
)

WRITE_ACTIONS = {
    "write",
    "add",
    "commit",
    "switch",
    "worktree-add",
    "rules-sync",
    "git-write",
}

REASON_CODE = {
    "missing": "missing_dependency",
    "unknown": "unknown_dependency",
    "cyclic": "cyclic_dependency",
    "incompatible": "incompatible_dependency",
}


def catalog_names(skills_root):
    names = set(COMPOSITION)
    current = Path(skills_root).resolve()
    for candidate in (current, *current.parents):
        path = candidate / "skills-catalog.json"
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        skills = data.get("skills") or {}
        if isinstance(skills, dict):
            names.update(skills)
        break
    return names


def parse_frontmatter(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}
    data = yaml.safe_load(text[4:end])
    return data if isinstance(data, dict) else {}


def parse_requires(data):
    raw = data.get("requires") or []
    if not isinstance(raw, list):
        return []
    items = []
    for item in raw:
        if isinstance(item, str):
            items.append({"name": item, "version": None})
        elif isinstance(item, dict) and isinstance(item.get("name"), str):
            version = item.get("version")
            items.append(
                {
                    "name": item["name"],
                    "version": None if version is None else str(version),
                }
            )
    return items


def _load(skills_root, name):
    path = Path(skills_root) / name / "SKILL.md"
    if not path.is_file():
        return None
    data = parse_frontmatter(path)
    if data.get("name") != name:
        return None
    return data


def is_known_skill(skills_root, name, catalog):
    if name in catalog:
        return True
    path = Path(skills_root) / name / "SKILL.md"
    if not path.is_file():
        return False
    return parse_frontmatter(path).get("name") == name


def _append(problems, item):
    if item not in problems:
        problems.append(item)


def resolve_entry(entry, skills_root, action="write"):
    skills_root = Path(skills_root)
    catalog = catalog_names(skills_root)
    problems = []
    ordered = []
    seen = set()
    visiting = []

    def visit(name, required_version=None):
        if not is_known_skill(skills_root, name, catalog):
            _append(problems, {"name": name, "reason": "unknown"})
            return
        data = _load(skills_root, name)
        if data is None:
            _append(problems, {"name": name, "reason": "missing"})
            return
        if required_version is not None and str(data.get("version")) != str(required_version):
            _append(
                problems,
                {
                    "name": name,
                    "reason": "incompatible",
                    "expected": str(required_version),
                    "actual": None if data.get("version") is None else str(data.get("version")),
                },
            )
            return
        if name in visiting:
            _append(
                problems,
                {
                    "name": name,
                    "reason": "cyclic",
                    "cycle": visiting[visiting.index(name) :] + [name],
                },
            )
            return
        if name in seen:
            return
        visiting.append(name)
        seen.add(name)
        ordered.append(name)
        for req in parse_requires(data):
            visit(req["name"], req["version"])
        visiting.pop()

    visit(entry)
    ok = not problems
    if not ok:
        ordered = []
    reason = None
    if problems:
        kinds = {item["reason"] for item in problems}
        reason = REASON_CODE[kinds.pop()] if len(kinds) == 1 else "unresolved_dependencies"
    return {
        "ok": ok,
        "entry": entry,
        "action": action,
        "resolved_skills": ordered,
        "excluded_skills": sorted(set(COMPOSITION) - set(ordered)),
        "problems": problems,
        "reason_code": reason,
        "blocked_action": action if problems and action in WRITE_ACTIONS else None,
        "read_only_continues": bool(problems),
    }


KIND_ENTRY = {
    "java": "f-boot-java",
    "vue": "f-boot-vue3",
    "git": "f-boot-git",
    "format": "f-boot-format",
    "spec": "f-boot-spec",
    "rules": "f-boot-rules",
    "init": "f-boot-init",
}


def route(request, skills_root, action="write"):
    files = request.get("files") or []
    mentions = {str(item).lower() for item in (request.get("mentions") or [])}
    kind = str(request.get("kind") or "").strip().lower()
    if kind == "codegen" or "codegen" in mentions:
        result = resolve_entry("f-boot-java", skills_root, action=action)
        result["scenario"] = "CWBS-C-008"
        result["codegen_reference"] = "f-boot-java/references/codegen.md"
        return result
    if kind in KIND_ENTRY:
        return resolve_entry(KIND_ENTRY[kind], skills_root, action=action)
    vue_only = bool(files) and all(str(item).endswith(".vue") for item in files)
    vue_only = vue_only and mentions.isdisjoint({"java", "init", "migration"})
    if vue_only:
        result = resolve_entry("f-boot-vue3", skills_root, action=action)
        result["scenario"] = "CWBS-C-001"
        return result
    java_only = bool(files) and all(str(item).endswith(".java") for item in files)
    if java_only and mentions.isdisjoint({"vue", "init", "migration"}):
        return resolve_entry("f-boot-java", skills_root, action=action)
    if request.get("entry"):
        return resolve_entry(request["entry"], skills_root, action=action)
    return {
        "ok": False,
        "entry": None,
        "action": action,
        "resolved_skills": [],
        "excluded_skills": sorted(COMPOSITION),
        "problems": [{"name": None, "reason": "unknown"}],
        "reason_code": "unknown_route",
        "blocked_action": action if action in WRITE_ACTIONS else None,
        "read_only_continues": True,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="解析技能 requires 闭包")
    parser.add_argument("--skills-root", required=True)
    parser.add_argument("--entry")
    parser.add_argument("--action", default="write")
    parser.add_argument("--files", nargs="*")
    parser.add_argument("--mentions", nargs="*")
    args = parser.parse_args(argv)
    root = Path(args.skills_root)
    if args.files is not None or args.mentions is not None:
        result = route(
            {"files": args.files or [], "mentions": args.mentions or [], "entry": args.entry},
            root,
            action=args.action,
        )
    else:
        result = resolve_entry(args.entry, root, action=args.action)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
