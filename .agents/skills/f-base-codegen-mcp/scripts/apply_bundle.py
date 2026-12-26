"""把远程 MCP 代码生成 ZIP 落到本地仓库的辅助脚本。"""

from __future__ import annotations

import argparse
import datetime
import difflib
import hashlib
import json
import os
import re
import shlex
import subprocess
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable

try:
    from scripts.bundle_rewrite import (
        SOURCE_FRONTEND_PREFIX,
        BundleShapeError,
        check_logical_path,
        normalize_prefixes,
        polish_java,
        strip_export_features,
    )
    from scripts.local_db_check import Expectation, print_local_db_check
    from scripts.project_config import (
        DEFAULT_SCAN_EXCLUDES,
        ConfigError,
        ProjectConfig,
        enum_reference,
        load_project_config,
    )
    from scripts.sql_rules import load_rules, next_id_in_segment, segment_bounds
except ModuleNotFoundError:  # 直接运行脚本时，脚本目录在 sys.path 上
    from bundle_rewrite import (
        SOURCE_FRONTEND_PREFIX,
        BundleShapeError,
        check_logical_path,
        normalize_prefixes,
        polish_java,
        strip_export_features,
    )
    from local_db_check import Expectation, print_local_db_check
    from project_config import (
        DEFAULT_SCAN_EXCLUDES,
        ConfigError,
        ProjectConfig,
        enum_reference,
        load_project_config,
    )
    from sql_rules import load_rules, next_id_in_segment, segment_bounds

TABLE_MARKER = re.compile(r"-- Table structure for (\w+)")
ERROR_CODE = re.compile(
    r"ErrorCode\s+(\w+)\s*=\s*new ErrorCode\(TODO[^,]*,\s*\"([^\"]*)\"\);"
)


def map_frontend_path(logical: str, front_type: int, config: ProjectConfig) -> Path:
    """把清单里的前端逻辑路径映射到 Vben 子应用。"""
    if not logical.startswith(config.frontend_path_prefix):
        raise ValueError(f"frontend path does not match prefix: {logical}")
    relative = logical[len(config.frontend_path_prefix):]
    if not relative.startswith("src/"):
        raise ValueError(f"frontend path missing src/: {logical}")
    suffix = relative[len("src/"):]
    check_logical_path(suffix)
    target = config.vben_root / config.frontend_app_root / suffix
    if not target.resolve().is_relative_to(config.vben_root.resolve()):
        raise ConfigError(f"前端文件不在工程目录内：{logical}")
    return target


def map_backend_path(logical: str, config: ProjectConfig) -> Path:
    """把清单里的后端逻辑路径映射到 boot 仓库。"""
    if not logical.startswith(config.backend_path_prefix):
        raise ValueError(f"backend path does not match prefix: {logical}")
    check_logical_path(logical)
    target = config.boot_root / logical
    if not target.resolve().is_relative_to(config.boot_root.resolve()):
        raise ConfigError(f"后端文件不在工程目录内：{logical}")
    return target


def module_sql_path(config: ProjectConfig, module: str) -> Path:
    """返回模块基线 SQL 路径。"""
    return config.sql_dir / f"{config.sql_module_prefix}{module}.sql"


def new_module_sql(module: str, prelude: list[str]) -> str:
    """返回符合新结构的最小模块 SQL 骨架。"""
    if not prelude:
        raise ConfigError("missing config field: sqlPrelude")
    order = " → ".join([*prelude, "本文件"])
    return (
        "-- ----------------------------\n"
        f"-- fan-module-{module}.sql\n"
        f"-- {module} 模块\n"
        "-- 依赖：system 模块的 system_menu、system_dict_type、system_dict_data。\n"
        f"-- 执行顺序：{order}\n"
        "-- 本文件只负责建表与预置数据；删表语句见 fan-drop.sql\n"
        "-- ----------------------------\n"
        "SET NAMES utf8mb4;\n"
        "-- 关闭外键检查\n"
        "SET FOREIGN_KEY_CHECKS = 0;\n\n"
        "-- 恢复外键检查\n"
        "SET FOREIGN_KEY_CHECKS = 1;\n"
    )


def all_module_sql(config: ProjectConfig) -> str:
    """聚合所有模块 SQL，用于全局菜单取号。"""
    files = sorted(config.sql_dir.glob(f"{config.sql_module_prefix}*.sql"))
    return "\n".join(path.read_text(encoding="utf-8") for path in files)


def next_menu_id(sql: str, table: str = "system_menu", start_id: int | None = None) -> int:
    """返回菜单表下一个可用编号。"""
    ids = [int(value) for value in re.findall(
        r"INSERT INTO `" + re.escape(table) + r"` .*?VALUES \((\d+),", sql, re.S)]
    if not ids:
        if re.search(r"INSERT INTO `" + re.escape(table) + r"`", sql, re.S):
            raise ValueError(f"cannot parse menu rows in {table}")
        return start_id or 1
    return max(max(ids) + 1, start_id or 1)


def append_menu_sql(sql: str, statements: list[str], table: str = "system_menu") -> str:
    """把菜单语句追加到菜单表 seed 末尾。"""
    pattern = re.compile(r"^INSERT INTO `" + re.escape(table) + r"` .*?;\s*$", re.M | re.S)
    matches = list(pattern.finditer(sql))
    if matches:
        position = matches[-1].end()
    else:
        position = sql.find("SET FOREIGN_KEY_CHECKS = 1")
        if position < 0:
            position = len(sql)
    return sql[:position] + "\n" + "\n".join(statements) + sql[position:]


def ensure_auto_increment(ddl: str, value: int = 10001) -> str:
    """把表选项 AUTO_INCREMENT 规范为指定值；没有自增列时原样返回。"""
    if "AUTO_INCREMENT" not in ddl.upper():
        return ddl
    if re.search(r"AUTO_INCREMENT\s*=\s*\d+", ddl, re.I):
        return re.sub(r"AUTO_INCREMENT\s*=\s*\d+", f"AUTO_INCREMENT = {value}", ddl, count=1, flags=re.I)
    if re.search(r"ENGINE\s*=\s*InnoDB", ddl, re.I):
        return re.sub(r"ENGINE\s*=\s*InnoDB", f"ENGINE = InnoDB AUTO_INCREMENT = {value}", ddl, count=1, flags=re.I)
    # 没有 ENGINE 表选项时，在语句结尾补 AUTO_INCREMENT
    head, separator, tail = ddl.rpartition(";")
    if separator:
        return f"{head.rstrip()} AUTO_INCREMENT = {value};{tail}"
    return f"{ddl.rstrip()} AUTO_INCREMENT = {value}"


def _menu_row_id(row: str) -> int:
    match = re.search(r"VALUES \((\d+),", row)
    if not match:
        raise ValueError(f"cannot parse menu id: {row[:80]}")
    return int(match.group(1))


_RECORD_SECTION_ORDER = {"system_dict_type": 0, "system_dict_data": 1, "system_menu": 2}


def _record_section_anchor(sql: str, table: str) -> int:
    """返回新记录段的插入点：排在第一个表名更大的记录段之前，否则在恢复外键前。"""
    rank = _RECORD_SECTION_ORDER.get(table)
    if rank is not None:
        for match in re.finditer(r"^-- Records of (\w+)", sql, re.M):
            other = _RECORD_SECTION_ORDER.get(match.group(1))
            if other is not None and other > rank:
                return _section_start(sql, match.start())
    for anchor in ("-- 恢复外键检查", "SET FOREIGN_KEY_CHECKS = 1"):
        found = sql.find(anchor)
        if found >= 0:
            return found
    return len(sql)


def _insert_one_menu_row(sql: str, row: str, table: str) -> str:
    row_re = re.compile(r"^INSERT INTO `" + re.escape(table) + r"` .*?VALUES \((\d+),", re.S | re.M)
    existing = [(int(match.group(1)), match.start()) for match in row_re.finditer(sql)]
    new_id = _menu_row_id(row)
    if existing:
        position = next((start for value, start in existing if value > new_id), None)
        if position is None:
            semicolon = sql.find(";", existing[-1][1])
            line_end = sql.find("\n", semicolon) if semicolon >= 0 else -1
            position = line_end + 1 if line_end >= 0 else len(sql)
        return sql[:position] + row + "\n" + sql[position:]
    anchor = _record_section_anchor(sql, table)
    block = ("-- ----------------------------\n"
             f"-- Records of {table}\n"
             "-- ----------------------------\n"
             "BEGIN;\n" + row + "\nCOMMIT;\n\n")
    return sql[:anchor] + block + sql[anchor:]


def insert_menu_rows(sql: str, statements: list[str], table: str = "system_menu") -> str:
    """按 id 顺序逐条插入菜单行；没有记录段时创建记录段。"""
    for row in sorted(statements, key=_menu_row_id):
        sql = _insert_one_menu_row(sql, row, table)
    return sql


def _normalize_ddl(ddl: str) -> str:
    lines = ddl.strip().splitlines()
    while lines and lines[0].lstrip().startswith("--"):
        lines.pop(0)
    text = "\n".join(lines).strip()
    text = re.sub(r"(?is)DROP TABLE IF EXISTS\s+`?\w+`?\s*;\s*", "", text).strip()
    text = ensure_auto_increment(text)
    if not text.endswith(";"):
        text += ";"
    return text


def _section_start(sql: str, position: int) -> int:
    """返回 position 所在 section 上方分隔线的起点；没有分隔线时返回 position。"""
    line_start = sql.rfind("\n", 0, position) + 1
    if line_start <= 0:
        return position
    prev_end = line_start - 1
    prev_start = sql.rfind("\n", 0, prev_end) + 1
    if sql[prev_start:prev_end].strip() == "-- ----------------------------":
        return prev_start
    return position


def insert_table_ddl(sql: str, table: str, ddl: str) -> str:
    """按表名顺序插入 DDL 段。"""
    markers = list(TABLE_MARKER.finditer(sql))
    if any(marker.group(1) == table for marker in markers):
        raise ValueError(f"table already exists in sql: {table}")
    position = next((marker.start() for marker in markers if marker.group(1) > table), None)
    if position is not None:
        position = _section_start(sql, position)
    if position is None:
        for anchor in ("-- Records of ", "-- 恢复外键检查", "SET FOREIGN_KEY_CHECKS = 1"):
            found = sql.find(anchor)
            if found >= 0:
                position = _section_start(sql, found) if anchor.startswith("-- Records") else found
                break
    if position is None:
        position = len(sql)
    block = _normalize_ddl(ddl)
    block = ("-- ----------------------------\n"
             f"-- Table structure for {table}\n"
             "-- ----------------------------\n"
             f"{block}\n")
    prefix = sql[:position]
    if prefix and not prefix.endswith("\n\n"):
        prefix = prefix.rstrip("\n") + "\n\n"
    return prefix + block + "\n" + sql[position:]


def append_drop_tables(sql_dir: Path, module: str, tables: list[str]) -> None:
    """把新表以注释态 DROP 追加到 fan-drop.sql 的模块分组。"""
    path = sql_dir / "fan-drop.sql"
    text = path.read_text(encoding="utf-8") if path.exists() else (
        "-- ----------------------------\n"
        "-- fan-drop.sql\n"
        "-- 注意：DROP 默认全部注释。\n"
        "-- ----------------------------\n"
        "SET NAMES utf8mb4;\n"
        "-- 关闭外键检查\n"
        "SET FOREIGN_KEY_CHECKS = 0;\n\n"
        "-- 恢复外键检查\n"
        "SET FOREIGN_KEY_CHECKS = 1;\n"
    )
    if not tables:
        return
    marker = f"-- {module} 模块"
    rows = "\n".join(f"-- DROP TABLE IF EXISTS `{name}`;"
                     for name in sorted(tables, reverse=True))
    if marker in text:
        start = text.index(marker)
        end = text.find("\n\n", start)
        if end < 0:
            end = len(text)
        marker_end = text.find("\n", start) + 1
        separator_end = text.find("\n", marker_end)
        separator_end = separator_end + 1 if separator_end >= 0 else marker_end
        existing = re.findall(r"`([^`]+)`", text[separator_end:end])
        names = sorted(set(existing) | set(tables), reverse=True)
        body = "\n".join(f"-- DROP TABLE IF EXISTS `{name}`;" for name in names)
        text = text[:separator_end] + body + text[end:]
    else:
        block = ("-- ----------------------------\n"
                 f"{marker}\n"
                 "-- ----------------------------\n"
                 f"{rows}\n\n")
        anchor = text.find("-- 恢复外键检查")
        if anchor < 0:
            anchor = len(text)
        text = text[:anchor] + block + text[anchor:]
    path.write_text(text, encoding="utf-8")


def merge_error_code_entries(source: str, entries: list[dict], start_code: int) -> str:
    """把错误码条目合并到模块常量文件，跳过同名常量。"""
    existing = set(re.findall(r"ErrorCode\s+(\w+)\s*=", source))
    used = set()
    for value in re.findall(r"new ErrorCode\((\d[\d_]*),", source):
        used.add(int(value.replace("_", "")))
    next_code = start_code
    while next_code in used:
        next_code += 1
    lines = []
    for entry in entries:
        name, message = entry["name"], entry["message"]
        if name in existing:
            continue
        lines.append(f'    ErrorCode {name} = new ErrorCode({format(next_code, "_")}, "{message}");')
        existing.add(name)
        used.add(next_code)
        next_code += 1
    if not lines:
        return source
    position = source.rfind("}")
    return source[:position] + "\n" + "\n".join(lines) + "\n" + source[position:]


def ensure_error_code_import(source: str, base_package: str) -> str:
    """常量文件出现 ErrorCode 时补上导入，已有则不重复。"""
    if "new ErrorCode(" not in source and not re.search(r"\bErrorCode\s+\w+\s*=", source):
        return source
    line = f"import {base_package}.framework.common.exception.ErrorCode;\n"
    if line in source:
        return source
    match = re.search(r"package [^;]+;\n", source)
    if not match:
        return line + source
    return source[:match.end()] + "\n" + line + source[match.end():]


def merge_error_codes(source: str, manual: str, start_code: int) -> str:
    """兼容手动 Java 文件：抽成条目后合并。"""
    entries = [{"name": match.group(1), "message": match.group(2)}
               for match in ERROR_CODE.finditer(manual)]
    return merge_error_code_entries(source, entries, start_code)



def load_bundle(zip_path: Path, workdir: Path) -> dict:
    """解压 ZIP 并读取清单。"""
    if workdir.is_symlink():
        raise ConfigError(f"解压目录不能是符号链接：{workdir}")
    workdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        for name in archive.namelist():
            check_logical_path(name.rstrip("/"))
            if not (workdir / name).resolve().is_relative_to(workdir.resolve()):
                raise ConfigError(f"unsafe zip entry: {name}")
        archive.extractall(workdir)
    return json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))


class FileConflict(RuntimeError):
    pass


BASELINE_DIR = Path(".tmp") / "f-base-codegen-base"

_DEFINE_OPTIONS_NAME = re.compile(r"defineOptions\(\s*\{\s*name:\s*'(\w+)'")
_EXPORT_API = re.compile(r"export const (\w+)Api\s*=")
_FRONTEND_CRUD_INDEX = re.compile(r"/(?:views|api)/.+/index\.(?:vue|ts)$")


def frontend_owner_class(text: str) -> str | None:
    """从生成的 index.vue / index.ts 取出归属 className。"""
    match = _DEFINE_OPTIONS_NAME.search(text)
    if match:
        return match.group(1)
    match = _EXPORT_API.search(text)
    if match:
        return match.group(1)
    return None


def is_frontend_crud_index(logical: str) -> bool:
    """列表页或 API 入口：views|api 下的 index.vue / index.ts。"""
    return bool(_FRONTEND_CRUD_INDEX.search(logical.replace("\\", "/")))


def zip_front_type(manifest: dict) -> int | None:
    """只接受 int 类型的 frontType；缺省或非 int 返回 None。"""
    value = manifest.get("frontType")
    return value if isinstance(value, int) else None


def check_frontend_index_owners(manifest: dict, workdir: Path,
                                config: ProjectConfig) -> None:
    """目标 index 已属于另一个 className 时停写，避免同 businessName 互盖。

    非 20 清单在此跳过并打印，不检查 owner；owner 检查只在 vue3 清单发生。
    """
    class_name = manifest.get("className")
    if not class_name:
        return
    front_type = zip_front_type(manifest)
    for item in manifest["files"]:
        if item.get("kind") != "frontend":
            continue
        logical = item["path"]
        if front_type != 20:
            print(f"skip non-vue3 frontend: {logical}")
            continue
        if not is_frontend_crud_index(logical):
            continue
        target = map_frontend_path(logical, front_type, config)
        if not target.is_file():
            continue
        owner = frontend_owner_class(target.read_text(encoding="utf-8"))
        if not owner:
            continue
        new_owner = frontend_owner_class(
            (workdir / logical).read_text(encoding="utf-8")) or class_name
        if owner != new_owner:
            raise FileConflict(
                f"frontend index owned by {owner}, refusing overwrite with "
                f"{new_owner}: {target}")

_COLUMN_FIELD = re.compile(r"field:\s*'(\w+)',([\s\S]*?)(?=\n\s*\},)")
_COLUMN_PROP = re.compile(r"(align|headerAlign):\s*'([^']*)'")
_METHOD_BLOCK = re.compile(
    r"((?:export\s+)?function\s+(\w+)\s*\([^)]*\)\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})"
)
_SELECT_PAGE = re.compile(
    r"(selectPage\b[\s\S]*?)(?=\n\s*(?:export\s+)?function\s+\w+|\Z)"
)
_JAVA_FIELD = re.compile(
    r"((?:/\*\*[\s\S]*?\*/\s*)?(?:@[^\n]+\n\s*)*(?:private|protected|public)\s+[^\n;]+;)"
)
_LINK_TAG = re.compile(r"\{@link\s+([^}]+)\}")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_state(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_state(path: Path, copied: list[tuple[Path, Path]]) -> None:
    state = {}
    for source, target in copied:
        state[str(target)] = {"source": _sha256(source), "target": _sha256(target)}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def baseline_path(workspace: Path, logical: str) -> Path:
    """返回逻辑路径对应的基线文件。"""
    return workspace / BASELINE_DIR / logical


def _column_props(text: str) -> dict[str, dict[str, str]]:
    """按 field 收集 align / headerAlign。"""
    props: dict[str, dict[str, str]] = {}
    for match in _COLUMN_FIELD.finditer(text):
        field = match.group(1)
        body = match.group(2)
        field_props = {key: value for key, value in _COLUMN_PROP.findall(body)}
        if field_props:
            props[field] = field_props
    return props


def _apply_column_props(text: str, props: dict[str, dict[str, str]]) -> str:
    """把指定列的 align / headerAlign 写回文本。"""

    def replace(match: re.Match) -> str:
        field = match.group(1)
        body = match.group(2)
        for key, value in props.get(field, {}).items():
            body = _set_ts_prop(body, key, value)
        return f"field: '{field}',{body}"

    return _COLUMN_FIELD.sub(replace, text)


def _methods(text: str) -> dict[str, str]:
    """方法名 → 完整方法文本。"""
    return {match.group(2): match.group(1) for match in _METHOD_BLOCK.finditer(text)}


def _prefer_filled_links(current: str, new: str) -> str:
    """当前已有无 TODO 的 {@link} 时，不让新结果的 TODO 链接盖掉。"""
    current_links = [match.group(0) for match in _LINK_TAG.finditer(current)
                     if "TODO" not in match.group(1)]
    if not current_links:
        return new

    result = new
    index = 0

    def replace(match: re.Match) -> str:
        nonlocal index
        if "TODO" in match.group(1) and index < len(current_links):
            filled = current_links[index]
            index += 1
            return filled
        return match.group(0)

    return _LINK_TAG.sub(replace, result)


def _merge_without_baseline(current: str, new: str) -> str:
    """无基线：以新结果为结构，保留人对齐、已填链接和多余方法。"""
    result = new
    props = _column_props(current)
    if props:
        result = _apply_column_props(result, props)
    result = _prefer_filled_links(current, result)
    new_methods = _methods(new)
    extras = [body for name, body in _methods(current).items() if name not in new_methods]
    if extras:
        result = result.rstrip() + "\n" + "\n".join(extras) + "\n"
    return result


def _extract_units(text: str) -> dict[str, str]:
    """拆成字段 / 列属性 / selectPage 块 / 方法；识别不到时整文件一块。"""
    units: dict[str, str] = {}
    for match in _COLUMN_FIELD.finditer(text):
        field = match.group(1)
        body = match.group(2)
        units[f"field:{field}"] = match.group(0)
        for key, value in _COLUMN_PROP.findall(body):
            units[f"prop:{field}:{key}"] = value
    for match in _SELECT_PAGE.finditer(text):
        units["selectPage"] = match.group(1)
    for name, body in _methods(text).items():
        units[f"method:{name}"] = body
    for index, match in enumerate(_JAVA_FIELD.finditer(text)):
        units[f"java-field:{index}"] = match.group(1)
    # 裸 align 片段（单测用）
    if not units:
        for key, value in _COLUMN_PROP.findall(text):
            units[f"prop::{key}"] = value
    if not units:
        units["__file__"] = text
    return units


def _merge_three_way(baseline: str, current: str, new: str) -> str:
    """有基线：按单位三方对比；同一单位两边都改则整文件冲突。"""
    base_units = _extract_units(baseline)
    current_units = _extract_units(current)
    new_units = _extract_units(new)
    keys = set(base_units) | set(current_units) | set(new_units)
    for key in keys:
        base_value = base_units.get(key)
        current_value = current_units.get(key)
        new_value = new_units.get(key)
        current_changed = current_value != base_value
        new_changed = new_value != base_value
        if current_changed and new_changed and current_value != new_value:
            raise FileConflict(f"both sides changed: {key}")
    # 以新结果为底，按单位套回「仅当前改过」的块
    result = new
    for key, current_value in current_units.items():
        base_value = base_units.get(key)
        new_value = new_units.get(key)
        if current_value == base_value:
            continue
        if new_value != base_value:
            continue
        if key.startswith("prop:"):
            _, field, prop = key.split(":", 2)
            if field:
                result = _apply_column_props(result, {field: {prop: current_value}})
            else:
                result = re.sub(
                    rf"{prop}:\s*'[^']*'", f"{prop}: '{current_value}'", result, count=1)
        elif key.startswith("method:"):
            name = key.split(":", 1)[1]
            if name not in _methods(result):
                result = result.rstrip() + "\n" + current_value + "\n"
        elif key == "selectPage" and "selectPage" in result:
            result = _SELECT_PAGE.sub(current_value, result, count=1)
        elif key.startswith("field:") or key.startswith("java-field:"):
            if key in new_units and new_units[key] == base_value:
                result = result.replace(new_units[key], current_value, 1)
        elif key == "__file__":
            return current
    return result


def merge_generated(baseline: str | None, current: str, new: str) -> str:
    """三方合并生成物。baseline 为 None 表示无基线。"""
    if baseline is None:
        return _merge_without_baseline(current, new)
    return _merge_three_way(baseline, current, new)


def format_unpacked_frontend(config: ProjectConfig, workdir: Path, manifest: dict) -> None:
    """格式化本次解压出的前端文件。失败只警告。"""
    files = []
    for item in manifest.get("files") or []:
        if item.get("kind") != "frontend":
            continue
        path = (workdir / item["path"]).resolve()
        if path.suffix.lower() in {".vue", ".ts", ".tsx", ".js", ".css", ".scss"} and path.is_file():
            files.append(path)
    if not files:
        return
    if not (config.vben_root / "node_modules").is_dir():
        print("warning: skip prettier, node_modules missing")
        return
    command = shlex.split(config.frontend_format_command)
    config_name = (getattr(config, "frontend_prettier_config", "") or "").strip()
    if config_name and "--config" not in command and "-c" not in command:
        config_path = (config.vben_root / config_name).resolve()
        if config_path.is_file():
            command.extend(["--config", str(config_path)])
        else:
            print("warning: prettier config not found: %s" % config_path)
    command.extend(str(path) for path in files)
    try:
        result = subprocess.run(command, cwd=config.vben_root, text=True)
    except OSError as exc:
        print("warning: skip prettier, command failed: %s (%s)" % (command, exc))
        return
    if result.returncode != 0:
        print("warning: skip prettier, command failed: %s exit %s"
              % (command, result.returncode))


def _merge_guarded_source(baseline: str | None, current: str, new: str) -> str:
    """用文本三方合并保护前缀迁移和导出关闭时的人工编辑。"""
    if baseline is None:
        raise FileConflict("现有文件没有生成基线")
    if current == baseline:
        return new
    if new == baseline:
        return current
    with TemporaryDirectory() as temp:
        files = [Path(temp) / name for name in ("current", "baseline", "generated")]
        for path, content in zip(files, (current, baseline, new)):
            path.write_text(content, encoding="utf-8")
        result = subprocess.run(["git", "merge-file", "-p", *map(str, files)],
                                capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise FileConflict("人工改动与新生成结果无法自动合并")
    return result.stdout


def _plan_sources(manifest: dict, workdir: Path, config: ProjectConfig,
                  force: bool, workspace: Path, guard: bool = False
                  ) -> list[tuple[str, Path, str, str]]:
    """在写入工程之前收齐全部源文件的合并结果。"""
    if not force:
        check_frontend_index_owners(manifest, workdir, config)
    planned = []
    for item in manifest["files"]:
        logical = item["path"]
        kind = item["kind"]
        if kind == "backend":
            target = map_backend_path(logical, config)
        elif kind == "frontend":
            if zip_front_type(manifest) != 20:
                print(f"skip non-vue3 frontend: {logical}")
                continue
            target = map_frontend_path(logical, 20, config)
        else:
            continue
        if target.exists() and not target.is_file():
            raise FileConflict(f"{target}: 目标不是普通文件")
        for parent in target.parents:
            if parent.exists():
                if not parent.is_dir():
                    raise FileConflict(f"{target}: 上级路径不是目录：{parent}")
                break
        source_path = workdir / logical
        new_content = source_path.read_text(encoding="utf-8")
        content = new_content
        if target.exists() and not force:
            current = target.read_text(encoding="utf-8")
            base_file = baseline_path(workspace, logical)
            if not base_file.exists() and kind == "frontend":
                suffix = logical[len(config.frontend_path_prefix):]
                base_file = baseline_path(workspace, SOURCE_FRONTEND_PREFIX + suffix)
            baseline = base_file.read_text(encoding="utf-8") if base_file.exists() else None
            if current != new_content:
                try:
                    merge = _merge_guarded_source if guard else merge_generated
                    content = merge(baseline, current, new_content)
                except FileConflict as error:
                    if guard:
                        raise FileConflict(f"{target}: {error}") from error
                    print(f"conflict skip {target}: {error}")
                    continue
        planned.append((logical, target, content, new_content))
    return planned


def _write_sources(planned: list[tuple[str, Path, str, str]], workdir: Path,
                   workspace: Path, dry_run: bool) -> list[tuple[Path, Path]]:
    copied = []
    for logical, target, content, new_content in planned:
        if dry_run:
            print(f"{logical} -> {target}")
            copied.append((workdir / logical, target))
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        base_file = baseline_path(workspace, logical)
        base_file.parent.mkdir(parents=True, exist_ok=True)
        base_file.write_text(new_content, encoding="utf-8")
        copied.append((workdir / logical, target))
    return copied


def copy_sources(manifest: dict, workdir: Path, config: ProjectConfig,
                 dry_run: bool, force: bool = False, state: dict | None = None,
                 workspace: Path | None = None) -> list[tuple[Path, Path]]:
    """复制源码，有目标时按基线三方合并。"""
    workspace = workspace or Path.cwd()
    planned = _plan_sources(manifest, workdir, config, force, workspace,
                            guard=manifest.get("exportEnable") is False)
    return _write_sources(planned, workdir, workspace, dry_run)


MENU_ICONS = {
    "ep:avatar", "ep:chat-dot-round", "ep:collection", "ep:connection",
    "ep:document", "ep:document-copy", "ep:house", "ep:link", "ep:list",
    "ep:menu", "ep:message", "ep:message-box", "ep:position", "ep:promotion",
    "ep:set-up", "ep:takeaway-box", "ep:tools", "ep:user",
}
ALIGN_BY_CATEGORY = {
    "编号": "center", "状态": "center", "时间": "center",
    "短名称": "left", "中等文本": "left", "长文本": "left",
}
_MENU_NAME = re.compile(r"^[\u4e00-\u9fff]{2,6}$")


def rewrite_menu_plan(plan: dict, decision: dict) -> dict:
    """按菜单结论改写计划。已有父菜单不改名称、路径和图标。"""
    menu_name = decision["menuName"]
    menu_icon = decision["menuIcon"]
    if not _MENU_NAME.match(menu_name) or "管理" in menu_name:
        raise ValueError(f"页面菜单名必须是 2–6 个汉字且不带「管理」: {menu_name}")
    if menu_icon not in MENU_ICONS:
        raise ValueError(f"图标不在清单内: {menu_icon}")
    if decision.get("parentExists"):
        plan["parent"]["name"] = decision["existingParentName"]
        plan["parent"]["path"] = decision["existingParentPath"]
        plan["parent"]["icon"] = decision["existingParentIcon"]
    else:
        parent_name = decision["parentName"]
        parent_icon = decision["parentIcon"]
        if not _MENU_NAME.match(parent_name):
            raise ValueError(f"父菜单名必须是 2–6 个汉字: {parent_name}")
        if parent_icon not in MENU_ICONS:
            raise ValueError(f"图标不在清单内: {parent_icon}")
        plan["parent"]["name"] = parent_name
        plan["parent"]["icon"] = parent_icon
    plan["menu"]["name"] = menu_name
    plan["menu"]["icon"] = menu_icon
    return plan


def _set_ts_prop(body: str, key: str, value: str) -> str:
    """在列对象片段里写入或替换字符串属性。"""
    pattern = rf"{key}:\s*'[^']*'"
    if re.search(pattern, body):
        return re.sub(pattern, f"{key}: '{value}'", body, count=1)
    return body.rstrip() + f"\n      {key}: '{value}',\n    "


def apply_column_align(text: str, categories: dict) -> str:
    """给 useGridColumns 的数据列写入对齐。表头一律居中，单元格按类别。操作列不写。"""

    def replace(match: re.Match) -> str:
        field = match.group(1)
        body = match.group(2)
        category = categories.get(field)
        if category is None:
            return match.group(0)
        align = ALIGN_BY_CATEGORY.get(category)
        if align is None:
            raise ValueError(f"未知列宽类别: {field}={category}")
        body = _set_ts_prop(body, "headerAlign", "center")
        body = _set_ts_prop(body, "align", align)
        return f"field: '{field}',{body}"

    return re.sub(r"field: '(\w+)',([\s\S]*?)(?=\n    \},)", replace, text)


_VUE3_COLUMN = re.compile(r"<el-table-column\b([^>]*?\sprop=\"(\w+)\")([^>]*)>", re.S)


def apply_vue3_column_align(text: str, categories: dict) -> str:
    """给生成后的 el-table-column 写对齐。无 prop 的列不动。"""

    def replace(match: re.Match) -> str:
        field = match.group(2)
        category = categories.get(field)
        if category is None:
            return match.group(0)
        align = ALIGN_BY_CATEGORY.get(category)
        if align is None:
            raise ValueError(f"未知列宽类别: {field}={category}")
        head = re.sub(r'\s(?:header-)?align="[^"]*"', "", match.group(1))
        tail = re.sub(r'\s(?:header-)?align="[^"]*"', "", match.group(3))
        stripped = tail.rstrip()
        if stripped.endswith("/"):
            tail, close = stripped[:-1].rstrip(), " />"
        else:
            close = ">"
        return (f'<el-table-column{head} header-align="center" '
                f'align="{align}"{tail}{close}')

    return _VUE3_COLUMN.sub(replace, text)


def _menu_rows_with_permissions(sql: str, table: str) -> list[tuple[int, str, str, int, str]]:
    pattern = re.compile(
        r"INSERT INTO `" + re.escape(table)
        + r"` .*?VALUES \((\d+), '([^']*)', '([^']*)', (\d+), (\d+), (\d+), '([^']*)'", re.S
    )
    return [(int(match.group(1)), match.group(2), match.group(7), int(match.group(6)), match.group(3))
            for match in pattern.finditer(sql)]


def find_menu_rows(sql: str, table: str = "system_menu") -> list[tuple[int, str, str, int]]:
    """解析菜单 INSERT 行，返回 (id, name, path, parent_id)。"""
    return [(row_id, name, path, parent_id)
            for row_id, name, path, parent_id, _ in _menu_rows_with_permissions(sql, table)]


def find_menu_id(sql: str, path: str, name: str, table: str = "system_menu") -> int | None:
    """查找菜单编号。绝对 path（以 / 开头）只比 path；相对 path 必须 path 与 name 同时相同。"""
    for row_id, row_name, row_path, _parent_id in find_menu_rows(sql, table):
        if path.startswith("/") and row_path == path:
            return row_id
        if not path.startswith("/") and row_path == path and row_name == name:
            return row_id
    return None


def _quote(value: str) -> str:
    return value.replace("'", "''")


def ensure_parent_menu(sql: str, parent: dict, config: ProjectConfig | None = None,
                       module: str | None = None,
                       search_sql: str | None = None,
                       db_max: int | None = None) -> tuple[str, int, str | None]:
    """确保父菜单存在，不存在时新建根目录菜单。"""
    table = config.menu_table if config else "system_menu"
    search = search_sql if search_sql is not None else sql
    parent_id = find_menu_id(search, parent["path"], parent["name"], table)
    if parent_id is not None:
        return sql, parent_id, None
    if config and config.sql_rules_path and module:
        ids = [int(match.group(1)) for match in re.finditer(
            r"INSERT INTO `" + re.escape(table) + r"` .*?VALUES \((\d+),", search, re.S)]
        rules = load_rules(config.sql_rules_path)
        base, upper = segment_bounds(rules, module)
        start_id = next_id_in_segment(ids, base, upper)
        start_id = next_menu_start(start_id, db_max, base, upper)
        if start_id >= upper:
            raise ValueError(f"menu segment is exhausted: [{base}, {upper})")
    else:
        start_id = next_menu_id(search, table, config.menu_start_id if config else None)
        if db_max is not None:
            start_id = max(start_id, db_max + 1)
    sort = base // 100 if config and config.sql_rules_path and module else 10
    row = (
        f"INSERT INTO `{table}` (`id`, `name`, `permission`, `type`, `sort`, `parent_id`, "
        "`path`, `icon`, `component`, `component_name`, `status`, `visible`, `keep_alive`, "
        "`always_show`, `creator`, `create_time`, `updater`, `update_time`, `deleted`) VALUES "
        f"({start_id}, '{_quote(parent['name'])}', '', 1, {sort}, 0, "
        f"'{_quote(parent['path'])}', '{_quote(parent.get('icon') or 'ep:menu')}', NULL, NULL, 0, "
        "b'1', b'1', b'1', '1', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0');"
    )
    return insert_menu_rows(sql, [row], table), start_id, row


def render_menu_sql(plan: dict, parent_id: int, start_id: int,
                    table: str = "system_menu") -> list[str]:
    """按项目格式渲染菜单和按钮 SQL。"""
    menu = plan["menu"]
    lines = [
        f"INSERT INTO `{table}` (`id`, `name`, `permission`, `type`, `sort`, `parent_id`, "
        "`path`, `icon`, `component`, `component_name`, `status`, `visible`, `keep_alive`, "
        "`always_show`, `creator`, `create_time`, `updater`, `update_time`, `deleted`) VALUES "
        f"({start_id}, '{_quote(menu['name'])}', '', {menu['type']}, {menu['sort']}, {parent_id}, "
        f"'{_quote(menu['path'])}', '{_quote(menu['icon'] or '')}', '{_quote(menu['component'])}', "
        f"'{_quote(menu['componentName'])}', 0, b'1', b'1', b'1', '1', CURRENT_TIMESTAMP, "
        "'1', CURRENT_TIMESTAMP, b'0');"
    ]
    for index, button in enumerate(plan["buttons"], start=1):
        lines.append(
            f"INSERT INTO `{table}` (`id`, `name`, `permission`, `type`, `sort`, `parent_id`, "
            "`path`, `icon`, `component`, `component_name`, `status`, `visible`, `keep_alive`, "
            "`always_show`, `creator`, `create_time`, `updater`, `update_time`, `deleted`) VALUES "
            f"({start_id + index}, '{_quote(button['name'])}', '{_quote(button['permission'])}', 3, "
            f"{button['sort']}, {start_id}, '', '', '', NULL, 0, b'1', b'1', b'1', '1', "
            "CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0');"
        )
    return lines


def upgrade_ddl(ddl: str) -> str:
    """增量脚本删除 DROP，规范 AUTO_INCREMENT，并让 CREATE TABLE 幂等。"""
    without_drop = re.sub(r"(?is)DROP TABLE IF EXISTS\s+`?\w+`?\s*;\s*", "", ddl)
    idempotent = re.sub(r"(?is)CREATE TABLE(?! IF NOT EXISTS)", "CREATE TABLE IF NOT EXISTS",
                        without_drop)
    return ensure_auto_increment(idempotent)


def _upgrade_record_block(table: str, rows: list[str]) -> str:
    """把同一表的增量行包进一个事务块。"""
    body = "\n".join(rows)
    return (
        "-- ----------------------------\n"
        f"-- Records of {table}\n"
        "-- ----------------------------\n"
        "BEGIN;\n" + body + "\nCOMMIT;"
    )


def parse_dict_values(sql: str, dict_type: str) -> list[tuple[str, str]]:
    """从模块 SQL 中读取一个字典类型的值/标签。"""
    pattern = re.compile(
        r"INSERT INTO `system_dict_data` .*?VALUES \(\d+,\s*\d+,\s*'([^']*)',\s*'([^']*)',\s*'"
        + re.escape(dict_type) + r"'")
    return [(value, label) for label, value in pattern.findall(sql)]


def _pascal(value: str) -> str:
    return "".join(part[:1].upper() + part[1:] for part in value.split("_") if part)


_ENUM_CONSTANT = re.compile(r"^[A-Z][A-Z0-9_]*$")


def create_enum_file(boot: Path, base_package: str, module: str, dict_type: str,
                     values: list[tuple[str, str]], module_dir: str | None = None,
                     *, constants: list[str]) -> Path:
    """按字典值与结论中的常量名创建枚举类。"""
    if len(constants) != len(values):
        raise ValueError("constants 必须与 values 等长")
    if len(set(constants)) != len(constants):
        raise ValueError("constants 不可重复")
    for name in constants:
        if not _ENUM_CONSTANT.fullmatch(name):
            raise ValueError(f"非法枚举常量名: {name}")
    enum_name = _pascal(dict_type) + "Enum"
    domain = dict_type.split("_")[0]
    java_type = "Integer" if all(value.isdigit() for value, _ in values) else "String"
    lines = [
        f"package {base_package}.module.{module}.enums.{domain};",
        "",
    ]
    if java_type == "Integer":
        lines.extend([
            f"import {base_package}.framework.common.core.ArrayValuable;",
            "import lombok.AllArgsConstructor;",
            "import lombok.Getter;",
            "",
            "import java.util.Arrays;",
            "",
        ])
    else:
        lines.extend([
            "import lombok.AllArgsConstructor;",
            "import lombok.Getter;",
            "",
        ])
    lines.extend([
        "/**",
        f" * {dict_type} 枚举。",
        " */",
        "@Getter",
        "@AllArgsConstructor",
    ])
    if java_type == "Integer":
        lines.append(f"public enum {enum_name} implements ArrayValuable<Integer> {{")
    else:
        lines.append(f"public enum {enum_name} {{")
    lines.append("")
    body = []
    for (value, label), name in zip(values, constants):
        literal = value if java_type == "Integer" else f'"{value}"'
        body.append(f'    {name}({literal}, "{label}")')
    lines.append(",\n".join(body) + ";")
    if java_type == "Integer":
        lines.extend([
            "",
            f"    public static final Integer[] ARRAYS = Arrays.stream(values())",
            f"            .map({enum_name}::getValue).toArray(Integer[]::new);",
            "",
            "    private final Integer value;",
            "    private final String name;",
            "",
            "    @Override",
            "    public Integer[] array() {",
            "        return ARRAYS;",
            "    }",
            "}",
            "",
        ])
    else:
        lines.extend([
            "",
            f"    private final {java_type} value;",
            "    private final String name;",
            "}",
            "",
        ])
    path = (boot / (module_dir or module) / "src/main/java"
            / Path(base_package.replace(".", "/")) / "module" / module / "enums" / domain
            / f"{enum_name}.java")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def collect_insert_ids(sql: str, table: str) -> list[int]:
    """从 INSERT 语句收集某表的编号。"""
    return [int(match.group(1)) for match in re.finditer(
        rf"INSERT INTO `{re.escape(table)}` .*?VALUES \((\d+),", sql, re.S)]


def next_dict_ids(sql: str, base: int, upper: int) -> tuple[int, int]:
    """分别按 system_dict_type / system_dict_data 段内最大编号加 1。"""
    type_id = next_id_in_segment(collect_insert_ids(sql, "system_dict_type"), base, upper)
    data_id = next_id_in_segment(collect_insert_ids(sql, "system_dict_data"), base, upper)
    return type_id, data_id


def render_dict_sql(creates: list[dict], sql: str, base: int, upper: int) -> list[str]:
    """按字典结论写出类型与数据 INSERT；两表分开取号。"""
    type_id, data_id = next_dict_ids(sql, base, upper)
    lines: list[str] = []
    for item in creates:
        dict_type = item["dictType"]
        name = item["name"]
        lines.append(
            f"INSERT INTO `system_dict_type` (`id`, `name`, `type`, `status`, `remark`, "
            f"`creator`, `create_time`, `updater`, `update_time`, `deleted`, `deleted_time`) "
            f"VALUES ({type_id}, '{_quote(name)}', '{_quote(dict_type)}', 0, '', '1', "
            f"CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0', NULL);")
        type_id += 1
        if type_id >= upper:
            raise ValueError(f"字典类型号段不足: 段上界 {upper}")
        for index, entry in enumerate(item["values"], start=1):
            label = entry["label"]
            value = entry["value"]
            lines.append(
                f"INSERT INTO `system_dict_data` (`id`, `sort`, `label`, `value`, `dict_type`, "
                f"`status`, `color_type`, `css_class`, `remark`, `creator`, `create_time`, "
                f"`updater`, `update_time`, `deleted`) VALUES ({data_id}, {index}, "
                f"'{_quote(label)}', '{_quote(value)}', '{_quote(dict_type)}', 0, 'default', "
                f"'', '', '1', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0');")
            data_id += 1
            if data_id >= upper:
                raise ValueError(f"字典数据号段不足: 段上界 {upper}")
    return lines


def find_dict_type(sql: str, dict_type: str) -> bool:
    """判断 system_dict_type 是否已有该 type。"""
    pattern = re.compile(
        r"INSERT INTO `system_dict_type` .*?VALUES \(\d+,\s*'[^']*',\s*'"
        + re.escape(dict_type) + r"'",
        re.S)
    return pattern.search(sql) is not None


def insert_dict_rows(sql: str, statements: list[str]) -> str:
    """把字典 INSERT 按表分别插入到对应记录段；不写 DROP。"""
    type_rows = [row for row in statements if "`system_dict_type`" in row]
    data_rows = [row for row in statements if "`system_dict_data`" in row]
    if type_rows:
        sql = insert_menu_rows(sql, type_rows, "system_dict_type")
    if data_rows:
        sql = insert_menu_rows(sql, data_rows, "system_dict_data")
    return sql


MODULE_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9]{0,29}$")


def validate_manifest_module(manifest: dict) -> None:
    """只校验模块名格式，demo 等合法模块不再特殊拦截。"""
    module = manifest.get("moduleName")
    if not module or not MODULE_NAME_PATTERN.fullmatch(module):
        raise ConfigError(f"非法 moduleName: {module}")


def _require_scaffold(scaffold: dict, key: str) -> None:
    if not scaffold.get(key):
        raise ConfigError(f"missing config field: {key}")


def _require_writable_dir(path: Path, label: str) -> None:
    """落盘前确认目录可写；不存在或不可写则 ConfigError。不创建目录。"""
    directory = path if path.is_dir() else path.parent
    if not directory.exists() or not os.access(directory, os.W_OK):
        raise ConfigError(f"不可写: {label} ({directory})")


def _dependency_xml(group_id: str, artifact_id: str, version: str | None = None) -> str:
    lines = [
        "<dependency>",
        f"    <groupId>{group_id}</groupId>",
        f"    <artifactId>{artifact_id}</artifactId>",
    ]
    if version:
        lines.append(f"    <version>{version}</version>")
    lines.append("</dependency>")
    return "\n".join(lines)


def insert_before_closing_line(text: str, closing_tag: str, relative_block: str,
                               *, before_marker: str | None = None) -> str:
    """插在闭合标签那一行前面。子块最外层缩进是该行行首空白 + 4。块已存在则不改。"""
    probe = "\n".join(line.lstrip(" ") for line in relative_block.strip("\n").split("\n"))
    if probe in "\n".join(line.lstrip(" ") for line in text.split("\n")):
        return text
    lines = text.splitlines(keepends=True)
    limit = len(lines)
    if before_marker:
        found = [index for index, line in enumerate(lines) if before_marker in line]
        if not found:
            raise ConfigError(f"找不到插入位置: {before_marker}")
        limit = found[-1]
    matches = [index for index in range(limit) if lines[index].strip() == closing_tag]
    if not matches:
        raise ConfigError(f"找不到插入位置: {closing_tag}")
    index = matches[-1]
    base = len(lines[index]) - len(lines[index].lstrip(" "))
    indented = []
    for line in relative_block.strip("\n").split("\n"):
        relative = len(line) - len(line.lstrip(" "))
        indented.append(" " * (base + 4 + relative) + line.lstrip(" "))
    lines.insert(index, "\n".join(indented) + "\n")
    return "".join(lines)


def _module_pom(group_id: str, parent_artifact_id: str, artifact_id: str,
                starters: list[str]) -> str:
    dependencies = "\n".join(
        "        <dependency>\n"
        f"            <groupId>{group_id}</groupId>\n"
        f"            <artifactId>{starter}</artifactId>\n"
        "        </dependency>"
        for starter in starters
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<project xmlns="http://maven.apache.org/POM/4.0.0"\n'
        '         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"\n'
        '         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 '
        'http://maven.apache.org/xsd/maven-4.0.0.xsd">\n'
        "    <parent>\n"
        f"        <groupId>{group_id}</groupId>\n"
        f"        <artifactId>{parent_artifact_id}</artifactId>\n"
        "        <version>${revision}</version>\n"
        "    </parent>\n"
        "    <modelVersion>4.0.0</modelVersion>\n"
        f"    <artifactId>{artifact_id}</artifactId>\n"
        "    <packaging>jar</packaging>\n"
        "\n"
        "    <dependencies>\n"
        f"{dependencies}\n"
        "    </dependencies>\n"
        "</project>\n"
    )


def _web_configuration(base_package: str, module: str, open_api_method: str) -> str:
    class_fqcn, method_name = open_api_method.rsplit(".", 1)
    simple_name = class_fqcn.rsplit(".", 1)[-1]
    class_name = module[:1].upper() + module[1:] + "WebConfiguration"
    package = f"{base_package}.module.{module}.framework.web.config"
    return (
        f"package {package};\n"
        "\n"
        f"import {class_fqcn};\n"
        "import org.springdoc.core.models.GroupedOpenApi;\n"
        "import org.springframework.context.annotation.Bean;\n"
        "import org.springframework.context.annotation.Configuration;\n"
        "\n"
        "/**\n"
        f" * {module} 模块的 web 组件的 Configuration\n"
        " */\n"
        "@Configuration(proxyBeanMethods = false)\n"
        f"public class {class_name} {{\n"
        "\n"
        "    /**\n"
        f"     * {module} 模块的 API 分组\n"
        "     */\n"
        "    @Bean\n"
        f"    public GroupedOpenApi {module}GroupedOpenApi() {{\n"
        f'        return {simple_name}.{method_name}("{module}");\n'
        "    }\n"
        "\n"
        "}\n"
    )


def ensure_module_scaffold(config: ProjectConfig, module: str, dry_run: bool,
                           *, tenant: bool = False, export: bool = False) -> bool:
    """模块 pom.xml 不存在时，按配置创建最小 Maven 骨架。"""
    module_dir = config.boot_root / f"{config.backend_path_prefix}{module}"
    if (module_dir / "pom.xml").exists():
        return False
    scaffold = config.module_scaffold or {}
    for key in ("rootPom", "serverPom", "bomPom", "groupId", "parentArtifactId",
                "openApiMethod", "starters"):
        _require_scaffold(scaffold, key)
    if tenant:
        _require_scaffold(scaffold, "tenantStarter")
    if export:
        _require_scaffold(scaffold, "excelStarter")
    if dry_run:
        print(f"scaffold {module_dir}")
        return True
    group_id = scaffold["groupId"]
    artifact = f"{config.backend_path_prefix}{module}"
    starters = list(scaffold["starters"])
    if tenant:
        starters.append(scaffold["tenantStarter"])
    if export:
        starters.append(scaffold["excelStarter"])
    module_dir.mkdir(parents=True, exist_ok=True)
    pom_path = module_dir / "pom.xml"
    if not pom_path.exists():
        pom_path.write_text(
            _module_pom(group_id, scaffold["parentArtifactId"], artifact, starters),
            encoding="utf-8")
    package_path = Path(*config.base_package.split(".")) / "module" / module / "enums"
    error_codes = module_dir / "src/main/java" / package_path / "ErrorCodeConstants.java"
    if not error_codes.exists():
        error_codes.parent.mkdir(parents=True, exist_ok=True)
        error_codes.write_text(
            f"package {config.base_package}.module.{module}.enums;\n\n"
            "public interface ErrorCodeConstants {\n}\n", encoding="utf-8")
    class_name = module[:1].upper() + module[1:] + "WebConfiguration"
    web_path = (module_dir / "src/main/java" / Path(*config.base_package.split("."))
                / "module" / module / "framework" / "web" / "config" / f"{class_name}.java")
    if not web_path.exists():
        web_path.parent.mkdir(parents=True, exist_ok=True)
        web_path.write_text(
            _web_configuration(config.base_package, module, scaffold["openApiMethod"]),
            encoding="utf-8")
    root_pom = config.boot_root / scaffold["rootPom"]
    root_text = root_pom.read_text(encoding="utf-8")
    root_pom.write_text(
        insert_before_closing_line(root_text, "</modules>", f"<module>{artifact}</module>"),
        encoding="utf-8")
    server_pom = config.boot_root / scaffold["serverPom"]
    server_text = server_pom.read_text(encoding="utf-8")
    server_pom.write_text(
        insert_before_closing_line(server_text, "</dependencies>", _dependency_xml(group_id, artifact)),
        encoding="utf-8")
    bom_pom = config.boot_root / scaffold["bomPom"]
    bom_text = bom_pom.read_text(encoding="utf-8")
    bom_pom.write_text(
        insert_before_closing_line(
            bom_text, "</dependencies>",
            _dependency_xml(group_id, artifact, "${revision}"),
            before_marker="</dependencyManagement>"),
        encoding="utf-8")
    print(f"created module scaffold: {module_dir}")
    return True


def apply_sql(config: ProjectConfig, manifest: dict, workdir: Path,
              ddl_files: list[Path], dry_run: bool,
              menu_start_id: int | None = None,
              db_host: str = "127.0.0.1", db_user: str = "root",
              db_name: str | None = None,
              docker_container: str | None = None,
              menu_decision: Path | None = None,
              dict_decision: Path | None = None) -> Path | None:
    """维护模块基线并生成增量 SQL；支持主表/子表多个 DDL。"""
    module = manifest["moduleName"]
    sql_path = module_sql_path(config, module)
    sql = (sql_path.read_text(encoding="utf-8") if sql_path.exists()
           else new_module_sql(module, list(config.sql_prelude)))
    ddl_blocks = []
    for ddl_file in ddl_files:
        block = ddl_file.read_text(encoding="utf-8").replace("\\n", "\n").strip()
        if block and not block.endswith(";"):
            block += ";"
        if block:
            ddl_blocks.append(block)
    new_ddl = False
    new_tables: list[str] = []
    for block in ddl_blocks:
        match = re.search(r"CREATE TABLE\s+`?(\w+)`?", block, re.I)
        if not match:
            raise ValueError(f"cannot find table name in ddl: {block[:80]}")
        try:
            sql = insert_table_ddl(sql, match.group(1), block)
            new_ddl = True
            new_tables.append(match.group(1))
        except ValueError:
            continue
    menu_file = workdir / "menu.plan.json"
    menu_plan = json.loads(menu_file.read_text(encoding="utf-8")) if menu_file.exists() else None
    if menu_plan is not None and menu_decision is not None:
        decision = json.loads(menu_decision.read_text(encoding="utf-8"))
        rewrite_menu_plan(menu_plan, decision)
        if not dry_run:
            menu_file.write_text(json.dumps(menu_plan, ensure_ascii=False, indent=2), encoding="utf-8")
    menu_sql = []
    parent_row = None
    if menu_plan is not None:
        parent = menu_plan["parent"]
        parent.setdefault("path", config.parent_menu_path or ("/" + module))
        all_sql = all_module_sql(config) + "\n" + sql
        db_parent_id = None
        if db_name:
            db_parent_id = query_menu_id(db_host, db_user, db_name, docker_container,
                                         parent["path"], parent["name"], config.menu_table)
        parent_row = None
        if db_parent_id is not None:
            parent_id = db_parent_id
        else:
            db_max = None
            if db_name:
                if config.sql_rules_path:
                    rules = load_rules(config.sql_rules_path)
                    base, upper = segment_bounds(rules, module)
                    db_max = query_menu_max_in_segment(
                        db_host, db_user, db_name, docker_container,
                        config.menu_table, base, upper)
                else:
                    db_max = query_menu_max(
                        db_host, db_user, db_name, docker_container, config.menu_table)
            sql, parent_id, parent_row = ensure_parent_menu(
                sql, parent, config, module, all_sql, db_max)
            # 父菜单可能刚插入，重新聚合内存 SQL，避免菜单重复占用父菜单编号
            all_sql = all_module_sql(config) + "\n" + sql
        skip_menu = False
        menu_name = menu_plan["menu"]["name"]
        menu_path = menu_plan["menu"]["path"]
        children = [(name, path)
                    for _row_id, name, path, row_parent_id
                    in find_menu_rows(all_sql, config.menu_table)
                    if row_parent_id == parent_id]
        conflict_path = next((path for name, path in children
                              if name == menu_name and path != menu_path), None)
        if conflict_path is not None:
            raise ConfigError(
                f"同父级已有菜单「{menu_name}」: 已有 path={conflict_path}，"
                f"本次 path={menu_path}")
        skip_menu = any(path == menu_path for _name, path in children)
        if not skip_menu and find_menu_id(all_sql, menu_path, menu_name,
                                          config.menu_table) is not None:
            # 父菜单 id 在 DB 与本地漂移时，仍按 path+name 兜底幂等
            skip_menu = True
        if not skip_menu:
            if config.sql_rules_path:
                rules = load_rules(config.sql_rules_path)
                base, upper = segment_bounds(rules, module)
                ids = [row_id for row_id, _name, _path, _parent_id
                       in find_menu_rows(all_sql, config.menu_table)]
                local_start = next_id_in_segment(ids, base, upper)
                floor = menu_start_id or config.menu_start_id
                if floor and floor >= upper:
                    raise ValueError(f"menuStartId {floor} 超出模块号段 [{base}, {upper})")
                if floor:
                    local_start = max(local_start, floor)
                db_max = query_menu_max_in_segment(
                    db_host, db_user, db_name, docker_container,
                    config.menu_table, base, upper) if db_name else None
                start_id = next_menu_start(local_start, db_max, base, upper)
                count = 1 + len(menu_plan.get("buttons", []))
                if start_id + count - 1 >= upper:
                    raise ValueError(f"菜单号段不足: 从 {start_id} 需要 {count} 个，段上界 {upper}")
            else:
                local_start = next_menu_id(all_sql, config.menu_table,
                                           menu_start_id or config.menu_start_id)
                print("warning: sqlRulesPath 未配置，回退到全局最大编号 + 1")
                db_max = query_menu_max(db_host, db_user, db_name, docker_container,
                                        config.menu_table) if db_name else None
                start_id = max(local_start, (db_max or 0) + 1)
            menu_sql = render_menu_sql(menu_plan, parent_id, start_id, config.menu_table)
    dict_sql: list[str] = []
    if dict_decision is not None:
        dict_plan = json.loads(dict_decision.read_text(encoding="utf-8"))
        creates = list(dict_plan.get("creates") or [])
        if creates:
            if not config.sql_rules_path:
                raise ConfigError("dict creates 需要 sqlRulesPath")
            rules = load_rules(config.sql_rules_path)
            base, upper = segment_bounds(rules, module)
            search = all_module_sql(config) + "\n" + sql
            for item in creates:
                _require_dict_create_name(item, item["dictType"])
            fresh = []
            for item in creates:
                dict_type = item["dictType"]
                if find_dict_type(search, dict_type):
                    print(f"skip dict type {dict_type}")
                else:
                    fresh.append(item)
            if fresh:
                dict_sql = render_dict_sql(fresh, sql, base, upper)
    if not (new_ddl or menu_sql or dict_sql):
        print("already applied")
        return None
    if dict_sql:
        sql = insert_dict_rows(sql, dict_sql)
    if menu_sql:
        sql = insert_menu_rows(sql, menu_sql, config.menu_table)
    readme_old = None
    readme_new = None
    if (menu_sql or dict_sql) and config.sql_rules_path:
        readme_old = config.sql_rules_path.read_text(encoding="utf-8")
        # job 等共享表种子可能在其他模块 SQL；用全量 + 本次内存 SQL 取段内最大号
        readme_new = refresh_readme_cursors(
            readme_old, all_module_sql(config) + "\n" + sql, module)
    if dry_run:
        if readme_new is not None and readme_old is not None:
            row = next(
                (match for match in _README_MODULE_ROW.finditer(readme_new)
                 if match.group(1) == module),
                None,
            )
            if row:
                print(
                    f"readme nexts: menu={row.group(4)} dict_type={row.group(5)} "
                    f"dict_data={row.group(6)} job={row.group(7)}"
                )
            print("".join(difflib.unified_diff(
                readme_old.splitlines(keepends=True),
                readme_new.splitlines(keepends=True),
                fromfile=str(config.sql_rules_path),
                tofile=str(config.sql_rules_path),
            )), end="")
        print(f"update {sql_path}")
        return None
    if readme_new is not None:
        config.sql_rules_path.write_text(readme_new, encoding="utf-8")
    sql_path.parent.mkdir(parents=True, exist_ok=True)
    sql_path.write_text(sql, encoding="utf-8")
    if new_tables:
        append_drop_tables(config.sql_dir, module, new_tables)
    base_name = (f"{datetime.date.today().isoformat()}-{module}-"
                 f"{manifest['businessName'].replace('/', '-')}")
    upgrade = config.sql_dir / "upgrade" / f"{base_name}.sql"
    index = 2
    while upgrade.exists():
        upgrade = config.sql_dir / "upgrade" / f"{base_name}-{index}.sql"
        index += 1
    upgrade.parent.mkdir(parents=True, exist_ok=True)
    menu_statements = ([parent_row] if parent_row else []) + menu_sql
    dict_type_rows = [row for row in dict_sql if row.startswith("INSERT INTO `system_dict_type`")]
    dict_data_rows = [row for row in dict_sql if row.startswith("INSERT INTO `system_dict_data`")]
    parts = [upgrade_ddl(block) for block in ddl_blocks] if new_ddl else []
    for table, rows in (
        ("system_dict_type", dict_type_rows),
        ("system_dict_data", dict_data_rows),
        (config.menu_table, menu_statements),
    ):
        if rows:
            parts.append(_upgrade_record_block(table, rows))
    upgrade.write_text("\n\n".join(parts).strip(), encoding="utf-8")
    return upgrade

def ensure_dict_constant(config: ProjectConfig, module: str, dict_type: str) -> None:
    """在模块字典常量文件中补充常量；文件不存在时创建。"""
    module_dir = config.backend_path_prefix + module
    targets = list(config.boot_root.glob(f"{module_dir}/src/main/java/**/enums/DictTypeConstants.java"))
    constant = re.sub(r"\W+", "_", dict_type).upper()
    if targets:
        target = targets[0]
        source = target.read_text(encoding="utf-8")
        if f'"{dict_type}"' in source:
            return
        position = source.rfind("}")
        source = source[:position] + f'\n    String {constant} = "{dict_type}";\n' + source[position:]
        target.write_text(source, encoding="utf-8")
        return
    package_path = config.base_package.replace(".", "/")
    target = (config.boot_root / module_dir / "src/main/java" / package_path
              / "module" / module / "enums" / "DictTypeConstants.java")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        f"package {config.base_package}.module.{module}.enums;\n\n"
        f"public interface DictTypeConstants {{\n\n"
        f'    String {constant} = "{dict_type}";\n'
        f"}}\n",
        encoding="utf-8",
    )


def _dict_constant_name(dict_type: str) -> str:
    return re.sub(r"\W+", "_", dict_type).upper()


def ensure_dict_type_constants_import(source: str, base_package: str, module: str) -> str:
    """Java 文件使用 DictTypeConstants 时补上导入，已有则不重复。"""
    line = f"import {base_package}.module.{module}.enums.DictTypeConstants;\n"
    if line.strip() in source:
        return source
    match = re.search(r"package [^;]+;\n", source)
    if not match:
        return line + source
    return source[:match.end()] + "\n" + line + source[match.end():]


def _replace_dict_todos(text: str, dict_type: str, enum_ref: str, constant: str,
                        reference_only: bool = False) -> str:
    """把字典 TODO 换成枚举全名与 DictTypeConstants 常量。"""
    if reference_only:
        text = text.replace(
            "{@link TODO %s 对应的类}" % dict_type,
            "DictTypeConstants.%s" % constant,
        )
    else:
        text = text.replace(f"TODO {dict_type} 对应的类", enum_ref)
    text = text.replace(
        f'@DictFormat("{dict_type}") // TODO 代码优化：建议设置到对应的 DictTypeConstants 枚举类中',
        f"@DictFormat(DictTypeConstants.{constant})",
    )
    return text


def ensure_frontend_dict_key(vben_root: Path, module: str, dict_type: str,
                             config: ProjectConfig | None = None, *,
                             comment: str) -> None:
    """在前端字典常量文件里补同名键；已存在则跳过。

    vue3 用 src/utils/dict.ts 的 DICT_TYPE 枚举，注释写字典中文名；
    下方 vben 分组写入分支保留，但 flavor 非 vue3 已直接停止，不再可达。
    """
    if config is None:
        raise ConfigError("缺少项目配置，无法确定前端字典 flavor")
    if config.frontend_dict_flavor != "vue3":
        raise ConfigError(
            f"前端字典 flavor 必须是 vue3，当前为 {config.frontend_dict_flavor!r}")
    if config.frontend_dict_flavor == "vue3":
        relative = config.frontend_dict_file or "src/utils/dict.ts"
        path = vben_root / relative
        if not path.exists():
            raise ConfigError(f"找不到前端字典常量文件: {path}")
        text = path.read_text(encoding="utf-8")
        constant = _dict_constant_name(dict_type)
        match = re.search(r"(export enum DICT_TYPE \{\n)([\s\S]*?)(\n\})", text)
        if not match:
            raise ConfigError(f"字典常量文件没有 DICT_TYPE 枚举: {path}")
        body = match.group(2)
        if re.search(rf"\b{re.escape(constant)}\s*=", body):
            return
        member_re = re.compile(
            r"^(\s*)([A-Za-z0-9_]+)(\s*=\s*)'([^']*)'(\s*,)?(\s*//.*)?\s*$")
        lines = body.split("\n")
        member_indexes = [i for i, line in enumerate(lines) if member_re.match(line)]
        content_indexes = [
            i for i, line in enumerate(lines)
            if line.strip() and not line.strip().startswith("//")
        ]
        if content_indexes and (
                not member_indexes or content_indexes[-1] != member_indexes[-1]):
            raise ConfigError(
                "无法识别最后一个 DICT_TYPE 枚举成员，先手工规范该行: "
                + lines[content_indexes[-1]].strip())
        if member_indexes:
            last = member_indexes[-1]
            member = member_re.match(lines[last])
            existing_comment = (member.group(6) or "").strip()
            lines[last] = (
                f"{member.group(1)}{member.group(2)}{member.group(3)}"
                f"'{member.group(4)}',"
                + (f" {existing_comment}" if existing_comment else ""))
        lines.append(f"  {constant} = '{dict_type}' // {comment}")
        path.write_text(text[:match.start(2)] + "\n".join(lines) + text[match.end(2):],
                        encoding="utf-8")
        return
    # 设计 §4.2：vben 写入分支本轮保留但不再调用。
    relative = config.frontend_dict_file or "packages/constants/src/dict-enum.ts"
    path = vben_root / relative
    if not path.exists():
        raise ConfigError(f"找不到前端字典常量文件: {path}")
    text = path.read_text(encoding="utf-8")
    constant = _dict_constant_name(dict_type)
    if re.search(rf"\b{re.escape(constant)}\s*:", text):
        return
    group_name = f"{module.upper()}_DICT"
    entry = f"  {constant}: '{dict_type}',"
    group_pattern = re.compile(
        rf"(const {re.escape(group_name)} = \{{)(.*?)(\n\}} as const;)",
        re.S,
    )
    match = group_pattern.search(text)
    if match:
        body = match.group(2)
        insertion = body if body.endswith("\n") else body + "\n"
        insertion += entry + "\n"
        text = text[:match.start(2)] + insertion + text[match.end(2):]
    else:
        block = (
            f"\n/** ========== {module.upper()} ========== */\n"
            f"const {group_name} = {{\n"
            f"{entry}\n"
            f"}} as const;\n"
        )
        dict_type_match = re.search(r"\nconst DICT_TYPE = \{", text)
        if dict_type_match:
            text = text[:dict_type_match.start()] + block + text[dict_type_match.start():]
        else:
            text = text.rstrip() + "\n" + block
        spread = f"  ...{group_name},"
        if spread not in text:
            spread_anchor = re.search(r"(const DICT_TYPE = \{\n)", text)
            if spread_anchor:
                text = (text[:spread_anchor.end()] + f"{spread}\n"
                        + text[spread_anchor.end():])
            else:
                raise ConfigError("dict-enum.ts 缺少 DICT_TYPE 展开")
    path.write_text(text, encoding="utf-8")


def _is_reference_only_bind(config: ProjectConfig, dict_type: str) -> bool:
    return ((config.dict_bind_whitelist or {}).get(dict_type) or {}).get("referenceOnly") is True


def _dict_prefix_ok(module: str, dict_type: str, action: str,
                    config: ProjectConfig | None = None) -> bool:
    own = dict_type.startswith(module + "_")
    if action == "create":
        return own
    if action == "bind":
        if own or dict_type.startswith("common_"):
            return True
        return config is not None and _is_reference_only_bind(config, dict_type)
    return False


def _require_dict_create_name(item: dict, dict_type: str) -> str:
    name = item.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[\u4e00-\u9fff]{2,8}", name):
        raise ConfigError(f"creates[{dict_type}] name 必须是 2–8 个汉字")
    if name == dict_type:
        raise ConfigError(f"creates[{dict_type}] name 不能等于 dictType")
    return name


def _validate_dict_decision(config: ProjectConfig, decision: dict,
                            module: str) -> tuple[list[dict], dict[str, dict]]:
    """校验 dict-decision 全文；全部通过后才允许落盘。返回 (columns, creates_by_type)。"""
    columns = list(decision.get("columns") or [])
    creates = list(decision.get("creates") or [])
    actions_by_col: dict[str, set[str]] = {}
    for item in columns:
        col = item.get("column")
        action = item.get("action")
        if not col or not action:
            raise ConfigError("dict-decision columns 需要 column 与 action")
        if action not in ("bind", "create", "none"):
            raise ConfigError(f"未知 dict action: {action}")
        actions_by_col.setdefault(col, set()).add(action)
    for col, actions in actions_by_col.items():
        if "bind" in actions and "create" in actions:
            raise ConfigError(f"同一列不能同时 bind 与 create: {col}")

    creates_by_type: dict[str, dict] = {}
    for item in creates:
        dict_type = item.get("dictType")
        if not dict_type:
            raise ConfigError("dict-decision creates 需要 dictType")
        if not _dict_prefix_ok(module, dict_type, "create", config):
            raise ConfigError(f"字典类型不属于模块 {module}: {dict_type}")
        if dict_type in creates_by_type:
            raise ConfigError(f"creates 重复 dictType: {dict_type}")
        values = item.get("values")
        if not isinstance(values, list) or not values:
            raise ConfigError(f"creates 缺少 values: {dict_type}")
        _require_dict_create_name(item, dict_type)
        constants: list[str] = []
        for index, entry in enumerate(values):
            if not isinstance(entry, dict):
                raise ConfigError(f"creates[{dict_type}] values[{index}] 必须是对象")
            missing = []
            if "value" not in entry or entry["value"] is None:
                missing.append("value")
            for key in ("label", "constant"):
                if not entry.get(key):
                    missing.append(key)
            if missing:
                raise ConfigError(
                    f"creates[{dict_type}] values[{index}] 缺少字段: {', '.join(missing)}")
            name = entry["constant"]
            if not _ENUM_CONSTANT.fullmatch(name):
                raise ConfigError(f"非法枚举常量名: {name}")
            constants.append(name)
        if len(set(constants)) != len(constants):
            raise ConfigError(f"字典常量名重复: {dict_type}")
        creates_by_type[dict_type] = item

    for item in columns:
        action = item["action"]
        if action == "none":
            continue
        dict_type = item.get("dictType")
        if not dict_type:
            raise ConfigError(f"dict-decision {action} 缺少 dictType: {item.get('column')}")
        if not _dict_prefix_ok(module, dict_type, action, config):
            if action == "bind":
                raise ConfigError(
                    f"字典类型不属于模块 {module} 且未加入 dictBindWhitelist: {dict_type}")
            raise ConfigError(f"字典类型不属于模块 {module}: {dict_type}")
        if action == "bind":
            if (not _is_reference_only_bind(config, dict_type)
                    and not enum_reference(config, dict_type)):
                raise ConfigError(f"enums 对照表缺少字典类型类名: {dict_type}")
        elif action == "create":
            if dict_type not in creates_by_type:
                raise ConfigError(f"create 缺少 creates 条目: {dict_type}")
    return columns, creates_by_type


def apply_dict_decision(config: ProjectConfig, module: str, decision: dict,
                        replace_root: Path | None, manifest_files: list[dict], *,
                        write_support: bool = True) -> None:
    """以 dict-decision.json 为唯一输入：建枚举、消 TODO、补前端键。"""
    columns, creates_by_type = _validate_dict_decision(config, decision, module)
    module_dir = config.backend_path_prefix + module

    def rewrite_java(dict_type: str, enum_ref: str,
                     reference_only: bool = False) -> None:
        if replace_root is None:
            return
        constant = _dict_constant_name(dict_type)
        for file in manifest_files:
            if file.get("kind") != "backend" or not str(file.get("path", "")).endswith(".java"):
                continue
            target = replace_root / file["path"]
            if not target.exists():
                continue
            text = target.read_text(encoding="utf-8")
            updated = _replace_dict_todos(
                text, dict_type, enum_ref, constant, reference_only)
            if updated == text:
                continue
            if f"DictTypeConstants.{constant}" in updated:
                updated = ensure_dict_type_constants_import(
                    updated, config.base_package, module)
            target.write_text(updated, encoding="utf-8")

    for item in columns:
        action = item["action"]
        if action == "none":
            continue
        dict_type = item["dictType"]
        if action == "bind":
            if write_support:
                ensure_dict_constant(config, module, dict_type)
            if _is_reference_only_bind(config, dict_type):
                rewrite_java(dict_type, "", reference_only=True)
            else:
                rewrite_java(dict_type, enum_reference(config, dict_type) or "")
        else:
            create_item = creates_by_type[dict_type]
            if write_support:
                values = [(entry["value"], entry["label"]) for entry in create_item["values"]]
                constants = [entry["constant"] for entry in create_item["values"]]
                create_enum_file(config.boot_root, config.base_package, module, dict_type,
                                 values, module_dir, constants=constants)
                ensure_dict_constant(config, module, dict_type)
                ensure_frontend_dict_key(config.vben_root, module, dict_type,
                                         config, comment=create_item["name"])
            enum_ref = (f"{config.base_package}.module.{module}.enums."
                        f"{dict_type.split('_')[0]}.{_pascal(dict_type)}Enum")
            rewrite_java(dict_type, enum_ref)


def maybe_apply_dict_decision(config: ProjectConfig, manifest: dict,
                              replace_root: Path | None,
                              dict_decision: Path | None, *, write_support: bool = True) -> None:
    """枚举与 TODO 只走 dict-decision；缺省跳过，不按 ZIP dicts 猜测。"""
    if dict_decision is None:
        return
    decision = json.loads(dict_decision.read_text(encoding="utf-8"))
    apply_dict_decision(
        config, manifest["moduleName"], decision,
        replace_root=replace_root, manifest_files=manifest.get("files") or [],
        write_support=write_support)


def apply_column_align_sources(root: Path, manifest: dict, categories: dict) -> None:
    """给包内 views 下的 data.ts 与 index.vue 写入对齐（合并前处理新结果）。"""
    for item in manifest["files"]:
        if item["kind"] != "frontend":
            continue
        logical = item["path"]
        path = Path(logical)
        if "views" not in path.parts:
            continue
        if path.name == "data.ts":
            rewrite = apply_column_align
        elif path.name == "index.vue":
            rewrite = apply_vue3_column_align
        else:
            continue
        target = root / logical
        if not target.exists():
            continue
        target.write_text(
            rewrite(target.read_text(encoding="utf-8"), categories),
            encoding="utf-8")


_RANGE_LINE = re.compile(r"模块\s+(\w+)\s+错误码区间\s+\[(\d+(?:-\d+)+)\s*~")
_README_MODULE_ROW = re.compile(
    r"\| (\w+) \| \[(\d+), (\d+)\) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|"
)


def find_error_code_ranges(boot: Path,
                           excludes: tuple[str, ...] = DEFAULT_SCAN_EXCLUDES) -> list[Path]:
    """在 boot 下找 ServiceErrorCodeRange.java。排除只看 boot 之内的目录名；多于一份即报错。"""
    matches = []
    for directory, names, files in os.walk(boot):
        names[:] = sorted(name for name in names if name not in excludes)
        if "ServiceErrorCodeRange.java" in files:
            matches.append(Path(directory) / "ServiceErrorCodeRange.java")
    if len(matches) > 1:
        raise ConfigError("ServiceErrorCodeRange.java 不止一份，可用 scanExcludeDirs 追加排除目录："
                          + "".join(f"\n  {path}" for path in matches))
    return matches


def error_code_segment_start(boot: Path, module: str,
                             excludes: tuple[str, ...] = DEFAULT_SCAN_EXCLUDES) -> int:
    """从 ServiceErrorCodeRange 的区间注释读取模块段首。"""
    matches = find_error_code_ranges(boot, excludes)
    if not matches:
        raise ConfigError("ServiceErrorCodeRange.java 未找到")
    found = {name: int(start.replace("-", ""))
             for name, start in _RANGE_LINE.findall(matches[0].read_text(encoding="utf-8"))}
    if module not in found:
        raise ConfigError(f"模块未登记错误码区间: {module}")
    return found[module]


def _register_module_hint(module: str, readme: Path | None, java: Path) -> str:
    return (
        f"python3 scripts/register_module.py --module {module} "
        f"--readme {readme} --java {java}"
    )


def _next_cursor_in_segment(sql: str, table: str, base: int, upper: int) -> int:
    ids = [value for value in collect_insert_ids(sql, table) if base <= value < upper]
    return max(ids) + 1 if ids else base


def refresh_readme_cursors(readme_text: str, all_sql: str, module: str) -> str:
    """按段内最大 id+1 回填人工表该模块行的四个「下一个」。"""
    match = next(
        (row for row in _README_MODULE_ROW.finditer(readme_text) if row.group(1) == module),
        None,
    )
    if match is None:
        raise ConfigError(f"missing human table row for module: {module}")
    base, upper = int(match.group(2)), int(match.group(3))
    menu_next = _next_cursor_in_segment(all_sql, "system_menu", base, upper)
    type_next = _next_cursor_in_segment(all_sql, "system_dict_type", base, upper)
    data_next = _next_cursor_in_segment(all_sql, "system_dict_data", base, upper)
    job_next = _next_cursor_in_segment(all_sql, "infra_job", base, upper)
    new_row = (
        f"| {module} | [{base}, {upper}) | "
        f"{menu_next} | {type_next} | {data_next} | {job_next} |"
    )
    return readme_text[:match.start()] + new_row + readme_text[match.end():]


def preflight(config: ProjectConfig, manifest: dict, error_code_file: Path) -> None:
    """落盘前检查：号段、错误码、骨架键、目标路径可写。不写文件，不绑定分支名。"""
    module = manifest["moduleName"]
    hint = _register_module_hint(module, config.sql_rules_path, error_code_file)
    try:
        if config.sql_rules_path is None:
            raise ValueError("sqlRulesPath not configured")
        rules = load_rules(config.sql_rules_path)
        segment_bounds(rules, module)
    except ValueError as error:
        raise ConfigError(f"{error}; {hint}") from error
    try:
        error_code_segment_start(config.boot_root, module, config.scan_exclude_dirs)
    except ConfigError as error:
        raise ConfigError(f"{error}; {hint}") from error
    module_pom = config.boot_root / f"{config.backend_path_prefix}{module}" / "pom.xml"
    scaffold = config.module_scaffold or {}
    if not module_pom.exists():
        for key in ("rootPom", "serverPom", "bomPom", "groupId", "parentArtifactId",
                    "openApiMethod", "starters"):
            _require_scaffold(scaffold, key)
    for key in ("rootPom", "serverPom", "bomPom"):
        rel = scaffold.get(key)
        if rel:
            _require_writable_dir(config.boot_root / rel, key)
    _require_writable_dir(config.sql_dir, "sql_dir")
    _require_writable_dir(error_code_file, "error_code_file")


def _resolve_error_code_file(boot: Path,
                             excludes: tuple[str, ...] = DEFAULT_SCAN_EXCLUDES) -> Path:
    matches = find_error_code_ranges(boot, excludes)
    return matches[0] if matches else boot / "ServiceErrorCodeRange.java"


def _constants_source(config: ProjectConfig, module: str) -> str:
    return (
        f"package {config.base_package}.module.{module}.enums;\n\n"
        "public interface ErrorCodeConstants {\n}\n"
    )


def apply_error_codes(boot: Path, manifest: dict, workdir: Path, config: ProjectConfig,
                      dry_run: bool) -> None:
    """把错误码合并到模块常量文件。已登记才写入。"""
    module = manifest["moduleName"]
    manual = next((workdir / item["path"] for item in manifest["files"]
                   if item["kind"] == "manual"), None)
    errors_file = workdir / "error-codes.json"
    if manual is None and not errors_file.exists():
        return
    if errors_file.exists():
        entries = json.loads(errors_file.read_text(encoding="utf-8"))
    else:
        entries = [{"name": match.group(1), "message": match.group(2)}
                   for match in ERROR_CODE.finditer(manual.read_text(encoding="utf-8"))]
    targets = list(boot.glob(
        f"{config.backend_path_prefix}{module}/src/main/java/**/enums/ErrorCodeConstants.java"))
    if targets:
        target = targets[0]
        source = target.read_text(encoding="utf-8")
    else:
        package_path = Path(*config.base_package.split(".")) / "module" / module / "enums"
        target = (boot / f"{config.backend_path_prefix}{module}" / "src/main/java"
                  / package_path / "ErrorCodeConstants.java")
        source = _constants_source(config, module)
    existing = set(re.findall(r"ErrorCode\s+(\w+)\s*=", source))
    for entry in entries:
        if entry["name"] in existing:
            print(f"skip error code {entry['name']}")
    fresh = [entry for entry in entries if entry["name"] not in existing]
    if not fresh:
        return
    used = [int(value.replace("_", "")) for value in re.findall(r"new ErrorCode\((\d[\d_]*)", source)]
    start_bound = error_code_segment_start(boot, module, config.scan_exclude_dirs)
    start = max(used) + 1 if used else start_bound
    merged = merge_error_code_entries(source, fresh, start)
    merged = ensure_error_code_import(merged, config.base_package)
    if dry_run:
        print(f"merge error codes -> {target}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(merged, encoding="utf-8")


def _mysql_command(host: str, user: str, database: str,
                   docker_container: str | None, extra: list[str] | None = None) -> list[str]:
    """构造 mysql 命令；Docker 模式走容器 socket。"""
    password = os.environ.get("MYSQL_PWD", "")
    command: list[str]
    if docker_container:
        command = ["docker", "exec", "-i"]
        if password:
            command.extend(["-e", f"MYSQL_PWD={password}"])
        command.extend([docker_container, "mysql", "--default-character-set=utf8mb4",
                        "-u", user, database])
    else:
        command = ["mysql", "--default-character-set=utf8mb4", "-h", host, "-u", user, database]
    if extra:
        command.extend(extra)
    return command


def _query(sql: str, host: str, user: str, database: str,
           docker_container: str | None) -> str | None:
    """执行只读查询；不可用时返回 None。"""
    env = dict(os.environ, MYSQL_PWD=os.environ.get("MYSQL_PWD", ""))
    try:
        result = subprocess.run(
            _mysql_command(host, user, database, docker_container, ["-N", "-B", "-e", sql]),
            capture_output=True, text=True, check=True, env=env)
        return result.stdout.rstrip("\r\n")
    except (OSError, subprocess.CalledProcessError):
        return None


def query_menu_max(host: str, user: str, database: str,
                   docker_container: str | None, table: str = "system_menu") -> int | None:
    value = _query(f"SELECT COALESCE(MAX(id), 0) FROM `{table}`", host, user, database,
                   docker_container)
    return int(value) if value and value.isdigit() else None


def query_menu_max_in_segment(host: str, user: str, database: str,
                              docker_container: str | None, table: str,
                              base: int, upper: int) -> int | None:
    """只查号段内的最大菜单 id；段外历史 id 不参与取号。"""
    value = _query(
        f"SELECT COALESCE(MAX(id), 0) FROM `{table}` WHERE id >= {base} AND id < {upper}",
        host, user, database, docker_container)
    return int(value) if value and value.isdigit() else None


def next_menu_start(local_start: int, db_max: int | None, base: int, upper: int) -> int:
    """把数据库段内最大值并入起点；段外 db_max 忽略。"""
    if db_max is not None and base <= db_max < upper:
        return max(local_start, db_max + 1)
    return local_start


def query_menu_id(host: str, user: str, database: str,
                  docker_container: str | None, path: str, name: str,
                  table: str = "system_menu") -> int | None:
    """与 find_menu_id 相同：绝对 path 只比 path；相对 path 比 path+name。"""
    safe_path = path.replace("'", "''")
    safe_name = name.replace("'", "''")
    sql = f"SELECT id FROM `{table}` WHERE path = '{safe_path}' AND `deleted` = b'0'"
    if not path.startswith("/"):
        sql += f" AND name = '{safe_name}'"
    sql += " LIMIT 1"
    value = _query(sql, host, user, database, docker_container)
    return int(value) if value and value.isdigit() else None


def apply_upgrade(upgrade: Path, host: str, user: str, database: str,
                  docker_container: str | None = None) -> None:
    """执行增量 SQL；本机无 mysql 时可用 Docker 容器。"""
    command = _mysql_command(host, user, database, docker_container)
    with upgrade.open("rb") as stdin:
        subprocess.run(command, stdin=stdin, check=True, env=os.environ)


def collect_expectation(config: ProjectConfig, manifest: dict, workdir: Path,
                        ddl_files: list[Path], menu_decision: Path | None,
                        dict_decision: Path | None, *,
                        find_db_parent: Callable[[str, str], int | None] | None = None) -> Expectation:
    """从 DDL、清单、菜单计划和本地 SQL 汇总本地库应有的表、字典与菜单。"""
    sql = all_module_sql(config)
    expected = Expectation(module_sql=module_sql_path(config, manifest["moduleName"]),
                           menu_table=config.menu_table)
    tables = [table for ddl in ddl_files for table in re.findall(
        r"CREATE TABLE\s+(?:IF NOT EXISTS\s+)?`?(\w+)`?", ddl.read_text(encoding="utf-8"), re.I)]
    if manifest.get("tableName"):
        tables.append(manifest["tableName"])
    expected.tables = list(dict.fromkeys(tables))

    creates: dict[str, list[str]] = {}
    if dict_decision is not None:
        decision = json.loads(dict_decision.read_text(encoding="utf-8"))
        types = [item["dictType"] for item in decision.get("columns") or []
                 if item.get("action") != "none" and item.get("dictType")]
        creates = {item["dictType"]: [str(entry["value"]) for entry in item["values"]]
                   for item in decision.get("creates") or []}
    else:
        types = [item["dictType"] for item in manifest.get("dicts") or [] if item.get("dictType")]
    for dict_type in [*types, *creates]:
        values = [value for value, _label in parse_dict_values(sql, dict_type)]
        expected.dicts[dict_type] = list(dict.fromkeys(values + creates.get(dict_type, [])))

    menu_file = workdir / "menu.plan.json"
    if not menu_file.exists():
        return expected
    plan = json.loads(menu_file.read_text(encoding="utf-8"))
    if menu_decision is not None:
        rewrite_menu_plan(plan, json.loads(menu_decision.read_text(encoding="utf-8")))
    parent, page = plan["parent"], plan["menu"]
    parent_path = parent.get("path") or config.parent_menu_path or "/" + manifest["moduleName"]
    rows = _menu_rows_with_permissions(sql, config.menu_table)
    parent_id = find_db_parent(parent_path, parent["name"]) if find_db_parent is not None else None
    if parent_id is None:
        parent_id = find_menu_id(sql, parent_path, parent["name"], config.menu_table)
    if parent_id is None:
        expected.unnumbered_menus.append(parent["name"])
    else:
        directory_parent = next((row[3] for row in rows if row[0] == parent_id and row[2] == parent_path), None)
        expected.menus.append((parent_id, parent["name"], parent_path, directory_parent, ""))
    page_id = next((row_id for row_id, _name, path, row_parent, _permission in rows
                    if row_parent == parent_id and path == page["path"]), None)
    if page_id is None:
        expected.unnumbered_menus += [page["name"],
                                      *(button["name"] for button in plan.get("buttons") or [])]
    else:
        expected.menus.append((page_id, page["name"], page["path"], parent_id, ""))
        buttons = {permission: (row_id, path) for row_id, _name, path, row_parent, permission in rows
                   if row_parent == page_id}
        for button in plan.get("buttons") or []:
            permission = button["permission"]
            if permission not in buttons:
                expected.unnumbered_menus.append(button["name"])
                continue
            row_id, path = buttons[permission]
            expected.menus.append((row_id, button["name"], path, page_id, permission))
    return expected


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", required=True, type=Path)
    parser.add_argument("--ddl", action="append", type=Path, default=[])
    parser.add_argument("--apply-sql", action="store_true")
    parser.add_argument("--db-host", default="127.0.0.1")
    parser.add_argument("--db-user", default="root")
    parser.add_argument("--db-name")
    parser.add_argument("--menu-start-id", type=int)
    parser.add_argument("--docker-container")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--menu-decision", type=Path)
    parser.add_argument("--dict-decision", type=Path)
    parser.add_argument("--column-categories", type=Path)
    args = parser.parse_args()

    try:
        config = load_project_config(Path.cwd())
    except ConfigError as error:
        print(f"配置错误：{error}")
        print("请参考 ~/.agents/skills/f-base-codegen-mcp/config.example.json")
        return 2
    with TemporaryDirectory(prefix="codegen-bundle-") as directory:
        return _apply_bundle(config, args, parser, Path(directory))


def _apply_bundle(config: ProjectConfig, args: argparse.Namespace,
                  parser: argparse.ArgumentParser, workdir: Path) -> int:
    try:
        manifest = load_bundle(args.zip, workdir)
        mapped_prefix = normalize_prefixes(manifest, workdir, config)
        validate_manifest_module(manifest)
        error_code_file = _resolve_error_code_file(config.boot_root, config.scan_exclude_dirs)
        preflight(config, manifest, error_code_file)
    except ConfigError as error:
        print(f"配置错误：{error}")
        return 2

    def query(sql: str) -> str | None:
        return _query(sql, args.db_host, args.db_user, args.db_name, args.docker_container)

    def find_db_parent(path: str, name: str) -> int | None:
        return query_menu_id(args.db_host, args.db_user, args.db_name, args.docker_container,
                             path, name, config.menu_table)

    def check_local_db(stage: str) -> None:
        expected = collect_expectation(config, manifest, workdir, args.ddl,
                                       args.menu_decision, args.dict_decision,
                                       find_db_parent=find_db_parent if args.db_name else None)
        print_local_db_check(stage, expected, config.sql_dir, query if args.db_name else None)

    # 改写放在任何写仓库的动作之前；改写后的内容才参与合并与基线保存
    try:
        strip_export_features(manifest, workdir)
        polish_java(manifest, workdir)
    except BundleShapeError as error:
        print(f"生成物形状不匹配：{error}")
        return 4
    check_local_db("生成前")
    workspace = Path.cwd()
    state_path = workspace / ".tmp" / "f-base-codegen-state.json"
    # 后处理先落在解压出的新结果上，再参与合并与基线保存
    if args.column_categories is not None:
        categories = json.loads(args.column_categories.read_text(encoding="utf-8"))
        apply_column_align_sources(workdir, manifest, categories)
    maybe_apply_dict_decision(config, manifest, workdir, args.dict_decision, write_support=False)
    format_unpacked_frontend(config, workdir, manifest)
    try:
        planned = _plan_sources(manifest, workdir, config, args.force, workspace,
                                guard=mapped_prefix or manifest.get("exportEnable") is False)
    except ConfigError as error:
        print(f"配置错误：{error}")
        return 2
    except FileConflict as error:
        print(f"落盘冲突：{error}")
        return 3
    ensure_module_scaffold(
        config, manifest["moduleName"], args.dry_run,
        tenant=bool(manifest.get("tenantEnabled")),
        export=bool(manifest.get("exportEnable", True)))
    if not args.dry_run:
        maybe_apply_dict_decision(config, manifest, None, args.dict_decision)
    copied = _write_sources(planned, workdir, workspace, args.dry_run)
    upgrade = apply_sql(config, manifest, workdir, args.ddl, args.dry_run,
                        args.menu_start_id, args.db_host, args.db_user,
                        args.db_name, args.docker_container,
                        args.menu_decision, args.dict_decision)
    apply_error_codes(config.boot_root, manifest, workdir, config, args.dry_run)
    if not args.dry_run:
        save_state(state_path, copied)
    if args.apply_sql and upgrade is not None:
        if not args.db_name:
            parser.error("--apply-sql 需要 --db-name")
        apply_upgrade(upgrade, args.db_host, args.db_user, args.db_name,
                      args.docker_container)
    check_local_db("生成后")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
