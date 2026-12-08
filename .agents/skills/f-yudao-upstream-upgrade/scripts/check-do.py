#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 system/infra 的 DO 字段是否都能在目标库找到同名列。

只解析 ``yudao-boot-mini`` 下 ``yudao-module-system`` 与
``yudao-module-infra`` 的 ``*DO.java``：

    * 取 ``@TableName`` 的表名；
    * 跳过 ``@TableField(exist = false)``、static、``serialVersionUID``；
    * 跳过 ``BaseDO`` / ``TenantBaseDO`` 的继承字段；
    * 字段默认按驼峰转下划线，``@TableField("x")`` / ``@TableId("x")`` 覆盖列名。

通过 ``docker exec <container> mysql`` 查询 ``information_schema.COLUMNS``。
有缺失列 / 缺失表 exit 1；全部命中 exit 0；参数或查询错误 exit 2。

用法:
    MYSQL_PWD=... python3 check-do.py --workspace <ws> --target-db <db>
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

DO_MODULES = ("yudao-module-system", "yudao-module-infra")
DATA_OBJECT_DIR = Path("dal") / "dataobject"
BASE_DO_FIELDS = {"creator", "create_time", "updater", "update_time", "deleted"}
TENANT_BASE_DO_FIELDS = BASE_DO_FIELDS | {"tenant_id"}

COMMENT_RE = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
CLASS_RE = re.compile(
    r"(?:public\s+)?(?:abstract\s+)?class\s+(\w+)"
    r"(?:\s+extends\s+([\w.]+))?[^{]*\{",
    re.S,
)
TABLE_RE = re.compile(
    r'@TableName\s*\(\s*(?:[^)]*?value\s*=\s*)?"([^"]+)"'
)
ANNOTATION_RE = re.compile(r"@\w+(?:\([^)]*\))?", re.S)
EXIST_FALSE_RE = re.compile(r"@TableField\s*\([^)]*\bexist\s*=\s*false\b")
COLUMN_RE = re.compile(
    r'@Table(?:Field|Id)\s*\(\s*(?:[^)]*?value\s*=\s*)?"([^"]+)"'
)


class CheckError(Exception):
    """参数、文件读取或数据库查询失败。"""


def camel_to_snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def strip_comments(text: str) -> str:
    return COMMENT_RE.sub("", text)


def class_body(text: str) -> Tuple[str, str, str]:
    """返回 (类名, 父类, 顶层类体)；找不到时抛 CheckError。"""
    match = CLASS_RE.search(text)
    if match is None:
        raise CheckError("class declaration not found")
    start = text.find("{", match.start())
    if start < 0:
        raise CheckError("class body not found")
    depth = 0
    for index in range(start, len(text)):
        char = text[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return match.group(1), match.group(2) or "", text[start + 1:index]
    raise CheckError("class body is not closed")


def drop_nested_blocks(body: str) -> str:
    """去掉方法体/嵌套类；只留下顶层字段声明。"""
    out: List[str] = []
    depth = 0
    index = 0
    while index < len(body):
        char = body[index]
        if char == "{":
            if depth == 0:
                # 顶层 { 来自方法或嵌套类，整块跳过。
                depth = 1
            else:
                depth += 1
            index += 1
            continue
        if char == "}":
            if depth > 0:
                depth -= 1
            index += 1
            continue
        if depth == 0:
            out.append(char)
        index += 1
    return "".join(out)


def parse_do(path: Path) -> Tuple[str, str, List[Tuple[str, str]]]:
    """返回 (类名, 表名, [(列名, 字段名)])。"""
    raw = path.read_text(encoding="utf-8", errors="replace")
    text = strip_comments(raw)
    table_match = TABLE_RE.search(text)
    if table_match is None:
        raise CheckError("{}: @TableName missing".format(path))
    table = table_match.group(1)
    class_name, parent, body = class_body(text)
    inherited: Set[str] = set()
    if parent.endswith("TenantBaseDO"):
        inherited = TENANT_BASE_DO_FIELDS
    elif parent.endswith("BaseDO"):
        inherited = BASE_DO_FIELDS
    body = drop_nested_blocks(body)
    columns: List[Tuple[str, str]] = []
    for statement in body.split(";"):
        statement = statement.strip()
        if not statement:
            continue
        annotations = " ".join(ANNOTATION_RE.findall(statement))
        declaration = ANNOTATION_RE.sub(" ", statement)
        declaration = declaration.split("=", 1)[0].strip()
        if not declaration or "(" in declaration or declaration.endswith(")"):
            continue
        tokens = re.findall(r"[A-Za-z_]\w*", declaration)
        if len(tokens) < 2:
            continue
        if "static" in tokens:
            continue
        name = tokens[-1]
        if name == "serialVersionUID":
            continue
        if EXIST_FALSE_RE.search(annotations):
            continue
        column_match = COLUMN_RE.search(annotations)
        column = (
            column_match.group(1)
            if column_match is not None
            else camel_to_snake(name)
        )
        if column in inherited:
            continue
        columns.append((column, name))
    return class_name, table, columns


def collect_dos(workspace: Path) -> Tuple[Dict[str, Dict[str, Set[str]]], List[str]]:
    """表名 -> {列名: {DO 类名}}，并标记缺失 @TableName 的错误。"""
    tables: Dict[str, Dict[str, Set[str]]] = {}
    errors: List[str] = []
    for module in DO_MODULES:
        root = workspace / "yudao-boot-mini" / module / "src" / "main" / "java"
        if not root.is_dir():
            errors.append("module not found: {}".format(root))
            continue
        for path in sorted(root.rglob("*DO.java")):
            if DATA_OBJECT_DIR.as_posix() not in path.as_posix():
                continue
            try:
                class_name, table, columns = parse_do(path)
            except (OSError, CheckError) as exc:
                errors.append("{}: {}".format(path, exc))
                continue
            table_columns = tables.setdefault(table, {})
            for column, _field in columns:
                table_columns.setdefault(column, set()).add(class_name)
    return tables, errors


def sql_quote(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'"


def query_columns(
    container: str, user: str, database: str
) -> Set[Tuple[str, str]]:
    password = os.environ.get("MYSQL_PWD")
    if not password:
        raise CheckError("MYSQL_PWD is required")
    sql = (
        "SELECT TABLE_NAME, COLUMN_NAME FROM information_schema.COLUMNS "
        "WHERE TABLE_SCHEMA = {}".format(sql_quote(database))
    )
    command = [
        "docker",
        "exec",
        "-i",
        "-e",
        "MYSQL_PWD",
        container,
        "mysql",
        "--default-character-set=utf8mb4",
        "-N",
        "-B",
        "-u" + user,
        "-e",
        sql,
    ]
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            env=os.environ.copy(),
        )
    except OSError as exc:
        raise CheckError("docker/mysql not runnable: {}".format(exc))
    if result.returncode != 0:
        raise CheckError(
            "information_schema query failed: {}".format(
                (result.stderr or result.stdout).strip()
            )
        )
    columns: Set[Tuple[str, str]] = set()
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        cells = line.split("\t")
        if len(cells) != 2:
            raise CheckError("unexpected mysql row: {}".format(line))
        columns.add((cells[0], cells[1]))
    return columns


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="check-do.py",
        description="校验 system/infra DO 字段与目标库列一致。",
    )
    parser.add_argument("--workspace", required=True, help="工作区根目录")
    parser.add_argument("--target-db", required=True, help="要查询的数据库名")
    parser.add_argument(
        "--mysql-container",
        default=os.environ.get("MYSQL_CONTAINER", "mysql8"),
        help="MySQL 容器名（默认 mysql8）",
    )
    parser.add_argument(
        "--mysql-user",
        default=os.environ.get("MYSQL_USER", "root"),
        help="MySQL 用户（默认 root）",
    )
    return parser


def main(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    workspace = Path(args.workspace)
    if not workspace.is_dir():
        print("check-do: workspace not found: {}".format(workspace), file=sys.stderr)
        return 2
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", args.target_db):
        print("check-do: invalid --target-db: {}".format(args.target_db), file=sys.stderr)
        return 2

    tables, errors = collect_dos(workspace)
    if errors:
        for error in errors:
            print("check-do: {}".format(error), file=sys.stderr)
        return 2
    if not tables:
        print("check-do: no *DO.java found", file=sys.stderr)
        return 2

    try:
        actual = query_columns(
            args.mysql_container, args.mysql_user, args.target_db
        )
    except CheckError as exc:
        print("check-do: {}".format(exc), file=sys.stderr)
        return 2

    missing: List[str] = []
    checked = 0
    for table in sorted(tables):
        table_actual = {column for name, column in actual if name == table}
        if not table_actual:
            missing.append(
                "missing table: {} ({})".format(
                    table, ",".join(sorted(set().union(*tables[table].values())))
                )
            )
            continue
        for column in sorted(tables[table]):
            checked += 1
            if column not in table_actual:
                missing.append(
                    "missing column: {}.{} ({})".format(
                        table,
                        column,
                        ",".join(sorted(tables[table][column])),
                    )
                )

    if missing:
        for item in missing:
            print(item, file=sys.stderr)
        print(
            "check-do: FAIL（缺失 {} 项，已检查 {} 列）".format(
                len(missing), checked
            ),
            file=sys.stderr,
        )
        return 1
    print(
        "check-do: PASS（{} 张表、{} 列）".format(len(tables), checked)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
