#!/usr/bin/env python3
"""按本次登录请求新增的应用日志和响应分类登录失败，只读日志。"""

from __future__ import annotations

import argparse
import os
import re
from dataclasses import dataclass
from pathlib import Path
from stat import S_ISREG

AUTH_HTTP_STATUS = 200
AUTH_CODE = "1002000000"
CATEGORIES = (
    "infra_failure",
    "authentication_rejected_with_user_row",
    "authentication_rejected",
    "unclassified",
)
SELECT_LIST = "AdminUserMapper.selectList"

INFRA_PATTERNS = (
    (
        "Unknown database",
        re.compile(r"unknown\s+database|未知数据库", re.IGNORECASE),
    ),
    (
        "Redis failure",
        re.compile(
            r"redisconnectionfailureexception"
            r"|redisconnectionexception"
            r"|redissystemexception"
            r"|redistimeoutexception"
            r"|jedisconnectionexception"
            r"|unable\s+to\s+connect\s+to\s+redis"
            r"|could\s+not\s+connect\s+to\s+redis"
            r"|failed\s+to\s+connect\s+to\s+redis"
            r"|redis\s*(?:连接)?(?:失败|异常)"
            r"|redis[^\r\n]{0,120}\b(?:connection\s+(?:failed|failure|refused|lost|timed\s+out)"
            r"|unavailable|unreachable|timed\s+out|timeout|down)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "database connection failure",
        re.compile(
            r"communications\s+link\s+failure"
            r"|communications\w*exception"
            r"|could\s+not\s+create\s+connection\s+to\s+(?:database|mysql|jdbc)\s+server"
            r"|unable\s+to\s+acquire\s+jdbc\s+connection"
            r"|cannotgetjdbcconnectionexception"
            r"|sqlnontransientconnectionexception"
            r"|sqltransientconnectionexception"
            r"|exception\s+during\s+pool\s+initialization"
            r"|hikaripool[^\r\n]*\b(?:failed|exception|timeout|not\s+started)\b"
            r"|(?:database|mysql|jdbc|datasource)\s+connection\s+"
            r"(?:failed|failure|refused|lost|timed\s+out|timeout|unreachable)"
            r"|failed\s+to\s+(?:connect|obtain)\s+(?:a\s+)?(?:database|jdbc|mysql)\s+connection"
            r"|(?:could\s+not|unable\s+to|failed\s+to)\s+(?:get|open)\s+(?:a\s+)?"
            r"(?:jdbc\s+connection|(?:database|mysql|jdbc)\s+connection)"
            r"|(?:could\s+not|unable\s+to)\s+connect\s+to\s+(?:database|mysql|jdbc)"
            r"|access\s+denied\s+for\s+user"
            r"|数据库连接失败",
            re.IGNORECASE,
        ),
    ),
    (
        "connection failure",
        re.compile(
            r"connection\s+refused"
            r"|connectexception"
            r"|no\s+route\s+to\s+host"
            r"|连接失败",
            re.IGNORECASE,
        ),
    ),
)

_PREPARING_RE = re.compile(r"==>\s*Preparing:", re.IGNORECASE)
_TOTAL_RE = re.compile(r"<==\s*Total:\s*(\d+)\b", re.IGNORECASE)
_SELECT_LIST_RE = re.compile(r"\bAdminUserMapper\.selectList\b")
_MAPPER_METHOD_RE = re.compile(
    r"\b([A-Za-z0-9_$]+Mapper\.[A-Za-z0-9_$]+)\b"
)
_BRACKET_RE = re.compile(r"\[([^\[\]]+)\]")
_DATE_LIKE_RE = re.compile(r"^\d{4}[-/]\d")
_ANSI_CSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


@dataclass(frozen=True)
class LoginClassification:
    category: str
    evidence: str

    def __post_init__(self):
        if self.category not in CATEGORIES:
            raise ValueError(
                "invalid login classification category: {}".format(self.category)
            )


def read_log_since(path: Path, offset: int) -> str | None:
    """只读读取 offset 字节之后的新增日志。

    不可读、非普通文件、offset 无效或 size < offset（截断/轮转后变小）返回 None。
    仅凭 offset 无法识别大小未缩小的轮转或替换。
    """
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        return None
    try:
        log_path = Path(path)
        before = log_path.stat()
        if not S_ISREG(before.st_mode) or before.st_size < offset:
            return None
        with log_path.open("rb") as handle:
            opened = os.fstat(handle.fileno())
            if not S_ISREG(opened.st_mode) or opened.st_size < offset:
                return None
            handle.seek(offset)
            data = handle.read()
            after = os.fstat(handle.fileno())
            if after.st_size < offset or len(data) > after.st_size - offset:
                return None
    except (OSError, ValueError):
        return None
    return data.decode("utf-8", errors="replace")


def _match_infra(text):
    for label, pattern in INFRA_PATTERNS:
        match = pattern.search(text)
        if match:
            return "{}: {}".format(label, match.group(0))
    return None


def _strip_ansi(text):
    return _ANSI_CSI_RE.sub("", text)


def _normalized_code(code):
    if isinstance(code, bool):
        return None
    if isinstance(code, int):
        return str(code)
    if isinstance(code, str):
        stripped = code.strip()
        if re.fullmatch(r"[0-9]+", stripped):
            return stripped.lstrip("0") or "0"
    return None


def _is_auth_failure_response(http_status, code):
    return (
        isinstance(http_status, int)
        and not isinstance(http_status, bool)
        and http_status == AUTH_HTTP_STATUS
        and _normalized_code(code) == AUTH_CODE
    )


def _thread_key(line):
    keys = [
        match.group(1)
        for match in _BRACKET_RE.finditer(line)
        if not _DATE_LIKE_RE.match(match.group(1))
    ]
    for key in keys:
        if "exec" in key or "nio" in key or "main" in key:
            return key
    return keys[0] if keys else None


def _has_user_row_evidence(text):
    active = set()
    for line in text.splitlines():
        mentions_select_list = bool(_SELECT_LIST_RE.search(line))
        preparing = bool(_PREPARING_RE.search(line))
        total_match = _TOTAL_RE.search(line)
        if total_match is not None and "==>" in line:
            total_match = None
        if preparing:
            key = _thread_key(line)
            if mentions_select_list:
                active.add(key)
                if total_match:
                    active.discard(key)
                    if int(total_match.group(1)) == 1:
                        return True
            else:
                active.discard(key)
            continue
        if total_match is None:
            continue
        count = int(total_match.group(1))
        mappers = set(_MAPPER_METHOD_RE.findall(line))
        if mappers and SELECT_LIST not in mappers:
            continue
        key = _thread_key(line)
        if key not in active:
            continue
        active.discard(key)
        if count == 1:
            return True
    return False


def classify_login_failure(
    http_status: int,
    code: int | str | None,
    msg: str,
    new_log_text: str | None,
) -> LoginClassification:
    """按响应与本次新增日志分类，先判定基础设施失败。"""
    log_text = (
        _strip_ansi(new_log_text) if isinstance(new_log_text, str) else None
    )
    if log_text:
        infra = _match_infra(log_text)
        if infra is not None:
            return LoginClassification(
                "infra_failure",
                "新增日志命中基础设施失败证据 - {}".format(infra),
            )
    facts = "HTTP {} / code={} / msg={}".format(http_status, code, msg)
    if not _is_auth_failure_response(http_status, code):
        return LoginClassification(
            "unclassified",
            "{}；未分类（响应或业务码不属于认证拒绝）".format(facts),
        )
    if log_text is None:
        return LoginClassification(
            "unclassified",
            "{}；未分类（新增日志不可读、缺失或已截断缩小，"
            "offset 超出当前大小，证据不足）".format(facts),
        )
    if not log_text.strip():
        return LoginClassification(
            "unclassified",
            "{}；未分类（没有新增日志切片，证据不足）".format(facts),
        )
    if _has_user_row_evidence(log_text):
        return LoginClassification(
            "authentication_rejected_with_user_row",
            "{}；新增日志中 AdminUserMapper.selectList 查询块以 Total: 1 结束".format(
                facts
            ),
        )
    return LoginClassification(
        "authentication_rejected",
        "{}；新增日志缺少 AdminUserMapper.selectList 查询块 Total: 1 证据".format(
            facts
        ),
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--http-status", required=True, type=int)
    parser.add_argument("--code")
    parser.add_argument("--msg", default="")
    parser.add_argument("--log-file")
    parser.add_argument("--offset", type=int, default=0)
    args = parser.parse_args(argv)
    if args.http_status == 200 and _normalized_code(args.code) == "0":
        print("success")
        return 0
    log_text = None
    if args.log_file is not None:
        log_text = read_log_since(Path(args.log_file), args.offset)
    result = classify_login_failure(
        args.http_status, args.code, args.msg, log_text
    )
    print(result.category)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
