#!/usr/bin/env python3
"""在隔离副本上按映射迁移。demo 与 MCP 各写各的 manifest。"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

from check_catalog_release import check_release
from sync_txn import (
    SyncReject,
    digest,
    load_manifest,
    prepare_files,
    rollback_saved,
    save_manifest,
    apply_saved,
)

CHECK = Path(__file__).resolve().parents[2] / "f-boot-core" / "scripts" / "check-project.py"
PROJECT = ".fan-skills/f-boot/project.yaml"
REQUIRED = [
    "schemaVersion",
    "project.name",
    "project.dialect",
    "repositories.backend.path",
    "repositories.frontend.path",
    "java.basePackage",
    "java.groupId",
    "database.engine",
    "database.sqlReadme",
    "frontend.framework",
    "frontend.catalogFile",
    "git.branches.development",
    "git.branches.testing",
    "git.branches.feature",
    "git.branches.featureTest",
    "git.commit.ancestorScope",
]
OP_ORDER = ["merge", "pull", "rebase", "fast-forward"]
BLOCKERS = ("rollback_failed", "failed", "offline", "blocked")


def emit(payload, code):
    print(json.dumps(payload, ensure_ascii=False))
    return code


def dump_text(path, payload):
    text = yaml.safe_dump(payload, allow_unicode=True, sort_keys=False)
    if any(token in text for token in ("/root/", "/tmp/", "/home/", "/Users/")):
        raise SyncReject("absolute-path")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def stage_payload(args, state, exit_code, local_status, reason, before_hash, after_hash, git_roots):
    return {
        "runId": args.run_id,
        "workspace": args.workspace_name,
        "phase": args.phase,
        "state": state,
        "target": PROJECT,
        "beforeHash": before_hash,
        "afterHash": after_hash,
        "command": "migrate-workspace.py",
        "exitCode": exit_code,
        "evidencePath": f"{args.run_id}/manifest.yaml",
        "localStatus": local_status,
        "shimDeleted": False,
        "cutoverComplete": False,
        "reason": reason,
        "gitRoots": git_roots,
        "preserved": [
            {"path": "AGENTS.md", "reason": "no-managed-marker"},
            {"path": "openspec/config.yaml", "reason": "user-rules-preserved"},
            {"path": ".fan-skills/f-boot/profile.yaml", "reason": "v1-pointer"},
        ],
    }


def blocked(args, stage_path, local_status, reason, git_roots, before_hash):
    dump_text(
        stage_path,
        stage_payload(args, "blocked", 2, local_status, reason, before_hash, None, git_roots),
    )
    return emit(
        {
            "result": "blocked",
            "state": "blocked",
            "reason": reason,
            "localStatus": local_status,
            "cutoverComplete": False,
            "shimDeleted": False,
        },
        2,
    )


def parse_value(field, value):
    if field == "schemaVersion":
        return int(value)
    if value == "true":
        return True
    if value == "false":
        return False
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [part.strip() for part in inner.split(",") if part.strip()]
    return value


def assignments(target):
    if not str(target).startswith("project.yaml#"):
        return []
    body = str(target).split("#", 1)[1].replace("；", ";")
    parent = None
    parsed = []
    for index, segment in enumerate(part.strip() for part in body.split(";")):
        if "=" not in segment:
            continue
        key, value = segment.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key or not value or re.search(r"[\u4e00-\u9fff]", value) or " " in value:
            continue
        if index > 0 and "." not in key and parent:
            dotted = f"{parent}.{key}"
        else:
            dotted = key
        parent = dotted.rsplit(".", 1)[0] if "." in dotted else None
        parsed.append((dotted, parse_value(dotted, value)))
    return parsed


def assign(tree, dotted, value):
    if dotted == "schemaVersion":
        tree["schemaVersion"] = value
        return
    cursor = tree
    parts = dotted.split(".")
    for part in parts[:-1]:
        cursor = cursor.setdefault(part, {})
    cursor[parts[-1]] = value


def manual_fields(records):
    found = set()
    for record in records:
        if record.get("classification") != "manual":
            continue
        target = str(record.get("target") or "")
        if target.startswith("project.yaml#") and "=" not in target.split("#", 1)[1]:
            found.add(target.split("#", 1)[1])
    return found


def fixture_edge(fixture):
    if not fixture or fixture == "n/a" or "#" not in str(fixture):
        return None
    spec = str(fixture).split("#", 1)[1]
    if spec.startswith("assertion"):
        return None
    parts = spec.split("|")
    if len(parts) != 6:
        return None
    role, source, target, operation, where, decision = parts
    return {
        "repositoryRole": role,
        "sourcePattern": source,
        "targetPattern": target,
        "operation": operation,
        "where": where or None,
        "decision": decision,
    }


def edge_key(edge):
    return (
        edge["repositoryRole"],
        edge["sourcePattern"],
        edge["targetPattern"],
        edge.get("operation"),
        edge.get("where") or None,
        edge["decision"],
    )


def policy_from(edges):
    groups = {}
    for edge in edges:
        key = (
            edge["repositoryRole"],
            edge["sourcePattern"],
            edge["targetPattern"],
            edge.get("where") or None,
            edge["decision"],
        )
        groups.setdefault(key, [])
        if edge["operation"] not in groups[key]:
            groups[key].append(edge["operation"])
    allow = []
    deny = []
    for key in sorted(groups, key=lambda item: tuple("" if part is None else str(part) for part in item)):
        role, source, target, where, decision = key
        rule = {
            "repositoryRole": role,
            "source": source,
            "target": target,
            "operations": sorted(groups[key], key=OP_ORDER.index),
        }
        if where:
            rule["where"] = where
        (allow if decision == "allow" else deny).append(rule)
    return allow, deny


def lookup(tree, dotted):
    cursor = tree
    for part in dotted.split("."):
        if not isinstance(cursor, dict) or part not in cursor:
            return False, None
        cursor = cursor[part]
    return True, cursor


def render_project(tree):
    ordered = {}
    for key in ("schemaVersion", "project", "repositories", "java", "database", "frontend", "git"):
        if key in tree:
            ordered[key] = tree[key]
    return yaml.safe_dump(ordered, allow_unicode=True, sort_keys=False)


def git_text(repo, *args):
    command = ["git", "-C", str(repo)]
    if args and args[0] == "status":
        command.append("--no-optional-locks")
    proc = subprocess.run(
        [*command, *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        raise SyncReject("git-unreadable")
    return proc.stdout


def porcelain_paths(text):
    paths = []
    for line in text.splitlines():
        if len(line) < 4:
            continue
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        if len(path) >= 2 and path[0] == path[-1] == '"':
            path = path[1:-1]
        paths.append(path)
    return paths


def display_path(repo, live_root):
    repo = repo.resolve()
    live_root = live_root.resolve()
    if repo == live_root:
        return "."
    try:
        return str(repo.relative_to(live_root))
    except ValueError:
        try:
            live_root.relative_to(repo)
        except ValueError:
            return "outside-ancestor"
        return "ancestor"


def dirty_for(repo, live_root):
    paths = porcelain_paths(git_text(repo, "status", "--porcelain", "--untracked-files=all"))
    try:
        prefix = str(live_root.resolve().relative_to(repo.resolve()))
    except ValueError:
        prefix = None
    if prefix is None:
        try:
            base = str(repo.resolve().relative_to(live_root.resolve()))
        except ValueError:
            return []
        if base == ".":
            return paths
        return paths
    if prefix == ".":
        return paths
    kept = []
    for path in paths:
        if path == prefix:
            kept.append(".")
        elif path.startswith(prefix + "/"):
            kept.append(path[len(prefix) + 1 :])
    return kept


def collect_git(live_root):
    live_root = Path(live_root)
    repos = []
    if (live_root / ".git").exists():
        repos.append(live_root)
    skip = {".git", "node_modules", "target", "dist", ".worktrees"}
    for current, dirnames, filenames in live_root.walk() if hasattr(Path, "walk") else _walk(live_root):
        if ".git" in dirnames or ".git" in filenames:
            repos.append(current)
        dirnames[:] = [name for name in dirnames if name not in skip]
    ancestor = live_root
    while ancestor.parent != ancestor:
        if (ancestor / ".git").exists():
            break
        ancestor = ancestor.parent
    if (ancestor / ".git").exists():
        repos.append(ancestor)
    seen = set()
    records = []
    for repo in repos:
        key = str(repo.resolve())
        if key in seen:
            continue
        seen.add(key)
        if not (repo / ".git").exists() and not (repo / ".git").is_file():
            continue
        worktrees = git_text(repo, "worktree", "list", "--porcelain")
        records.append(
            {
                "path": display_path(repo, live_root),
                "branch": git_text(repo, "branch", "--show-current").strip(),
                "head": git_text(repo, "rev-parse", "HEAD").strip(),
                "dirty": dirty_for(repo, live_root),
                "worktrees": worktrees.count("\nworktree ") + (1 if worktrees.startswith("worktree ") else 0),
            }
        )
    return records


def _walk(root):
    import os

    for dirpath, dirnames, filenames in os.walk(root):
        yield Path(dirpath), dirnames, filenames


def local_status(workspace, presence):
    info = presence["localFile"]
    exists = (workspace / info["path"]).is_file()
    if info.get("declared") and not exists:
        return "missing", "declared-local-missing"
    if not info.get("declared") and info.get("optional", False) and not exists:
        return "not-applicable", None
    if exists:
        return "present", None
    return "not-applicable", None


def legacy_read(workspace, mapping):
    profile = workspace / mapping["presence"]["profile"]["path"]
    if not profile.is_file():
        return False
    text = profile.read_text(encoding="utf-8")
    try:
        yaml.safe_load(text)
    except yaml.YAMLError:
        return False
    local = mapping["presence"]["localFile"]
    if local.get("declared"):
        if "localRules:" not in text:
            return False
        if not (workspace / local["path"]).is_file():
            return False
    return True


def verify_sources(workspace, mapping):
    profile = (mapping.get("presence") or {}).get("profile") or {}
    fingerprints = {}
    if profile.get("path") and profile.get("sha256"):
        fingerprints[profile["path"]] = profile["sha256"]
    used = {record.get("source_file") for record in mapping.get("records") or [] if record.get("source_file")}
    for rel in sorted(used):
        path = workspace / rel
        expected = fingerprints.get(rel)
        if not expected or not path.is_file() or digest(path.read_bytes()) != expected:
            raise SyncReject("source-unverified")


def profile_edges(text):
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        raise SyncReject("matrix-unproven")
    merges = data.get("git", {}).get("merges", {}) if isinstance(data.get("git"), dict) else {}
    if not isinstance(merges, dict):
        raise SyncReject("matrix-unproven")
    edges = []
    for decision in ("allow", "deny"):
        rules = merges.get(decision) or []
        if not isinstance(rules, list):
            raise SyncReject("matrix-unproven")
        for rule in rules:
            if not isinstance(rule, dict):
                raise SyncReject("matrix-unproven")
            operations = rule.get("operations") or []
            if isinstance(operations, str):
                operations = [operations]
            for operation in operations:
                edges.append(edge_key({
                    "repositoryRole": rule.get("repositoryRole"),
                    "sourcePattern": rule.get("source"),
                    "targetPattern": rule.get("target"),
                    "operation": operation,
                    "where": rule.get("where"),
                    "decision": decision,
                }))
    return edges


def verify_matrix(workspace, mapping, matrix):
    for rel in ("AGENTS.md", "openspec/config.yaml"):
        path = workspace / rel
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            if "禁止" in text or re.search(r"(?m)^\s*deny\s*:", text):
                raise SyncReject("prose-policy-unmapped")
    profile = ((mapping.get("presence") or {}).get("profile") or {}).get("path")
    if not profile or not (workspace / profile).is_file():
        raise SyncReject("source-unverified")
    cited = profile_edges((workspace / profile).read_text(encoding="utf-8"))
    actual = [edge_key(edge) for edge in matrix.get("edges") or []]
    if sorted(cited) != sorted(actual):
        raise SyncReject("matrix-mismatch")


def build_tree(records, confirms, matrix):
    allowed = manual_fields(records)
    confirmed = {}
    for item in confirms:
        if "=" not in item:
            raise SyncReject("confirm-not-manual")
        key, value = item.split("=", 1)
        if key not in allowed:
            raise SyncReject("confirm-not-manual")
        confirmed[key] = value
    values = {}
    present = set()
    for record in records:
        if record.get("classification") != "automatic":
            continue
        for dotted, value in assignments(record.get("target")):
            if dotted in values and values[dotted] != value:
                raise SyncReject("assignment-conflict")
            values[dotted] = value
            present.add(dotted)
        edge = fixture_edge(record.get("fixture"))
        if edge is not None and edge_key(edge) not in {edge_key(item) for item in matrix.get("edges", [])}:
            raise SyncReject("matrix-missing-edge")
    for key, value in confirmed.items():
        if key in values and values[key] != value:
            raise SyncReject("assignment-conflict")
        values[key] = value
        present.add(key)
    missing = [field for field in REQUIRED if field not in present]
    if missing:
        if any(field in allowed for field in missing):
            raise SyncReject("manual-unconfirmed")
        raise SyncReject("required-missing")
    tree = {}
    for dotted, value in values.items():
        assign(tree, dotted, value)
    allow, deny = policy_from(matrix.get("edges") or [])
    if allow or deny:
        tree.setdefault("git", {})["policy"] = {"allow": allow, "deny": deny}
    found, read_only = lookup(tree, "repositories.reference.readOnly")
    found_path, _ = lookup(tree, "repositories.reference.path")
    if found_path and (not found or read_only is not True):
        raise SyncReject("required-missing")
    return tree


def check_project(workspace, text, candidate):
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text(text, encoding="utf-8")
    proc = subprocess.run(
        ["python3", str(CHECK), "--file", str(candidate), "--workspace", str(workspace)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        raise SyncReject("project-invalid")


def cmd_migrate(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--mapping", required=True)
    parser.add_argument("--matrix", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--workspace-name", required=True)
    parser.add_argument("--phase", required=True)
    parser.add_argument("--confirm", action="append", default=[])
    parser.add_argument("--live-root")
    args = parser.parse_args(argv)
    workspace = Path(args.workspace)
    out = Path(args.out)
    stage_path = out / args.run_id / "stage.yaml"
    mapping = yaml.safe_load(Path(args.mapping).read_text(encoding="utf-8"))
    matrix = json.loads(Path(args.matrix).read_text(encoding="utf-8"))
    status, problem = local_status(workspace, mapping["presence"])
    git_roots = collect_git(args.live_root) if args.live_root else []
    profile = workspace / mapping["presence"]["profile"]["path"]
    project = workspace / PROJECT
    before_hash = digest(project.read_bytes()) if project.is_file() else None
    if problem:
        return blocked(args, stage_path, status, problem, git_roots, before_hash)
    if not profile.is_file():
        return blocked(args, stage_path, status, "pointer-missing", git_roots, before_hash)
    try:
        verify_sources(workspace, mapping)
        verify_matrix(workspace, mapping, matrix)
        tree = build_tree(mapping.get("records") or [], args.confirm, matrix)
        text = render_project(tree)
        if any(token in text for token in ("/root/", "/tmp/", "/home/", "/Users/")):
            raise SyncReject("absolute-path")
        check_project(workspace, text, out / args.run_id / "candidate-project.yaml")
    except SyncReject as exc:
        return blocked(args, stage_path, status, exc.reason, git_roots, before_hash)
    dirty = {path for root in git_roots for path in root["dirty"]}
    if PROJECT in dirty:
        return blocked(args, stage_path, status, "external-dirty", git_roots, before_hash)
    action = "replace" if project.is_file() else "create"
    if project.is_file() and profile.is_file() and project.read_bytes() != text.encode("utf-8"):
        return blocked(args, stage_path, status, "coexistence", git_roots, before_hash)
    if project.is_file() and project.read_bytes() == text.encode("utf-8"):
        result = prepare_files(
            workspace,
            args.run_id,
            out,
            args.workspace_name,
            [
                {
                    "path": PROJECT,
                    "action": "replace",
                    "managedRegion": "whole",
                    "content": text,
                }
            ],
        )
        dump_text(
            stage_path,
            stage_payload(
                args,
                "verified",
                0,
                status,
                "zero_diff",
                before_hash,
                before_hash,
                git_roots,
            ),
        )
        return emit(
            {
                "result": "zero_diff",
                "state": "verified",
                "localStatus": status,
                "cutoverComplete": False,
                "shimDeleted": False,
                "runId": args.run_id,
                "evidencePath": result["manifest"],
            },
            0,
        )
    result = prepare_files(
        workspace,
        args.run_id,
        out,
        args.workspace_name,
        [
            {
                "path": PROJECT,
                "action": action,
                "managedRegion": "whole",
                "content": text,
            }
        ],
    )
    applied = apply_saved(workspace, out / result["manifest"])
    if applied["result"] != "applied":
        return blocked(args, stage_path, status, applied["result"], git_roots, before_hash)
    after_hash = digest(project.read_bytes())
    dump_text(
        stage_path,
        stage_payload(args, "verified", 0, status, None, before_hash, after_hash, git_roots),
    )
    return emit(
        {
            "result": "applied",
            "state": "verified",
            "localStatus": status,
            "cutoverComplete": False,
            "shimDeleted": False,
            "runId": args.run_id,
            "evidencePath": result["manifest"],
        },
        0,
    )


def cmd_rollback(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--mapping", required=True)
    args = parser.parse_args(argv)
    workspace = Path(args.workspace)
    manifest_path = Path(args.manifest)
    mapping = yaml.safe_load(Path(args.mapping).read_text(encoding="utf-8"))
    result = rollback_saved(workspace, manifest_path)
    if result["state"] == "rolled_back":
        if legacy_read(workspace, mapping):
            result["legacyRead"] = "ok"
        else:
            manifest = load_manifest(manifest_path)
            manifest["state"] = "rollback_failed"
            save_manifest(manifest_path, manifest)
            result = {"result": "rollback_failed", "state": "rollback_failed", "legacyRead": "failed"}
    stage_path = manifest_path.parent / "stage.yaml"
    if stage_path.is_file():
        stage = yaml.safe_load(stage_path.read_text(encoding="utf-8"))
        stage["state"] = result["state"] if result["state"] == "rollback_failed" else "rolled_back"
        stage["exitCode"] = 0 if stage["state"] == "rolled_back" else 5
        stage["cutoverComplete"] = False
        dump_text(stage_path, stage)
    return emit(result, 0 if result["state"] == "rolled_back" else 5)


def _stage_projects(stages):
    projects = {}
    for item in stages:
        workspace = item.get("workspace")
        if workspace not in ("demo", "mcp"):
            continue
        projects[workspace] = {
            "phase": item.get("phase"),
            "state": item.get("state"),
            "runId": item.get("runId"),
        }
    return projects


def cmd_gate(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", action="append", required=True)
    parser.add_argument("--library")
    parser.add_argument("--roster")
    parser.add_argument("--machines")
    parser.add_argument("--retirement")
    args = parser.parse_args(argv)
    stages = [yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {} for path in args.stage]
    states = [item.get("state") for item in stages]
    for name in BLOCKERS:
        if name in states:
            return emit({"cutoverComplete": False, "reason": name}, 0)
    if not args.library or not args.roster:
        return emit({"cutoverComplete": False, "reason": "unverified"}, 0)
    machines = []
    if args.machines:
        loaded = yaml.safe_load(Path(args.machines).read_text(encoding="utf-8")) or []
        if not isinstance(loaded, list):
            return emit({"cutoverComplete": False, "reason": "unverified"}, 0)
        machines = loaded
    retirement = None
    if args.retirement:
        retirement = yaml.safe_load(Path(args.retirement).read_text(encoding="utf-8")) or {}
        if not isinstance(retirement, dict):
            return emit({"cutoverComplete": False, "reason": "unverified"}, 0)
    result = check_release(
        args.library,
        args.roster,
        machines,
        _stage_projects(stages),
        retirement_result=retirement,
    )
    if result.get("cutoverComplete") is True:
        return emit({"cutoverComplete": True, "reason": None}, 0)
    return emit({"cutoverComplete": False, "reason": "unverified"}, 0)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "rollback":
        return cmd_rollback(argv[1:])
    if argv and argv[0] == "gate":
        return cmd_gate(argv[1:])
    return cmd_migrate(argv)


if __name__ == "__main__":
    sys.exit(main())
