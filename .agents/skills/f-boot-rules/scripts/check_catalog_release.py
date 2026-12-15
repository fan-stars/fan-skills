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
import tempfile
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
PHASES = {
    "prepared",
    "catalog-rendered",
    "machine-verified",
    "demo-migrated",
    "mcp-migrated",
    "cutover-complete",
    "rolled_back",
    "rollback_failed",
}
FILE_KEYS = (
    "path",
    "existsBefore",
    "modeBefore",
    "symlinkBefore",
    "preconditionHash",
    "targetHash",
    "managedRegion",
    "action",
    "externalChange",
    "state",
)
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


def _mode_text(path: Path):
    if not path.exists():
        return None
    return format(path.stat().st_mode & 0o777, "04o")


def _file_record(rel, path: Path, region, action, state, target_hash=None):
    exists = path.exists()
    pre_hash = None
    if exists and path.is_dir():
        pre_hash = content_hash(path)
    elif exists and path.is_file():
        pre_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "path": rel,
        "existsBefore": exists,
        "modeBefore": _mode_text(path),
        "symlinkBefore": path.is_symlink() if exists else False,
        "preconditionHash": pre_hash,
        "targetHash": target_hash,
        "managedRegion": region,
        "action": action,
        "externalChange": False,
        "state": state,
    }


def _write_manifest(library: Path, shim: str, step: str, files: list, state: str) -> None:
    path = library / "retirement" / shim / step / "manifest.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "runId": f"{shim}-{step}",
        "shim": shim,
        "step": step,
        "state": state,
        "files": files,
    }
    path.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _mark_manifest(path: Path, state: str) -> None:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["state"] = state
    for item in data.get("files") or []:
        item["state"] = state
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _roster_target_bytes(roster_path: Path, name: str):
    if not roster_path.is_file():
        return None
    roster = _load_json(roster_path)
    skills = roster.get("skills") or {}
    entry = skills.get(name)
    if not isinstance(entry, dict):
        return None
    entry["status"] = "delete"
    skills[name] = entry
    roster["skills"] = skills
    return (json.dumps(roster, indent=2) + "\n").encode()


def _catalog_target_bytes(library: Path, name: str):
    catalog_path = library / "skills-catalog.json"
    if not catalog_path.is_file():
        return None
    catalog = _load_json(catalog_path)
    skills = catalog.get("skills") or {}
    if name not in skills:
        return None
    skills.pop(name)
    catalog["skills"] = skills
    return (json.dumps(catalog, indent=2) + "\n").encode()


def _step_files(library: Path, roster_path: Path, name: str, step: str, state: str) -> list:
    if step == "roster-status":
        intended = _roster_target_bytes(roster_path, name)
        target = _sha256_bytes(intended) if intended is not None else None
        return [_file_record("skills-roster.json", roster_path, "roster", "replace", state, target)]
    if step == "catalog-item":
        intended = _catalog_target_bytes(library, name)
        target = _sha256_bytes(intended) if intended is not None else None
        return [
            _file_record(
                "skills-catalog.json",
                library / "skills-catalog.json",
                "catalog",
                "replace",
                state,
                target,
            )
        ]
    if step == "shim-file":
        return [
            _file_record(
                f".agents/skills/{name}",
                library / ".agents" / "skills" / name,
                "shim",
                "delete",
                state,
                None,
            )
        ]
    return [
        _file_record(
            f"legacy-fingerprints/{name}",
            library / "legacy-fingerprints" / name,
            "fingerprint",
            "delete",
            state,
            None,
        )
    ]


def _snapshot(library: Path, roster_path: Path, name: str, backup: Path) -> dict:
    catalog_path = library / "skills-catalog.json"
    categories = ()
    if catalog_path.is_file():
        meta = (_load_json(catalog_path).get("skills") or {}).get(name) or {}
        categories = tuple(meta.get("categories") or SHIMS.get(name, {}).get("categories") or ())
    else:
        categories = tuple(SHIMS.get(name, {}).get("categories") or ())
    derived = {}
    for category in categories:
        src = library / "skills" / category / name
        dest = backup / "derived" / category
        if src.is_dir():
            shutil.copytree(src, dest, symlinks=True)
            derived[category] = dest
        else:
            derived[category] = None
    shim_src = library / ".agents" / "skills" / name
    shim_dest = backup / "shim"
    if shim_src.is_dir():
        shutil.copytree(shim_src, shim_dest, symlinks=True)
    return {
        "roster": roster_path.read_bytes() if roster_path.is_file() else None,
        "catalog": catalog_path.read_bytes() if catalog_path.is_file() else None,
        "derived": derived,
        "shim": shim_dest if shim_dest.is_dir() else None,
    }


def _restore(library: Path, roster_path: Path, name: str, snap: dict) -> None:
    if snap["roster"] is not None:
        roster_path.write_bytes(snap["roster"])
    catalog_path = library / "skills-catalog.json"
    if snap["catalog"] is not None:
        catalog_path.write_bytes(snap["catalog"])
    shim = library / ".agents" / "skills" / name
    if shim.exists() or shim.is_symlink():
        shutil.rmtree(shim)
    if snap["shim"] is not None:
        shutil.copytree(snap["shim"], shim, symlinks=True)
    for category, backup in snap["derived"].items():
        dest = library / "skills" / category / name
        if dest.exists() or dest.is_symlink():
            shutil.rmtree(dest)
        if backup is not None:
            shutil.copytree(backup, dest, symlinks=True)


def _matches_fail(fail_at, name: str, step: str) -> bool:
    if fail_at is None:
        return False
    if isinstance(fail_at, tuple):
        return tuple(fail_at) == (name, step)
    return fail_at == step


def _rollback_all(library: Path, roster_path: Path, backups: list) -> None:
    for item in reversed(backups):
        _restore(library, roster_path, item["name"], item["snap"])
        for path in item["written"]:
            _mark_manifest(path, "rolled_back")
        failed = item.get("failed")
        if failed is not None and failed.is_file():
            _mark_manifest(failed, "rollback_failed")


def _stopped(performed, stopped_at, reason=None) -> dict:
    result = {
        "shimDeleted": False,
        "shimsRetained": list(SHIMS),
        "performed": list(performed),
        "stoppedAt": stopped_at,
        "cutoverComplete": False,
    }
    if reason is not None:
        result["reason"] = reason
    return result


def apply_retirement(library: Path, roster_path: Path, plans: list, enabled: bool, fail_at=None) -> dict:
    if not enabled:
        return _stopped([], None)
    library = Path(library)
    roster_path = Path(roster_path)
    performed = []
    completed = []
    with tempfile.TemporaryDirectory() as directory:
        backups = []
        base = Path(directory)
        for index, plan in enumerate(plans):
            if plan.get("retain"):
                _rollback_all(library, roster_path, backups)
                return _stopped(performed, plan.get("shim"), plan.get("reason"))
            name = plan["shim"]
            snap = _snapshot(library, roster_path, name, base / f"{index}-{name}")
            current = {"name": name, "snap": snap, "written": [], "failed": None}
            backups.append(current)
            for step in plan.get("steps") or []:
                manifest = library / "retirement" / name / step / "manifest.yaml"
                _write_manifest(
                    library,
                    name,
                    step,
                    _step_files(library, roster_path, name, step, "prepared"),
                    "prepared",
                )
                if _matches_fail(fail_at, name, step) or not _perform(library, roster_path, name, step):
                    current["failed"] = manifest
                    _rollback_all(library, roster_path, backups)
                    return _stopped(performed, step)
                _mark_manifest(manifest, "applied")
                current["written"].append(manifest)
                performed.append(step)
            completed.append(name)
    finished = set(completed) == set(SHIMS)
    return {
        "shimDeleted": finished,
        "shimsRetained": [] if finished else [name for name in SHIMS if name not in set(completed)],
        "performed": performed,
        "stoppedAt": None,
        "cutoverComplete": finished,
    }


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


def _judge_skill(machine_state, detail, expected, checked_at):
    detail = detail or {}
    caller = detail.get("state")
    if machine_state == "offline":
        return "offline", None, "not-run", "not-run", None
    installed = detail.get("installedContentHash")
    entry = detail.get("entryCheck")
    status = detail.get("statusCheck") or "unchecked"
    kept = None
    if machine_state in ("failed", "rollback_failed"):
        kept = machine_state
    elif caller in ("failed", "rollback_failed"):
        kept = caller
    if expected is not None and installed == expected and entry == "present" and kept is None:
        return "verified", installed, "present", status, checked_at
    if installed is not None and installed != expected:
        entry = "mismatch"
    elif entry not in ("missing", "mismatch", "conflict", "present"):
        entry = "missing"
    if kept is not None:
        return kept, installed, entry or "present", status, None
    return "blocked", installed, entry, status, None


def _items(machines, hashes, release_id, checked_at, evidence_path) -> list:
    items = []
    for machine in machines:
        alias = machine.get("alias")
        observed = machine.get("skills") or {}
        for name in TRACKED:
            state, installed, entry, status, verified_at = _judge_skill(
                machine.get("state"),
                observed.get(name),
                hashes.get(name),
                checked_at,
            )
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


def _machine_stage(machine, skill_items, catalog_ok):
    caller = machine.get("state")
    skill_block = next(
        (item["state"] for item in skill_items if item["state"] in ("failed", "rollback_failed")),
        None,
    )
    if caller == "offline":
        state = "offline"
    elif caller in ("failed", "rollback_failed"):
        state = caller
    elif skill_block:
        state = skill_block
    elif skill_items and all(item["state"] == "verified" for item in skill_items):
        state = "verified"
    else:
        state = "blocked"
    if state == "verified":
        phase = "machine-verified"
    elif catalog_ok:
        phase = "catalog-rendered"
    else:
        phase = "prepared"
    if phase not in PHASES:
        phase = "prepared"
    return {"phase": phase, "state": state}


def check_release(
    library,
    roster_path,
    machines,
    projects,
    release_id="20261215-composable-skills",
    checked_at=None,
    evidence_path="release-evidence.yaml",
    retirements=None,
    retirement_result=None,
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
    items = _items(machines, hashes, release_id, checked_at, evidence_path)
    by_alias = {}
    for item in items:
        by_alias.setdefault(item["machineAlias"], []).append(item)
    catalog_ok = not problems
    stages = {
        "catalog": {
            "phase": "catalog-rendered" if catalog_ok else "prepared",
            "state": "verified" if catalog_ok else "blocked",
        }
    }
    machine_states = {}
    for machine in machines:
        alias = machine.get("alias")
        stages[alias] = _machine_stage(machine, by_alias.get(alias) or [], catalog_ok)
        machine_states[alias] = stages[alias]["state"]
    for name, item in projects.items():
        stages[name] = _copy_project(item)
    machines_ok = {"fan127", "mac-mini"} <= set(machine_states) and all(
        state == "verified" for state in machine_states.values()
    )
    if retirement_result:
        shim_deleted = bool(retirement_result.get("shimDeleted"))
        retained = retirement_result.get("shimsRetained")
        retained = list(SHIMS) if retained is None else list(retained)
    else:
        shim_deleted = False
        retained = list(SHIMS)
    caller_blocks = any(item["state"] in ("failed", "rollback_failed") for item in items) or any(
        state in ("failed", "rollback_failed") for state in machine_states.values()
    )
    cutover = (
        catalog_ok
        and machines_ok
        and _projects_allow(projects)
        and shim_deleted
        and not any(name in retained for name in SHIMS)
        and not caller_blocks
    )
    if not catalog_ok:
        phase = "prepared"
    elif not machines_ok or caller_blocks:
        phase = "catalog-rendered"
    elif cutover:
        phase = "cutover-complete"
    else:
        phase = "machine-verified"
    install = catalog_ok and not delta and machines_ok and not caller_blocks
    return {
        "ok": catalog_ok,
        "install": install,
        "problems": problems,
        "rosterDelta": delta,
        "rosterApplied": False,
        "phase": phase,
        "cutoverComplete": cutover,
        "shimDeleted": shim_deleted,
        "shimsRetained": retained,
        "stages": stages,
        "releaseId": release_id,
        "items": items,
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
