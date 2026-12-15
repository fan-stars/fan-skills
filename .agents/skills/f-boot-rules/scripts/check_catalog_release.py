#!/usr/bin/env python3
"""检查十个组合入口、四组 shim、catalog 派生目录和 roster 差额。

不写 roster，不调用安装器，不在证据不足时删除 shim。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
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
    "f-boot-rules": {
        "categories": ("fan", "workflow"),
        "requires": ("f-boot-core", "f-boot-spec", "f-workspace-rules"),
    },
    "f-boot-init": {"categories": ("fan", "workflow"), "requires": ("f-boot-core", "f-boot-rules")},
}
SHIMS = {
    "f-workspace-checkout": {
        "categories": ("fan", "workflow"),
        "requires": ("f-workspace-git",),
        "canonical": ("f-workspace-git",),
    },
    "f-boot-backend": {
        "categories": ("fan", "java"),
        "requires": ("f-boot-java",),
        "canonical": ("f-boot-java",),
    },
    "f-boot-agents": {
        "categories": ("fan", "workflow"),
        "requires": ("f-boot-rules",),
        "canonical": ("f-boot-rules",),
    },
    "f-boot-workflow": {
        "categories": ("fan",),
        "requires": ("f-boot-git", "f-boot-format", "f-boot-spec"),
        "canonical": ("f-boot-git", "f-boot-format", "f-boot-spec"),
    },
}
TRACKED = {**CANONICAL, **SHIMS}
RETIRE_ORDER = ("roster-status", "catalog-item", "shim-file", "legacy-fingerprint")
EVIDENCE_KEYS = (
    "machineProof",
    "activeCallersCleared",
    "targetResolved",
    "projectMigrated",
    "legacyRead",
)
BLOCKING = {"offline", "blocked", "failed", "rollback_failed"}
TRANSIENT_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".venv"}
TRANSIENT_FILES = {".DS_Store"}
TRANSIENT_SUFFIXES = {".pyc", ".pyo"}
ITEM_KEYS = (
    "machineAlias",
    "releaseId",
    "skillName",
    "expectedContentHash",
    "installedContentHash",
    "entryCheck",
    "statusCheck",
    "verifiedAt",
    "state",
    "evidencePath",
)


def content_hash(skill_dir: Path) -> str:
    digest = hashlib.sha256()
    files = sorted(
        (
            path
            for path in skill_dir.rglob("*")
            if path.is_file()
            and not any(part in TRANSIENT_DIRS for part in path.relative_to(skill_dir).parts)
            and path.name not in TRANSIENT_FILES
            and path.suffix not in TRANSIENT_SUFFIXES
        ),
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


def _requires(data: dict) -> list:
    raw = data.get("requires") or []
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, str)]


def _canonical(data: dict) -> list:
    raw = data.get("canonicalEntry") or []
    if isinstance(raw, str):
        return [raw]
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, str)]


def _problem(problems: list, code: str, name: str) -> None:
    problems.append({"code": code, "name": name})


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _machines_verified(machines: list) -> bool:
    aliases = {item.get("alias") for item in machines}
    return {"fan127", "mac-mini"} <= aliases and all(
        item.get("state") == "verified" for item in machines
    )


def _projects_allow(projects: dict) -> bool:
    demo = projects.get("demo") or {}
    mcp = projects.get("mcp") or {}
    if demo.get("phase") != "demo-migrated" or demo.get("state") != "verified":
        return False
    if mcp.get("phase") != "mcp-migrated" or mcp.get("state") != "verified":
        return False
    return not any((item or {}).get("state") in BLOCKING for item in projects.values())


def _copy_project(item: dict) -> dict:
    copied = {}
    for key in ("phase", "state", "runId"):
        if key in item:
            copied[key] = item[key]
    return copied


def retirement_plan(name: str, evidence: dict, machines: list) -> dict:
    if not _machines_verified(machines):
        return {"shim": name, "retain": True, "reason": "unverified", "steps": []}
    for key in EVIDENCE_KEYS:
        if not evidence.get(key):
            return {"shim": name, "retain": True, "reason": key, "steps": []}
    return {"shim": name, "retain": False, "reason": None, "steps": list(RETIRE_ORDER)}


def _roster_step(roster_path: Path, name: str) -> bool:
    roster = _load_json(roster_path)
    skills = roster.get("skills") or {}
    entry = skills.get(name)
    if not isinstance(entry, dict):
        return False
    entry["status"] = "delete"
    skills[name] = entry
    roster["skills"] = skills
    roster_path.write_text(json.dumps(roster, indent=2) + "\n", encoding="utf-8")
    return True


def _catalog_step(library: Path, name: str) -> bool:
    catalog_path = library / "skills-catalog.json"
    catalog = _load_json(catalog_path)
    skills = catalog.get("skills") or {}
    if name not in skills:
        return False
    meta = skills.pop(name)
    catalog["skills"] = skills
    catalog_path.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    for category in meta.get("categories") or []:
        derived = library / "skills" / category / name
        if derived.exists():
            shutil.rmtree(derived)
    return True


def _shim_step(library: Path, name: str) -> bool:
    path = library / ".agents" / "skills" / name
    if not path.is_dir():
        return False
    shutil.rmtree(path)
    return True


def _fingerprint_step(library: Path, name: str) -> bool:
    path = library / "legacy-fingerprints" / name
    if path.is_file() or path.is_dir():
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
    return True


def _perform(library: Path, roster_path: Path, name: str, step: str) -> bool:
    if step == "roster-status":
        return _roster_step(roster_path, name)
    if step == "catalog-item":
        return _catalog_step(library, name)
    if step == "shim-file":
        return _shim_step(library, name)
    if step == "legacy-fingerprint":
        return _fingerprint_step(library, name)
    return False


def apply_retirement(library: Path, roster_path: Path, plans: list, enabled: bool) -> dict:
    if not enabled:
        return {"shimDeleted": False, "performed": [], "stoppedAt": None}
    library = Path(library)
    roster_path = Path(roster_path)
    catalog_path = library / "skills-catalog.json"
    roster_bytes = roster_path.read_bytes() if roster_path.is_file() else None
    catalog_bytes = catalog_path.read_bytes() if catalog_path.is_file() else None
    performed = []
    for plan in plans:
        if plan.get("retain"):
            return {
                "shimDeleted": False,
                "performed": performed,
                "stoppedAt": plan.get("shim"),
                "reason": plan.get("reason"),
            }
        name = plan["shim"]
        for step in plan.get("steps") or []:
            if not _perform(library, roster_path, name, step):
                if roster_bytes is not None:
                    roster_path.write_bytes(roster_bytes)
                if catalog_bytes is not None:
                    catalog_path.write_bytes(catalog_bytes)
                return {"shimDeleted": False, "performed": list(performed), "stoppedAt": step}
            performed.append(step)
    deleted = bool(performed) and all(not plan.get("retain") for plan in plans)
    return {"shimDeleted": deleted, "performed": performed, "stoppedAt": None}


def _check_names(library: Path, catalog: dict, problems: list, hashes: dict) -> None:
    skills = catalog.get("skills") or {}
    categories = catalog.get("categories") or {}
    catalog_names = set(skills)
    for name, expected in TRACKED.items():
        source = library / ".agents" / "skills" / name
        skill_file = source / "SKILL.md"
        if not skill_file.is_file():
            _problem(problems, "missing-source", name)
            hashes[name] = None
        else:
            hashes[name] = content_hash(source)
        meta = skills.get(name)
        if not isinstance(meta, dict):
            _problem(problems, "missing-catalog", name)
            continue
        actual = list(meta.get("categories") or [])
        for category in actual:
            if category not in categories:
                _problem(problems, "unknown-category", name)
        if set(actual) != set(expected["categories"]):
            _problem(problems, "category-mismatch", name)
        if skill_file.is_file():
            data = parse_frontmatter(skill_file)
            requires = _requires(data)
            if requires != list(expected["requires"]):
                _problem(problems, "requires-mismatch", name)
            for item in requires:
                if item not in catalog_names:
                    _problem(problems, "requires-not-cataloged", name)
                    break
            if name in SHIMS:
                if data.get("cataloged") is not False:
                    _problem(problems, "shim-cataloged", name)
                if _canonical(data) != list(expected["canonical"]):
                    _problem(problems, "shim-canonical", name)
        for category in expected["categories"]:
            if category not in categories:
                continue
            derived = library / "skills" / category / name
            derived_file = derived / "SKILL.md"
            if not derived_file.is_file():
                _problem(problems, "missing-derived", name)
                continue
            if hashes[name] is not None and content_hash(derived) != hashes[name]:
                _problem(problems, "derived-mismatch", name)


def _roster_delta(roster: dict, hashes: dict) -> list:
    skills = roster.get("skills") or {}
    delta = []
    for name in TRACKED:
        expected = hashes.get(name)
        entry = skills.get(name)
        if not isinstance(entry, dict):
            if expected is not None:
                delta.append(
                    {
                        "skillName": name,
                        "action": "add",
                        "expectedContentHash": expected,
                        "rosterContentHash": None,
                    }
                )
            continue
        current = entry.get("contentHash")
        if expected is not None and current != expected:
            delta.append(
                {
                    "skillName": name,
                    "action": "update-hash",
                    "expectedContentHash": expected,
                    "rosterContentHash": current,
                }
            )
    return delta


def _items(machines, hashes, release_id, checked_at, evidence_path) -> list:
    items = []
    for machine in machines:
        alias = machine.get("alias")
        offline = machine.get("state") == "offline"
        observed = machine.get("skills") or {}
        for name in TRACKED:
            detail = observed.get(name) or {}
            if offline:
                state = "offline"
                installed = None
                entry = "not-run"
                status = "not-run"
                verified_at = None
            else:
                state = detail.get("state") or machine.get("state") or "blocked"
                installed = detail.get("installedContentHash")
                entry = detail.get("entryCheck") or ("present" if state == "verified" else "missing")
                status = detail.get("statusCheck") or ("ok" if state == "verified" else "unchecked")
                verified_at = checked_at if state == "verified" else None
            items.append(
                {
                    "machineAlias": alias,
                    "releaseId": release_id,
                    "skillName": name,
                    "expectedContentHash": hashes.get(name),
                    "installedContentHash": installed,
                    "entryCheck": entry,
                    "statusCheck": status,
                    "verifiedAt": verified_at,
                    "state": state,
                    "evidencePath": evidence_path,
                }
            )
    return items


def check_release(
    library,
    roster_path,
    machines,
    projects,
    release_id="20261215-composable-skills",
    checked_at=None,
    evidence_path="release-evidence.yaml",
    retirements=None,
) -> dict:
    library = Path(library)
    roster_path = Path(roster_path)
    problems = []
    hashes = {}
    catalog_path = library / "skills-catalog.json"
    if catalog_path.is_file():
        catalog = _load_json(catalog_path)
    else:
        catalog = {"categories": {}, "skills": {}}
        _problem(problems, "missing-catalog", "skills-catalog.json")
    _check_names(library, catalog, problems, hashes)
    roster = _load_json(roster_path) if roster_path.is_file() else {"skills": {}}
    delta = _roster_delta(roster, hashes)
    verified = _machines_verified(machines)
    plans = []
    if retirements:
        for name in SHIMS:
            plans.append(retirement_plan(name, retirements.get(name) or {}, machines))
    retirement_ready = bool(plans) and all(not plan["retain"] for plan in plans)
    cutover = not problems and verified and _projects_allow(projects) and retirement_ready
    if problems:
        phase = "prepared"
        catalog_stage = {"phase": "prepared", "state": "blocked"}
    elif not verified:
        phase = "catalog-rendered"
        catalog_stage = {"phase": "catalog-rendered", "state": "verified"}
    elif cutover:
        phase = "cutover-complete"
        catalog_stage = {"phase": "catalog-rendered", "state": "verified"}
    else:
        phase = "machine-verified"
        catalog_stage = {"phase": "catalog-rendered", "state": "verified"}
    stages = {"catalog": catalog_stage}
    for machine in machines:
        state = machine.get("state")
        stages[machine.get("alias")] = {
            "phase": "machine-verified" if state == "verified" else state,
            "state": state,
        }
    for name, item in projects.items():
        stages[name] = _copy_project(item)
    install = not problems and not delta and verified
    return {
        "ok": not problems,
        "install": install,
        "problems": problems,
        "rosterDelta": delta,
        "rosterApplied": False,
        "phase": phase,
        "cutoverComplete": cutover,
        "shimDeleted": False,
        "shimsRetained": list(SHIMS),
        "stages": stages,
        "releaseId": release_id,
        "items": _items(machines, hashes, release_id, checked_at, evidence_path),
    }


def render_evidence(result: dict) -> str:
    document = {
        "releaseId": result.get("releaseId"),
        "phase": result.get("phase"),
        "cutoverComplete": result.get("cutoverComplete"),
        "install": result.get("install"),
        "shimDeleted": result.get("shimDeleted"),
        "shimsRetained": result.get("shimsRetained"),
        "rosterApplied": result.get("rosterApplied"),
        "rosterDelta": result.get("rosterDelta"),
        "stages": result.get("stages"),
        "problems": result.get("problems"),
        "items": result.get("items"),
    }
    text = yaml.safe_dump(document, allow_unicode=True, sort_keys=False)
    for item in document["items"] or []:
        missing = [key for key in ITEM_KEYS if key not in item]
        if missing:
            raise SystemExit("evidence item missing " + ",".join(missing))
    return text


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="检查 catalog 与 shim 发布门禁")
    parser.add_argument("--library", required=True)
    parser.add_argument("--roster", required=True)
    parser.add_argument("--machines", required=True)
    parser.add_argument("--projects", required=True)
    parser.add_argument("--release-id", default="20261215-composable-skills")
    parser.add_argument("--checked-at", default=None)
    parser.add_argument("--evidence-path", default="release-evidence.yaml")
    args = parser.parse_args(argv)
    machines = yaml.safe_load(Path(args.machines).read_text(encoding="utf-8")) or []
    projects = yaml.safe_load(Path(args.projects).read_text(encoding="utf-8")) or {}
    result = check_release(
        args.library,
        args.roster,
        machines,
        projects,
        release_id=args.release_id,
        checked_at=args.checked_at,
        evidence_path=args.evidence_path,
    )
    sys.stdout.write(render_evidence(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
