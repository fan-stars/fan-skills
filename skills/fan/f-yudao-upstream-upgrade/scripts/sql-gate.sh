#!/usr/bin/env bash
# fan SQL 门禁：报告决策 + 临时库 schema + 种子 + QRTZ + drop 覆盖 + 编码。
#
# 用法:
#   sql-gate.sh --workspace <ws> --report <path> [--baseline <path>]
#               [--target-db <name>] [--target-commit <sha>]
#               [--skip-mail] [--skip-git]
#
# 凭据只从环境变量 MYSQL_PWD 读取（MYSQL_USER 默认 root），不写默认口令。
# MySQL 默认通过 `docker exec mysql8` 执行；密码只以环境变量名传递，不进 argv。
# 邮件 API 默认要求 SMOKE_PASSWORD；显式 --skip-mail 才跳过。
set -euo pipefail

MYSQL_CONTAINER="${MYSQL_CONTAINER:-mysql8}"
MYSQL_USER="${MYSQL_USER:-root}"

WORKSPACE="${PWD}"
REPORT=""
BASELINE=""
TARGET_DB="boot_mini"
TARGET_COMMIT=""
SKIP_MAIL=0
SKIP_GIT=0
CHECK_DO=0

# >>> sql-gate constants
# 本块由 tests/sql-gate-checks.sh 原样 eval，保证门禁与测试只有一份常量。
QRTZ_TABLES=(
  QRTZ_BLOB_TRIGGERS
  QRTZ_CALENDARS
  QRTZ_CRON_TRIGGERS
  QRTZ_FIRED_TRIGGERS
  QRTZ_JOB_DETAILS
  QRTZ_LOCKS
  QRTZ_PAUSED_TRIGGER_GRPS
  QRTZ_SCHEDULER_STATE
  QRTZ_SIMPLE_TRIGGERS
  QRTZ_SIMPROP_TRIGGERS
  QRTZ_TRIGGERS
)
SQL_IMPORT_FILES=(
  fan-module-system.sql
  fan-module-infra.sql
  quartz.sql
)
SQL_DROP_FILE="fan-drop.sql"
# <<< sql-gate constants

usage() {
  cat <<'TXT'
usage: sql-gate.sh --workspace <ws> --report <path> [--baseline <path>]
                   [--target-db <name>] [--target-commit <sha>]
                   [--skip-mail] [--skip-git] [--check-do]

  --workspace     工作区根目录，默认 $PWD
  --report        报告路径（相对 workspace），必填
  --baseline      基线路径，默认 <ws>/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md
  --target-db     目标库，默认 boot_mini
  --target-commit 核对报告 meta 的 target_commit（7-40 位小写十六进制）
  --skip-mail     显式跳过邮件 API；未设置 SMOKE_PASSWORD 时必须有此开关
  --skip-git      跳过 yudao-boot-mini 的 git status 检查
  --check-do      解析 system/infra *DO.java，校验临时库列；要求报告 meta do_check: PASS
TXT
}

need_value() {
  [[ "$1" -ge 2 ]] || { echo "missing value for $2" >&2; usage >&2; exit 1; }
}

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --workspace)
      need_value "$#" "$1"; WORKSPACE="$2"; shift 2 ;;
    --report)
      need_value "$#" "$1"; REPORT="$2"; shift 2 ;;
    --baseline)
      need_value "$#" "$1"; BASELINE="$2"; shift 2 ;;
    --target-db)
      need_value "$#" "$1"; TARGET_DB="$2"; shift 2 ;;
    --target-commit)
      need_value "$#" "$1"; TARGET_COMMIT="$2"; shift 2 ;;
    --skip-mail)
      SKIP_MAIL=1; shift ;;
    --skip-git)
      SKIP_GIT=1; shift ;;
    --check-do)
      CHECK_DO=1; shift ;;
    --help|-h)
      usage; exit 0 ;;
    *)
      echo "unknown arg: $1" >&2; usage >&2; exit 1 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fail() { echo "SQL GATE FAILED: $*" >&2; exit 1; }
blocked() { echo "SQL GATE BLOCKED: $*" >&2; exit 2; }
info() { echo "[sql-gate] $*"; }
trim() { printf '%s' "$1" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//'; }

[[ -n "${MYSQL_PWD:-}" ]] || fail "MYSQL_PWD is required（不提供默认口令）"
[[ -n "$WORKSPACE" ]] || fail "--workspace 不能为空"
[[ -d "$WORKSPACE" ]] || fail "workspace 不存在: $WORKSPACE"
WORKSPACE="$(cd "$WORKSPACE" && pwd -P)"

[[ -n "$REPORT" ]] || fail "--report 必填"
if [[ "$REPORT" == /* ]]; then
  REPORT_PATH="$REPORT"
else
  REPORT_PATH="$WORKSPACE/$REPORT"
fi
if [[ -z "$BASELINE" ]]; then
  BASELINE="$WORKSPACE/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md"
elif [[ "$BASELINE" != /* ]]; then
  BASELINE="$WORKSPACE/$BASELINE"
fi

[[ -f "$REPORT_PATH" ]] || fail "report 不存在: $REPORT_PATH"
[[ -f "$BASELINE" ]] || fail "baseline 不存在: $BASELINE"
[[ "$TARGET_DB" =~ ^[A-Za-z0-9_][A-Za-z0-9_-]*$ ]] || fail "非法 --target-db: $TARGET_DB"

SQLDIR="$WORKSPACE/yudao-boot-mini/sql/mysql"
for f in "${SQL_IMPORT_FILES[@]}"; do
  [[ -f "$SQLDIR/$f" ]] || fail "缺少 SQL 文件: $SQLDIR/$f"
done

if [[ -n "$TARGET_COMMIT" ]]; then
  [[ "$TARGET_COMMIT" =~ ^[0-9a-f]{7,40}$ ]] || fail "非法 --target-commit: $TARGET_COMMIT"
fi

WORK="$(mktemp -d "${TMPDIR:-/tmp}/sql-gate.XXXXXX")" || fail "mktemp 失败"
TMPDB=""
TMPDB_CREATED=0
TMPDB_DROPPED=0
CLEANUP_DONE=0

cleanup() {
  local rc=$?
  if [[ "${CLEANUP_DONE:-0}" -eq 1 ]]; then return 0; fi
  CLEANUP_DONE=1
  if [[ -n "$TMPDB" && "$TMPDB_CREATED" -eq 1 && "$TMPDB_DROPPED" -eq 0 ]]; then
    if [[ "$rc" -eq 0 ]]; then
      drop_db "$TMPDB" || true
      echo "TEMP CHECK DB DROPPED: $TMPDB"
    else
      echo "TEMP CHECK DB KEPT: $TMPDB" >&2
    fi
  fi
  if [[ -n "${WORK:-}" ]]; then
    rm -rf "$WORK"
  fi
}
trap cleanup EXIT INT TERM

# 1) 报告结构门（不连库、不写报告）：确认块、baseline、表/TSV 编号、do_check、邮件前置。
REPORT_PARSE="$WORK/report.md"
tr -d '\r' < "$REPORT_PATH" > "$REPORT_PARSE" || fail "读取 report 失败"
BASELINE_PARSE="$WORK/baseline.md"
tr -d '\r' < "$BASELINE" > "$BASELINE_PARSE" || fail "读取 baseline 失败"

meta_block="$(awk '/<!-- sql-report-meta:start -->/{f=1;next}/<!-- sql-report-meta:end -->/{f=0}f' "$REPORT_PARSE")"
meta_value() {
  printf '%s\n' "$meta_block" | awk -v key="$1" '
    index($0, key ":") == 1 {
      line = $0
      sub("^[^:]*:[[:space:]]*", "", line)
      print line
      exit
    }'
}

no_diff="$(meta_value no_diff | tr -d '[:space:]')"
case "$no_diff" in
  true|false) ;;
  *) fail "report meta 缺少合法 no_diff: '${no_diff}'" ;;
esac
info "no_diff: $no_diff"

confirmation_block="$(awk '/<!-- sql-confirmation:start -->/{f=1;next}/<!-- sql-confirmation:end -->/{f=0}f' "$REPORT_PARSE")"
confirmation_incomplete=0
confirmation_ids=""
for field in 确认人 确认时间 确认原话 确认编号; do
  value="$(printf '%s\n' "$confirmation_block" | sed -n "s/^[[:space:]]*${field}[[:space:]]*:[[:space:]]*//p" | head -1)"
  value="$(printf '%s' "$value" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
  if [[ -z "$value" ]]; then
    confirmation_incomplete=1
    break
  fi
  if [[ "$field" == "确认编号" ]]; then
    confirmation_ids="$value"
  fi
done
[[ "$confirmation_incomplete" -eq 0 ]] || blocked "confirmation incomplete"

confirmation_ids_norm="$(printf '%s' "$confirmation_ids" | sed -e 's/，/,/g' -e 's/、/,/g' -e 's/；/;/g')"
id_covered() {
  local want="$1" token start end sp ep sn en wp wn
  local normalized
  normalized="$(printf '%s' "$confirmation_ids_norm" | tr ',;' '  ')"
  for token in $normalized; do
    [[ -n "$token" ]] || continue
    if [[ "$token" == "$want" ]]; then return 0; fi
    if [[ "$token" == *..* ]]; then
      start="${token%%..*}"
      end="${token#*..}"
      sp="${start%-*}"; sn="${start##*-}"
      ep="${end%-*}"; en="${end##*-}"
      wp="${want%-*}"; wn="${want##*-}"
      if [[ "$sp" == "$wp" && "$ep" == "$wp" ]] \
        && [[ "$sn" =~ ^[0-9]+$ && "$en" =~ ^[0-9]+$ && "$wn" =~ ^[0-9]+$ ]]; then
        if (( 10#$sn <= 10#$wn && 10#$wn <= 10#$en )); then return 0; fi
      fi
    fi
  done
  return 1
}

decision_block="$(awk '/<!-- sql-decisions:start -->/{f=1;next}/<!-- sql-decisions:end -->/{f=0}f' "$REPORT_PARSE")"
rows="$(printf '%s\n' "$decision_block" | awk '
  /^```tsv[ \t]*$/ { inside=1; next }
  /^```[ \t]*$/ { if (inside) inside=0; next }
  inside { print }
')"
rows="$(printf '%s\n' "$rows" | sed '/^[[:space:]]*$/d')"

decision_rows=()
if [[ -n "$rows" ]]; then
  while IFS= read -r line; do
    [[ -n "$line" ]] || continue
    decision_rows+=("$line")
  done <<< "$rows"
fi
decision_count="${#decision_rows[@]}"
: > "$WORK/decision.ids"
: > "$WORK/decision.objects"
if [[ "$decision_count" -gt 0 ]]; then
  printf '%s\n' "$rows" | awk -F'\t' 'NF { print $1 }' | sed 's/[[:space:]]//g' | sed '/^$/d' > "$WORK/decision.ids"
  printf '%s\n' "$rows" | awk -F'\t' 'NF >= 2 { print $2 }' > "$WORK/decision.objects"
fi
info "决策行: $decision_count"

table_ids="$(awk '/^## 逐条待确认[[:space:]]*$/{f=1;next}/^## /{f=0}f' "$REPORT_PARSE" \
  | sed -nE 's/^\|[[:space:]]*(S-[0-9]+)[[:space:]]*\|.*/\1/p' | sort -u)"
decision_ids="$(sort -u "$WORK/decision.ids")"
[[ "$table_ids" == "$decision_ids" ]] \
  || fail "report table ids != decision TSV ids"

while IFS= read -r id; do
  [[ -n "$id" ]] || continue
  id_covered "$id" || fail "confirmation ids do not cover decision: $id"
done < "$WORK/decision.ids"

baseline_block="$(awk '/<!-- sql-baseline:start -->/{f=1;next}/<!-- sql-baseline:end -->/{f=0}f' "$BASELINE_PARSE")"
[[ -n "$(printf '%s' "$baseline_block" | tr -d '[:space:]')" ]] \
  || fail "baseline block missing or empty"
baseline_tsv="$(printf '%s\n' "$baseline_block" | awk '
  /^```tsv[ \t]*$/ { inside=1; next }
  /^```[ \t]*$/ { if (inside) inside=0; next }
  inside { print }
')"
[[ -n "$(printf '%s' "$baseline_tsv" | tr -d '[:space:]')" ]] || fail "baseline tsv is empty"

: > "$WORK/baseline.ids"
: > "$WORK/baseline.objects"
: > "$WORK/baseline.tsv"
baseline_line=0
while IFS= read -r line; do
  [[ -n "$line" ]] || continue
  baseline_line=$((baseline_line + 1))
  nf="$(printf '%s' "$line" | awk -F'\t' '{print NF}')"
  [[ "$nf" == "4" ]] || fail "baseline TSV 不是 4 列（第 ${baseline_line} 行）: $line"
  IFS=$'\t' read -r bid bobj breason bsince <<< "$line"
  bid="$(trim "$bid")"; bobj="$(trim "$bobj")"; breason="$(trim "$breason")"; bsince="$(trim "$bsince")"
  [[ -n "$bid" ]] || fail "baseline 第 ${baseline_line} 行编号为空"
  [[ -n "$bobj" && -n "$breason" && -n "$bsince" ]] \
    || fail "baseline 第 ${baseline_line} 行对象/原因/since 为空"
  [[ "$bobj" =~ ^(column|row|index|table|comment|scope):.+$ ]] \
    || fail "baseline 第 ${baseline_line} 行对象格式非法: $bobj"
  if grep -Fxq "$bid" "$WORK/baseline.ids"; then
    fail "baseline 编号重复: $bid"
  fi
  printf '%s\n' "$bid" >> "$WORK/baseline.ids"
  printf '%s\n' "$bobj" >> "$WORK/baseline.objects"
  printf '%s\t%s\n' "$bid" "$bobj" >> "$WORK/baseline.tsv"
done <<< "$baseline_tsv"

while IFS= read -r id; do
  [[ -n "$id" ]] || continue
  id_covered "$id" || fail "confirmation ids do not cover baseline: $id"
done < "$WORK/baseline.ids"

batch_keys="$(awk '/^## 批量基线命中[[:space:]]*$/{f=1;next}/^## /{f=0}f' "$REPORT_PARSE" \
  | sed -nE 's/^(scope:[^[:space:]]+)[[:space:]]+[0-9]+ 条$/\1/p')"
printf '%s\n' "$batch_keys" > "$WORK/batch.keys"

baseline_obj_has_diff() {
  local obj="$1" candidate=""
  if grep -Fxq "$obj" "$WORK/decision.objects"; then return 0; fi
  if grep -Fxq "$obj" "$WORK/batch.keys"; then return 0; fi
  case "$obj" in
    table:*) candidate="scope:tables#table~=${obj#table:}" ;;
  esac
  if [[ -n "$candidate" ]] && grep -Fxq "$candidate" "$WORK/batch.keys"; then
    return 0
  fi
  return 1
}

do_check="$(meta_value do_check | tr -d '[:space:]')"
if [[ "$CHECK_DO" -eq 1 && "$do_check" != "PASS" ]]; then
  fail "do_check: --check-do 要求报告 meta 为 PASS（当前 '${do_check}'）"
fi
case "$do_check" in
  PASS) ;;
  MANUAL)
    exceptions_block="$(awk '/^## 例外[[:space:]]*$/{f=1;next}/^## /{f=0}f' "$REPORT_PARSE")"
    printf '%s\n' "$exceptions_block" | grep -Fq 'do_check: MANUAL' \
      || fail "do_check: MANUAL 缺少 ## 例外 标记"
    query_output="$(printf '%s\n' "$exceptions_block" \
      | grep -E '^[[:space:]]*-[[:space:]]+' \
      | grep -vF 'do_check: MANUAL' \
      | sed '/^[[:space:]]*$/d' || true)"
    [[ -n "$query_output" ]] \
      || fail "do_check: MANUAL 需要 ## 例外 至少一行查询输出"
    ;;
  FAIL) fail "do_check: FAIL" ;;
  *) fail "report meta do_check 非法或缺失: '${do_check}'" ;;
esac

if [[ -n "$TARGET_COMMIT" ]]; then
  meta_target="$(meta_value target_commit | tr -d '[:space:]')"
  if [[ "$meta_target" != "$TARGET_COMMIT"* && "$TARGET_COMMIT" != "$meta_target"* ]]; then
    fail "target_commit mismatch: report=${meta_target} arg=${TARGET_COMMIT}"
  fi
fi

if [[ "$SKIP_MAIL" -eq 0 && -z "${SMOKE_PASSWORD:-}" ]]; then
  blocked "SMOKE_PASSWORD unset"
fi

command -v docker >/dev/null 2>&1 || fail "missing command: docker"
running="$(docker inspect -f '{{.State.Running}}' "$MYSQL_CONTAINER" 2>/dev/null || true)"
[[ "$running" == "true" ]] || fail "MySQL 容器未运行: $MYSQL_CONTAINER"

# 查询/管理语句用 /dev/null 隔离 stdin，避免循环里的 here-string 被 docker exec 吃掉。
mysql_query() {
  MYSQL_PWD="$MYSQL_PWD" docker exec -i -e MYSQL_PWD "$MYSQL_CONTAINER" \
    mysql --default-character-set=utf8mb4 -u"$MYSQL_USER" "$@" </dev/null
}

# 仅导入路径保留 stdin。
mysql_import() {
  MYSQL_PWD="$MYSQL_PWD" docker exec -i -e MYSQL_PWD "$MYSQL_CONTAINER" \
    mysql --default-character-set=utf8mb4 -u"$MYSQL_USER" "$@"
}

dump_db() {
  MYSQL_PWD="$MYSQL_PWD" docker exec -e MYSQL_PWD "$MYSQL_CONTAINER" \
    mysqldump -u"$MYSQL_USER" --no-data --skip-comments --compact \
    --skip-add-locks --skip-disable-keys "$1"
}

drop_db() {
  mysql_query -e "DROP DATABASE IF EXISTS \`$1\`;" >/dev/null 2>&1
}

sql_str() {
  local v="$1" q="''"
  v="${v//\\/\\\\}"
  v="${v//\'/$q}"
  printf "'%s'" "$v"
}

# b'0' / b'1' 是 MySQL bit 字面量：直接写回 SQL，不能包成普通字符串。
sql_value_expr() {
  local v="$1"
  if [[ "$v" =~ ^b\'[01]+\'$ ]]; then
    printf '%s' "$v"
  else
    sql_str "$v"
  fi
}

db_scalar() {
  mysql_query -N -B "$TMPDB" -e "$1"
}

table_count() {
  local c
  c="$(db_scalar "SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=$(sql_str "$TMPDB") AND TABLE_NAME=$(sql_str "$1")")" || return 1
  [[ "$(trim "$c")" == "1" ]]
}

column_count() {
  local c
  c="$(db_scalar "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=$(sql_str "$TMPDB") AND TABLE_NAME=$(sql_str "$1") AND COLUMN_NAME=$(sql_str "$2")")" || return 1
  [[ "$(trim "$c")" =~ ^[0-9]+$ && "$(trim "$c")" -gt 0 ]]
}

index_count() {
  local c
  c="$(db_scalar "SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=$(sql_str "$TMPDB") AND TABLE_NAME=$(sql_str "$1") AND INDEX_NAME=$(sql_str "$2")")" || return 1
  [[ "$(trim "$c")" =~ ^[0-9]+$ && "$(trim "$c")" -gt 0 ]]
}

# 解码 URL 百分号序列（含 UTF-8 多字节）；反斜杠原样保留，
# 不能把用户数据里的 \x41 / \t 当转义解释。
decode_key() {
  local s="$1" out="" ch hex byte
  while [[ -n "$s" ]]; do
    ch="${s:0:1}"
    if [[ "$ch" == "%" && "${#s}" -ge 3 ]]; then
      hex="${s:1:2}"
      if [[ "$hex" =~ ^[0-9A-Fa-f]{2}$ ]]; then
        printf -v byte "%b" "\\x$hex"
        out+="$byte"
        s="${s:3}"
        continue
      fi
    fi
    out+="$ch"
    s="${s:1}"
  done
  printf '%s' "$out"
}

# 父链比较：按除 parent_chain 外的自然键找到候选行，再从 parent_id 逐级
# 查 id,parent_id,name,path，拼出 name/path 链；循环或超过 20 层直接失败。
check_parent_chain() {
  local table="$1" where="$2" want="$3" ids pid current depth seen row id parent name path piece chain
  [[ -n "$where" ]] || return 1
  ids="$(db_scalar "SELECT parent_id FROM \`$table\` WHERE $where")" || return 1
  [[ -n "$(trim "$ids")" ]] || return 1
  while IFS= read -r pid; do
    [[ -n "$pid" ]] || continue
    current="$pid"
    depth=0
    seen=","
    chain=""
    while [[ -n "$current" && "$current" != "NULL" && "$current" != "0" ]]; do
      depth=$((depth + 1))
      [[ "$depth" -le 20 ]] || return 1
      [[ "$seen" != *",$current,"* ]] || return 1
      seen+="$current,"
      if [[ "$table" == "system_menu" ]]; then
        row="$(db_scalar "SELECT id, parent_id, name, path FROM \`$table\` WHERE id = $(sql_value_expr "$current") LIMIT 1")" || return 1
        [[ -n "$row" ]] || return 1
        IFS=$'\t' read -r id parent name path <<< "$row"
        piece="$name"
        [[ -n "$piece" ]] || piece="$path"
      else
        row="$(db_scalar "SELECT id, parent_id, name FROM \`$table\` WHERE id = $(sql_value_expr "$current") LIMIT 1")" || return 1
        [[ -n "$row" ]] || return 1
        IFS=$'\t' read -r id parent name <<< "$row"
        piece="$name"
      fi
      chain="${piece}${chain:+/$chain}"
      current="$parent"
    done
    [[ "$chain" == "$want" ]] && return 0
  done <<< "$ids"
  return 1
}

# row:<table>#<k1=v1&k2=v2>：按自然键查临时库；期望值按 & 拆分并 unquote。
# system_menu/system_dept 额外校验 parent_chain；红色 *** 无法直查，跳过。
check_row() {
  local rest="$1" expected="${2:--}" table key p c v where="" count c_count exp efield evalue
  local -a parts eparts
  local expected_chain="" chain_set=0
  [[ "$rest" == *"#"* ]] || return 1
  table="${rest%%#*}"
  key="${rest#*#}"
  [[ -n "$table" && -n "$key" ]] || return 1
  [[ "$table" =~ ^[A-Za-z0-9_]+$ ]] || return 1
  table_count "$table" || return 1

  IFS='&' read -r -a parts <<< "$key"
  for p in "${parts[@]}"; do
    [[ -n "$p" ]] || continue
    c="${p%%=*}"
    v="${p#*=}"
    if [[ "$c" == "parent_chain" ]]; then
      if [[ "$v" == '""' ]]; then expected_chain=""; else expected_chain="$(decode_key "$v")"; fi
      chain_set=1
      continue
    fi
    [[ "$v" == "***" ]] && continue
    [[ "$c" =~ ^[A-Za-z0-9_]+$ ]] || return 1
    c_count="$(db_scalar "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=$(sql_str "$TMPDB") AND TABLE_NAME=$(sql_str "$table") AND COLUMN_NAME=$(sql_str "$c")")" || return 1
    [[ "$(trim "$c_count")" == "1" ]] || return 1
    if [[ "$v" == "NULL" ]]; then
      where="${where:+$where AND }\`$c\` IS NULL"
    else
      if [[ "$v" == '""' ]]; then v=""; else v="$(decode_key "$v")"; fi
      where="${where:+$where AND }\`$c\` = $(sql_value_expr "$v")"
    fi
  done

  if [[ -n "$expected" && "$expected" != "-" ]]; then
    IFS='&' read -r -a eparts <<< "$expected"
    for p in "${eparts[@]}"; do
      [[ -n "$p" ]] || continue
      efield="${p%%=*}"
      evalue="${p#*=}"
      if [[ "$efield" == "parent_chain" ]]; then
        if [[ "$chain_set" -eq 0 ]]; then
          if [[ "$evalue" == '""' ]]; then expected_chain=""; else expected_chain="$(decode_key "$evalue")"; fi
          chain_set=1
        fi
        continue
      fi
      [[ "$evalue" == "***" ]] && continue
      [[ "$efield" =~ ^[A-Za-z0-9_]+$ ]] || return 1
      c_count="$(db_scalar "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=$(sql_str "$TMPDB") AND TABLE_NAME=$(sql_str "$table") AND COLUMN_NAME=$(sql_str "$efield")")" || return 1
      [[ "$(trim "$c_count")" == "1" ]] || return 1
      if [[ "$evalue" == "NULL" ]]; then
        where="${where:+$where AND }\`$efield\` IS NULL"
      else
        if [[ "$evalue" == '""' ]]; then evalue=""; else evalue="$(decode_key "$evalue")"; fi
        where="${where:+$where AND }\`$efield\` = $(sql_value_expr "$evalue")"
      fi
    done
  fi

  if [[ "$chain_set" -eq 1 ]]; then
    case "$table" in
      system_menu|system_dept)
        check_parent_chain "$table" "$where" "$expected_chain" || return 1 ;;
    esac
  fi

  if [[ -z "$where" ]]; then
    count="$(db_scalar "SELECT COUNT(*) FROM \`$table\`")" || return 1
  else
    count="$(db_scalar "SELECT COUNT(*) FROM \`$table\` WHERE $where")" || return 1
  fi
  count="$(trim "$count")"
  [[ "$count" =~ ^[0-9]+$ && "$count" -gt 0 ]]
}

# comment:<table>[.<column>]；第 4 列 comment=... 时同时比对实际注释。
check_comment() {
  local rest="$1" expected="$2" table name want c
  if [[ "$rest" == *.* ]]; then
    table="${rest%%.*}"
    name="${rest#*.}"
    column_count "$table" "$name" || return 1
    if [[ "$expected" == comment=* ]]; then
      want="${expected#comment=}"
      c="$(db_scalar "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=$(sql_str "$TMPDB") AND TABLE_NAME=$(sql_str "$table") AND COLUMN_NAME=$(sql_str "$name") AND COLUMN_COMMENT=$(sql_str "$want")")" || return 1
      [[ "$(trim "$c")" =~ ^[0-9]+$ && "$(trim "$c")" -gt 0 ]] || return 1
    fi
  else
    table_count "$rest" || return 1
    if [[ "$expected" == comment=* ]]; then
      want="${expected#comment=}"
      c="$(db_scalar "SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=$(sql_str "$TMPDB") AND TABLE_NAME=$(sql_str "$rest") AND TABLE_COMMENT=$(sql_str "$want")")" || return 1
      [[ "$(trim "$c")" =~ ^[0-9]+$ && "$(trim "$c")" -gt 0 ]] || return 1
    fi
  fi
}

# 校验 补 的对象真实存在于临时库。
check_object() {
  local obj="$1" expected="${2:--}" kind rest table name
  kind="${obj%%:*}"
  rest="${obj#*:}"
  case "$kind" in
    table)
      table_count "$rest" ;;
    comment)
      check_comment "$rest" "$expected" ;;
    column)
      table="${rest%%.*}"
      name="${rest#*.}"
      [[ "$table" != "$rest" && -n "$name" ]] || return 1
      column_count "$table" "$name" ;;
    index)
      table="${rest%%.*}"
      name="${rest#*.}"
      [[ "$table" != "$rest" && -n "$name" ]] || return 1
      index_count "$table" "$name" ;;
    row)
      check_row "$rest" "$expected" ;;
    *)
      return 1 ;;
  esac
}

# 剥离 mysqldump 头尾，只保留 CREATE TABLE 块；去掉 AUTO_INCREMENT，按表名排序。
normalize_dump() {
  local src="$1" out="$2" dir f
  dir="$(mktemp -d "$WORK/norm.XXXXXX")" || return 1
  awk -v dir="$dir" '
    /^CREATE TABLE / {
      name = $0
      sub(/^CREATE TABLE `/, "", name)
      sub(/`.*/, "", name)
      if (name == "" || name ~ / /) name = "zz_" NR
      f = dir "/" name ".sql"
      inside = 1
    }
    inside { print $0 >> f }
    inside && /^\) ENGINE=/ { close(f); inside = 0; f = "" }
  ' "$src" || { rm -rf "$dir"; return 1; }
  : > "$out" || { rm -rf "$dir"; return 1; }
  for f in "$dir"/*.sql; do
    [[ -e "$f" ]] || continue
    sed -E 's/ AUTO_INCREMENT=[0-9]+//g' "$f" | tr -d '\r' >> "$out" \
      || { rm -rf "$dir"; return 1; }
    printf '\n' >> "$out" || { rm -rf "$dir"; return 1; }
  done
  rm -rf "$dir" || return 1
  return 0
}

# 2) 临时库：导入 fan SQL
TMPDB="fan_sql_check_$$_$(date +%s)"
info "创建临时库 $TMPDB"
mysql_query -e "DROP DATABASE IF EXISTS \`$TMPDB\`; CREATE DATABASE \`$TMPDB\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;" \
  || fail "创建临时库失败: $TMPDB"
TMPDB_CREATED=1
echo "TEMP CHECK DB: $TMPDB"
for f in "${SQL_IMPORT_FILES[@]}"; do
  mysql_import "$TMPDB" < "$SQLDIR/$f" || fail "导入失败: $SQLDIR/$f"
done
info "导入完成: ${SQL_IMPORT_FILES[*]}"

if [[ "$CHECK_DO" -eq 1 ]]; then
  command -v python3 >/dev/null 2>&1 || fail "missing command: python3（--check-do）"
  python3 "$SCRIPT_DIR/check-do.py" --workspace "$WORKSPACE" \
    --target-db "$TMPDB" --mysql-container "$MYSQL_CONTAINER" \
    --mysql-user "$MYSQL_USER" \
    || fail "do_check: FAIL（DO 字段与临时库不一致，见上方缺失列）"
  info "do_check: PASS（check-do.py）"
fi

# 3) schema diff：临时库 vs 目标库
target_count="$(db_scalar "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=$(sql_str "$TARGET_DB")")" \
  || fail "查询目标库失败: $TARGET_DB"
[[ "$(trim "$target_count")" == "1" ]] || fail "目标库不存在: $TARGET_DB"

dump_db "$TMPDB" > "$WORK/tmp.dump" 2>"$WORK/tmp.err" \
  || { cat "$WORK/tmp.err" >&2; fail "mysqldump 临时库失败"; }
dump_db "$TARGET_DB" > "$WORK/target.dump" 2>"$WORK/target.err" \
  || { cat "$WORK/target.err" >&2; fail "mysqldump 目标库失败: $TARGET_DB"; }

normalize_dump "$WORK/tmp.dump" "$WORK/tmp.norm" || fail "归一化临时库 dump 失败"
normalize_dump "$WORK/target.dump" "$WORK/target.norm" || fail "归一化目标库 dump 失败"

diff_rc=0
diff -u "$WORK/target.norm" "$WORK/tmp.norm" > "$WORK/schema.diff" || diff_rc=$?
if [[ "$diff_rc" -ne 0 ]]; then
  sed -n '1,200p' "$WORK/schema.diff" >&2
  fail "schema diff 非空（临时库 vs ${TARGET_DB}）"
fi
info "schema 一致: $TMPDB vs $TARGET_DB"

# 4) 决策：不能空（no_diff=false）、不能 待确认、不能非法、补对象必须存在。
[[ -n "$decision_block" ]] || fail "sql-decisions 块缺失"
if [[ "$no_diff" == "false" && "$decision_count" -eq 0 ]]; then
  fail "decision TSV is empty（no_diff: false）"
fi

if [[ "$decision_count" -gt 0 ]]; then
  tsv_line_count="$(printf '%s\n' "$rows" | awk 'NF {n++} END {print n+0}')"
  [[ "$decision_count" -eq "$tsv_line_count" ]] \
    || fail "决策行数不一致: 数组 ${decision_count} / TSV ${tsv_line_count}"
  line_no=0
  for line in "${decision_rows[@]}"; do
    line_no=$((line_no + 1))
    line="${line%$'\r'}"
    nf="$(printf '%s' "$line" | awk -F'\t' '{print NF}')"
    [[ "$nf" == "4" ]] || fail "决策 TSV 不是 4 列（第 ${line_no} 行）: $line"
    IFS=$'\t' read -r ident obj decision expected <<< "$line"
    [[ "$decision" == "待确认" ]] && fail "pending decision: $ident $obj"
    case "$decision" in
      补|不补) ;;
      *) fail "invalid decision: '${decision}' ($ident $obj)" ;;
    esac
    case "$obj" in
      column:*|index:*|table:*|row:*|comment:*) ;;
      *) fail "invalid decision object: '$obj'（${ident}）" ;;
    esac
    if [[ "$decision" == "补" ]]; then
      if [[ "$obj" == row:* && "$no_diff" == "true" ]]; then
        :
      else
        check_object "$obj" "$expected" \
          || fail "decision object not found in temp db: ${obj}（${ident}）"
      fi
    elif [[ "$decision" == "不补" ]]; then
      grep -Fxq "$obj" "$WORK/baseline.objects" \
        || fail "不补 decision not in baseline: ${ident} ${obj}"
    fi
  done
fi

# 4b) baseline 反向：no_diff=false 时每条 baseline 都必须仍有对应 diff。
if [[ "$no_diff" == "false" ]]; then
  while IFS=$'\t' read -r bid bobj; do
    [[ -n "$bid" ]] || continue
    baseline_obj_has_diff "$bobj" || fail "STALE $bid"
  done < "$WORK/baseline.tsv"
else
  info "baseline reverse check skipped: no_diff=true（历史基线例外；baseline ID 仍确认）"
fi

# 5) fan-drop.sql 覆盖 fan-module-*.sql 的业务表（QRTZ 除外）
shopt -s nullglob
fan_files=("$SQLDIR"/fan-module-*.sql)
shopt -u nullglob
[[ "${#fan_files[@]}" -gt 0 ]] || fail "缺少 fan-module-*.sql"
drop_file="$SQLDIR/$SQL_DROP_FILE"
[[ -f "$drop_file" ]] || fail "缺少 $SQL_DROP_FILE"
tables="$(LC_ALL=C sed -nE 's/^[[:space:]]*CREATE TABLE[[:space:]]+(IF NOT EXISTS[[:space:]]+)?`([^`]+)`.*/\2/p' "${fan_files[@]}" | LC_ALL=C sort -u)" \
  || fail "解析 fan-module-*.sql 失败"
[[ -n "$tables" ]] || fail "fan-module-*.sql 未发现业务表"
missing_drop=""
while IFS= read -r t; do
  [[ -n "$t" ]] || continue
  [[ "$t" == QRTZ_* ]] && continue
  if ! grep -Eq "^[[:space:]]*(--[[:space:]]*|/\*[[:space:]]*)DROP TABLE IF EXISTS[[:space:]]+\`${t}\`" "$drop_file"; then
    missing_drop="$missing_drop $t"
  fi
done <<< "$tables"
[[ -z "$missing_drop" ]] || fail "$SQL_DROP_FILE 缺少注释态 DROP TABLE IF EXISTS:$missing_drop"

# 6) QRTZ 表齐全
qrtz_missing=""
for t in "${QRTZ_TABLES[@]}"; do
  c="$(db_scalar "SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=$(sql_str "$TMPDB") AND TABLE_NAME=$(sql_str "$t")")" \
    || fail "查询 QRTZ 表失败: $t"
  [[ "$(trim "$c")" == "1" ]] || qrtz_missing="$qrtz_missing $t"
done
[[ -z "$qrtz_missing" ]] || fail "缺少 QRTZ 表:$qrtz_missing"

# 7) 编码：UTF-8、无 U+FFFD；infra_file_config.config 为合法 JSON
shopt -s nullglob
enc_files=("$SQLDIR"/fan-module-*.sql)
shopt -u nullglob
for f in "${SQL_IMPORT_FILES[@]}"; do
  [[ "$f" == "quartz.sql" ]] && enc_files+=("$SQLDIR/$f")
done
enc_files+=("$SQLDIR/$SQL_DROP_FILE")
for f in "${enc_files[@]}"; do
  [[ -f "$f" ]] || fail "编码检查文件不存在: $f"
  if [[ -s "$f" ]]; then
    charset="$(file -I "$f" 2>/dev/null | tr 'A-Z' 'a-z' || true)"
    case "$charset" in
      *charset=utf-8*|*charset=us-ascii*) ;;
      *) fail "encoding: $f 不是 UTF-8（${charset}）" ;;
    esac
  fi
  if grep -q $'\xef\xbf\xbd' "$f"; then
    fail "encoding: $f 含 U+FFFD"
  fi
done

file_config_exists="$(db_scalar "SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=$(sql_str "$TMPDB") AND TABLE_NAME='infra_file_config'")" \
  || fail "查询 infra_file_config 失败"
if [[ "$(trim "$file_config_exists")" == "1" ]]; then
  bad_json="$(db_scalar "SELECT COUNT(*) FROM infra_file_config WHERE config IS NOT NULL AND JSON_VALID(config) = 0")" \
    || fail "校验 infra_file_config.config 失败"
  [[ "$(trim "$bad_json")" == "0" ]] || fail "infra_file_config.config 非法 JSON: $(trim "$bad_json") 行"
fi
info "编码/JSON 检查通过"

# 8) 邮件 API（默认必需；显式 --skip-mail 才跳过）
if [[ "$SKIP_MAIL" -eq 1 ]]; then
  echo "SKIP mail API (explicit --skip-mail)"
elif [[ -n "${SMOKE_PASSWORD:-}" ]]; then
  command -v curl >/dev/null 2>&1 || fail "SMOKE_PASSWORD 已设置但缺少 curl"
  command -v jq >/dev/null 2>&1 || fail "SMOKE_PASSWORD 已设置但缺少 jq"
  BASE_URL="${BASE_URL:-http://127.0.0.1:48080}"
  TENANT_ID="${TENANT_ID:-1}"
  USERNAME="${USERNAME:-admin}"
  login_body="$(jq -nc --arg u "$USERNAME" --arg p "$SMOKE_PASSWORD" '{username:$u,password:$p}')"
  login="$(printf '%s' "$login_body" | curl -sS -X POST "$BASE_URL/admin-api/system/auth/login" \
    -H 'Content-Type: application/json' -H "tenant-id: $TENANT_ID" -d @-)" \
    || fail "mail API login 请求失败"
  token="$(printf '%s' "$login" | jq -r '.data.accessToken // empty')"
  [[ -n "$token" ]] || fail "mail API login 失败: accessToken 缺失"
  mail_count=0
  for p in \
    "/admin-api/system/mail-account/simple-list" \
    "/admin-api/system/mail-template/page?pageNo=1&pageSize=10" \
    "/admin-api/system/mail-log/page?pageNo=1&pageSize=10"; do
    body="$(curl -sS -H "Authorization: Bearer $token" -H "tenant-id: $TENANT_ID" "$BASE_URL$p")" \
      || fail "mail API 请求失败: $p"
    code="$(printf '%s' "$body" | jq -r '.code // "null"')"
    [[ "$code" == "0" ]] || fail "mail API $p code=$code"
    mail_count=$((mail_count + 1))
  done
  info "mail API ${mail_count}/3 PASS"
fi

# 9) git status：只允许 fan SQL 与 README
git_path_allowed() {
  case "$1" in
    sql/mysql/fan-*.sql|sql/mysql/quartz.sql|sql/mysql/README.md) return 0 ;;
    *) return 1 ;;
  esac
}

if [[ "$SKIP_GIT" -eq 0 ]]; then
  SUB="$WORKSPACE/yudao-boot-mini"
  if git -C "$SUB" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    status_out="$(git -C "$SUB" status --porcelain=v1)" || fail "git status 失败: $SUB"
    while IFS= read -r line; do
      [[ -n "$line" ]] || continue
      path="${line:3}"
      case "$path" in
        *" -> "*)
          old_path="${path%% -> *}"
          new_path="${path##* -> }"
          git_path_allowed "$old_path" || fail "git status: unexpected path outside fan SQL: $old_path"
          git_path_allowed "$new_path" || fail "git status: unexpected path outside fan SQL: $new_path"
          ;;
        *)
          path="${path#\"}"; path="${path%\"}"
          git_path_allowed "$path" || fail "git status: unexpected path outside fan SQL: $path"
          ;;
      esac
    done <<< "$status_out"
  else
    echo "SKIP git status (not a git repo: $SUB)"
  fi
fi

# 10) 成功：清理临时库
drop_db "$TMPDB" || fail "清理临时库失败: $TMPDB"
TMPDB_DROPPED=1
echo "TEMP CHECK DB DROPPED: $TMPDB"
TMPDB=""
echo "SQL GATE PASSED"
