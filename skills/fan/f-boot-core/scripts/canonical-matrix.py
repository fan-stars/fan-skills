#!/usr/bin/env python3
"""规范化 Git 矩阵并比较。序列化字段是 where，不写 condition。"""

import argparse
import json
import re
import sys
from pathlib import Path

STATUSES = ("equal", "missing", "weaker", "conflict", "manual")


def sort_key(edge):
    return (
        edge["repositoryRole"],
        edge["sourcePattern"],
        edge["targetPattern"],
        edge["operation"],
        "" if edge["where"] is None else edge["where"],
        edge["decision"],
    )


def canonical_edge(raw):
    return {
        "repositoryRole": raw["repositoryRole"],
        "sourcePattern": raw["sourcePattern"],
        "targetPattern": raw["targetPattern"],
        "operation": raw["operation"],
        "where": raw.get("where"),
        "decision": raw["decision"],
    }


def canonicalize(edges):
    normalized = []
    for raw in edges:
        if "condition" in raw:
            raise ValueError("策略序列化字段是 where")
        normalized.append(canonical_edge(raw))
    return sorted(normalized, key=sort_key)


def identity(edge):
    return (
        edge["repositoryRole"],
        edge["sourcePattern"],
        edge["targetPattern"],
        edge["operation"],
        edge["where"],
    )


def pattern_match(pattern, value):
    if "*" not in pattern:
        return pattern == value
    return re.fullmatch("[^/]+".join(re.escape(part) for part in pattern.split("*")), value) is not None


def specificity(edge):
    def score(pattern):
        if "*" not in pattern:
            return (1, len(pattern))
        return (0, len(pattern) - pattern.count("*"))

    return (score(edge["sourcePattern"]), score(edge["targetPattern"]))


def decide(matrix, probe):
    edges = canonicalize(matrix.get("edges", []))
    excluded = matrix.get("excludedTargets") or []
    target_excluded = probe["targetPattern"] in excluded
    matched = []
    for edge in edges:
        if edge["repositoryRole"] != probe["repositoryRole"]:
            continue
        if edge["operation"] != probe["operation"]:
            continue
        if not pattern_match(edge["sourcePattern"], probe["sourcePattern"]):
            continue
        if not pattern_match(edge["targetPattern"], probe["targetPattern"]):
            continue
        if edge["where"] is not None and edge["where"] != probe.get("where"):
            continue
        if target_excluded and edge["decision"] == "allow":
            continue
        matched.append(edge)
    denies = [edge for edge in matched if edge["decision"] == "deny"]
    allows = [edge for edge in matched if edge["decision"] == "allow"]
    if denies:
        return {
            "decision": "deny",
            "matchedRule": max(denies, key=specificity),
            "reason": "deny-outranks-allow" if allows else "matched-deny",
        }
    if allows:
        return {
            "decision": "allow",
            "matchedRule": max(allows, key=specificity),
            "reason": "matched-allow",
        }
    if target_excluded:
        return {"decision": "deny", "matchedRule": None, "reason": "excluded-target"}
    return {"decision": "deny", "matchedRule": None, "reason": "default-deny"}


def matches_filter(edge, assertion):
    for field in ("repositoryRole", "sourcePattern", "targetPattern", "operation"):
        want = assertion[field]
        if want != "*" and edge.get(field) != want:
            return False
    want_where = assertion.get("where")
    if want_where is not None and edge.get("where") != want_where:
        return False
    return True


def evaluate(matrix):
    results = []
    for assertion in matrix["assertions"]:
        if assertion["expected"] == "absent":
            actual = "present" if any(matches_filter(edge, assertion) for edge in matrix["edges"]) else "absent"
        else:
            actual = decide(matrix, assertion)["decision"]
        results.append({
            "name": assertion["name"],
            "expected": assertion["expected"],
            "actual": actual,
            "ok": actual == assertion["expected"],
        })
    return results


def document_parts(document):
    if isinstance(document, list):
        return document, None
    edges = document.get("edges", [])
    if "excludedTargets" in document:
        return edges, list(document["excludedTargets"])
    return edges, None


def blank_summary():
    return {status: 0 for status in STATUSES}


def finish(items):
    summary = blank_summary()
    for item in items:
        summary[item["status"]] += 1
    zero_diff = all(item["status"] == "equal" for item in items)
    return {"items": items, "zero_diff": zero_diff, "summary": summary}


def compare(source, candidate):
    source_edges, source_excluded = document_parts(source)
    candidate_edges, candidate_excluded = document_parts(candidate)
    left = {identity(item): item for item in canonicalize(source_edges)}
    right = {identity(item): item for item in canonicalize(candidate_edges)}
    items = []
    keys = sorted(
        set(left) | set(right),
        key=lambda item: tuple("" if part is None else str(part) for part in item),
    )
    for key in keys:
        original = left.get(key)
        proposed = right.get(key)
        if original and proposed and original["decision"] == proposed["decision"]:
            status = "equal"
        elif original and proposed and original["decision"] == "deny" and proposed["decision"] == "allow":
            status = "weaker"
        elif original and proposed:
            status = "conflict"
        elif original:
            status = "missing"
        elif proposed["decision"] == "allow":
            status = "weaker"
        else:
            status = "conflict"
        items.append({"source": original, "candidate": proposed, "status": status})
    if source_excluded is None and candidate_excluded is None:
        return finish(items)
    if source_excluded is None or candidate_excluded is None:
        items.append({
            "source": None if source_excluded is None else {"excludedTargets": list(source_excluded)},
            "candidate": None if candidate_excluded is None else {"excludedTargets": list(candidate_excluded)},
            "status": "weaker" if candidate_excluded is None else "conflict",
        })
        return finish(items)
    for name in source_excluded:
        if name not in candidate_excluded:
            items.append({
                "source": {"excludedTarget": name},
                "candidate": None,
                "status": "weaker",
            })
    for name in candidate_excluded:
        if name not in source_excluded:
            items.append({
                "source": None,
                "candidate": {"excludedTarget": name},
                "status": "conflict",
            })
    return finish(items)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--candidate", required=True)
    args = parser.parse_args(argv)
    source = json.loads(Path(args.source).read_text(encoding="utf-8"))
    candidate = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
    print(json.dumps(compare(source, candidate), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
