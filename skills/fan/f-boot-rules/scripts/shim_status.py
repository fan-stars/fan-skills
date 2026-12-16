#!/usr/bin/env python3
"""只读盘点本地旧入口引用；远端机器状态由其 roster 同步流程管理。"""

from pathlib import Path

TEXT_SUFFIXES = {".md", ".py", ".yaml", ".yml", ".json"}


def classify_callers(root, legacy_name):
    root = Path(root)
    active = []
    ignored = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        rel = path.relative_to(root).as_posix()
        if legacy_name not in path.read_text(encoding="utf-8", errors="ignore"):
            continue
        if "archive" in rel.split("/"):
            ignored.append(rel)
        else:
            active.append(rel)
    return {"active": active, "ignored": ignored}
