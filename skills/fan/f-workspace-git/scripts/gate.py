#!/usr/bin/env python3
"""Git 写前门禁。先看策略 decision，再匹配授权，再复核现场，最后才可能写入。"""

import hashlib
import subprocess
from pathlib import Path

DECISIONS = {"allow", "deny", "unknown"}
WRITE_OPS = {"add", "commit", "switch", "worktree-add"}
SNAPSHOT_FIELDS = (
    "project_root",
    "declared_repo_root",
    "head",
    "branch",
    "refs",
    "ignore_summary",
    "occupancy",
    "path_scope",
)
LIVE_FIELDS = (
    "project_root",
    "declared_repo_root",
    "head",
    "branch",
    "refs",
    "ignore_summary",
    "occupancy",
)
AUTH_FIELDS = ("repository_role", "operation", "source_ref", "target_ref")


def _git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
    )


def _git_text(repo, *args):
    result = _git(repo, *args)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout.strip()


def _norm(path):
    return str(Path(path).resolve())


def ignore_summary(repo):
    repo = Path(repo)
    parts = []
    gitignore = repo / ".gitignore"
    if gitignore.is_file():
        parts.append(gitignore.read_bytes())
    located = _git(repo, "rev-parse", "--git-path", "info/exclude")
    if located.returncode == 0:
        exclude = Path(located.stdout.strip())
        if not exclude.is_absolute():
            exclude = repo / exclude
        if exclude.is_file():
            parts.append(exclude.read_bytes())
    return hashlib.sha256(b"\0".join(parts)).hexdigest()


def occupancy(repo):
    result = _git(repo, "worktree", "list", "--porcelain")
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git worktree list failed")
    return hashlib.sha256(result.stdout.encode()).hexdigest()


def probe(workspace, repo):
    workspace = Path(workspace)
    repo = Path(repo)
    head = _git_text(repo, "rev-parse", "HEAD")
    branch = _git_text(repo, "branch", "--show-current")
    refs = {"HEAD": head}
    if branch:
        refs[f"refs/heads/{branch}"] = head
    return {
        "project_root": _norm(workspace),
        "declared_repo_root": _norm(_git_text(repo, "rev-parse", "--show-toplevel")),
        "head": head,
        "branch": branch,
        "refs": refs,
        "ignore_summary": ignore_summary(repo),
        "occupancy": occupancy(repo),
        "path_scope": None,
    }


def _structured(policy):
    return isinstance(policy, dict) and policy.get("decision") in DECISIONS


def _deny(reason, diagnostics, site):
    return {
        "decision": "deny",
        "reason_code": reason,
        "diagnostics": diagnostics,
        "site": site,
        "performed": None,
    }


def _canonical_relative(path):
    text = str(path).replace("\\", "/")
    if text.startswith("/") or any(part == ".." for part in text.split("/")):
        return None
    parts = [part for part in text.split("/") if part not in {"", "."}]
    return "/".join(parts)


def _scope_items(scope):
    if not isinstance(scope, (list, tuple)) or not scope:
        return None
    items = []
    for item in scope:
        text = str(item).replace("\\", "/")
        canonical = _canonical_relative(text)
        if canonical is None or not text or (not canonical and set(text) - {"."}):
            return None
        items.append(canonical)
    return items


def _within_scope(rel, scope, repo):
    root = Path(repo).resolve()
    relative = _canonical_relative(rel)
    items = _scope_items(scope)
    if relative is None or items is None:
        return False
    try:
        (root / relative).resolve().relative_to(root)
    except ValueError:
        return False
    for item in items:
        if relative == item or relative.startswith(item + "/"):
            return True
    return False


def _diff_refs(expected, actual):
    if not isinstance(expected, dict):
        return [{"field": "refs", "expected": "mapping", "actual": expected}]
    diagnostics = []
    actual = actual if isinstance(actual, dict) else {}
    for key, value in expected.items():
        got = actual.get(key)
        if got != value:
            diagnostics.append({"field": f"refs.{key}", "expected": value, "actual": got})
    return diagnostics


def _match_authorization(policy, authorization):
    if not isinstance(authorization, dict):
        return [{"field": "authorization", "expected": "present", "actual": None}]
    diagnostics = []
    for field in AUTH_FIELDS:
        if field not in policy or policy.get(field) in (None, ""):
            diagnostics.append({"field": field, "expected": "present", "actual": None})
            continue
        if field not in authorization or authorization.get(field) in (None, ""):
            diagnostics.append({"field": field, "expected": policy.get(field), "actual": None})
            continue
        expected = policy.get(field)
        actual = authorization.get(field)
        if expected != actual:
            diagnostics.append({"field": field, "expected": expected, "actual": actual})
    if "path_scope" not in authorization:
        diagnostics.append({"field": "path_scope", "expected": "present", "actual": None})
    return diagnostics


def _match_snapshot(request):
    snapshot = request.get("snapshot")
    if not isinstance(snapshot, dict):
        return [
            {"field": field, "expected": "present", "actual": None} for field in SNAPSHOT_FIELDS
        ]
    diagnostics = []
    live = probe(request["workspace"], request["repo"])
    for field in LIVE_FIELDS:
        if field not in snapshot:
            diagnostics.append({"field": field, "expected": "present", "actual": None})
            continue
        expected = snapshot[field]
        actual = live[field]
        if field in {"project_root", "declared_repo_root"}:
            if _norm(expected) != _norm(actual):
                diagnostics.append({"field": field, "expected": expected, "actual": actual})
        elif field == "refs":
            diagnostics.extend(_diff_refs(expected, actual))
        elif expected != actual:
            diagnostics.append({"field": field, "expected": expected, "actual": actual})
    authorization = request.get("authorization") or {}
    if "path_scope" not in snapshot:
        diagnostics.append({"field": "path_scope", "expected": "present", "actual": None})
    else:
        auth_scope = authorization.get("path_scope")
        auth_items = _scope_items(auth_scope)
        snapshot_items = _scope_items(snapshot["path_scope"])
        if auth_items is None or snapshot_items is None or auth_items != snapshot_items:
            diagnostics.append(
                {"field": "path_scope", "expected": snapshot["path_scope"], "actual": auth_scope}
            )
        for rel in request.get("paths") or []:
            if not _within_scope(rel, snapshot["path_scope"], request["repo"]):
                diagnostics.append(
                    {"field": "path_scope", "expected": snapshot["path_scope"], "actual": rel}
                )
    return diagnostics


def _toplevel(path):
    result = _git(path, "rev-parse", "--show-toplevel")
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def _foreign_repo(root, path):
    if not path.exists():
        return False
    start = path if path.is_dir() else path.parent
    top = _toplevel(start)
    if top is None:
        return False
    return Path(top).resolve() != root


def _tree_contains_foreign_repo(root, directory):
    if not directory.is_dir():
        return _foreign_repo(root, directory)
    if directory.resolve() != root and _foreign_repo(root, directory):
        return True
    try:
        children = list(directory.iterdir())
    except OSError:
        return False
    for child in children:
        if child.is_symlink():
            continue
        if child.name == ".git":
            if directory.resolve() != root:
                return True
            continue
        if child.is_dir() and _tree_contains_foreign_repo(root, child):
            return True
    return False


def _path_records_child_repo(repo, rel):
    root = Path(repo).resolve()
    text = str(rel).replace("\\", "/")
    candidate = root if text in {"", "."} else root / text
    try:
        (candidate if candidate.exists() else candidate.parent).resolve().relative_to(root)
    except ValueError:
        return False
    if not candidate.exists():
        return _foreign_repo(root, candidate)
    return _tree_contains_foreign_repo(root, candidate)


def _request_operation_mismatch(request, policy):
    requested = request.get("operation")
    decided = policy.get("operation")
    if requested == decided:
        return []
    return [{"field": "operation", "expected": decided, "actual": requested}]


def _ancestor_boundary(request, policy):
    if policy.get("repository_role") != "ancestor":
        return []
    operation = policy.get("operation")
    identity = {"field": "repository_role", "expected": "ancestor", "actual": "ancestor"}
    if operation in {"switch", "worktree-add"}:
        return [
            identity,
            {"field": "operation", "expected": "no-branch-switch-or-worktree", "actual": operation},
        ]
    hits = [rel for rel in (request.get("paths") or []) if _path_records_child_repo(request["repo"], rel)]
    if not hits:
        return []
    return [identity] + [
        {"field": "path", "expected": "ancestor-owned", "actual": rel} for rel in hits
    ]


def evaluate(request):
    operation = request.get("operation")
    if operation == "query":
        return {
            "decision": "allow",
            "reason_code": "read_only",
            "diagnostics": [],
            "site": probe(request["workspace"], request["repo"]),
            "performed": "query",
        }
    site = probe(request["workspace"], request["repo"])
    policy = request.get("policy")
    if operation not in WRITE_OPS or not _structured(policy):
        return _deny(
            "missing_policy_decision",
            [{"field": "policy", "expected": "structured decision", "actual": None}],
            site,
        )
    if policy["decision"] == "unknown":
        return _deny("unknown_decision", [], site)
    if policy["decision"] == "deny":
        return _deny(policy.get("reason_code") or "policy_denied", [], site)
    auth_diagnostics = _match_authorization(policy, request.get("authorization"))
    if auth_diagnostics:
        return _deny("authorization_mismatch", auth_diagnostics, site)
    verb_diagnostics = _request_operation_mismatch(request, policy)
    if verb_diagnostics:
        return _deny("operation_mismatch", verb_diagnostics, site)
    snapshot_diagnostics = _match_snapshot(request)
    if snapshot_diagnostics:
        return _deny("snapshot_mismatch", snapshot_diagnostics, site)
    boundary = _ancestor_boundary(request, policy)
    if boundary:
        return _deny("ancestor_boundary", boundary, site)
    if policy.get("repository_role") not in {"ancestor", "child", "reference"}:
        return _deny(
            "uncertain",
            [{"field": "repository_role", "expected": "ancestor|child|reference", "actual": policy.get("repository_role")}],
            site,
        )
    return {
        "decision": "allow",
        "reason_code": policy.get("reason_code") or "allow",
        "diagnostics": [],
        "site": site,
        "performed": None,
    }


def _git_add(request):
    paths = [str(path) for path in request.get("paths") or []]
    if not paths:
        raise RuntimeError("add requires paths")
    normalized = [_canonical_relative(path) for path in paths]
    if any(path is None or not path for path in normalized):
        raise RuntimeError("add requires safe repository-relative paths")
    result = subprocess.run(
        [
            "git",
            "-C",
            str(request["repo"]),
            "--literal-pathspecs",
            "add",
            "--pathspec-from-file=-",
            "--pathspec-file-nul",
        ],
        input="\0".join(normalized) + "\0",
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git add failed")


def execute(request):
    result = evaluate(request)
    if result["decision"] != "allow" or request.get("operation") == "query":
        result["performed"] = None if result["decision"] != "allow" else "query"
        return result
    decided = (request.get("policy") or {}).get("operation")
    if decided != request.get("operation"):
        return _deny(
            "operation_mismatch",
            [{"field": "operation", "expected": decided, "actual": request.get("operation")}],
            result.get("site"),
        )
    if decided == "add":
        _git_add(request)
        result["performed"] = "add"
        return result
    result["decision"] = "deny"
    result["reason_code"] = "unsupported_operation"
    result["performed"] = None
    return result
