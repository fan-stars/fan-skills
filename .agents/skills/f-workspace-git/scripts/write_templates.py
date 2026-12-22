#!/usr/bin/env python3
"""按需写出 f-workspace-rules 原始模板：缺哪份写哪份，已存在不覆盖。"""

import argparse
import subprocess
import sys
from pathlib import Path

MARKERS = (
    "AGENTS.md",
    "openspec/config.yaml",
    ".fan-skills/f-boot/project.yaml",
)
DEFAULT_TEMPLATES = (
    Path(__file__).resolve().parents[2] / "f-workspace-rules" / "references"
)


def git_toplevel(path):
    try:
        proc = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    text = proc.stdout.strip()
    if not text:
        return None
    try:
        return Path(text).resolve()
    except OSError:
        return None


def is_repo_root(path):
    return git_toplevel(path) == Path(path).resolve()


def outermost_git(start):
    found = None
    current = start if start.is_dir() else start.parent
    while True:
        if (current / ".git").exists() and is_repo_root(current):
            found = current
        parent = current.parent
        if parent == current:
            return found
        current = parent


def has_marker(path):
    return any((path / marker).is_file() for marker in MARKERS)


def under_reference(ancestor, path):
    try:
        relative = path.resolve().relative_to(ancestor.resolve())
    except ValueError:
        return False
    return "reference" in relative.parts


def inside_nested_git(ancestor, path):
    current = path if path.is_dir() else path.parent
    while current != ancestor:
        if (current / ".git").exists() and is_repo_root(current):
            return True
        parent = current.parent
        if parent == current:
            return False
        current = parent
    return False


def find_workspace(start):
    """工作区根是祖先仓里、不在嵌套仓内、含标记文件的最深目录。不把 reference/ 当成工作区。"""
    start = start.resolve()
    if start.is_file():
        start = start.parent
    if not start.exists():
        return start
    ancestor = outermost_git(start)
    if ancestor is None:
        return start

    def acceptable(path):
        if under_reference(ancestor, path):
            return False
        if inside_nested_git(ancestor, path):
            return False
        return has_marker(path)

    current = start
    while True:
        if acceptable(current):
            return current
        if current == ancestor:
            break
        current = current.parent
    current = start
    while True:
        if not under_reference(ancestor, current) and not inside_nested_git(ancestor, current):
            return current
        if current == ancestor:
            return ancestor
        current = current.parent


def check_target_path(workspace, target):
    current = Path(workspace)
    for part in target.relative_to(workspace).parts[:-1]:
        current = current / part
        if current.is_symlink():
            raise OSError(f"父目录是符号链接：{current}")
        if current.exists() and not current.is_dir():
            raise OSError(f"目标不是普通文件：{target}")
    try:
        target.parent.resolve().relative_to(Path(workspace).resolve())
    except ValueError:
        raise OSError(f"目标超出工作区：{target}")


def write_missing(workspace, templates_dir):
    workspace = Path(workspace)
    templates_dir = Path(templates_dir)
    plan = (
        (workspace / "AGENTS.md", templates_dir / "AGENTS.md"),
        (workspace / "openspec" / "config.yaml", templates_dir / "openspec.yaml"),
    )
    written = []
    created_dirs = []
    try:
        for target, template in plan:
            check_target_path(workspace, target)
            if target.is_symlink() or (target.exists() and not target.is_file()):
                raise OSError(f"目标不是普通文件：{target}")
            if target.exists():
                continue
            payload = template.read_bytes()
            missing = []
            current = target.parent
            while not current.exists():
                missing.append(current)
                current = current.parent
            for directory in reversed(missing):
                directory.mkdir()
                created_dirs.append(directory)
            written.append((target, payload))
            target.write_bytes(payload)
        for target, payload in written:
            if target.read_bytes() != payload:
                raise OSError(f"写出后与模板不一致：{target}")
    except OSError as exc:
        for target, _payload in reversed(written):
            try:
                target.unlink()
            except OSError:
                pass
        for directory in reversed(created_dirs):
            try:
                directory.rmdir()
            except OSError:
                pass
        print(f"校验失败：{exc}", file=sys.stderr)
        return 1
    for target, _payload in written:
        print(f"已写出：{target}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--templates-dir", default=str(DEFAULT_TEMPLATES))
    args = parser.parse_args(argv)
    given = Path(args.workspace)
    if not given.is_dir():
        print(f"workspace not found: {given}", file=sys.stderr)
        return 2
    templates_dir = Path(args.templates_dir)
    for name in ("AGENTS.md", "openspec.yaml"):
        if not (templates_dir / name).is_file():
            print(f"模板缺失：{templates_dir / name}", file=sys.stderr)
            return 2
    return write_missing(find_workspace(given), templates_dir)


if __name__ == "__main__":
    sys.exit(main())
