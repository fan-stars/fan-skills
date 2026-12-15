#!/usr/bin/env python3
"""比较生成器 JSON 与项目事实。冲突时不改写 JSON。"""

import json
from pathlib import Path

FIELDS = ("targetDirectory", "basePackage", "sqlReadme")


def check_codegen_gate(json_path, project_facts):
    path = Path(json_path)
    original = path.read_text(encoding="utf-8")
    data = json.loads(original)
    conflicts = [
        field
        for field in FIELDS
        if data.get(field) != project_facts.get(field)
    ]
    return {"ok": not conflicts, "conflicts": conflicts, "rewritten": False}
