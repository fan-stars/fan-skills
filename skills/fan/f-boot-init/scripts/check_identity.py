#!/usr/bin/env python3
"""只读检查初始化后的模板身份残留与说明文档家目录绝对路径。"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

TOKEN_RE = re.compile(r"fan-base-vue3|fan-base|fan_base|cn\.fanstars\.base")
HOME_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:"
    r"/(?:Users|home)/[A-Za-z0-9._-]+/"
    r"|[Cc]:\\Users\\[^\\\s\"'<>]+\\"
    r")"
)
POM_URL_RE = re.compile(
    r"<url>\s*(https://gitee\.com/fan-stars/fan-base(?:/[^\s<]*)?)\s*</url>"
)
TEMPLATE_PACKAGE_URL_RE = re.compile(
    r"^(?:(?:git\+)?https?://gitee\.com/fan-stars/fan-base-vue3(?:\.git)?(?:/[^\s]*)?"
    r"|git@gitee\.com:fan-stars/fan-base-vue3(?:\.git)?)$"
)
EXCLUDED_DIRS = {
    ".git",
    "target",
    "node_modules",
    "dist",
    ".cache",
    "logs",
    "log",
    "cache",
    "caches",
    ".npm",
    ".pnpm-store",
    ".yarn",
    ".turbo",
    ".parcel-cache",
    ".vite",
    ".next",
    ".nuxt",
    ".output",
    ".nyc_output",
    "coverage",
}
EXCLUDED_FILES = {
    ".git",
    ".cache",
    ".flattened-pom.xml",
    "pom.xml.flattened",
    "pnpm-lock.yaml",
    "package-lock.json",
    "npm-shrinkwrap.json",
    "yarn.lock",
    "bun.lock",
    "bun.lockb",
    "composer.lock",
    "Cargo.lock",
    "poetry.lock",
    "Pipfile.lock",
    "Gemfile.lock",
    "flake.lock",
}
EXCLUDED_SUFFIXES = (".log", ".lock", ".lockb")


class ScanError(Exception):
    pass


def _excluded_dir(name):
    return name in EXCLUDED_DIRS or name.startswith("dist-")


def _excluded_file(name):
    return name in EXCLUDED_FILES or name.endswith(EXCLUDED_SUFFIXES)


def _raise_walk_error(error):
    raise error


def _walk_files(root):
    root = Path(root)
    if root.is_symlink():
        raise ScanError("scan root is a symlink: {}".format(root))
    if not root.exists():
        raise ScanError("scan root does not exist: {}".format(root))
    if not root.is_dir():
        raise ScanError("scan root is not a directory: {}".format(root))
    for dirpath, dirnames, filenames in os.walk(
        str(root),
        topdown=True,
        followlinks=False,
        onerror=_raise_walk_error,
    ):
        kept = []
        for name in sorted(dirnames):
            if _excluded_dir(name):
                continue
            child = os.path.join(dirpath, name)
            if os.path.islink(child):
                raise ScanError("symlinked directory in scan tree: {}".format(child))
            kept.append(name)
        dirnames[:] = kept
        for name in sorted(filenames):
            if _excluded_file(name):
                continue
            path = Path(dirpath) / name
            if path.is_symlink():
                raise ScanError("symlinked file in scan tree: {}".format(path))
            if not path.is_file():
                continue
            yield path


def _read_text(path):
    if path.is_symlink() or not path.is_file():
        return None
    data = path.read_bytes()
    if b"\x00" in data:
        return None
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None


def _mask(text, spans):
    if not spans:
        return text
    chars = list(text)
    for start, end in spans:
        for index in range(max(0, start), min(end, len(chars))):
            if chars[index] not in "\r\n":
                chars[index] = " "
    return "".join(chars)


def _mask_pom_urls(text):
    return _mask(text, [(match.start(1), match.end(1)) for match in POM_URL_RE.finditer(text)])


def _json_string_spans(text):
    """返回 JSON 字符串节点的 (起, 止, 路径, 值)；对象键不计入。"""
    spans = []
    length = len(text)
    scanstring = json.decoder.scanstring

    def skip(index):
        while index < length and text[index] in " \t\r\n":
            index += 1
        return index

    def parse(index, path):
        index = skip(index)
        if index >= length:
            raise ValueError("unexpected end")
        char = text[index]
        if char == "{":
            index = skip(index + 1)
            if index < length and text[index] == "}":
                return index + 1
            while True:
                index = skip(index)
                if index >= length or text[index] != '"':
                    raise ValueError("expected object key")
                key, index = scanstring(text, index + 1)
                index = skip(index)
                if index >= length or text[index] != ":":
                    raise ValueError("expected colon")
                index = parse(index + 1, path + (key,))
                index = skip(index)
                if index < length and text[index] == ",":
                    index += 1
                    continue
                if index < length and text[index] == "}":
                    return index + 1
                raise ValueError("expected object end")
        if char == "[":
            index = skip(index + 1)
            if index < length and text[index] == "]":
                return index + 1
            item = 0
            while True:
                index = parse(index, path + (item,))
                item += 1
                index = skip(index)
                if index < length and text[index] == ",":
                    index += 1
                    continue
                if index < length and text[index] == "]":
                    return index + 1
                raise ValueError("expected array end")
        if char == '"':
            value, end = scanstring(text, index + 1)
            spans.append((index, end, path, value))
            return end
        match = re.match(
            r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null",
            text[index:],
        )
        if not match:
            raise ValueError("invalid JSON value")
        return index + match.end()

    end = parse(0, ())
    if skip(end) != length:
        raise ValueError("trailing JSON data")
    return spans


def _mask_package_urls(text):
    try:
        spans = _json_string_spans(text)
    except (ValueError, IndexError):
        return text
    allowed_paths = {
        ("repository", "url"),
        ("bugs", "url"),
        ("homepage",),
    }
    allowed = []
    for start, end, path, value in spans:
        if path in allowed_paths and isinstance(value, str) and TEMPLATE_PACKAGE_URL_RE.match(value):
            allowed.append((start, end))
    return _mask(text, allowed)


def _matching_lines(text, pattern):
    for number, line in enumerate(text.splitlines(), 1):
        if pattern.search(line):
            yield number


def _format(items):
    items.sort(key=lambda item: (item[0], item[1], item[2]))
    return ["{}:{}:{}".format(path, line, category) for path, line, category in items]


def scan_repo_tokens(workspace, backend, frontend, frontend_target_url=None):
    """扫描前后端子仓源码中的模板身份残留。"""
    workspace = Path(workspace)
    if not workspace.is_dir():
        raise ScanError("workspace not found: {}".format(workspace))
    has_frontend_target = bool(str(frontend_target_url or "").strip())
    found = []
    repos = (
        ("backend", backend),
        ("frontend", frontend),
    )
    for role, directory in repos:
        root = workspace / directory
        if root.is_symlink():
            raise ScanError("{} directory is a symlink: {}".format(role, root))
        if not root.exists():
            raise ScanError("{} directory does not exist: {}".format(role, root))
        if not root.is_dir():
            raise ScanError("{} path is not a directory: {}".format(role, root))
        for path in _walk_files(root):
            text = _read_text(path)
            if text is None:
                continue
            masked = text
            if role == "backend" and path.name == "pom.xml":
                masked = _mask_pom_urls(masked)
            elif (
                role == "frontend"
                and path.name == "package.json"
                and not has_frontend_target
            ):
                masked = _mask_package_urls(masked)
            relative = path.relative_to(workspace).as_posix()
            for line in _matching_lines(masked, TOKEN_RE):
                found.append((relative, line, "repo-token"))
    return _format(found)


def scan_doc_paths(workspace):
    """扫描 AGENTS、openspec 与 .fan-skills 文档中的家目录绝对路径。"""
    workspace = Path(workspace)
    if not workspace.is_dir():
        raise ScanError("workspace not found: {}".format(workspace))
    candidates = []
    agents = workspace / "AGENTS.md"
    if agents.is_symlink():
        raise ScanError("AGENTS.md is a symlink: {}".format(agents))
    if agents.exists():
        if not agents.is_file():
            raise ScanError("AGENTS.md is not a file: {}".format(agents))
        candidates.append(agents)
    for root_name in ("openspec", ".fan-skills"):
        root = workspace / root_name
        if root.is_symlink():
            raise ScanError("{} is a symlink: {}".format(root_name, root))
        if not root.exists():
            continue
        if not root.is_dir():
            raise ScanError("{} is not a directory: {}".format(root_name, root))
        candidates.extend(_walk_files(root))
    seen = set()
    found = []
    for path in candidates:
        key = str(path)
        if key in seen:
            continue
        seen.add(key)
        text = _read_text(path)
        if text is None:
            continue
        relative = path.relative_to(workspace).as_posix()
        for line in _matching_lines(text, HOME_PATH_RE):
            found.append((relative, line, "absolute-path"))
    return _format(found)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--backend", required=True)
    parser.add_argument("--frontend", required=True)
    parser.add_argument("--frontend-target-url")
    parser.add_argument("--scope", choices=("repos", "docs", "all"), default="all")
    args = parser.parse_args(argv)
    workspace = Path(args.workspace)
    if not workspace.is_dir():
        print("check_identity: workspace not found: {}".format(args.workspace), file=sys.stderr)
        return 1
    try:
        found = []
        if args.scope in ("repos", "all"):
            found.extend(
                scan_repo_tokens(
                    workspace,
                    args.backend,
                    args.frontend,
                    args.frontend_target_url,
                )
            )
        if args.scope in ("docs", "all"):
            found.extend(scan_doc_paths(workspace))
    except (OSError, ScanError) as error:
        print("check_identity: {}".format(error), file=sys.stderr)
        return 1
    if found:
        for item in found:
            print(item, file=sys.stderr)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
