#!/usr/bin/env python3
"""只读检查工作区 .fan-skills/f-fan-base/profile.yaml 与 local.md。

用法：check-profile.py <profile.yaml> [--agents AGENTS.md] [--redlines redlines.md]
退出码：0 通过；1 有违规（每条违规打印一行）。
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

try:
    import yaml  # PyYAML 优先，与 f-skills-catalog/scripts/sync.py 同策略
except ImportError:  # 兜底：降级为极简 key: value 解析，仅覆盖本仓 profile 形状
    yaml = None

REQUIRED = {
    "paths": ["backendRoot", "frontendRoot", "referenceRoot", "sqlReadme", "fmtDir"],
    "java": ["basePackage", "groupId"],
    "vue3": ["catalogFile"],
    "git": ["commit", "branches"],
}
FORBIDDEN_KEYS = {"errorCode", "nextNumber"}
SECRET_LITERALS = ("SECRET", "TOKEN", "PASSWORD", "AKIA", "ghp_", "github_pat_")
SAFE_VALUE_RE = re.compile(r"^type\([a-z-]+\): .+$|^(release/)?[a-z0-9/_.<>-]+$")
HEX_RE = re.compile(r"^[0-9a-f]{32,}$")
B64_RE = re.compile(r"^[A-Za-z0-9+/]{32,}={0,2}$")
RED_RE = re.compile(r"RED-[A-Z]+-\d+")
TIGHTEN_RE = re.compile(r"加严：\s*(RED-[A-Z]+-\d+)")
ALLOWED_OPS = {"merge", "pull", "rebase", "fast-forward"}


def agents_redline_ids(lines: list[str]) -> list[str]:
    return [m.group(1) for ln in lines if ln.startswith("- `RED-") for m in [re.match(r"- `(RED-[A-Z]+-\d+)`", ln)] if m]


def parse_range(text: str) -> tuple[tuple[int, ...], tuple[int, ...]] | None:
    m = re.search(r"版本区间：`>=\s*([\d.]+)\s*<\s*([\d.]+)`", text)
    if not m:
        return None
    return (
        tuple(int(x) for x in m.group(1).split(".")),
        tuple(int(x) for x in m.group(2).split(".")),
    )


def load_yaml(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if yaml is not None:
        return yaml.safe_load(text) or {}
    data: dict = {}
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip() or line.startswith((" ", "\t", "-")):
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            data[key.strip()] = value.strip()
    return data


def flatten(obj, prefix="") -> list[tuple[str, object]]:
    if isinstance(obj, dict):
        out = []
        for k, v in obj.items():
            out.extend(flatten(v, f"{prefix}.{k}" if prefix else str(k)))
        return out
    if isinstance(obj, list):
        out = []
        for i, v in enumerate(obj):
            out.extend(flatten(v, f"{prefix}[{i}]"))
        return out
    return [(prefix, obj)]


def looks_like_secret(value: str) -> bool:
    upper = value.upper()
    if any(lit.upper() in upper for lit in SECRET_LITERALS):
        return True
    stripped = value.strip()
    if SAFE_VALUE_RE.match(stripped):
        return False
    if HEX_RE.match(stripped):
        return True
    if B64_RE.match(stripped) and re.search(r"[a-z]", stripped) and re.search(r"[A-Z]", stripped):
        return True
    return False


def check(profile_path: Path, agents_path: Path | None, redlines_path: Path | None) -> list[str]:
    errors: list[str] = []
    if not profile_path.is_file():
        return [f"缺少 profile：{profile_path}"]
    data = load_yaml(profile_path)

    if data.get("version") != 1:
        errors.append(f"version 必须为 1，实际 {data.get('version')!r}")

    for section, keys in REQUIRED.items():
        block = data.get(section)
        if not isinstance(block, dict):
            errors.append(f"缺少必填节：{section}")
            continue
        for key in keys:
            if key not in block:
                errors.append(f"缺少必填键：{section}.{key}")

    for path, value in flatten(data):
        segments = [re.sub(r"\[\d+\]$", "", s) for s in path.split(".")]
        if any(seg in FORBIDDEN_KEYS for seg in segments):
            errors.append(f"禁止键：{path}")
        if isinstance(value, str):
            if value.startswith(("/", "~")) or ".." in value or re.match(r"^[A-Za-z]:", value):
                errors.append(f"路径形态非法：{path} = {value}")
            if looks_like_secret(value):
                errors.append(f"疑似口令或令牌：{path}")

    merges = (data.get("git") or {}).get("merges") or {}
    for group in ("allow", "deny"):
        for i, entry in enumerate(merges.get(group) or []):
            for op in entry.get("ops") or ["merge"]:
                if op not in ALLOWED_OPS:
                    errors.append(f"merges.{group}[{i}] 的 ops 非法：{op}")
            if "where" in entry and not isinstance(entry["where"], str):
                errors.append(f"merges.{group}[{i}] 的 where 必须是字符串")

    for op in (data.get("git") or {}).get("forbiddenOps") or []:
        if op not in ALLOWED_OPS:
            errors.append(f"git.forbiddenOps 取值非法：{op}")

    local_rules = data.get("localRules")
    if local_rules:
        local_path = profile_path.parent / str(local_rules)
        if not local_path.is_file():
            errors.append(f"localRules 指向的文件不存在：{local_rules}")
        else:
            registered: set[str] = set()
            if agents_path and agents_path.is_file():
                registered = set(RED_RE.findall(agents_path.read_text(encoding="utf-8")))
            for lineno, line in enumerate(local_path.read_text(encoding="utf-8").splitlines(), 1):
                if any(lit.upper() in line.upper() for lit in SECRET_LITERALS):
                    errors.append(f"local.md 第 {lineno} 行疑似口令或令牌")
                if not line.lstrip().startswith(("-", "*")):
                    continue
                for rid in RED_RE.findall(line):
                    if rid not in registered:
                        errors.append(f"local.md 第 {lineno} 行引用了未登记的编号：{rid}")
                if RED_RE.search(line) and not TIGHTEN_RE.search(line):
                    errors.append(f"local.md 第 {lineno} 行出现编号但未用「加严：」前缀")

    if redlines_path and redlines_path.is_file():
        rows = [
            ln for ln in redlines_path.read_text(encoding="utf-8").splitlines()
            if ln.startswith("|") and RED_RE.search(ln)
        ]
        if agents_path and agents_path.is_file():
            agents_text = agents_path.read_text(encoding="utf-8")
            agents_lines = agents_text.splitlines()
            declared = parse_range(redlines_path.read_text(encoding="utf-8"))
            version = re.search(r"规范版本：v([\d.]+)", agents_text)
            if declared is None or version is None:
                errors.append("redlines.md 未声明版本区间或 AGENTS.md 未写规范版本")
            else:
                cur = tuple(int(x) for x in version.group(1).split("."))
                if not (declared[0] <= cur < declared[1]):
                    errors.append(f"redlines.md 版本区间不含 AGENTS.md v{version.group(1)}")
            table_ids = []
            for row in rows:
                cells = [c.strip() for c in row.strip().strip("|").split("|")]
                if len(cells) < 3:
                    continue
                rid, summary, digest = cells[0], cells[1], cells[2]
                table_ids.append(rid)
                if digest in ("（填入）", "", "-"):
                    errors.append(f"redlines.md 的 {rid} 未填 sha256")
                    continue
                sentence = next((ln for ln in agents_lines if ln.startswith(f"- `{rid}`")), None)
                if sentence is None:
                    errors.append(f"redlines.md 的 {rid} 在本仓 AGENTS.md 找不到")
                    continue
                if summary not in sentence.replace("`", ""):
                    errors.append(f"redlines.md 的 {rid} summary 与 AGENTS.md 不一致")
                actual = hashlib.sha256(sentence.strip().encode("utf-8")).hexdigest()
                if actual != digest:
                    errors.append(f"redlines.md 的 {rid} sha256 不匹配")
            missing = [r for r in agents_redline_ids(agents_lines) if r not in table_ids]
            extra = [r for r in table_ids if r not in agents_redline_ids(agents_lines)]
            if missing or extra:
                errors.append(f"redlines.md 的 id 集合与 AGENTS.md 不一致：缺 {missing}，多 {extra}")
    return errors


def main(argv: list[str]) -> int:
    args = [a for a in argv[1:] if not a.startswith("--")]
    opts = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in argv[1:] if a.startswith("--") and "=" in a}
    if not args:
        print("用法：check-profile.py <profile.yaml> [--agents=AGENTS.md] [--redlines=redlines.md]", file=sys.stderr)
        return 2
    profile_path = Path(args[0])
    agents_path = Path(opts["--agents"]) if "--agents" in opts else None
    if agents_path is None:
        candidate = profile_path.parent.parent.parent / "AGENTS.md"
        agents_path = candidate if candidate.is_file() else None
    redlines_path = Path(opts["--redlines"]) if "--redlines" in opts else None
    if redlines_path is None:
        candidate = profile_path.parent / "references" / "redlines.md"
        redlines_path = candidate if candidate.is_file() else None

    errors = check(profile_path, agents_path, redlines_path)
    for err in errors:
        print(err)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
