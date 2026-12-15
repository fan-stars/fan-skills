#!/usr/bin/env python3
"""shim 退役判断与活动调用方分类。未 verified 时不删除 shim。"""

from pathlib import Path

TEXT_SUFFIXES = {".md", ".py", ".yaml", ".yml", ".json"}


def assess_retirement(machine_states):
    states = list(machine_states)
    if not states:
        state = "blocked"
    elif any(item == "offline" for item in states):
        state = "offline"
    elif any(item != "verified" for item in states):
        state = "blocked"
    else:
        state = "verified"
    allowed = state == "verified"
    return {
        "retire": allowed,
        "switch_shared_routes": allowed,
        "shim_retained": not allowed,
        "delete_paths": [],
        "state": state,
    }


def classify_callers(root, legacy_name):
    root = Path(root)
    active = []
    ignored = []
    shim_rel = f"skills/{legacy_name}/SKILL.md"
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="ignore")
        mentioned = legacy_name in text
        is_shim = rel == shim_rel or rel.endswith(f"/{legacy_name}/SKILL.md")
        is_archive = "archive" in rel.split("/")
        if is_shim or (mentioned and is_archive):
            ignored.append(rel)
        elif mentioned:
            active.append(rel)
    if (root / shim_rel).is_file() and shim_rel not in ignored:
        ignored.append(shim_rel)
    return {"active": active, "ignored": ignored}
