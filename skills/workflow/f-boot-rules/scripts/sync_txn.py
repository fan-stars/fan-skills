#!/usr/bin/env python3
"""prepare/apply/rollback 事务。manifest 只记录相对路径。"""

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

import yaml

ACTIONS = {"create", "replace", "delete", "rename"}
FILE_FIELDS = (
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
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s[^)]*)?\)")
MACHINE = re.compile(
    r"(?:^|[\s\"'`=(])(?:/(?:root|home|Users|tmp|opt|usr|var|etc)/|[A-Za-z]:\\|~/)"
)


class SyncReject(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class UniqueLoader(yaml.SafeLoader):
    pass


def _construct_map(loader, node):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=False)
        if key in mapping:
            raise yaml.YAMLError(f"duplicate key {key}")
        mapping[key] = loader.construct_object(value_node, deep=True)
    return mapping


UniqueLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_map,
)


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def guard(rel):
    raw = str(rel).replace("\\", "/")
    if raw.startswith("/") or raw.startswith("~"):
        return "path-outside"
    parts = [part for part in raw.split("/") if part not in ("", ".")]
    if any(part == ".." for part in parts):
        return "path-outside"
    normal = "/".join(parts)
    if normal == ".fan-skills/skills-roster.json" or normal.endswith("/skills-roster.json"):
        return "roster-protected"
    if normal.startswith("openspec/changes/archive/"):
        return "archive-protected"
    return None


def normalize(rel):
    parts = [part for part in str(rel).replace("\\", "/").split("/") if part not in ("", ".")]
    return "/".join(parts)


def mode_of(path):
    if not path.exists() and not path.is_symlink():
        return None
    return stat.S_IMODE(path.lstat().st_mode)


def file_hash(path):
    if not path.exists() and not path.is_symlink():
        return None
    return digest(path.read_bytes())


def symlink_escapes(workspace, path):
    if not path.is_symlink():
        return False
    try:
        path.resolve().relative_to(workspace.resolve())
    except ValueError:
        return True
    return False


def link_escapes(file_rel, link):
    if "://" in link or link.startswith("#") or link.startswith("mailto:"):
        return False
    if link.startswith(("/", "~")) or re.match(r"^[A-Za-z]:[\\/]", link):
        return True
    parts = list(Path(file_rel).parent.parts)
    for part in link.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not parts:
                return True
            parts.pop()
            continue
        parts.append(part)
    return False


def check_text(file_rel, text):
    if MACHINE.search(text):
        raise SyncReject("link-escape")
    for match in LINK.finditer(text):
        if link_escapes(file_rel, match.group(1)):
            raise SyncReject("link-escape")


def check_yaml(path_rel, text):
    if not path_rel.endswith((".yaml", ".yml")):
        return
    try:
        yaml.load(text, Loader=UniqueLoader)
    except yaml.YAMLError as exc:
        raise SyncReject("yaml-invalid") from exc


def merge_marker(existing, name, inner):
    open_tag = f"<!-- fan-managed:{name} -->"
    close_tag = f"<!-- /fan-managed:{name} -->"
    start = existing.find(open_tag)
    end = existing.find(close_tag, start + len(open_tag) if start >= 0 else 0)
    if start < 0 or end < 0:
        raise SyncReject("marker-broken")
    second = existing.find(open_tag, start + len(open_tag))
    if 0 <= second < end:
        raise SyncReject("marker-broken")
    if not inner.endswith("\n"):
        inner += "\n"
    prefix = existing[: start + len(open_tag)]
    if not prefix.endswith("\n"):
        prefix += "\n"
    return prefix + inner + existing[end:]


def missing_openspec(workspace, item):
    rel = normalize(item["path"])
    if item.get("action") != "create":
        return False
    if rel != "openspec" and not rel.startswith("openspec/"):
        return False
    return not (workspace / rel).exists()


def entry(rel, action, region, exists, mode, symlink, before_hash, after_hash):
    return {
        "path": rel,
        "existsBefore": exists,
        "modeBefore": mode,
        "symlinkBefore": symlink,
        "preconditionHash": before_hash,
        "targetHash": after_hash,
        "managedRegion": region,
        "action": action,
        "externalChange": False,
        "state": "prepared",
    }


def build_candidate(workspace, item):
    action = item.get("action")
    if action not in ACTIONS:
        raise SyncReject("action-invalid")
    rel = normalize(item["path"])
    problem = guard(rel)
    if problem:
        raise SyncReject(problem)
    region = item.get("managedRegion") or "whole"
    path = workspace / rel
    if path.is_dir():
        raise SyncReject("path-outside")
    if symlink_escapes(workspace, path):
        raise SyncReject("symlink-escape")
    content = item.get("content")
    text = "" if content is None else str(content)
    exists = path.exists() or path.is_symlink()
    if action == "create" and exists:
        raise SyncReject("already-exists")
    if action in {"replace", "delete"} and not exists:
        raise SyncReject("missing")
    source = None
    if action == "rename":
        if not region.startswith("rename-from:"):
            raise SyncReject("action-invalid")
        source = normalize(region.split(":", 1)[1])
        if guard(source):
            raise SyncReject(guard(source))
        source_path = workspace / source
        if symlink_escapes(workspace, source_path):
            raise SyncReject("symlink-escape")
        if not source_path.is_file():
            raise SyncReject("missing")
        if exists:
            raise SyncReject("already-exists")
    if action == "delete":
        return entry(rel, action, region, True, mode_of(path), path.is_symlink(), file_hash(path), None), path.read_bytes(), None
    if region.startswith("marker:"):
        if not path.is_file():
            raise SyncReject("marker-broken")
        merged = merge_marker(path.read_text(encoding="utf-8"), region.split(":", 1)[1], text)
        check_text(rel, text)
        check_yaml(rel, merged)
        data = merged.encode("utf-8")
    else:
        check_text(rel, text)
        check_yaml(rel, text)
        data = text.encode("utf-8")
    if action == "rename":
        source_path = workspace / source
        return (
            entry(rel, action, region, False, mode_of(source_path), False, file_hash(source_path), digest(data)),
            source_path.read_bytes(),
            data,
        )
    before = path.read_bytes() if exists and path.is_file() else None
    if action == "replace" and before == data:
        return None
    return (
        entry(
            rel,
            action,
            region,
            exists,
            mode_of(path) if exists else None,
            path.is_symlink() if exists else False,
            file_hash(path) if exists else None,
            digest(data),
        ),
        before,
        data,
    )


def dump_manifest(path, manifest):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(manifest, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


def prepare_files(workspace, run_id, out, workspace_name, files, phase="rules-sync"):
    workspace = Path(workspace)
    out = Path(out)
    built = []
    for item in files:
        if missing_openspec(workspace, item):
            continue
        candidate = build_candidate(workspace, item)
        if candidate is None:
            continue
        built.append(candidate)
    manifest = {
        "runId": run_id,
        "workspace": workspace_name,
        "phase": phase,
        "state": "prepared",
        "files": [item[0] for item in built],
    }
    for item in manifest["files"]:
        if set(item) != set(FILE_FIELDS):
            raise SyncReject("manifest-field")
    target = out / run_id / "manifest.yaml"
    if not built:
        dump_manifest(target, manifest)
        return {
            "result": "zero_diff",
            "state": "prepared",
            "runId": run_id,
            "manifest": f"{run_id}/manifest.yaml",
        }
    snap = target.parent / "snapshots"
    snap.mkdir(parents=True, exist_ok=True)
    for index, (item, before, after) in enumerate(built):
        meta = {"mode": item["modeBefore"]}
        if before is None:
            meta["missing"] = True
        else:
            (snap / f"{index}.before").write_bytes(before)
        if after is not None:
            (snap / f"{index}.after").write_bytes(after)
        (snap / f"{index}.meta").write_text(json.dumps(meta), encoding="utf-8")
    dump_manifest(target, manifest)
    return {
        "result": "prepared",
        "state": "prepared",
        "runId": run_id,
        "manifest": f"{run_id}/manifest.yaml",
    }


def load_manifest(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def read_snapshots(snap, files):
    snapshots = []
    for index, item in enumerate(files):
        before_required = item["existsBefore"] or item["action"] == "rename"
        after_required = item["action"] != "delete"
        expected_meta = {"mode": item["modeBefore"]}
        if not before_required:
            expected_meta["missing"] = True
        try:
            data = []
            for suffix, required, expected_hash in (
                ("before", before_required, item["preconditionHash"]),
                ("after", after_required, item["targetHash"]),
            ):
                path = snap / f"{index}.{suffix}"
                if path.is_symlink() or (not path.is_file() if required else path.exists()):
                    raise SyncReject("snapshot-corrupt")
                content = path.read_bytes() if required else None
                if (digest(content) if required else None) != expected_hash:
                    raise SyncReject("snapshot-corrupt")
                data.append(content)
            meta_path = snap / f"{index}.meta"
            if meta_path.is_symlink() or not meta_path.is_file():
                raise SyncReject("snapshot-corrupt")
            if meta_path.read_bytes() != json.dumps(expected_meta).encode("utf-8"):
                raise SyncReject("snapshot-corrupt")
        except OSError as exc:
            raise SyncReject("snapshot-corrupt") from exc
        snapshots.append((*data, expected_meta))
    return snapshots


def save_manifest(path, manifest):
    dump_manifest(Path(path), manifest)


def observed(workspace, item):
    path = workspace / item["path"]
    if item["action"] == "rename":
        source = workspace / normalize(item["managedRegion"].split(":", 1)[1])
        return (
            path.exists() or path.is_symlink(),
            path.is_symlink(),
            mode_of(source),
            file_hash(source),
        )
    exists = path.exists() or path.is_symlink()
    return (
        exists,
        path.is_symlink() if exists else False,
        mode_of(path),
        file_hash(path) if exists else None,
    )


def matches_precondition(workspace, item):
    exists, symlink, mode, hashed = observed(workspace, item)
    return (
        exists == item["existsBefore"]
        and symlink == item["symlinkBefore"]
        and mode == item["modeBefore"]
        and hashed == item["preconditionHash"]
    )


def apply_order(files):
    writes = [index for index, item in enumerate(files) if item["action"] != "delete"]
    deletes = [index for index, item in enumerate(files) if item["action"] == "delete"]
    writes.sort(key=lambda index: files[index]["path"])
    deletes.sort(key=lambda index: files[index]["path"])
    return writes + deletes


def fsync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write(path, data, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.txn-tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode or 0o644)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)
    if mode is not None:
        os.chmod(path, mode)
    fsync_dir(path.parent)


def apply_saved(workspace, manifest_path, interrupt_after=None):
    workspace = Path(workspace)
    manifest_path = Path(manifest_path)
    manifest = load_manifest(manifest_path)
    if not manifest["files"]:
        return {"result": "zero_diff", "state": manifest["state"], "externalChange": False}
    snap = manifest_path.parent / "snapshots"
    try:
        snapshots = read_snapshots(snap, manifest["files"])
    except SyncReject:
        return {"result": "conflict", "state": manifest["state"], "externalChange": False, "reason": "snapshot-corrupt"}
    mismatched = []
    for item in manifest["files"]:
        if not matches_precondition(workspace, item):
            item["externalChange"] = True
            mismatched.append(item["path"])
    if mismatched:
        save_manifest(manifest_path, manifest)
        return {"result": "conflict", "state": "prepared", "externalChange": True}
    written = 0
    for index in apply_order(manifest["files"]):
        if interrupt_after is not None and written >= interrupt_after:
            save_manifest(manifest_path, manifest)
            return {"result": "partial", "state": "prepared", "externalChange": False}
        item = manifest["files"][index]
        if not matches_precondition(workspace, item):
            item["externalChange"] = True
            save_manifest(manifest_path, manifest)
            return {"result": "partial", "state": "prepared", "externalChange": True}
        path = workspace / item["path"]
        if item["action"] == "delete":
            path.unlink()
            fsync_dir(path.parent)
        else:
            _, data, _ = snapshots[index]
            mode = 0o644 if item["action"] == "create" else item["modeBefore"]
            atomic_write(path, data, mode)
            if item["action"] == "rename":
                source = workspace / normalize(item["managedRegion"].split(":", 1)[1])
                source.unlink()
                fsync_dir(source.parent)
        item["state"] = "applied"
        written += 1
        save_manifest(manifest_path, manifest)
    manifest["state"] = "applied"
    save_manifest(manifest_path, manifest)
    return {"result": "applied", "state": "applied", "externalChange": False}


def still_target(workspace, item):
    path = workspace / item["path"]
    if item["action"] == "delete":
        return not path.exists() and not path.is_symlink()
    expected_mode = 0o644 if item["action"] == "create" else item["modeBefore"]
    return (
        not path.is_symlink()
        and path.is_file()
        and mode_of(path) == expected_mode
        and file_hash(path) == item["targetHash"]
    )


def rename_source_changed(workspace, item):
    if item["action"] != "rename":
        return False
    source = workspace / normalize(item["managedRegion"].split(":", 1)[1])
    return source.exists() or source.is_symlink()


def rollback_saved(workspace, manifest_path):
    workspace = Path(workspace)
    manifest_path = Path(manifest_path)
    manifest = load_manifest(manifest_path)
    if manifest.get("state") == "rollback_failed":
        return {"result": "rollback_failed", "state": "rollback_failed"}
    snap = manifest_path.parent / "snapshots"
    applied = [index for index, item in enumerate(manifest["files"]) if item["state"] == "applied"]
    try:
        snapshots = read_snapshots(snap, manifest["files"])
    except SyncReject:
        return {"result": "rollback_failed", "state": "rollback_failed", "reason": "snapshot-corrupt"}
    changed = []
    for index in applied:
        item = manifest["files"][index]
        if not still_target(workspace, item) or rename_source_changed(workspace, item):
            changed.append(index)
    if changed:
        for index in changed:
            manifest["files"][index]["externalChange"] = True
            manifest["files"][index]["state"] = "rollback_failed"
        manifest["state"] = "rollback_failed"
        save_manifest(manifest_path, manifest)
        return {"result": "rollback_failed", "state": "rollback_failed"}
    for index in reversed(applied):
        item = manifest["files"][index]
        before, _, meta = snapshots[index]
        path = workspace / item["path"]
        if meta.get("missing"):
            if path.exists() or path.is_symlink():
                path.unlink()
                fsync_dir(path.parent)
        elif item["action"] == "rename":
            source = workspace / normalize(item["managedRegion"].split(":", 1)[1])
            atomic_write(source, before, meta["mode"])
            if path.exists() or path.is_symlink():
                path.unlink()
                fsync_dir(path.parent)
        else:
            atomic_write(path, before, meta["mode"])
        item["state"] = "rolled_back"
    manifest["state"] = "rolled_back"
    save_manifest(manifest_path, manifest)
    return {"result": "rolled_back", "state": "rolled_back"}


def read_plan(path):
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    return data.get("files") or []


def main_prepare(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--workspace-name", required=True)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--phase", default="rules-sync")
    args = parser.parse_args(argv)
    try:
        result = prepare_files(
            args.workspace,
            args.run_id,
            args.out,
            args.workspace_name,
            read_plan(args.plan),
            args.phase,
        )
    except SyncReject as exc:
        print(json.dumps({"result": "rejected", "reason": exc.reason}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


def main_apply(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--interrupt-after", type=int)
    args = parser.parse_args(argv)
    result = apply_saved(args.workspace, args.manifest, args.interrupt_after)
    print(json.dumps(result, ensure_ascii=False))
    return {"applied": 0, "zero_diff": 0, "conflict": 3, "partial": 4}[result["result"]]


def main_rollback(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--manifest", required=True)
    args = parser.parse_args(argv)
    result = rollback_saved(args.workspace, args.manifest)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["state"] == "rolled_back" else 5


if __name__ == "__main__":
    sys.exit(main_prepare())
