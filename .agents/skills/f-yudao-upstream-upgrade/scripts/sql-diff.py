#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fan SQL 跟随报告生成器（Task 2 契约版）。

对比上游 yudao ``ruoyi-vue-pro.sql`` 与 fan 的
``fan-module-system.sql`` / ``fan-module-infra.sql``，只枚举“上游有、fan
缺或不一致”的对象，生成带机器决策块与人工确认区的 Markdown 报告。

约定
    * 只读输入 SQL 与 baseline，只写 ``<version>.md`` 报告。
    * 表结构只比较共同表；上游独有表、范围外表进 ``## 批量基线命中``。
    * 行只比较 ``NATURAL_KEYS`` 里的表，绝不按 id 比较全部表；代理键与
      审计列（id/parent_id/creator/create_time/updater/update_time/
      deleted/deleted_time）不参与行内容比较。
    * ``system_menu`` 只保留根 ``/system``、``/infra`` 子树；
      ``system_dict_type`` 只比 fan 已有 type；``system_dict_data`` 只按
      fan ``system_dict_type`` 的 type 过滤；其余 natural-key 表只比 fan
      已有自然键。
    * baseline 在 Task 2 只做 4 列与对象前缀（column/row/index/table/
      comment/scope）校验，**不参与抑制**；抑制、``不补`` 覆盖与
      ``STALE`` 判定由 ``sql-gate.sh`` 负责。所有差异初始 ``待确认``。
    * ``--target-commit <sha>`` 写入报告 ``target_commit``；未传时写
      ``unknown``，不猜工作区 HEAD。
    * ``--force`` 保留当前 diff 的旧决策与确认块；旧对象已无 diff 时移入
      ``## 例外`` 的 ``STALE <id>`` 行，exit 0。
    * 报告行内容对 password/passwd/pwd/secret/apiKey/accessKey/
      privateKey/token/credential/tencent.lbs.key 等敏感列统一输出
      ``***``，JSON key 同样处理。
    * 重复自然键：stderr ``duplicate natural key: <table> <key>``，exit 1，
      不写半成品报告。
    * 上游 SQL 必须是合法 UTF-8（允许 BOM），且解析出 system_/infra_ 表，
      否则 exit 1。

退出码
    0 成功；1 参数 / IO / baseline 格式 / 上游空或截断 / 重复自然键 /
    报告已存在 / 旧报告标记或 TSV 损坏。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from urllib.parse import quote, unquote

SCRIPT_VERSION = "0.2.0"

SKILL_DIR_REL = Path(".fan-skills") / "f-yudao-upstream-upgrade"
SQL_DIR_REL = Path("yudao-boot-mini") / "sql" / "mysql"
DEFAULT_BASELINE_REL = SKILL_DIR_REL / "sql" / "baseline.md"

UPSTREAM_SQL = "ruoyi-vue-pro.sql"
FAN_SQL_FILES = ("fan-module-system.sql", "fan-module-infra.sql")
AUX_SQL_FILES = ("quartz.sql", "fan-drop.sql")
ALL_SQL_FILES = (UPSTREAM_SQL,) + FAN_SQL_FILES + AUX_SQL_FILES

VERSION_RE = re.compile(r"^v\d{4}\.\d{2}$")

# 列名与 JSON key 共用同一套敏感词；大小写不敏感。
SENSITIVE_PATTERN = (
    r"(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?key|"
    r"private[_-]?key|token|credential|tencent\.lbs\.key)"
)
SENSITIVE_RE = re.compile(SENSITIVE_PATTERN, re.I)
SECRET_JSON_RE = re.compile(
    r'("(?:[^"\\]|\\.)*'
    + SENSITIVE_PATTERN
    + r'(?:[^"\\]|\\.)*"\s*:\s*)'
    + r'("(?:[^"\\]|\\.)*"|[^,}\]]+)',
    re.I,
)

MENU_TABLE = "system_menu"
DEPT_TABLE = "system_dept"
MENU_ROOT_PATHS = ("/system", "/infra")

NATURAL_KEYS: Dict[str, Tuple[str, ...]] = {
    "demo_mail": ("id",),
    "system_menu": ("type", "parent_chain", "name", "path", "permission"),
    "system_dict_type": ("type",),
    "system_dict_data": ("dict_type", "value"),
    "system_role": ("code", "tenant_id"),
    "system_dept": ("name", "parent_chain"),
    "system_post": ("code",),
    "system_tenant": ("name",),
    "system_oauth2_client": ("client_id",),
    "infra_config": ("config_key",),
    "infra_file_config": ("name",),
    "infra_job": ("handler_name",),
}

ROW_MODES: Dict[str, str] = {
    MENU_TABLE: "menu",
    "system_dict_type": "dict_type",
    "system_dict_data": "dict_data",
    DEPT_TABLE: "fan_keys",
}
DEFAULT_ROW_MODE = "fan_keys"

# 行内容比较忽略的列：代理键与审计列不构成“跟随上游”的决策。
# parent_id 只通过 parent_chain 影响自然键，不单独产生噪声。
AUDIT_COLUMNS = {
    "id",
    "parent_id",
    "creator",
    "create_time",
    "updater",
    "update_time",
    "deleted",
    "deleted_time",
}

CONSTRAINT_KEYWORDS = {
    "PRIMARY",
    "UNIQUE",
    "KEY",
    "INDEX",
    "CONSTRAINT",
    "FULLTEXT",
    "SPATIAL",
    "FOREIGN",
    "CHECK",
    "PARTITION",
}

DEFAULT_CONFIRMATION_BLOCK = (
    "<!-- sql-confirmation:start -->\n"
    "确认人: \n"
    "确认时间: \n"
    "确认原话: \n"
    "确认编号: \n"
    "<!-- sql-confirmation:end -->"
)


class SqlDiffError(Exception):
    """可预期的输入/格式错误。"""


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------


def read_text(path: Path, label: str) -> str:
    # utf-8-sig 同时接受 BOM 与普通 UTF-8；严格解码，损坏文件直接报错。
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SqlDiffError(
            "{} 不是合法 UTF-8：{}（{}）".format(label, path, exc)
        )
    except OSError as exc:
        raise SqlDiffError("无法读取{}：{}（{}）".format(label, path, exc))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise SqlDiffError("无法计算 sha256：{}（{}）".format(path, exc))
    return digest.hexdigest()


def resolve_target_commit(value: Optional[str]) -> str:
    """显式目标提交优先；未传时固定 unknown，不猜工作区 HEAD。"""
    if value is None:
        return "unknown"
    value = value.strip()
    if not re.fullmatch(r"[0-9a-f]{7,40}", value):
        raise SqlDiffError(
            "--target-commit 格式非法（应为 7-40 位小写十六进制）：{}".format(value)
        )
    return value


# ---------------------------------------------------------------------------
# SQL 词法 / 语句切分
# ---------------------------------------------------------------------------


def strip_comments(sql: str) -> str:
    out: List[str] = []
    i = 0
    n = len(sql)
    quote: Optional[str] = None
    while i < n:
        ch = sql[i]
        if quote is not None:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(sql[i + 1])
                i += 2
                continue
            if ch == quote:
                if i + 1 < n and sql[i + 1] == quote:
                    out.append(sql[i + 1])
                    i += 2
                    continue
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "-" and sql.startswith("--", i):
            newline = sql.find("\n", i)
            i = n if newline < 0 else newline
            continue
        if ch == "#":
            newline = sql.find("\n", i)
            i = n if newline < 0 else newline
            continue
        if ch == "/" and sql.startswith("/*", i):
            end = sql.find("*/", i + 2)
            i = n if end < 0 else end + 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def split_statements(sql: str) -> List[str]:
    body = strip_comments(sql)
    statements: List[str] = []
    buffer: List[str] = []
    quote: Optional[str] = None
    i = 0
    n = len(body)
    while i < n:
        ch = body[i]
        if quote is not None:
            buffer.append(ch)
            if ch == "\\" and i + 1 < n:
                buffer.append(body[i + 1])
                i += 2
                continue
            if ch == quote:
                if i + 1 < n and body[i + 1] == quote:
                    buffer.append(body[i + 1])
                    i += 2
                    continue
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            buffer.append(ch)
            i += 1
            continue
        if ch == ";":
            statement = "".join(buffer).strip()
            if statement:
                statements.append(statement)
            buffer = []
            i += 1
            continue
        buffer.append(ch)
        i += 1
    tail = "".join(buffer).strip()
    if tail:
        statements.append(tail)
    return statements


def find_matching(text: str, open_index: int) -> int:
    depth = 0
    quote: Optional[str] = None
    i = open_index
    n = len(text)
    while i < n:
        ch = text[i]
        if quote is not None:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == quote:
                if i + 1 < n and text[i + 1] == quote:
                    i += 2
                    continue
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def split_top_level(text: str, separator: str = ",") -> List[str]:
    parts: List[str] = []
    buffer: List[str] = []
    depth = 0
    quote: Optional[str] = None
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if quote is not None:
            buffer.append(ch)
            if ch == "\\" and i + 1 < n:
                buffer.append(text[i + 1])
                i += 2
                continue
            if ch == quote:
                if i + 1 < n and text[i + 1] == quote:
                    buffer.append(text[i + 1])
                    i += 2
                    continue
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            buffer.append(ch)
        elif ch == "(":
            depth += 1
            buffer.append(ch)
        elif ch == ")":
            depth -= 1
            buffer.append(ch)
        elif ch == separator and depth == 0:
            parts.append("".join(buffer))
            buffer = []
        else:
            buffer.append(ch)
        i += 1
    tail = "".join(buffer)
    if tail.strip():
        parts.append(tail)
    return parts


def read_ident(text: str) -> Tuple[str, str]:
    s = text.lstrip()
    if not s:
        return "", s
    if s[0] == "`":
        end = s.find("`", 1)
        if end < 0:
            return s[1:], ""
        return s[1:end], s[end + 1 :]
    match = re.match(r"[A-Za-z0-9_$\u0080-\uffff]+", s)
    if not match:
        return "", s
    return match.group(0), s[match.end() :]


def parse_qualified_name(raw: str) -> str:
    parts: List[str] = []
    rest = raw.strip()
    while rest:
        name, rest = read_ident(rest)
        if not name:
            break
        parts.append(name)
        rest = rest.lstrip()
        if rest.startswith("."):
            rest = rest[1:].lstrip()
            continue
        break
    return parts[-1] if parts else ""


def unquote_sql_string(token: str) -> str:
    quote = token[0]
    escapes = {
        "n": "\n",
        "t": "\t",
        "r": "\r",
        "0": "\0",
        "b": "\b",
        "Z": "\x1a",
    }
    out: List[str] = []
    i = 1
    n = len(token)
    while i < n:
        ch = token[i]
        if ch == "\\" and i + 1 < n:
            nxt = token[i + 1]
            out.append(escapes.get(nxt, nxt))
            i += 2
            continue
        if ch == quote:
            if i + 1 < n and token[i + 1] == quote:
                out.append(quote)
                i += 2
                continue
            break
        out.append(ch)
        i += 1
    return "".join(out)


def parse_literal(token: str) -> Optional[str]:
    value = token.strip()
    if not value:
        return ""
    if value.upper() == "NULL":
        return None
    if value[0] in ("'", '"'):
        return unquote_sql_string(value)
    return value


# ---------------------------------------------------------------------------
# CREATE TABLE / INSERT INTO
# ---------------------------------------------------------------------------


@dataclass
class ColumnDef:
    name: str
    structural: str
    comment: str


@dataclass
class TableDef:
    name: str
    columns: Dict[str, ColumnDef] = field(default_factory=dict)
    indexes: Dict[str, str] = field(default_factory=dict)
    comment: str = ""
    rows: List[Dict[str, Optional[str]]] = field(default_factory=list)


@dataclass
class RowDef:
    key: str
    key_fields: List[Tuple[str, str]]
    data: Dict[str, Optional[str]]


@dataclass
class Decision:
    obj: str
    diff: str
    category: str
    expected: str
    decision: str = "待确认"
    ident: str = ""


@dataclass
class BaselineRow:
    ident: str
    obj: str
    reason: str
    since: str


def split_column_comment(definition: str) -> Tuple[str, str]:
    match = re.search(
        r"\s+COMMENT\s+('(?:[^'\\]|\\.|'')*')\s*$", definition, re.I
    )
    if not match:
        return definition.strip(), ""
    return (
        definition[: match.start()].strip(),
        unquote_sql_string(match.group(1)),
    )


def norm_sql(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def norm_column_list(text: str) -> str:
    columns = []
    for part in text.split(","):
        name = re.sub(r"[`\"'\s]", "", part).strip().lower()
        if name:
            columns.append(name)
    return ",".join(columns)


def parse_index_entry(entry: str) -> Optional[Tuple[str, str]]:
    e = re.sub(r"\s+", " ", entry).strip()
    e = re.sub(r"\s+USING\s+(BTREE|HASH)\b", "", e, flags=re.I)
    match = re.match(r"^PRIMARY\s+KEY\s*\(([^)]*)\)", e, re.I)
    if match:
        return "PRIMARY", "PRIMARY({})".format(norm_column_list(match.group(1)))
    match = re.match(
        r"^(UNIQUE\s+)?(?:KEY|INDEX)\s+(`[^`]+`|[A-Za-z0-9_$]+)\s*\(([^)]*)\)",
        e,
        re.I,
    )
    if match:
        name = match.group(2).strip("`")
        kind = "UNIQUE" if match.group(1) else "KEY"
        return name, "{}({})".format(kind, norm_column_list(match.group(3)))
    match = re.match(
        r"^CONSTRAINT\s+(`[^`]+`|[A-Za-z0-9_$]+)\s+"
        r"(FOREIGN\s+KEY|UNIQUE|PRIMARY\s+KEY)\s*\(([^)]*)\)",
        e,
        re.I,
    )
    if match:
        name = match.group(1).strip("`")
        kind = (
            "FOREIGN"
            if match.group(2).upper().startswith("FOREIGN")
            else match.group(2).upper()
        )
        return name, "{}({})".format(kind, norm_column_list(match.group(3)))
    match = re.match(r"^FOREIGN\s+KEY\s*\(([^)]*)\)", e, re.I)
    if match:
        name = "FOREIGN({})".format(norm_column_list(match.group(1)))
        return name, name
    return None


def is_constraint_entry(entry: str) -> bool:
    match = re.match(r"^([A-Za-z]+)", entry)
    return bool(match) and match.group(1).upper() in CONSTRAINT_KEYWORDS


def parse_create_table(statement: str, source: str) -> TableDef:
    match = re.match(
        r"^CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?", statement, re.I
    )
    if not match:
        raise SqlDiffError("{}: 无法解析 CREATE TABLE".format(source))
    rest = statement[match.end() :]
    paren = rest.find("(")
    if paren < 0:
        raise SqlDiffError("{}: CREATE TABLE 缺少列定义".format(source))
    name = parse_qualified_name(rest[:paren])
    if not name:
        raise SqlDiffError("{}: CREATE TABLE 表名为空".format(source))

    open_index = match.end() + paren
    close_index = find_matching(statement, open_index)
    if close_index < 0:
        raise SqlDiffError("{}: 表 {} 的列定义括号未闭合".format(source, name))
    body = statement[open_index + 1 : close_index]
    tail = statement[close_index + 1 :]

    table = TableDef(name=name)
    comment_match = re.search(
        r"\bCOMMENT\s*=\s*('(?:[^'\\]|\\.|'')*')", tail, re.I
    )
    if comment_match:
        table.comment = unquote_sql_string(comment_match.group(1))

    for entry in split_top_level(body):
        e = entry.strip()
        if not e:
            continue
        if is_constraint_entry(e):
            index = parse_index_entry(e)
            if index:
                table.indexes[index[0]] = index[1]
            continue
        column, remaining = read_ident(e)
        if not column:
            continue
        definition = re.sub(r"\s+", " ", remaining).strip()
        if not definition:
            continue
        structural, comment = split_column_comment(definition)
        table.columns[column] = ColumnDef(
            name=column, structural=structural, comment=comment
        )
    return table


def parse_value_tuples(text: str, source: str) -> List[List[Optional[str]]]:
    tuples: List[List[Optional[str]]] = []
    i = 0
    n = len(text)
    while i < n:
        while i < n and text[i] in " \t\r\n,":
            i += 1
        if i >= n:
            break
        if text[i] != "(":
            paren = text.find("(", i)
            if paren < 0:
                break
            i = paren
        end = find_matching(text, i)
        if end < 0:
            raise SqlDiffError("{}: INSERT VALUES 括号未闭合".format(source))
        inner = text[i + 1 : end]
        tuples.append([parse_literal(v) for v in split_top_level(inner)])
        i = end + 1
    return tuples


def parse_insert(
    statement: str, tables: Dict[str, TableDef], source: str
) -> None:
    match = re.match(
        r"^INSERT\s+(?:IGNORE\s+)?INTO\s+"
        r"((?:`[^`]+`|[A-Za-z0-9_$]+)(?:\s*\.\s*(?:`[^`]+`|[A-Za-z0-9_$]+))?)",
        statement,
        re.I,
    )
    if not match:
        return
    name = parse_qualified_name(match.group(1))
    if not name:
        return
    rest = statement[match.end() :].lstrip()

    columns: List[str] = []
    if rest.startswith("("):
        close = find_matching(rest, 0)
        if close < 0:
            raise SqlDiffError("{}: INSERT 列清单括号未闭合".format(source))
        for part in split_top_level(rest[1:close]):
            column = read_ident(part.strip())[0]
            if column:
                columns.append(column)
        rest = rest[close + 1 :].lstrip()

    values_match = re.match(r"^VALUES\b", rest, re.I)
    if not values_match:
        return
    values_text = rest[values_match.end() :]

    table = tables.get(name)
    if table is None:
        table = TableDef(name=name)
        tables[name] = table

    target_columns = columns or list(table.columns)
    for values in parse_value_tuples(values_text, source):
        if target_columns and len(values) != len(target_columns):
            row = {"col{}".format(i + 1): v for i, v in enumerate(values)}
        else:
            row = dict(zip(target_columns, values))
        table.rows.append(row)


def merge_table(target: TableDef, source: TableDef) -> None:
    for name, column in source.columns.items():
        target.columns.setdefault(name, column)
    for name, signature in source.indexes.items():
        target.indexes.setdefault(name, signature)
    if not target.comment:
        target.comment = source.comment
    target.rows.extend(source.rows)


def parse_sql_text(text: str, source: str) -> Dict[str, TableDef]:
    tables: Dict[str, TableDef] = {}
    for statement in split_statements(text):
        upper = statement.lstrip().upper()
        if upper.startswith("CREATE TABLE"):
            table = parse_create_table(statement, source)
            if table.name in tables:
                merge_table(tables[table.name], table)
            else:
                tables[table.name] = table
        elif upper.startswith("INSERT "):
            parse_insert(statement, tables, source)
    return tables


# ---------------------------------------------------------------------------
# 敏感值 / 键编码
# ---------------------------------------------------------------------------


def is_sensitive(column: str) -> bool:
    return bool(SENSITIVE_RE.search(column))


def encode_key(value: Optional[str], column: str = "") -> str:
    if column and is_sensitive(column):
        return "***"
    if value is None:
        return "NULL"
    text = str(value)
    for raw, replacement in (
        ("%", "%25"),
        ("&", "%26"),
        ("#", "%23"),
        ("=", "%3D"),
        ("\t", "%09"),
        ("\n", "%0A"),
        ("\r", "%0D"),
    ):
        text = text.replace(raw, replacement)
    return text if text != "" else '""'


# expected 值的保留字面量：不是数据，不能当 URL 文本再编码。
EXPECTED_SENTINELS = {"***", "NULL", '""', "-"}


def encode_expected(value: str) -> str:
    """URL 编码单个 expected 值；保留 ***/NULL/空串/- 字面量。"""
    if value in EXPECTED_SENTINELS:
        return value
    return quote(unquote(value), safe="")


def canonical_expected(value: str) -> str:
    """把旧报告的 row expected 归一到新格式；无法安全拆分时原样返回。"""
    value = value.strip()
    if not value or value == "-":
        return value
    if "; " in value:
        parts = value.split("; ")
    else:
        parts = re.split(r"&(?=[A-Za-z0-9_]+=)", value)
    fields: List[str] = []
    for part in parts:
        if "=" not in part:
            return value
        key, raw = part.split("=", 1)
        if not re.fullmatch(r"[A-Za-z0-9_]+", key):
            return value
        fields.append("{}={}".format(key, encode_expected(raw)))
    return "&".join(fields)


def sanitize_text(value: str) -> str:
    if "{" not in value and "[" not in value:
        return value
    return SECRET_JSON_RE.sub(r'\1"***"', value)


def format_field_value(
    value: Optional[str],
    column: str = "",
    row: Optional[Dict[str, Optional[str]]] = None,
    table_name: str = "",
) -> str:
    if column and is_sensitive(column):
        return "***"
    if (
        row is not None
        and table_name == "infra_config"
        and is_sensitive(str(row.get("config_key") or ""))
    ):
        # config_key 本身是 init-password / *-secret 时，value、remark 都不能落盘。
        return "***"
    if value is None:
        return "NULL"
    return sanitize_text(str(value))


# ---------------------------------------------------------------------------
# 行准备（自然键 / parent_chain）
# ---------------------------------------------------------------------------


def parent_chain(
    row: Dict[str, Optional[str]],
    by_id: Dict[str, Dict[str, Optional[str]]],
    memo: Dict[str, Tuple[Optional[str], Optional[Dict[str, Optional[str]]]]],
    visiting: set,
    label,
) -> Tuple[Optional[str], Optional[Dict[str, Optional[str]]]]:
    row_id = row.get("id")
    key = str(row_id).strip() if row_id is not None else None
    if key is not None and key in memo:
        return memo[key]
    if key is not None:
        if key in visiting:
            return None, None
        visiting.add(key)
    try:
        parent_id = row.get("parent_id")
        if parent_id is None or str(parent_id).strip() in ("", "0"):
            result: Tuple[
                Optional[str], Optional[Dict[str, Optional[str]]]
            ] = ("", row)
        else:
            parent = by_id.get(str(parent_id).strip())
            if parent is None:
                result = (None, None)
            else:
                chain, root = parent_chain(parent, by_id, memo, visiting, label)
                if chain is None or root is None:
                    result = (None, None)
                else:
                    piece = label(parent)
                    result = ((chain + "/" + piece) if chain else piece, root)
    finally:
        if key is not None:
            visiting.discard(key)
    if key is not None:
        memo[key] = result
    return result


def prepare_menu_rows(table: TableDef) -> Tuple[List[RowDef], int, int]:
    by_id: Dict[str, Dict[str, Optional[str]]] = {}
    for row in table.rows:
        row_id = row.get("id")
        if row_id is not None:
            by_id.setdefault(str(row_id).strip(), row)

    memo: Dict[str, Tuple[Optional[str], Optional[Dict[str, Optional[str]]]]] = {}
    rows: List[RowDef] = []
    excluded = 0
    broken = 0
    label = lambda r: str(r.get("name") or r.get("path") or "")
    for row in table.rows:
        chain, root = parent_chain(row, by_id, memo, set(), label)
        if root is None:
            broken += 1
            excluded += 1
            continue
        if not is_scope_path(root.get("path")):
            excluded += 1
            continue
        fields = [
            ("type", encode_key(row.get("type"), "type")),
            ("parent_chain", encode_key(chain or "")),
            ("name", encode_key(row.get("name"), "name")),
            ("path", encode_key(row.get("path"), "path")),
            ("permission", encode_key(row.get("permission"), "permission")),
        ]
        rows.append(
            RowDef(
                key="&".join("{}={}".format(k, v) for k, v in fields),
                key_fields=fields,
                data=row,
            )
        )
    return rows, excluded, broken


def prepare_dept_rows(table: TableDef) -> Tuple[List[RowDef], int, int]:
    by_id: Dict[str, Dict[str, Optional[str]]] = {}
    for row in table.rows:
        row_id = row.get("id")
        if row_id is not None:
            by_id.setdefault(str(row_id).strip(), row)

    memo: Dict[str, Tuple[Optional[str], Optional[Dict[str, Optional[str]]]]] = {}
    rows: List[RowDef] = []
    broken = 0
    label = lambda r: str(r.get("name") or "")
    for row in table.rows:
        chain, _root = parent_chain(row, by_id, memo, set(), label)
        if chain is None:
            broken += 1
            chain = "?{}".format(row.get("parent_id"))
        fields = [
            ("name", encode_key(row.get("name"), "name")),
            ("parent_chain", encode_key(chain)),
        ]
        rows.append(
            RowDef(
                key="&".join("{}={}".format(k, v) for k, v in fields),
                key_fields=fields,
                data=row,
            )
        )
    return rows, 0, broken


def prepare_key_rows(table_name: str, table: TableDef) -> Tuple[List[RowDef], int, int]:
    key_columns = NATURAL_KEYS[table_name]
    rows: List[RowDef] = []
    for raw in table.rows:
        fields = [
            (column, encode_key(raw.get(column), column)) for column in key_columns
        ]
        rows.append(
            RowDef(
                key="&".join("{}={}".format(k, v) for k, v in fields),
                key_fields=fields,
                data=raw,
            )
        )
    return rows, 0, 0


def prepare_rows(table_name: str, table: TableDef) -> Tuple[List[RowDef], int, int]:
    if table_name == MENU_TABLE:
        return prepare_menu_rows(table)
    if table_name == DEPT_TABLE:
        return prepare_dept_rows(table)
    return prepare_key_rows(table_name, table)


def is_scope_path(path: Optional[str]) -> bool:
    value = (path or "").strip()
    for root in MENU_ROOT_PATHS:
        if value == root or value.startswith(root + "/"):
            return True
    return False


def row_mode(table_name: str) -> Optional[str]:
    if table_name not in NATURAL_KEYS:
        return None
    return ROW_MODES.get(table_name, DEFAULT_ROW_MODE)


def filter_upstream_rows(
    table_name: str,
    upstream_rows: List[RowDef],
    fan_rows: List[RowDef],
    fan_dict_types: Optional[set] = None,
) -> Tuple[List[RowDef], int]:
    """按 spec 的行级范围过滤上游行，返回 (参与 diff 的行, 批量基线行数)。"""
    mode = row_mode(table_name)
    if mode is None:
        return [], 0
    if mode == "menu":
        # 含 codegen 的菜单属于裁剪范围，只计数，不逐条生成决策。
        kept = []
        for row in upstream_rows:
            component = str(row.data.get("component") or "")
            if "codegen" in component.lower():
                continue
            kept.append(row)
        return kept, len(upstream_rows) - len(kept)
    if mode == "dict_type":
        fan_types = {str(row.data.get("type")) for row in fan_rows}
        kept = [
            row for row in upstream_rows if str(row.data.get("type")) in fan_types
        ]
        return kept, len(upstream_rows) - len(kept)
    if mode == "dict_data":
        # dict_data 的字典范围以 fan system_dict_type 为准，而不是 fan 已有的
        # dict_data 行；否则新 type 下的整组字典会被误判为批量基线。
        allowed = fan_dict_types or set()
        kept = [
            row
            for row in upstream_rows
            if str(row.data.get("dict_type")) in allowed
        ]
        return kept, len(upstream_rows) - len(kept)
    fan_keys = {row.key for row in fan_rows}
    kept = [row for row in upstream_rows if row.key in fan_keys]
    return kept, len(upstream_rows) - len(kept)


def find_duplicate_keys(
    table_name: str,
    upstream_rows: Sequence[RowDef],
    fan_rows: Sequence[RowDef],
) -> List[Tuple[str, str]]:
    duplicates: List[Tuple[str, str]] = []
    for rows in (upstream_rows, fan_rows):
        seen: Dict[str, int] = {}
        for row in rows:
            seen[row.key] = seen.get(row.key, 0) + 1
        for key, count in seen.items():
            if count > 1:
                duplicates.append((table_name, key))
    return duplicates


# ---------------------------------------------------------------------------
# 差异生成
# ---------------------------------------------------------------------------


def changed_field_expectations(
    table_name: str,
    upstream_table: TableDef,
    fan_table: TableDef,
    upstream_row: RowDef,
    fan_row: RowDef,
) -> List[str]:
    key_columns = set(NATURAL_KEYS.get(table_name, ()))
    expectations: List[str] = []
    for column in upstream_table.columns:
        if column in AUDIT_COLUMNS or column in key_columns:
            continue
        if column not in fan_table.columns:
            continue
        if column not in upstream_row.data:
            continue
        upstream_value = upstream_row.data.get(column)
        fan_value = fan_row.data.get(column)
        if upstream_value == fan_value:
            continue
        expectations.append(
            "{}={}".format(
                column,
                encode_expected(
                    format_field_value(
                        upstream_value, column, upstream_row.data, table_name
                    )
                ),
            )
        )
    return expectations


def new_row_expectation(row: RowDef) -> str:
    if not row.key_fields:
        return "-"
    return "&".join(
        "{}={}".format(k, encode_expected(v)) for k, v in row.key_fields
    )


def build_structure_decisions(
    table_name: str,
    upstream_table: TableDef,
    fan_table: TableDef,
) -> Tuple[List[Decision], int, int]:
    decisions: List[Decision] = []
    fan_only_columns = 0
    fan_only_indexes = 0

    for name, upstream_column in upstream_table.columns.items():
        fan_column = fan_table.columns.get(name)
        if fan_column is None:
            decisions.append(
                Decision(
                    obj="column:{}.{}".format(table_name, name),
                    diff="上游有、fan 无",
                    category="本次升级引入",
                    expected="-",
                )
            )
            continue
        if norm_sql(upstream_column.structural) != norm_sql(
            fan_column.structural
        ):
            decisions.append(
                Decision(
                    obj="column:{}.{}".format(table_name, name),
                    diff="上游有、fan 不同",
                    category="本次升级引入",
                    expected="-",
                )
            )
        elif upstream_column.comment != fan_column.comment:
            decisions.append(
                Decision(
                    obj="comment:{}.{}".format(table_name, name),
                    diff="上游有、fan 不同",
                    category="本次升级引入",
                    expected="comment={}".format(upstream_column.comment),
                )
            )

    for name in fan_table.columns:
        if name not in upstream_table.columns:
            fan_only_columns += 1

    if norm_sql(upstream_table.comment) != norm_sql(fan_table.comment):
        decisions.append(
            Decision(
                obj="comment:{}".format(table_name),
                diff="上游有、fan 不同",
                category="本次升级引入",
                expected="comment={}".format(upstream_table.comment),
            )
        )

    for name, signature in upstream_table.indexes.items():
        fan_signature = fan_table.indexes.get(name)
        if fan_signature is None:
            decisions.append(
                Decision(
                    obj="index:{}.{}".format(table_name, name),
                    diff="上游有、fan 无",
                    category="本次升级引入",
                    expected="-",
                )
            )
        elif norm_sql(signature) != norm_sql(fan_signature):
            decisions.append(
                Decision(
                    obj="index:{}.{}".format(table_name, name),
                    diff="上游有、fan 不同",
                    category="本次升级引入",
                    expected="-",
                )
            )

    for name in fan_table.indexes:
        if name not in upstream_table.indexes:
            fan_only_indexes += 1

    return decisions, fan_only_columns, fan_only_indexes


def build_row_decisions(
    table_name: str,
    upstream_table: TableDef,
    fan_table: TableDef,
    upstream_rows: Sequence[RowDef],
    fan_rows: Sequence[RowDef],
) -> List[Decision]:
    decisions: List[Decision] = []
    mode = row_mode(table_name)
    fan_by_key = {row.key: row for row in fan_rows}
    for upstream_row in upstream_rows:
        fan_row = fan_by_key.get(upstream_row.key)
        if fan_row is None:
            if mode in ("menu", "dict_data"):
                decisions.append(
                    Decision(
                        obj="row:{}#{}".format(table_name, upstream_row.key),
                        diff="上游有、fan 无",
                        category="本次升级引入",
                        expected=new_row_expectation(upstream_row),
                    )
                )
            continue
        expectations = changed_field_expectations(
            table_name,
            upstream_table,
            fan_table,
            upstream_row,
            fan_row,
        )
        if expectations:
            decisions.append(
                Decision(
                    obj="row:{}#{}".format(table_name, upstream_row.key),
                    diff="上游有、fan 不同",
                    category="本次升级引入",
                    expected="&".join(expectations),
                )
            )
    return decisions


# ---------------------------------------------------------------------------
# baseline
# ---------------------------------------------------------------------------


def parse_baseline(path: Path) -> List[BaselineRow]:
    text = read_text(path, "baseline")
    marker = re.search(
        r"<!--\s*sql-baseline:start\s*-->(.*?)<!--\s*sql-baseline:end\s*-->",
        text,
        re.S,
    )
    if not marker:
        raise SqlDiffError(
            "baseline 缺少 <!-- sql-baseline:start --> / end 标记：{}".format(path)
        )
    fence = re.search(r"```tsv[ \t]*\n(.*?)```", marker.group(1), re.S)
    if not fence:
        raise SqlDiffError("baseline 缺少 tsv 代码块：{}".format(path))

    rows: List[BaselineRow] = []
    for line_no, line in enumerate(fence.group(1).splitlines(), 1):
        if not line.strip():
            continue
        columns = line.split("\t")
        if columns[0].strip() in ("编号", "ID", "id"):
            continue
        if len(columns) != 4:
            raise SqlDiffError(
                "baseline 第 {} 行应为 4 列（编号/对象/原因/since）：{}".format(
                    line_no, line
                )
            )
        ident, obj, reason, since = (columns[0].strip(), columns[1].strip(), columns[2].strip(), columns[3].strip())
        if not ident:
            raise SqlDiffError("baseline 第 {} 行编号为空".format(line_no))
        if not re.match(
            r"^(?:column|row|index|table|comment|scope):.+$", obj
        ):
            raise SqlDiffError(
                "baseline 第 {} 行对象格式非法（应为 column:/row:/index:/table:/comment:/scope:）：{}".format(
                    line_no, obj
                )
            )
        if not reason or not since:
            raise SqlDiffError(
                "baseline 第 {} 行原因或 since 为空：{}".format(line_no, line)
            )
        rows.append(BaselineRow(ident=ident, obj=obj, reason=reason, since=since))
    return rows


def assign_ids(decisions: Sequence[Decision]) -> None:
    for index, decision in enumerate(decisions, 1):
        decision.ident = "S-{:02d}".format(index)


# ---------------------------------------------------------------------------
# 旧报告（--force）
# ---------------------------------------------------------------------------


def extract_full_block(text: str, name: str) -> Optional[str]:
    match = re.search(
        r"<!--\s*{0}:start\s*-->.*?<!--\s*{0}:end\s*-->".format(name),
        text,
        re.S,
    )
    return match.group(0) if match else None


def extract_block(text: str, name: str) -> Optional[str]:
    match = re.search(
        r"<!--\s*{0}:start\s*-->(.*?)<!--\s*{0}:end\s*-->".format(name),
        text,
        re.S,
    )
    return match.group(1) if match else None


def validate_existing_report(text: str) -> None:
    """--force 覆盖前校验旧报告；坏标记/坏 TSV 一律 exit 1，避免丢数据。"""
    for name in ("sql-decisions", "sql-confirmation"):
        starts = list(
            re.finditer(r"<!--\s*{0}:start\s*-->".format(name), text)
        )
        ends = list(re.finditer(r"<!--\s*{0}:end\s*-->".format(name), text))
        if len(starts) != len(ends) or len(starts) > 1:
            raise SqlDiffError(
                "旧报告 {} 块标记不完整（start {} / end {}），拒绝覆盖".format(
                    name, len(starts), len(ends)
                )
            )
        if starts and starts[0].start() > ends[0].start():
            raise SqlDiffError(
                "旧报告 {} 块 end 在 start 之前，拒绝覆盖".format(name)
            )

    block = extract_block(text, "sql-decisions")
    if block is None:
        return
    fence = re.search(r"```tsv[ \t]*\n(.*?)```", block, re.S)
    if not fence:
        raise SqlDiffError("旧报告 sql-decisions 缺少 tsv 代码块，拒绝覆盖")
    for line_no, line in enumerate(fence.group(1).splitlines(), 1):
        if not line.strip():
            continue
        if len(line.split("\t")) != 4:
            raise SqlDiffError(
                "旧报告 sql-decisions 第 {} 行不是 4 列，拒绝覆盖".format(line_no)
            )


def parse_existing_decisions(text: str) -> List[Dict[str, str]]:
    block = extract_block(text, "sql-decisions")
    if block is None:
        return []
    fence = re.search(r"```tsv[ \t]*\n(.*?)```", block, re.S)
    if not fence:
        return []
    rows: List[Dict[str, str]] = []
    for line in fence.group(1).splitlines():
        if not line.strip():
            continue
        columns = line.split("\t")
        if columns[0].strip() in ("编号", "ID", "id"):
            continue
        while len(columns) < 4:
            columns.append("")
        rows.append(
            {
                "编号": columns[0].strip(),
                "对象": columns[1].strip(),
                "决策": columns[2].strip(),
                "期望值": columns[3].strip(),
            }
        )
    return rows


def parse_existing_table_categories(text: str) -> Dict[str, str]:
    """读旧报告人读表的分类列；--force 时保留人工判定，不按脚本默认重算。"""
    section = re.search(
        r"^##\s*逐条待确认\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S
    )
    if section is None:
        return {}
    categories: Dict[str, str] = {}
    for line in section.group(1).splitlines():
        line = line.strip()
        if not line.startswith("| S-"):
            continue
        # 分类在第 4 列；对象里可能的 `\|` 不是列分隔符。
        cells = line.strip("|").rsplit(" | ", 2)
        if len(cells) != 3:
            continue
        ident = cells[0].split(" | ", 1)[0].strip()
        category = cells[1].strip()
        if re.fullmatch(r"S-\d+", ident) and category:
            categories[ident] = category
    return categories


def parse_existing_batch_hits(text: str) -> List[Tuple[str, int]]:
    """读旧报告批量基线命中行；用于保留 fan 独有表等脚本未生成的 scope。"""
    section = re.search(
        r"^##\s*批量基线命中\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S
    )
    if section is None:
        return []
    hits: List[Tuple[str, int]] = []
    for line in section.group(1).splitlines():
        match = re.match(r"^(scope:[^\s]+)\s+([0-9]+)\s+条$", line.strip())
        if match:
            hits.append((match.group(1), int(match.group(2))))
    return hits


def merge_force_rows(
    old_text: Optional[str], decisions: Sequence[Decision]
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    old_rows = parse_existing_decisions(old_text) if old_text else []
    old_categories = parse_existing_table_categories(old_text) if old_text else {}
    current_objects = {decision.obj for decision in decisions}
    stale_rows = [row for row in old_rows if row["对象"] not in current_objects]
    if not decisions:
        return [], stale_rows
    old_by_object = {row["对象"]: row for row in old_rows}
    max_number = 0
    for row in old_rows:
        match = re.search(r"S-(\d+)$", row["编号"])
        if match:
            max_number = max(max_number, int(match.group(1)))

    rows: List[Dict[str, str]] = []
    used_ids = set()
    for decision in decisions:
        old = old_by_object.get(decision.obj)
        category = ""
        if old and re.fullmatch(r"S-\d+", old["编号"]):
            ident = old["编号"]
            decision_text = old["决策"] or decision.decision
            # 同一对象保留旧第 4 列：期望值经过人工确认，重算会把确认值冲掉。
            # row 的 expected 统一归一到 URL 编码 + & 连接，兼容旧 ``; `` 格式。
            if decision.obj.startswith("row:"):
                expected = canonical_expected(old["期望值"]) or decision.expected
            else:
                expected = old["期望值"] or decision.expected
            category = old_categories.get(ident, "")
        else:
            ident = ""
            decision_text = decision.decision
            expected = decision.expected
        if not ident or ident in used_ids:
            while True:
                max_number += 1
                candidate = "S-{:02d}".format(max_number)
                if candidate not in used_ids:
                    ident = candidate
                    break
        used_ids.add(ident)
        rows.append(
            {
                "编号": ident,
                "对象": decision.obj,
                "决策": decision_text,
                "期望值": expected,
                "分类": category,
            }
        )
    return rows, stale_rows


def merge_force_batch_hits(
    batch_hits: Sequence[Tuple[str, int]], old_text: Optional[str]
) -> List[Tuple[str, int]]:
    """保留旧报告里脚本本次未生成的 scope 行；同 key 以本次结果为准，不重复。"""
    merged = list(batch_hits)
    if not old_text:
        return merged
    keys = {key for key, _ in merged}
    for key, count in parse_existing_batch_hits(old_text):
        if key in keys:
            continue
        prefix = key.split("#", 1)[0] + "#"
        insert_at: Optional[int] = None
        for index, (existing_key, _) in enumerate(merged):
            if existing_key.startswith(prefix):
                insert_at = index
        if insert_at is None:
            merged.append((key, count))
        else:
            merged.insert(insert_at + 1, (key, count))
        keys.add(key)
    return merged


# ---------------------------------------------------------------------------
# 渲染 / 写入
# ---------------------------------------------------------------------------


def tsv_safe(value: object) -> str:
    return (
        ("" if value is None else str(value))
        .replace("\r", " ")
        .replace("\n", " ")
        .replace("\t", " ")
    )


def md_safe(value: object) -> str:
    return tsv_safe(value).replace("|", "\\|")


def render_meta(meta: Sequence[Tuple[str, str]]) -> str:
    lines = ["<!-- sql-report-meta:start -->"]
    for key, value in meta:
        lines.append("{}: {}".format(key, tsv_safe(value)))
    lines.append("<!-- sql-report-meta:end -->")
    return "\n".join(lines)


def render_report(
    version: str,
    meta: Sequence[Tuple[str, str]],
    facts: Sequence[str],
    batch_hits: Sequence[Tuple[str, int]],
    decision_rows: Sequence[Dict[str, str]],
    decisions_by_object: Dict[str, Decision],
    confirmation_block: str,
    exceptions: Sequence[str],
    no_diff: bool,
) -> str:
    lines: List[str] = []
    lines.append(render_meta(meta))
    lines.append("")
    lines.append("# {} fan SQL 跟随报告".format(version))
    lines.append("")

    lines.append("## 事实")
    lines.append("")
    for fact in facts:
        lines.append("- {}".format(fact))
    lines.append("")

    lines.append("## 批量基线命中")
    lines.append("")
    if batch_hits:
        for key, count in batch_hits:
            lines.append("{}  {} 条".format(key, count))
    else:
        lines.append("无。")
    lines.append("")

    lines.append("## 逐条待确认")
    lines.append("")
    if not decision_rows:
        lines.append("本次无差异（`no_diff: true`）。")
    else:
        lines.append("| 编号 | 对象 | 差异 | 分类 | 决策 |")
        lines.append("|---|---|---|---|---|")
        for row in decision_rows:
            decision = decisions_by_object.get(row["对象"])
            if decision is None:
                continue
            category = row.get("分类") or decision.category
            lines.append(
                "| {} | `{}` | {} | {} | {} |".format(
                    md_safe(row["编号"]),
                    md_safe(row["对象"]),
                    md_safe(decision.diff),
                    md_safe(category),
                    md_safe(row["决策"]),
                )
            )
    lines.append("")

    lines.append("## 确认")
    lines.append("")
    lines.append("决策回填 `sql-decisions`；人工确认记录写入 `sql-confirmation`。")
    lines.append("")
    lines.append("<!-- sql-decisions:start -->")
    lines.append("```tsv")
    for row in decision_rows:
        lines.append(
            "{}\t{}\t{}\t{}".format(
                tsv_safe(row["编号"]),
                tsv_safe(row["对象"]),
                tsv_safe(row["决策"]),
                tsv_safe(row["期望值"]),
            )
        )
    lines.append("```")
    lines.append("<!-- sql-decisions:end -->")
    lines.append("")
    lines.append(confirmation_block.rstrip("\n"))
    lines.append("")

    lines.append("## 例外")
    lines.append("")
    if exceptions:
        for item in exceptions:
            lines.append("- {}".format(item))
    else:
        lines.append("无。")
    lines.append("")
    return "\n".join(lines)


def write_atomic(path: Path, text: str, backup: bool = False) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise SqlDiffError("无法创建报告目录：{}（{}）".format(path.parent, exc))

    if backup and path.exists():
        backup_path = path.parent / (path.name + ".bak")
        try:
            shutil.copyfile(path, backup_path)
        except OSError as exc:
            raise SqlDiffError("无法生成报告备份：{}（{}）".format(backup_path, exc))

    fd = -1
    temp_name = ""
    try:
        fd, temp_name = tempfile.mkstemp(
            prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
        )
        os.fchmod(fd, 0o644)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            fd = -1
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temp_name, 0o644)
        os.replace(temp_name, path)
        os.chmod(path, 0o644)
        try:
            dir_fd = os.open(str(path.parent), os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            # 某些文件系统不支持目录 fsync，不因此中断报告落盘。
            pass
    except OSError as exc:
        raise SqlDiffError("无法写入报告：{}（{}）".format(path, exc))
    finally:
        if fd >= 0:
            os.close(fd)
        if temp_name and os.path.exists(temp_name):
            try:
                os.unlink(temp_name)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


class ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> "None":
        self.print_usage(sys.stderr)
        print("sql-diff: {}".format(message), file=sys.stderr)
        raise SystemExit(1)


def build_parser() -> ArgumentParser:
    parser = ArgumentParser(
        prog="sql-diff.py",
        description="生成 fan SQL 与上游 yudao SQL 的跟随报告（只读输入，只写报告）。",
    )
    parser.add_argument("--workspace", required=True, help="工作区根目录")
    parser.add_argument("--version", required=True, help="目标版本，格式 vYYYY.MM")
    parser.add_argument(
        "--baseline", default=None, help="baseline.md 路径（默认取工作区内技能目录）"
    )
    parser.add_argument(
        "--target-commit",
        default=None,
        help="目标提交 sha（7-40 位小写十六进制）；未传时报告写 unknown",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="报告已存在时重写正文，保留已有决策与确认块",
    )
    return parser


def run(args: argparse.Namespace) -> int:
    """Task 2 编排函数：参数/输入校验 → 解析 → 差异 → 报告。

    这里保留线性流程便于逐步核对；具体解析、行准备、差异、渲染、原子写
    分别在 parse_sql_text / prepare_rows / build_* / render_report /
    write_atomic 中实现。
    """
    version = args.version.strip()
    if not VERSION_RE.match(version):
        raise SqlDiffError("--version 格式非法（应为 vYYYY.MM）：{}".format(args.version))

    workspace = Path(args.workspace).expanduser()
    try:
        workspace = workspace.resolve()
    except OSError as exc:
        raise SqlDiffError("工作区路径无法解析：{}（{}）".format(args.workspace, exc))
    if not workspace.is_dir():
        raise SqlDiffError("工作区不存在或不是目录：{}".format(workspace))

    target_commit = resolve_target_commit(args.target_commit)

    sql_dir = workspace / SQL_DIR_REL
    sql_paths: Dict[str, Path] = {}
    for file_name in ALL_SQL_FILES:
        path = sql_dir / file_name
        if not path.is_file():
            raise SqlDiffError("缺少输入 SQL：{}".format(path))
        sql_paths[file_name] = path

    baseline_path = (
        Path(args.baseline).expanduser()
        if args.baseline
        else workspace / DEFAULT_BASELINE_REL
    )
    if not baseline_path.is_file():
        raise SqlDiffError("缺少 baseline：{}".format(baseline_path))

    report_path = workspace / SKILL_DIR_REL / "sql" / "{}.md".format(version)
    existing_text: Optional[str] = None
    if report_path.exists():
        if not args.force:
            raise SqlDiffError(
                "报告已存在：{}（如需重写正文请加 --force，已有决策/确认块会保留）".format(
                    report_path
                )
            )
        existing_text = read_text(report_path, "旧报告")
        validate_existing_report(existing_text)

    baselines = parse_baseline(baseline_path)

    parsed: Dict[str, Dict[str, TableDef]] = {}
    for file_name in ALL_SQL_FILES:
        parsed[file_name] = parse_sql_text(
            read_text(sql_paths[file_name], file_name), file_name
        )
    upstream = parsed[UPSTREAM_SQL]
    if not upstream or not any(
        name.startswith("system_") or name.startswith("infra_")
        for name in upstream
    ):
        raise SqlDiffError(
            "上游 SQL 未解析出 system_/infra_ 表（解析到 {} 张），疑似空文件或截断：{}".format(
                len(upstream), sql_paths[UPSTREAM_SQL]
            )
        )

    # 输入统计必须在合并 fan 文件之前计算：merge_table 会复用并扩展 system
    # 侧的 TableDef，合并后再按文件统计会把 infra 的共享表行算进 system。
    input_facts: List[str] = []
    for file_name in ALL_SQL_FILES:
        table_count = len(parsed[file_name])
        row_total = sum(len(table.rows) for table in parsed[file_name].values())
        input_facts.append(
            "`{}`：表 {} 张、INSERT 行 {}".format(
                file_name, table_count, row_total
            )
        )

    fan: Dict[str, TableDef] = {}
    for file_name in FAN_SQL_FILES:
        for name, table in parsed[file_name].items():
            if name in fan:
                merge_table(fan[name], table)
            else:
                fan[name] = table

    upstream_scope = {
        name
        for name in upstream
        if name.startswith("system_") or name.startswith("infra_")
    }
    fan_scope = set(fan)
    scope = upstream_scope | fan_scope
    common = sorted(scope & set(upstream) & set(fan))
    upstream_only = sorted((scope & set(upstream)) - set(fan))
    fan_only = sorted(set(fan) - set(upstream))
    out_of_scope = sorted(set(upstream) - scope)

    prepared_up: Dict[str, List[RowDef]] = {}
    prepared_fan: Dict[str, List[RowDef]] = {}
    menu_excluded = {"upstream": 0, "fan": 0}
    dept_broken = {"upstream": 0, "fan": 0}
    for table_name in sorted(NATURAL_KEYS):
        if table_name in upstream:
            rows, excluded, broken = prepare_rows(
                table_name, upstream[table_name]
            )
            prepared_up[table_name] = rows
            menu_excluded["upstream"] += excluded
            dept_broken["upstream"] += broken
        if table_name in fan:
            rows, excluded, broken = prepare_rows(table_name, fan[table_name])
            prepared_fan[table_name] = rows
            menu_excluded["fan"] += excluded
            dept_broken["fan"] += broken

    fan_dict_type_rows = fan.get("system_dict_type")
    fan_dict_types = (
        {str(row.get("type")) for row in fan_dict_type_rows.rows}
        if fan_dict_type_rows is not None
        else set()
    )

    row_plan: Dict[str, Tuple[List[RowDef], List[RowDef], int]] = {}
    duplicates: List[Tuple[str, str]] = []
    for table_name in sorted(NATURAL_KEYS):
        if table_name not in upstream or table_name not in fan:
            continue
        upstream_rows = prepared_up.get(table_name, [])
        fan_rows = prepared_fan.get(table_name, [])
        kept, batch_count = filter_upstream_rows(
            table_name, upstream_rows, fan_rows, fan_dict_types
        )
        row_plan[table_name] = (kept, fan_rows, batch_count)
        duplicates.extend(
            find_duplicate_keys(table_name, kept, fan_rows)
        )

    if duplicates:
        for table_name, key in duplicates:
            print(
                "duplicate natural key: {} {}".format(table_name, key),
                file=sys.stderr,
            )
        print(
            "sql-diff: 检测到 {} 个重复自然键，未生成报告".format(len(duplicates)),
            file=sys.stderr,
        )
        return 1

    decisions: List[Decision] = []
    batch_hits: List[Tuple[str, int]] = []
    exceptions: List[str] = []
    fan_only_columns = 0
    fan_only_indexes = 0

    dict_type_batch = 0
    dict_data_batch = 0
    menu_codegen_batch = 0
    row_batch: Dict[str, int] = {}
    for table_name, (kept, fan_rows, batch_count) in row_plan.items():
        if batch_count <= 0:
            continue
        mode = row_mode(table_name)
        if mode == "menu":
            menu_codegen_batch += batch_count
        elif mode == "dict_type":
            dict_type_batch += batch_count
        elif mode == "dict_data":
            dict_data_batch += batch_count
        else:
            row_batch[table_name] = batch_count

    if menu_excluded["upstream"]:
        batch_hits.append(
            ("scope:menus#root=other", menu_excluded["upstream"])
        )
    if menu_codegen_batch:
        batch_hits.append(
            ("scope:menus#component~=codegen", menu_codegen_batch)
        )
    for table_name in sorted(set(upstream_only) | set(out_of_scope)):
        batch_hits.append(
            ("scope:tables#table~={}".format(table_name), 1)
        )
    if dict_type_batch:
        batch_hits.append(
            ("scope:dict_types#type~=not-in-fan", dict_type_batch)
        )
    if dict_data_batch:
        batch_hits.append(
            ("scope:dict_data#dict_type~=not-in-fan", dict_data_batch)
        )
    for table_name in sorted(row_batch):
        batch_hits.append(
            ("scope:rows#table~={}".format(table_name), row_batch[table_name])
        )
    for table_name in common:
        if table_name in NATURAL_KEYS:
            continue
        table = upstream.get(table_name)
        if table is not None and table.rows:
            # 非 natural-key 表不做行决策，但上游行数必须计数，不能静默忽略。
            batch_hits.append(
                ("scope:rows#table~={}".format(table_name), len(table.rows))
            )

    for table_name in common:
        upstream_table = upstream[table_name]
        fan_table = fan[table_name]
        structure, extra_columns, extra_indexes = build_structure_decisions(
            table_name, upstream_table, fan_table
        )
        decisions.extend(structure)
        fan_only_columns += extra_columns
        fan_only_indexes += extra_indexes

        if table_name not in row_plan:
            continue
        kept, fan_rows, _batch = row_plan[table_name]
        decisions.extend(
            build_row_decisions(
                table_name, upstream_table, fan_table, kept, fan_rows
            )
        )

    if existing_text is not None:
        batch_hits = merge_force_batch_hits(batch_hits, existing_text)

    no_diff = not decisions
    assign_ids(decisions)

    force_stale: List[Dict[str, str]] = []
    if existing_text is not None:
        decision_rows, force_stale = merge_force_rows(existing_text, decisions)
        confirmation_block = (
            extract_full_block(existing_text, "sql-confirmation")
            or DEFAULT_CONFIRMATION_BLOCK
        )
    else:
        decision_rows = [
            {
                "编号": decision.ident,
                "对象": decision.obj,
                "决策": decision.decision,
                "期望值": decision.expected,
            }
            for decision in decisions
        ]
        confirmation_block = DEFAULT_CONFIRMATION_BLOCK

    decisions_by_object = {decision.obj: decision for decision in decisions}
    redactions = sum(
        decision.expected.count("***")
        + decision.expected.count("%2A%2A%2A")
        for decision in decisions
    )

    column_count = sum(1 for d in decisions if d.obj.startswith("column:"))
    comment_count = sum(1 for d in decisions if d.obj.startswith("comment:"))
    index_count = sum(1 for d in decisions if d.obj.startswith("index:"))
    row_count = sum(1 for d in decisions if d.obj.startswith("row:"))

    facts: List[str] = [
        "目标版本：`{}`".format(version),
        "target_commit：`{}`".format(target_commit),
        "reference_sha256：`{}`".format(sha256_file(sql_paths[UPSTREAM_SQL])),
        "输入：" + "；".join(input_facts),
        "表数对账：上游 {} 张 = 共同 {} + 上游独有 {} + 范围外 {}；fan 合计 {} 张 = 共同 {} + fan 独有 {}。".format(
            len(upstream),
            len(common),
            len(upstream_only),
            len(out_of_scope),
            len(fan),
            len(common),
            len(fan_only),
        ),
        "行比较：仅 {} 张 natural-key 表；忽略审计列 `{}`。".format(
            len(row_plan), "`, `".join(sorted(AUDIT_COLUMNS))
        ),
        "差异：{} 条（列 {}、注释 {}、索引 {}、行 {}）。".format(
            len(decisions), column_count, comment_count, index_count, row_count
        ),
        "baseline：{} 条（仅校验 4 列与对象前缀，不参与抑制）。".format(
            len(baselines)
        ),
        "敏感列值已统一 `***`（本报告 {} 处）。".format(redactions),
        "do_check：MANUAL（未连接数据库）。",
    ]

    if fan_only:
        exceptions.append(
            "fan 独有表 {} 张：{}。".format(
                len(fan_only), "、".join("`{}`".format(t) for t in fan_only)
            )
        )
    if fan_only_columns:
        exceptions.append("fan 独有列 {} 个（未列入跟随决策）。".format(fan_only_columns))
    if fan_only_indexes:
        exceptions.append("fan 独有索引 {} 个（未列入跟随决策）。".format(fan_only_indexes))

    for table_name in sorted(row_plan):
        upstream_keys = {row.key for row in prepared_up.get(table_name, [])}
        fan_extra = sum(
            1 for row in prepared_fan.get(table_name, []) if row.key not in upstream_keys
        )
        if fan_extra:
            exceptions.append(
                "fan 独有行：`{}` {} 条（未列入跟随决策）。".format(
                    table_name, fan_extra
                )
            )
    if menu_excluded["fan"]:
        exceptions.append(
            "fan 菜单根不在 `/system`、`/infra` 的范围：{} 条（已跳过）。".format(
                menu_excluded["fan"]
            )
        )
    if dept_broken["upstream"] or dept_broken["fan"]:
        exceptions.append(
            "部门 parent_id 链断裂：上游 {} 条、fan {} 条。".format(
                dept_broken["upstream"], dept_broken["fan"]
            )
        )
    for stale_row in force_stale:
        exceptions.append("STALE {}".format(stale_row["编号"]))
    if no_diff:
        exceptions.append("本次对比无差异。")

    meta = [
        ("target_commit", target_commit),
        ("reference_sha256", sha256_file(sql_paths[UPSTREAM_SQL])),
        (
            "generated_at",
            datetime.now().astimezone().isoformat(timespec="seconds"),
        ),
        ("script_version", SCRIPT_VERSION),
        ("do_check", "MANUAL"),
        ("no_diff", "true" if no_diff else "false"),
    ]

    report = render_report(
        version=version,
        meta=meta,
        facts=facts,
        batch_hits=batch_hits,
        decision_rows=decision_rows,
        decisions_by_object=decisions_by_object,
        confirmation_block=confirmation_block,
        exceptions=exceptions,
        no_diff=no_diff,
    )
    write_atomic(report_path, report, backup=existing_text is not None)
    print("sql-diff: 报告已写入 {}".format(report_path))
    print(
        "sql-diff: 差异 {} 条（列 {}、注释 {}、索引 {}、行 {}），no_diff={}".format(
            len(decisions),
            column_count,
            comment_count,
            index_count,
            row_count,
            "true" if no_diff else "false",
        )
    )
    print(
        "sql-diff: 批量基线 {} 组（baseline 仅格式校验）".format(len(batch_hits))
    )
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except SqlDiffError as exc:
        print("sql-diff: {}".format(exc), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("sql-diff: 已中断", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
