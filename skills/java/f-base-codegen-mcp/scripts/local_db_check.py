"""本地开发库只读核对：表、字典类型、字典数据、菜单编号。只发 SELECT，不执行 DDL。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

IDENTIFIER = re.compile(r"^\w+$", re.ASCII)
DICT_TYPE_TABLE = "system_dict_type"
DICT_DATA_TABLE = "system_dict_data"
NOTICE = ("提示：MCP 数据源建表不等于本地库可用；"
          "核对只读，不执行 DDL，本地 DDL 需要用户授权。")


@dataclass
class Expectation:
    """本次生成的代码在本地库里需要的东西。"""

    module_sql: Path
    menu_table: str = "system_menu"
    tables: list[str] = field(default_factory=list)
    # 字典类型 → 期望的数据值；空列表表示不知道具体值，只要求至少有一行
    dicts: dict[str, list[str]] = field(default_factory=dict)
    # (编号, 名称, 路径, 父级编号, 权限)，只存在于本地库的目录没有 SQL 父级编号
    menus: list[tuple[int, str, str, int | None, str]] = field(default_factory=list)
    # 本地 SQL 里还没有编号的菜单名
    unnumbered_menus: list[str] = field(default_factory=list)


def _literal(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'"


def _name(value: str) -> str:
    if not IDENTIFIER.fullmatch(value):
        raise ValueError(f"非法的表名: {value!r}")
    return value


def _in(values: list[str]) -> str:
    return ", ".join(_literal(value) for value in values)


def _rows(output: str) -> list[list[str]]:
    return [line.split("\t") for line in output.splitlines() if line]


def _sql_source(sql_dir: Path, pattern: str, fallback: Path) -> str:
    """找出收录该对象的本地 SQL 文件；没有就给出应写入的模块文件。"""
    files = sorted(sql_dir.glob("*.sql")) + sorted((sql_dir / "upgrade").glob("*.sql"))
    regex = re.compile(pattern, re.I)
    found = [str(path) for path in files if regex.search(path.read_text(encoding="utf-8"))]
    return "、".join(found) if found else f"本地 SQL 未收录，应写入 {fallback}"


def check_local_db(expected: Expectation, sql_dir: Path,
                   query: Callable[[str], str | None] | None) -> tuple[str, list[str]]:
    """返回 (结论, 明细)。结论是「通过」「未核对」「不可运行」之一。"""
    if query is None:
        return "未核对", ["未提供 --db-name，没有连接本地开发库"]
    missing: list[str] = []
    unchecked: list[str] = []

    def ask(label: str, sql: str) -> list[list[str]] | None:
        output = query(sql)
        if output is None:
            unchecked.append(f"{label}: 查询失败或连接不上")
            return None
        return _rows(output)

    def report(label: str, pattern: str) -> None:
        missing.append(f"{label} → SQL: {_sql_source(sql_dir, pattern, expected.module_sql)}")

    needed = [_name(table) for table in expected.tables]
    if expected.dicts:
        needed += [DICT_TYPE_TABLE, DICT_DATA_TABLE]
    if expected.menus or expected.unnumbered_menus:
        needed.append(_name(expected.menu_table))
    needed = list(dict.fromkeys(needed))
    found = ask("表", "SELECT TABLE_NAME FROM information_schema.TABLES "
                     f"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN ({_in(needed)})"
                ) if needed else []
    if found is None:
        return "未核对", unchecked
    existing = {row[0].lower() for row in found}
    for table in needed:
        if table.lower() not in existing:
            report(f"缺表 {table}", rf"CREATE TABLE\s+(?:IF NOT EXISTS\s+)?`?{table}`?\s*\(")

    types = list(expected.dicts)
    if types and DICT_TYPE_TABLE in existing:
        rows = ask("字典类型", f"SELECT `type` FROM `{DICT_TYPE_TABLE}` "
                            f"WHERE `deleted` = b'0' AND `type` IN ({_in(types)})")
        if rows is not None:
            present = {row[0] for row in rows}
            for dict_type in types:
                if dict_type not in present:
                    report(f"缺字典类型 {dict_type}",
                           rf"INSERT INTO `{DICT_TYPE_TABLE}`[^\n]*'{re.escape(dict_type)}'")
    if types and DICT_DATA_TABLE in existing:
        rows = ask("字典数据", f"SELECT `dict_type`, `value` FROM `{DICT_DATA_TABLE}` "
                            f"WHERE `deleted` = b'0' AND `dict_type` IN ({_in(types)})")
        if rows is not None:
            values: dict[str, set[str]] = {}
            for row in rows:
                values.setdefault(row[0], set()).add(row[1] if len(row) > 1 else "")
            for dict_type, wanted in expected.dicts.items():
                actual = values.get(dict_type, set())
                lost = [value for value in wanted if value not in actual]
                source = rf"INSERT INTO `{DICT_DATA_TABLE}`[^\n]*'{re.escape(dict_type)}'"
                if lost:
                    report(f"缺字典数据 {dict_type}: {', '.join(repr(value) for value in lost)}",
                           source)
                elif not wanted and not actual:
                    report(f"缺字典数据 {dict_type}: 一行都没有", source)

    for name in expected.unnumbered_menus:
        missing.append(f"缺菜单 {name}: 本地 SQL 还没有编号，应写入 {expected.module_sql}")
    if expected.menus and expected.menu_table.lower() in existing:
        ids = ", ".join(str(row[0]) for row in expected.menus)
        rows = ask("菜单", f"SELECT `id`, COALESCE(`path`, ''), `parent_id`, COALESCE(`permission`, '') "
                          f"FROM `{expected.menu_table}` "
                         f"WHERE `deleted` = b'0' AND `id` IN ({ids})")
        if rows is not None:
            actual = {int(row_id): (path, int(parent), permission)
                      for row_id, path, parent, permission in rows}
            for row_id, label, path, parent, permission in expected.menus:
                source = rf"INSERT INTO `{expected.menu_table}`[^;]*?VALUES\s*\({row_id},"
                if row_id not in actual:
                    report(f"缺菜单 {row_id} {label}", source)
                    continue
                found_path, found_parent, found_permission = actual[row_id]
                if (found_path != path or found_permission != permission
                        or (parent is not None and found_parent != parent)):
                    report(f"菜单编号 {row_id} 已被占用: 期望 {label} "
                           f"path={path!r}, parent_id={parent}, permission={permission!r}，"
                           f"库里 path={found_path!r}, parent_id={found_parent}, "
                           f"permission={found_permission!r}", source)
    if missing:
        return "不可运行", missing + [f"未核对 {item}" for item in unchecked]
    if unchecked:
        return "未核对", unchecked
    return "通过", []


def print_local_db_check(stage: str, expected: Expectation, sql_dir: Path,
                         query: Callable[[str], str | None] | None) -> str:
    """打印核对结论与逐项缺失，返回结论。"""
    verdict, details = check_local_db(expected, sql_dir, query)
    print(f"本地库核对（{stage}）: {verdict}")
    for detail in details:
        print(f"  - {detail}")
    print(f"  {NOTICE}")
    return verdict
