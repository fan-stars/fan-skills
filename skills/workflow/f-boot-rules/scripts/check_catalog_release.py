#!/usr/bin/env python3
"""只读检查十个组合入口、旧入口退役状态和 fan127 本机发布证据。"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

import yaml

CANONICAL = {
    "f-workspace-git": {"categories": ("fan", "workflow"), "requires": ()},
    "f-workspace-rules": {"categories": ("fan", "workflow"), "requires": ("f-workspace-git",)},
    "f-boot-core": {"categories": ("fan",), "requires": ("f-workspace-git",)},
    "f-boot-java": {"categories": ("fan", "java"), "requires": ("f-boot-core", "f-boot-git")},
    "f-boot-vue3": {"categories": ("fan", "web/vue"), "requires": ("f-boot-core", "f-boot-git")},
    "f-boot-git": {"categories": ("fan", "workflow"), "requires": ("f-boot-core", "f-workspace-git")},
    "f-boot-format": {"categories": ("fan",), "requires": ("f-boot-core", "f-workspace-git")},
    "f-boot-spec": {"categories": ("fan", "spec"), "requires": ("f-boot-core",)},
    "f-boot-rules": {"categories": ("fan", "workflow"), "requires": ("f-boot-core", "f-boot-spec", "f-workspace-rules")},
    "f-boot-init": {"categories": ("fan", "workflow"), "requires": ("f-boot-core", "f-boot-rules")},
}
RETIRED = ("f-workspace-checkout", "f-boot-backend", "f-boot-agents", "f-boot-workflow")
BLOCKING = {"offline", "blocked", "failed", "rollback_failed"}
TRANSIENT_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".venv"}
TRANSIENT_FILES = {".DS_Store"}
TRANSIENT_SUFFIXES = {".pyc", ".pyo"}
ITEM_KEYS = ("machineAlias", "releaseId", "skillName", "expectedContentHash", "installedContentHash", "entryCheck", "statusCheck", "verifiedAt", "state", "evidencePath")


def content_hash(skill_dir: Path) -> str:
    digest = hashlib.sha256()
    files = sorted(
        (path for path in skill_dir.rglob("*") if path.is_file()
         and not any(part in TRANSIENT_DIRS for part in path.relative_to(skill_dir).parts)
         and path.name not in TRANSIENT_FILES and path.suffix not in TRANSIENT_SUFFIXES),
        key=lambda path: unicodedata.normalize("NFC", path.relative_to(skill_dir).as_posix()),
    )
    for path in files:
        rel = unicodedata.normalize("NFC", path.relative_to(skill_dir).as_posix())
        data = path.read_bytes()
        if b"\0" not in data:
            data = data.replace(b"\r\n", b"\n")
        digest.update(rel.encode())
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
    return digest.hexdigest()


def parse_frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}
    data = yaml.safe_load(text[4:end])
    return data if isinstance(data, dict) else {}


def _problem(problems: list, code: str, name: str) -> None:
    problems.append({"code": code, "name": name})


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _machines_verified(machines: list) -> bool:
    current = [item for item in machines if item.get("alias") == "fan127"]
    return len(current) == 1 and current[0].get("state") == "verified"


def _projects_allow(projects: dict) -> bool:
    for name, phase in (("demo", "demo-migrated"), ("mcp", "mcp-migrated")):
        item = projects.get(name) or {}
        if item.get("phase") != phase or item.get("state") != "verified":
            return False
    return not any((item or {}).get("state") in BLOCKING for item in projects.values())


def _copy_project(item: dict) -> dict:
    return {key: item[key] for key in ("phase", "state", "runId") if key in item}


def _check_names(library: Path, catalog: dict, problems: list, hashes: dict) -> None:
    skills = catalog.get("skills") or {}
    categories = catalog.get("categories") or {}
    for name, expected in CANONICAL.items():
        source = library / ".agents/skills" / name
        skill_file = source / "SKILL.md"
        hashes[name] = content_hash(source) if skill_file.is_file() else None
        if hashes[name] is None:
            _problem(problems, "missing-source", name)
        meta = skills.get(name)
        if not isinstance(meta, dict):
            _problem(problems, "missing-catalog", name)
            continue
        actual = list(meta.get("categories") or [])
        if any(category not in categories for category in actual):
            _problem(problems, "unknown-category", name)
        if set(actual) != set(expected["categories"]):
            _problem(problems, "category-mismatch", name)
        if skill_file.is_file():
            requires = parse_frontmatter(skill_file).get("requires") or []
            if requires != list(expected["requires"]):
                _problem(problems, "requires-mismatch", name)
            if isinstance(requires, list) and any(item not in skills for item in requires if isinstance(item, str)):
                _problem(problems, "requires-not-cataloged", name)
        for category in expected["categories"]:
            if category not in categories:
                continue
            derived = library / "skills" / category / name
            if not (derived / "SKILL.md").is_file():
                _problem(problems, "missing-derived", name)
            elif hashes[name] is not None and content_hash(derived) != hashes[name]:
                _problem(problems, "derived-mismatch", name)


def _retired_state(library: Path, catalog: dict, roster: dict, problems: list) -> list:
    retained = []
    for name in RETIRED:
        source = library / ".agents/skills" / name
        present = False
        if source.exists() or source.is_symlink():
            _problem(problems, "retired-source-present", name)
            present = True
        if name in (catalog.get("skills") or {}):
            _problem(problems, "retired-catalog-present", name)
            present = True
        if any(path.exists() or path.is_symlink() for path in (library / "skills").rglob(name)):
            _problem(problems, "retired-derived-present", name)
            present = True
        if present:
            retained.append(name)
        entry = (roster.get("skills") or {}).get(name)
        aliases = list(entry.get("aliases") or []) if isinstance(entry, dict) else []
        if not isinstance(entry, dict) or entry.get("status") != "delete" or "mac-mini" not in aliases:
            _problem(problems, "retired-roster-incomplete", name)
            retained.append(name)
    return retained


def _roster_delta(roster: dict, hashes: dict) -> list:
    skills = roster.get("skills") or {}
    delta = []
    for name in CANONICAL:
        expected = hashes.get(name)
        if expected is None:
            continue
        entry = skills.get(name)
        if not isinstance(entry, dict):
            action, current = "add", None
        else:
            current = entry.get("contentHash")
            if entry.get("status") == "delete":
                action = "restore"
            elif current != expected:
                action = "update-hash"
            else:
                continue
        delta.append({"skillName": name, "action": action, "expectedContentHash": expected, "rosterContentHash": current})
    return delta


def _judge_skill(machine_state, detail, expected, checked_at):
    detail = detail or {}
    caller = detail.get("state")
    if machine_state == "offline":
        return "offline", None, "not-run", "not-run", None
    installed = detail.get("installedContentHash")
    entry = detail.get("entryCheck")
    status = detail.get("statusCheck") or "unchecked"
    kept = machine_state if machine_state in ("failed", "rollback_failed") else caller if caller in ("failed", "rollback_failed") else None
    if expected is not None and installed == expected and entry == "present" and kept is None:
        return "verified", installed, "present", status, checked_at
    if installed is not None and installed != expected:
        entry = "mismatch"
    elif entry not in ("missing", "mismatch", "conflict", "present"):
        entry = "missing"
    return kept or "blocked", installed, entry, status, None


def _items(machines, hashes, release_id, checked_at, evidence_path) -> list:
    items = []
    for machine in machines:
        observed = machine.get("skills") or {}
        for name in CANONICAL:
            state, installed, entry, status, verified_at = _judge_skill(machine.get("state"), observed.get(name), hashes.get(name), checked_at)
            items.append(dict(zip(ITEM_KEYS, (machine.get("alias"), release_id, name, hashes.get(name), installed, entry, status, verified_at, state, evidence_path))))
    return items


def _machine_stage(machine, skill_items, catalog_ok):
    caller = machine.get("state")
    skill_block = next((item["state"] for item in skill_items if item["state"] in ("failed", "rollback_failed")), None)
    if caller in ("offline", "failed", "rollback_failed"):
        state = caller
    elif skill_block:
        state = skill_block
    elif skill_items and all(item["state"] == "verified" for item in skill_items):
        state = "verified"
    else:
        state = "blocked"
    phase = "machine-verified" if state == "verified" else "catalog-rendered" if catalog_ok else "prepared"
    return {"phase": phase, "state": state}


def check_release(library, roster_path, machines, projects, release_id="20261215-composable-skills", checked_at=None, evidence_path="release-evidence.yaml", retirements=None, retirement_result=None) -> dict:
    # 历史调用方可继续传退役声明，判断只使用本次读取的现场。
    library, roster_path = Path(library), Path(roster_path)
    problems, hashes = [], {}
    catalog_path = library / "skills-catalog.json"
    if catalog_path.is_file():
        catalog = _load_json(catalog_path)
    else:
        catalog = {"categories": {}, "skills": {}}
        _problem(problems, "missing-catalog", "skills-catalog.json")
    _check_names(library, catalog, problems, hashes)
    roster = _load_json(roster_path) if roster_path.is_file() else {"skills": {}}
    retained = _retired_state(library, catalog, roster, problems)
    delta = _roster_delta(roster, hashes)
    items = _items(machines, hashes, release_id, checked_at, evidence_path)
    catalog_ok = not problems
    stages = {"catalog": {"phase": "catalog-rendered" if catalog_ok else "prepared", "state": "verified" if catalog_ok else "blocked"}}
    observed_machines = []
    for machine in machines:
        alias = machine.get("alias")
        stage = _machine_stage(machine, [item for item in items if item["machineAlias"] == alias], catalog_ok)
        stages[alias] = stage
        observed_machines.append({"alias": alias, "state": stage["state"]})
    for name, item in projects.items():
        stages[name] = _copy_project(item)
    machines_ok = _machines_verified(observed_machines)
    install = catalog_ok and not delta and machines_ok
    shim_deleted = not retained
    cutover = install and _projects_allow(projects) and shim_deleted
    phase = "prepared" if not catalog_ok else "catalog-rendered" if not machines_ok else "cutover-complete" if cutover else "machine-verified"
    return {
        "ok": catalog_ok, "install": install, "problems": problems,
        "rosterDelta": delta, "rosterApplied": False, "phase": phase,
        "cutoverComplete": cutover, "shimDeleted": shim_deleted,
        "shimsRetained": retained, "stages": stages, "releaseId": release_id,
        "verificationScope": {"kind": "local", "machineAliases": ["fan127"]},
        "items": items,
    }


def render_evidence(result: dict) -> str:
    keys = ("releaseId", "verificationScope", "phase", "cutoverComplete", "install", "shimDeleted", "shimsRetained", "rosterApplied", "rosterDelta", "stages", "problems", "items")
    document = {key: result.get(key) for key in keys}
    for item in document["items"] or []:
        missing = [key for key in ITEM_KEYS if key not in item]
        if missing:
            raise SystemExit("evidence item missing " + ",".join(missing))
    return yaml.safe_dump(document, allow_unicode=True, sort_keys=False)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="检查 canonical 发布与旧入口退役现场（仅 fan127 本机门禁）")
    for name in ("library", "roster", "machines", "projects"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--release-id", default="20261215-composable-skills")
    parser.add_argument("--checked-at", default=None)
    parser.add_argument("--evidence-path", default="release-evidence.yaml")
    args = parser.parse_args(argv)
    machines = yaml.safe_load(Path(args.machines).read_text(encoding="utf-8")) or []
    projects = yaml.safe_load(Path(args.projects).read_text(encoding="utf-8")) or {}
    result = check_release(args.library, args.roster, machines, projects, release_id=args.release_id, checked_at=args.checked_at, evidence_path=args.evidence_path)
    sys.stdout.write(render_evidence(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
