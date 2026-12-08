#!/usr/bin/env bash
# SQL 门禁检查：报告决策、临时库 schema、种子、drop 覆盖、QRTZ、编码、清理。
#
# 依赖本机 docker 容器 mysql8；凭据只从 MYSQL_PWD 读取（不写默认口令）。
set -euo pipefail

SKILL="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(mktemp -d)"
MYSQL_CONTAINER="${MYSQL_CONTAINER:-mysql8}"
MYSQL_USER="${MYSQL_USER:-root}"

# 避免宿主环境把可选邮件检查/后端地址带进本测试。
unset SMOKE_PASSWORD BASE_URL TENANT_ID USERNAME

[[ -n "${MYSQL_PWD:-}" ]] || { echo "FAIL MYSQL_PWD required（测试不写默认口令）" >&2; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "FAIL missing command: docker" >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "FAIL missing command: python3" >&2; exit 1; }
running="$(docker inspect -f '{{.State.Running}}' "$MYSQL_CONTAINER" 2>/dev/null || true)"
[[ "$running" == "true" ]] || { echo "FAIL MySQL 容器未运行: $MYSQL_CONTAINER" >&2; exit 1; }

die() { echo "FAIL $*" >&2; exit 1; }
pass() { echo "PASS $*"; }

# 密码只以变量名进 docker exec 的 argv，从客户端环境继承。
mysql_query() {
  MYSQL_PWD="$MYSQL_PWD" docker exec -i -e MYSQL_PWD "$MYSQL_CONTAINER" \
    mysql --default-character-set=utf8mb4 -u"$MYSQL_USER" "$@" </dev/null
}
mysql_import() {
  MYSQL_PWD="$MYSQL_PWD" docker exec -i -e MYSQL_PWD "$MYSQL_CONTAINER" \
    mysql --default-character-set=utf8mb4 -u"$MYSQL_USER" "$@"
}
mysql_root() { mysql_query "$@"; }

TARGETS=()
cleanup() {
  local rc=$? db
  if [[ "${#TARGETS[@]}" -gt 0 ]]; then
    for db in "${TARGETS[@]}"; do
      mysql_root -e "DROP DATABASE IF EXISTS \`$db\`;" >/dev/null 2>&1 || true
    done
  fi
  if [[ "$rc" -eq 0 ]]; then
    rm -rf "$ROOT"
  else
    echo "logs kept: $ROOT" >&2
  fi
}
trap cleanup EXIT

# 门禁脚本里的常量块是唯一来源。
eval "$(sed -n '/^# >>> sql-gate constants$/,/^# <<< sql-gate constants$/p' "$SKILL/scripts/sql-gate.sh")"
[[ "${#QRTZ_TABLES[@]}" -eq 11 ]] || die "shared constants: QRTZ_TABLES != 11"
[[ "${#SQL_IMPORT_FILES[@]}" -eq 3 ]] || die "shared constants: SQL_IMPORT_FILES != 3"
[[ -n "${SQL_DROP_FILE:-}" ]] || die "shared constants: SQL_DROP_FILE empty"

REAL_DOCKER="$(command -v docker)"
mkdir -p "$ROOT/bin"
cat > "$ROOT/bin/docker" <<EOF
#!/usr/bin/env bash
printf '%s\n' "\$*" >> "\${DOCKER_ARGV_LOG:?}"
exec "$REAL_DOCKER" "\$@"
EOF
chmod +x "$ROOT/bin/docker"

fill_quartz() {
  local ws="$1" skip="${2:-}" t sql
  sql="$ws/yudao-boot-mini/sql/mysql/quartz.sql"
  : > "$sql"
  for t in "${QRTZ_TABLES[@]}"; do
    [[ -n "$skip" && "$t" == "$skip" ]] && continue
    printf 'CREATE TABLE `%s` (\n  `SCHED_NAME` varchar(120) NOT NULL,\n  PRIMARY KEY (`SCHED_NAME`)\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;\n\n' "$t" >> "$sql"
  done
}

new_ws() {
  local name="$1"
  local ws="$ROOT/$name"
  bash "$SKILL/tests/sql-fixture.sh" "$ws" >/dev/null
  fill_quartz "$ws"
  printf '%s\n' "$ws"
}

TARGET_DB=""
make_target() {
  local name="$1" ws="$2" f
  TARGET_DB="fan_sql_target_$$_$name"
  mysql_root -e "DROP DATABASE IF EXISTS \`$TARGET_DB\`; CREATE DATABASE \`$TARGET_DB\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;" \
    || die "create target $TARGET_DB"
  for f in "${SQL_IMPORT_FILES[@]}"; do
    [[ -f "$ws/yudao-boot-mini/sql/mysql/$f" ]] || die "missing import file $f"
    mysql_import "$TARGET_DB" < "$ws/yudao-boot-mini/sql/mysql/$f" \
      || die "import target $TARGET_DB/$f"
  done
  TARGETS+=("$TARGET_DB")
}

# 生成真实报告，再按用例改写 meta / 决策 TSV / 确认块 / baseline / 例外。
# baseline 必须非空（gate 拒绝空块），所以每个用例都按当前决策重写一条。
gen_report() {
  local ws="$1" mode="$2" report
  report="$ws/.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md"
  rm -f "$report"
  python3 "$SKILL/scripts/sql-diff.py" --workspace "$ws" --version v2026.12 >/dev/null 2>&1 \
    || die "sql-diff failed for $ws"
  python3 - "$report" "$mode" "$ws" <<'PY'
import re
import sys
from pathlib import Path

path, mode, ws = sys.argv[1], sys.argv[2], sys.argv[3]
rows = {
    "empty": [],
    "no-diff": [],
    "pending": ["S-01\tcolumn:demo_mail.timeout\t待确认\t-"],
    "bad-tsv": ["S-01\tcolumn:demo_mail.timeout\t补"],
    "bad-decision": ["S-01\tcolumn:demo_mail.timeout\t先放着\t-"],
    "missing-object": ["S-01\tcolumn:demo_mail.no_such_col\t补\t-"],
    "add": ["S-01\tcolumn:demo_mail.timeout\t补\t-"],
    "row": ["S-01\trow:demo_mail#id=1\t补\t-"],
    "row-expected": ["S-01\trow:demo_mail#id=1\t补\tremark=upstream seed"],
    "row-bit-expected": ["S-01\trow:demo_mail#id=1\t补\tvisible=b'1'"],
    "row-encoded-expected": ["S-01\trow:demo_mail#id=1\t补\tprobe=A%26B&note=A%3B%20B&pct=100%25"],
    "row-encoded-expected-bad": ["S-01\trow:demo_mail#id=1\t补\tprobe=A%26B&note=wrong&pct=100%25"],
    "row-menu-chain-ok": ["S-01\trow:system_menu#type=2&parent_chain=系统管理/父A&name=同名&path=child&permission=\"\"\t补\t-"],
    "row-menu-chain-bad": ["S-01\trow:system_menu#type=2&parent_chain=系统管理/父C&name=同名&path=child&permission=\"\"\t补\t-"],
    "row-menu-chain-cycle": ["S-01\trow:system_menu#type=2&parent_chain=循环乙/循环甲&name=循环甲&path=cycle&permission=\"\"\t补\t-"],
    "row-menu-chain-deep": [],
    "row-dept-chain-ok": ["S-01\trow:system_dept#name=同名&parent_chain=总部/父A\t补\t-"],
    "row-dept-chain-bad": ["S-01\trow:system_dept#name=同名&parent_chain=总部/父C\t补\t-"],
    "row-expected-bad": ["S-01\trow:demo_mail#id=1\t补\tremark=no-such"],
    "comment": ["S-01\tcomment:demo_mail\t补\tcomment=演示邮件"],
    "backslash-row": ["S-01\trow:demo_mail#id=1&remark=C:\\x41\\temp\t补\t-"],
    "multi-pending": [
        "S-01\tcolumn:demo_mail.remark\t补\t-",
        "S-02\tcolumn:demo_mail.timeout\t待确认\t-",
    ],
    "multi-missing": [
        "S-01\tcolumn:demo_mail.remark\t补\t-",
        "S-02\tcolumn:demo_mail.no_such_col\t补\t-",
    ],
    "multi-add": [
        "S-01\tcolumn:demo_mail.remark\t补\t-",
        "S-02\tcolumn:demo_mail.parent_id\t补\t-",
    ],
}
if mode == "row-menu-chain-deep":
    chain = "/".join("层{:02d}".format(index) for index in range(22))
    rows[mode] = [
        "S-01\trow:system_menu#type=2&parent_chain={}&name=深层&path=deep&permission=\"\"\t补\t-".format(
            chain
        )
    ]
if mode not in rows:
    raise SystemExit("unknown mode: " + mode)

text = Path(path).read_text(encoding="utf-8")
if mode != "pending":
    block = "\n".join(rows[mode])
    text, count = re.subn(
        r"(<!-- sql-decisions:start -->\n```tsv\n).*?(\n?```\n<!-- sql-decisions:end -->)",
        lambda m: m.group(1) + block + ("\n" if block else "") + "```\n<!-- sql-decisions:end -->",
        text,
        flags=re.S,
    )
    if count != 1:
        raise SystemExit("sql-decisions block not found")
if mode == "no-diff":
    text = text.replace("no_diff: false", "no_diff: true")
else:
    text = text.replace("no_diff: true", "no_diff: false")

match = re.search(
    r"<!-- sql-decisions:start -->\n```tsv\n(.*?)\n?```\n<!-- sql-decisions:end -->",
    text,
    re.S,
)
if not match:
    raise SystemExit("sql-decisions block not found after rewrite")
current = [line for line in match.group(1).splitlines() if line.strip()]
ids = [line.split("\t")[0].strip() for line in current]
objects = [
    line.split("\t")[1].strip() for line in current if len(line.split("\t")) > 1
]

confirm_parts = []
if ids:
    confirm_parts.append(ids[0] if len(ids) == 1 else "{}..{}".format(ids[0], ids[-1]))
baseline_count = len(objects) if objects else 1
confirm_parts.append(
    "B-01" if baseline_count == 1 else "B-01..B-{:02d}".format(baseline_count)
)
confirm_id = ", ".join(confirm_parts)
confirmation = (
    "<!-- sql-confirmation:start -->\n"
    "确认人: 测试用户\n"
    "确认时间: 2026-12-06T00:00:00+08:00\n"
    "确认原话: 测试确认全部决策\n"
    "确认编号: {}\n"
    "<!-- sql-confirmation:end -->"
).format(confirm_id)
text = re.sub(
    r"<!-- sql-confirmation:start -->.*?<!-- sql-confirmation:end -->",
    confirmation,
    text,
    flags=re.S,
)

text = re.sub(
    r"## 例外\n(?:.|\n)*\Z",
    "## 例外\n\n- do_check: MANUAL\n- 查询输出: `SELECT 1`\n",
    text,
)

if current:
    table_lines = ["| 编号 | 对象 | 差异 | 分类 | 决策 |", "|---|---|---|---|---|"]
    for line in current:
        cols = line.split("\t")
        ident = cols[0].strip()
        obj = cols[1].strip() if len(cols) > 1 else ""
        decision = cols[2].strip() if len(cols) > 2 else ""
        table_lines.append(
            "| {} | `{}` | 测试差异 | 测试分类 | {} |".format(ident, obj, decision)
        )
    table = "\n".join(table_lines)
elif "no_diff: true" in text:
    table = "本次无差异（`no_diff: true`）。"
else:
    table = ""
text = re.sub(
    r"(## 逐条待确认\n\n).*?(\n\n## 确认)",
    lambda m: m.group(1) + table + m.group(2),
    text,
    flags=re.S,
)

Path(path).write_text(text, encoding="utf-8")

if objects:
    base_rows = [
        "B-{:02d}\t{}\t测试基线\tsince v2026.12".format(index, obj)
        for index, obj in enumerate(objects, 1)
    ]
else:
    base_rows = ["B-01\tcolumn:demo_mail.timeout\t测试基线\tsince v2026.12"]
baseline_text = (
    "# fan SQL 有意差异基线\n\n"
    "<!-- sql-baseline:start -->\n"
    "```tsv\n"
    + "\n".join(base_rows)
    + "\n```\n"
    "<!-- sql-baseline:end -->\n"
)
Path(
    ws, ".fan-skills/f-yudao-upstream-upgrade/sql/baseline.md"
).write_text(baseline_text, encoding="utf-8")
PY
  printf '%s\n' "$report"
}

CASE=0
GATE_LOG=""
GATE_RC=0
file_hash() { shasum -a 256 "$1" | awk '{print $1}'; }
run_gate() {
  local ws="$1" report="$2" target="$3"
  shift 3
  CASE=$((CASE + 1))
  GATE_LOG="$ROOT/gate-$CASE.log"
  GATE_RC=0
  bash "$SKILL/scripts/sql-gate.sh" --workspace "$ws" --report "$report" \
    --target-db "$target" --skip-mail "$@" >"$GATE_LOG" 2>&1 || GATE_RC=$?
}

run_gate_relative() {
  local ws="$1" report_rel="$2" target="$3"
  CASE=$((CASE + 1))
  GATE_LOG="$ROOT/gate-$CASE.log"
  GATE_RC=0
  ( cd "$ws" && bash "$SKILL/scripts/sql-gate.sh" --report "$report_rel" --target-db "$target" --skip-mail ) \
    >"$GATE_LOG" 2>&1 || GATE_RC=$?
}

run_gate_with_argv_log() {
  local ws="$1" report="$2" target="$3" log="$4"
  CASE=$((CASE + 1))
  GATE_LOG="$ROOT/gate-$CASE.log"
  GATE_RC=0
  : > "$log"
  PATH="$ROOT/bin:$PATH" DOCKER_ARGV_LOG="$log" \
    bash "$SKILL/scripts/sql-gate.sh" --workspace "$ws" --report "$report" \
    --target-db "$target" --skip-mail >"$GATE_LOG" 2>&1 || GATE_RC=$?
}

run_gate_no_mail_flag() {
  local ws="$1" report="$2" target="$3"
  CASE=$((CASE + 1))
  GATE_LOG="$ROOT/gate-$CASE.log"
  GATE_RC=0
  bash "$SKILL/scripts/sql-gate.sh" --workspace "$ws" --report "$report" \
    --target-db "$target" >"$GATE_LOG" 2>&1 || GATE_RC=$?
}

expect_fail() {
  local name="$1" pattern="$2"
  [[ "$GATE_RC" -eq 1 ]] || die "$name: exit=$GATE_RC, want 1 (log $GATE_LOG)"
  grep -q "$pattern" "$GATE_LOG" || die "$name: missing '$pattern' (log $GATE_LOG)"
  pass "$name"
}

expect_blocked() {
  local name="$1" pattern="$2"
  [[ "$GATE_RC" -eq 2 ]] || die "$name: exit=$GATE_RC, want 2 (log $GATE_LOG)"
  grep -q "$pattern" "$GATE_LOG" || die "$name: missing '$pattern' (log $GATE_LOG)"
  pass "$name"
}

check_no_temp_db() {
  local name="$1"
  if grep -q 'TEMP CHECK DB' "$GATE_LOG"; then
    die "$name: preflight failure must not create temp db (log $GATE_LOG)"
  fi
  pass "$name does not create temp db"
}

expect_pass() {
  local name="$1"
  [[ "$GATE_RC" -eq 0 ]] || die "$name: exit=$GATE_RC, want 0 (log $GATE_LOG)"
  grep -q 'SQL GATE PASSED' "$GATE_LOG" || die "$name: missing SQL GATE PASSED (log $GATE_LOG)"
  pass "$name"
}

assert_decision_count() {
  local want="$1"
  grep -F "[sql-gate] 决策行: $want" "$GATE_LOG" >/dev/null \
    || die "decision count != $want (log $GATE_LOG)"
  pass "decision rows = $want"
}

kept_db() {
  sed -n 's/^TEMP CHECK DB KEPT: \([A-Za-z0-9_]*\)$/\1/p' "$GATE_LOG" | tail -1
}

db_exists() {
  local c
  c="$(mysql_root -N -B -e "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='$1'" | tr -d '[:space:]')"
  [[ "$c" == "1" ]]
}

# 失败保留临时库名；验证后立即删掉，避免测试残留。
check_kept_and_drop() {
  local name="$1" kept
  kept="$(kept_db)"
  [[ -n "$kept" ]] || die "$name: missing TEMP CHECK DB KEPT (log $GATE_LOG)"
  [[ "$kept" == fan_sql_check_* ]] || die "$name: bad kept db name: $kept"
  db_exists "$kept" || die "$name: kept db does not exist: $kept"
  mysql_root -e "DROP DATABASE IF EXISTS \`$kept\`;" >/dev/null 2>&1 || true
  pass "$name keeps temp db ($kept)"
}

check_dropped() {
  local name="$1" created dropped
  created="$(sed -n 's/^TEMP CHECK DB: \([A-Za-z0-9_]*\)$/\1/p' "$GATE_LOG" | tail -1)"
  dropped="$(sed -n 's/^TEMP CHECK DB DROPPED: \([A-Za-z0-9_]*\)$/\1/p' "$GATE_LOG" | tail -1)"
  [[ -n "$created" && -n "$dropped" && "$created" == "$dropped" ]] \
    || die "$name: created='$created' dropped='$dropped'"
  if db_exists "$dropped"; then die "$name: temp db still exists: $dropped"; fi
  pass "$name drops temp db ($dropped)"
}

assert_argv_log_clean() {
  local log="$1"
  [[ -s "$log" ]] || die "docker argv log missing: $log"
  if grep -F "MYSQL_PWD=$MYSQL_PWD" "$log" >/dev/null 2>&1; then
    die "docker argv contains MYSQL_PWD value"
  fi
  grep -F -- '-e MYSQL_PWD' "$log" >/dev/null \
    || die "docker exec does not pass -e MYSQL_PWD by name"
  pass "docker argv contains no MYSQL_PWD value"
}

assert_ps_clean() {
  local hits
  command -v ps >/dev/null 2>&1 || return 0
  # 只看 docker 进程的 argv；调用方父 shell 的 env 赋值不属于泄漏。
  hits="$(ps -eo args= 2>/dev/null | grep -E '(^|[[:space:]/])docker[[:space:]]' | grep -F "MYSQL_PWD=$MYSQL_PWD" || true)"
  [[ -z "$hits" ]] || die "ps shows MYSQL_PWD in docker argv: $hits"
  pass "ps shows no MYSQL_PWD in docker argv"
}

# 1) 未设置 MYSQL_PWD 直接失败
WS_PW="$(new_ws no-password)"
REPORT_PW="$(gen_report "$WS_PW" pending)"
make_target no-password "$WS_PW"
CASE=$((CASE + 1))
GATE_LOG="$ROOT/gate-$CASE.log"
GATE_RC=0
env -u MYSQL_PWD bash "$SKILL/scripts/sql-gate.sh" --workspace "$WS_PW" \
  --report "$REPORT_PW" --target-db "$TARGET_DB" --skip-mail >"$GATE_LOG" 2>&1 || GATE_RC=$?
expect_fail 'missing MYSQL_PWD rejected' 'MYSQL_PWD'

# 2) 待确认决策必须失败，并保留临时库
WS_PENDING="$(new_ws pending)"
REPORT_PENDING="$(gen_report "$WS_PENDING" pending)"
make_target pending "$WS_PENDING"
run_gate "$WS_PENDING" "$REPORT_PENDING" "$TARGET_DB"
expect_fail 'pending decision rejected' 'pending decision'
assert_decision_count 1
check_kept_and_drop 'pending decision'

# 3) no_diff=false 但决策为空必须失败
WS_EMPTY="$(new_ws empty-decisions)"
REPORT_EMPTY="$(gen_report "$WS_EMPTY" empty)"
make_target empty-decisions "$WS_EMPTY"
run_gate "$WS_EMPTY" "$REPORT_EMPTY" "$TARGET_DB"
expect_fail 'empty decision TSV rejected' 'decision TSV is empty'
assert_decision_count 0
check_kept_and_drop 'empty decision TSV'

# 4) 坏 TSV（3 列）必须失败
WS_BADTSV="$(new_ws bad-tsv)"
REPORT_BADTSV="$(gen_report "$WS_BADTSV" bad-tsv)"
make_target bad-tsv "$WS_BADTSV"
run_gate "$WS_BADTSV" "$REPORT_BADTSV" "$TARGET_DB"
expect_fail '3-column decision TSV rejected' '4 列'
assert_decision_count 1
check_kept_and_drop '3-column decision TSV'

# 5) 非法决策 / 补对象不存在必须失败
WS_BADDEC="$(new_ws bad-decision)"
REPORT_BADDEC="$(gen_report "$WS_BADDEC" bad-decision)"
make_target bad-decision "$WS_BADDEC"
run_gate "$WS_BADDEC" "$REPORT_BADDEC" "$TARGET_DB"
expect_fail 'invalid decision rejected' 'invalid decision'
assert_decision_count 1
check_kept_and_drop 'invalid decision'

WS_MISSOBJ="$(new_ws missing-object)"
REPORT_MISSOBJ="$(gen_report "$WS_MISSOBJ" missing-object)"
make_target missing-object "$WS_MISSOBJ"
run_gate "$WS_MISSOBJ" "$REPORT_MISSOBJ" "$TARGET_DB"
expect_fail 'missing 补 object rejected' 'decision object not found'
assert_decision_count 1
check_kept_and_drop 'missing 补 object'

# 6) 多行决策：不能只检查第一行；第二行待确认/缺失对象都必须失败
WS_MULTI_PENDING="$(new_ws multi-pending)"
REPORT_MULTI_PENDING="$(gen_report "$WS_MULTI_PENDING" multi-pending)"
make_target multi-pending "$WS_MULTI_PENDING"
run_gate "$WS_MULTI_PENDING" "$REPORT_MULTI_PENDING" "$TARGET_DB"
expect_fail 'multi-row pending decision rejected' 'pending decision'
assert_decision_count 2
check_kept_and_drop 'multi-row pending decision'

WS_MULTI_MISSING="$(new_ws multi-missing)"
REPORT_MULTI_MISSING="$(gen_report "$WS_MULTI_MISSING" multi-missing)"
make_target multi-missing "$WS_MULTI_MISSING"
run_gate "$WS_MULTI_MISSING" "$REPORT_MULTI_MISSING" "$TARGET_DB"
expect_fail 'multi-row missing object rejected' 'decision object not found'
assert_decision_count 2
check_kept_and_drop 'multi-row missing object'

# 7) 目标库多一列 -> schema diff 失败
WS_SCHEMA="$(new_ws schema-extra-column)"
REPORT_SCHEMA="$(gen_report "$WS_SCHEMA" no-diff)"
make_target schema-extra-column "$WS_SCHEMA"
mysql_root "$TARGET_DB" -e 'ALTER TABLE `demo_mail` ADD COLUMN `extra_probe` int NULL;' \
  || die 'alter target extra column'
run_gate "$WS_SCHEMA" "$REPORT_SCHEMA" "$TARGET_DB"
expect_fail 'target extra column rejected' 'schema diff'
check_kept_and_drop 'target extra column'

# 8) no_diff=true + 空决策 -> 成功，且临时库被清理
WS_OK="$(new_ws no-diff-ok)"
REPORT_OK="$(gen_report "$WS_OK" no-diff)"
make_target no-diff-ok "$WS_OK"
run_gate "$WS_OK" "$REPORT_OK" "$TARGET_DB"
expect_pass 'no_diff true with empty decisions'
assert_decision_count 0
grep -q 'SKIP mail API (explicit --skip-mail)' "$GATE_LOG" \
  || die 'no_diff true: missing explicit mail API SKIP'
check_dropped 'no_diff true with empty decisions'

grep -q 'baseline reverse check skipped: no_diff=true' "$GATE_LOG" \
  || die 'no_diff true: missing baseline reverse skip message'
grep -q '历史基线例外；baseline ID 仍确认' "$GATE_LOG" \
  || die 'no_diff true: missing baseline id confirmation message'
pass 'no_diff true keeps baseline id confirmation'

# 8b) no_diff=true 仍要求确认编号覆盖 baseline B-xx
WS_NODIFF_CONF="$(new_ws no-diff-confirmation)"
REPORT_NODIFF_CONF="$(gen_report "$WS_NODIFF_CONF" no-diff)"
make_target no-diff-confirmation "$WS_NODIFF_CONF"
python3 - "$REPORT_NODIFF_CONF" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = "确认编号: B-01"
new = "确认编号: S-01"
if old not in text:
    raise SystemExit("confirmation ids not found")
path.write_text(text.replace(old, new), encoding="utf-8")
PY
run_gate "$WS_NODIFF_CONF" "$REPORT_NODIFF_CONF" "$TARGET_DB"
expect_fail 'no_diff confirmation must cover baseline' 'confirmation ids do not cover baseline'
check_no_temp_db 'no_diff confirmation covers baseline'

# 9) 补对象存在 -> 成功
WS_ADD="$(new_ws add-object-ok)"
REPORT_ADD="$(gen_report "$WS_ADD" add)"
cat >> "$WS_ADD/yudao-boot-mini/sql/mysql/fan-module-system.sql" <<'SQL'

ALTER TABLE `demo_mail` ADD COLUMN `timeout` int NOT NULL DEFAULT 0 COMMENT 'SMTP读取超时，毫秒，0表示不限制' AFTER `id`;
SQL
make_target add-object-ok "$WS_ADD"
run_gate "$WS_ADD" "$REPORT_ADD" "$TARGET_DB"
expect_pass 'existing 补 object accepted'
assert_decision_count 1
check_dropped 'existing 补 object'

# 10) 种子 row: 自然键存在 -> 成功
WS_ROW="$(new_ws seed-row-ok)"
REPORT_ROW="$(gen_report "$WS_ROW" row)"
make_target seed-row-ok "$WS_ROW"
run_gate "$WS_ROW" "$REPORT_ROW" "$TARGET_DB"
expect_pass 'existing seed row accepted'
assert_decision_count 1
check_dropped 'existing seed row'

# 11) 第 4 列期望值：row 的 field=value 与 comment 的 comment=...
WS_ROW_EXPECT="$(new_ws row-expected-ok)"
REPORT_ROW_EXPECT="$(gen_report "$WS_ROW_EXPECT" row-expected)"
make_target row-expected-ok "$WS_ROW_EXPECT"
run_gate "$WS_ROW_EXPECT" "$REPORT_ROW_EXPECT" "$TARGET_DB"
expect_pass 'row expected value accepted'
check_dropped 'row expected value'

WS_ROW_EXPECT_BAD="$(new_ws row-expected-bad)"
REPORT_ROW_EXPECT_BAD="$(gen_report "$WS_ROW_EXPECT_BAD" row-expected-bad)"
make_target row-expected-bad "$WS_ROW_EXPECT_BAD"
run_gate "$WS_ROW_EXPECT_BAD" "$REPORT_ROW_EXPECT_BAD" "$TARGET_DB"
expect_fail 'row expected mismatch rejected' 'decision object not found'
check_kept_and_drop 'row expected mismatch'

WS_COMMENT="$(new_ws comment-expected-ok)"
REPORT_COMMENT="$(gen_report "$WS_COMMENT" comment)"
make_target comment-expected-ok "$WS_COMMENT"
run_gate "$WS_COMMENT" "$REPORT_COMMENT" "$TARGET_DB"
expect_pass 'comment expected value accepted'
check_dropped 'comment expected value'

# 12) 反斜杠不按转义解码（C:\x41\temp 必须能命中）
WS_BS="$(new_ws backslash-row)"
python3 - "$WS_BS/yudao-boot-mini/sql/mysql/fan-module-system.sql" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
needle = "VALUES (1, 'upstream seed', 99, '2020-01-01 00:00:00');"
replacement = "VALUES (1, 'C:\\\\x41\\\\temp', 99, '2020-01-01 00:00:00');"
if needle not in text:
    raise SystemExit("seed row not found")
path.write_text(text.replace(needle, replacement), encoding="utf-8")
PY
REPORT_BS="$(gen_report "$WS_BS" backslash-row)"
make_target backslash-row "$WS_BS"
run_gate "$WS_BS" "$REPORT_BS" "$TARGET_DB"
expect_pass 'backslash row key accepted'
check_dropped 'backslash row key'

# 12b) bit 列期望值：visible=b'1' 必须按 bit 字面量比较
WS_BIT="$(new_ws row-bit-expected)"
python3 - "$WS_BIT/yudao-boot-mini/sql/mysql/ruoyi-vue-pro.sql" \
         "$WS_BIT/yudao-boot-mini/sql/mysql/fan-module-system.sql" <<'PY'
import pathlib
import sys

up, fan = (pathlib.Path(p) for p in sys.argv[1:3])
for path in (up, fan):
    text = path.read_text(encoding="utf-8")
    needle = "  `remark` varchar(64) NULL COMMENT '备注',"
    if needle not in text:
        raise SystemExit("remark column not found: " + str(path))
    text = text.replace(
        needle,
        needle + "\n  `visible` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可见',",
        1,
    )
    path.write_text(text, encoding="utf-8")
text = up.read_text(encoding="utf-8")
old = "VALUES (1, 0, 'upstream seed', 0, NULL);"
if old not in text:
    raise SystemExit("upstream insert not found")
up.write_text(
    text.replace(
        "(`id`, `timeout`, `remark`, `parent_id`, `deleted_time`)",
        "(`id`, `timeout`, `remark`, `visible`, `parent_id`, `deleted_time`)",
        1,
    ).replace(old, "VALUES (1, 0, 'upstream seed', b'1', 0, NULL);", 1),
    encoding="utf-8",
)
text = fan.read_text(encoding="utf-8")
old = "VALUES (1, 'upstream seed', 99, '2020-01-01 00:00:00');"
if old not in text:
    raise SystemExit("fan insert not found")
fan.write_text(
    text.replace(
        "(`id`, `remark`, `parent_id`, `deleted_time`)",
        "(`id`, `remark`, `visible`, `parent_id`, `deleted_time`)",
        1,
    ).replace(old, "VALUES (1, 'upstream seed', b'1', 99, '2020-01-01 00:00:00');", 1),
    encoding="utf-8",
)
PY
REPORT_BIT="$(gen_report "$WS_BIT" row-bit-expected)"
make_target row-bit-expected "$WS_BIT"
run_gate "$WS_BIT" "$REPORT_BIT" "$TARGET_DB"
expect_pass 'bit literal expected value accepted'
check_dropped 'bit literal expected value'

# 13) CRLF 报告 -> 解析前统一换行
WS_CRLF="$(new_ws crlf-report)"
REPORT_CRLF="$(gen_report "$WS_CRLF" no-diff)"
python3 - "$REPORT_CRLF" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = path.read_bytes().replace(b"\r\n", b"\n")
path.write_bytes(data.replace(b"\n", b"\r\n"))
PY
make_target crlf-report "$WS_CRLF"
run_gate "$WS_CRLF" "$REPORT_CRLF" "$TARGET_DB"
expect_pass 'CRLF report accepted'
check_dropped 'CRLF report'

# 14) 相对 --report：cwd=workspace
WS_REL="$(new_ws relative-report)"
REPORT_REL="$(gen_report "$WS_REL" no-diff)"
make_target relative-report "$WS_REL"
run_gate_relative "$WS_REL" ".fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md" "$TARGET_DB"
expect_pass 'relative --report from workspace cwd'
check_dropped 'relative --report'

# 15) 密码不进 docker argv
WS_ARGV="$(new_ws docker-argv)"
REPORT_ARGV="$(gen_report "$WS_ARGV" no-diff)"
make_target docker-argv "$WS_ARGV"
ARGV_LOG="$ROOT/docker-argv.log"
run_gate_with_argv_log "$WS_ARGV" "$REPORT_ARGV" "$TARGET_DB" "$ARGV_LOG"
expect_pass 'docker argv run'
assert_argv_log_clean "$ARGV_LOG"
assert_ps_clean
check_dropped 'docker argv run'

# 16) 缺 fan-drop.sql 行 -> 失败
WS_DROP="$(new_ws missing-drop)"
REPORT_DROP="$(gen_report "$WS_DROP" no-diff)"
: > "$WS_DROP/yudao-boot-mini/sql/mysql/$SQL_DROP_FILE"
make_target missing-drop "$WS_DROP"
run_gate "$WS_DROP" "$REPORT_DROP" "$TARGET_DB"
expect_fail 'missing fan-drop line rejected' "$SQL_DROP_FILE"
check_kept_and_drop 'missing fan-drop line'

# 17) 缺 QRTZ 表 -> 失败（目标库同步缺少，确保 schema 先通过）
WS_QRTZ="$(new_ws missing-qrtz)"
fill_quartz "$WS_QRTZ" QRTZ_LOCKS
REPORT_QRTZ="$(gen_report "$WS_QRTZ" no-diff)"
make_target missing-qrtz "$WS_QRTZ"
run_gate "$WS_QRTZ" "$REPORT_QRTZ" "$TARGET_DB"
expect_fail 'missing QRTZ table rejected' 'QRTZ'
check_kept_and_drop 'missing QRTZ table'

# 18) U+FFFD -> 失败
WS_FFFD="$(new_ws u-fffd)"
printf '\n-- \xef\xbf\xbd\n' >> "$WS_FFFD/yudao-boot-mini/sql/mysql/fan-module-system.sql"
REPORT_FFFD="$(gen_report "$WS_FFFD" no-diff)"
make_target u-fffd "$WS_FFFD"
run_gate "$WS_FFFD" "$REPORT_FFFD" "$TARGET_DB"
expect_fail 'U+FFFD rejected' 'U+FFFD'
check_kept_and_drop 'U+FFFD'

# 19) 非 UTF-8 -> 失败
WS_GBK="$(new_ws non-utf8)"
printf -- '-- \xc4\xe3\n' > "$WS_GBK/yudao-boot-mini/sql/mysql/fan-module-extra.sql"
REPORT_GBK="$(gen_report "$WS_GBK" no-diff)"
make_target non-utf8 "$WS_GBK"
run_gate "$WS_GBK" "$REPORT_GBK" "$TARGET_DB"
expect_fail 'non-UTF-8 SQL rejected' 'encoding:'
check_kept_and_drop 'non-UTF-8 SQL'

# 20) git 白名单：只允许 fan-*.sql / quartz.sql / README.md
WS_GIT="$(new_ws git-whitelist)"
REPORT_GIT="$(gen_report "$WS_GIT" no-diff)"
make_target git-whitelist "$WS_GIT"
SUB="$WS_GIT/yudao-boot-mini"
git -C "$SUB" init -q
git -C "$SUB" add -A
git -C "$SUB" -c user.name=test -c user.email=test@example.com commit -qm init
run_gate "$WS_GIT" "$REPORT_GIT" "$TARGET_DB"
expect_pass 'git clean workspace accepted'
check_dropped 'git clean workspace'

printf '\n-- allowed fan sql change\n' >> "$SUB/sql/mysql/fan-drop.sql"
run_gate "$WS_GIT" "$REPORT_GIT" "$TARGET_DB"
expect_pass 'git allowed fan-*.sql change'
check_dropped 'git allowed fan-*.sql change'

printf '\n-- upstream snapshot change\n' >> "$SUB/sql/mysql/ruoyi-vue-pro.sql"
run_gate "$WS_GIT" "$REPORT_GIT" "$TARGET_DB"
expect_fail 'git upstream snapshot change rejected' 'ruoyi-vue-pro.sql'
check_kept_and_drop 'git upstream snapshot change'

git -C "$SUB" checkout -- sql/mysql/ruoyi-vue-pro.sql
printf 'CREATE TABLE `unrelated` (`id` int NOT NULL);\n' > "$SUB/sql/mysql/unrelated-new.sql"
run_gate "$WS_GIT" "$REPORT_GIT" "$TARGET_DB"
expect_fail 'git unrelated SQL rejected' 'unrelated-new.sql'
check_kept_and_drop 'git unrelated SQL'


# 21) 确认块为空 -> BLOCKED exit 2，不建临时库、不改报告
WS_CONF_EMPTY="$(new_ws confirmation-empty)"
REPORT_CONF_EMPTY="$(gen_report "$WS_CONF_EMPTY" no-diff)"
python3 - "$REPORT_CONF_EMPTY" <<'PY'
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
empty = (
    "<!-- sql-confirmation:start -->\n"
    "确认人: \n确认时间: \n确认原话: \n确认编号: \n"
    "<!-- sql-confirmation:end -->"
)
text = re.sub(
    r"<!-- sql-confirmation:start -->.*?<!-- sql-confirmation:end -->",
    empty,
    text,
    flags=re.S,
)
path.write_text(text, encoding="utf-8")
PY
BEFORE="$(file_hash "$REPORT_CONF_EMPTY")"
run_gate "$WS_CONF_EMPTY" "$REPORT_CONF_EMPTY" unused_confirmation_target
expect_blocked 'empty confirmation rejected' 'SQL GATE BLOCKED: confirmation incomplete'
check_no_temp_db 'empty confirmation'
[[ "$(file_hash "$REPORT_CONF_EMPTY")" == "$BEFORE" ]] || die 'confirmation failure wrote report'
pass 'confirmation failure does not write report'

# 22) 确认块缺确认人 -> BLOCKED exit 2
WS_CONF_NO_USER="$(new_ws confirmation-missing-user)"
REPORT_CONF_NO_USER="$(gen_report "$WS_CONF_NO_USER" no-diff)"
python3 - "$REPORT_CONF_NO_USER" <<'PY'
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = re.sub(r"^确认人:.*\n", "", text, flags=re.M)
path.write_text(text, encoding="utf-8")
PY
run_gate "$WS_CONF_NO_USER" "$REPORT_CONF_NO_USER" unused_confirmation_target
expect_blocked 'missing 确认人 rejected' 'SQL GATE BLOCKED: confirmation incomplete'
check_no_temp_db 'missing 确认人'

# 23) 确认编号不覆盖决策 -> FAIL exit 1
WS_CONF_ID="$(new_ws confirmation-id-mismatch)"
REPORT_CONF_ID="$(gen_report "$WS_CONF_ID" add)"
python3 - "$REPORT_CONF_ID" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8").replace("确认编号: S-01", "确认编号: S-02")
path.write_text(text, encoding="utf-8")
PY
run_gate "$WS_CONF_ID" "$REPORT_CONF_ID" unused_confirmation_target
expect_fail 'confirmation id mismatch rejected' 'confirmation ids do not cover decision: S-01'
check_no_temp_db 'confirmation id mismatch'

# 23b) 确认编号只覆盖决策、不覆盖 baseline B-xx -> FAIL exit 1
WS_CONF_BASE_ID="$(new_ws confirmation-baseline-mismatch)"
REPORT_CONF_BASE_ID="$(gen_report "$WS_CONF_BASE_ID" add)"
python3 - "$REPORT_CONF_BASE_ID" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8").replace(
    "确认编号: S-01, B-01", "确认编号: S-01"
)
path.write_text(text, encoding="utf-8")
PY
run_gate "$WS_CONF_BASE_ID" "$REPORT_CONF_BASE_ID" unused_confirmation_target
expect_fail 'confirmation missing baseline id rejected' 'confirmation ids do not cover baseline: B-01'
check_no_temp_db 'confirmation missing baseline id'

# 24) baseline 缺块 / 空块 / 坏列 / 重复编号
WS_BASELINE_MISSING="$(new_ws baseline-missing)"
REPORT_BASELINE_MISSING="$(gen_report "$WS_BASELINE_MISSING" no-diff)"
printf '# no baseline block\n' > "$WS_BASELINE_MISSING/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md"
run_gate "$WS_BASELINE_MISSING" "$REPORT_BASELINE_MISSING" unused_baseline_target
expect_fail 'baseline missing block rejected' 'baseline block missing or empty'
check_no_temp_db 'baseline missing block'

WS_BASELINE_EMPTY="$(new_ws baseline-empty)"
REPORT_BASELINE_EMPTY="$(gen_report "$WS_BASELINE_EMPTY" no-diff)"
cat > "$WS_BASELINE_EMPTY/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md" <<'MD'
<!-- sql-baseline:start -->
```tsv
```
<!-- sql-baseline:end -->
MD
run_gate "$WS_BASELINE_EMPTY" "$REPORT_BASELINE_EMPTY" unused_baseline_target
expect_fail 'baseline empty tsv rejected' 'baseline tsv is empty'
check_no_temp_db 'baseline empty tsv'

WS_BASELINE_COLS="$(new_ws baseline-columns)"
REPORT_BASELINE_COLS="$(gen_report "$WS_BASELINE_COLS" no-diff)"
cat > "$WS_BASELINE_COLS/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md" <<'MD'
<!-- sql-baseline:start -->
```tsv
B-01	column:demo_mail.timeout	原因
```
<!-- sql-baseline:end -->
MD
run_gate "$WS_BASELINE_COLS" "$REPORT_BASELINE_COLS" unused_baseline_target
expect_fail 'baseline 3 columns rejected' 'baseline TSV 不是 4 列'
check_no_temp_db 'baseline 3 columns'

WS_BASELINE_DUP="$(new_ws baseline-duplicate)"
REPORT_BASELINE_DUP="$(gen_report "$WS_BASELINE_DUP" no-diff)"
cat > "$WS_BASELINE_DUP/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md" <<'MD'
<!-- sql-baseline:start -->
```tsv
B-01	column:demo_mail.timeout	原因	since v2026.12
B-01	column:demo_mail.remark	原因	since v2026.12
```
<!-- sql-baseline:end -->
MD
run_gate "$WS_BASELINE_DUP" "$REPORT_BASELINE_DUP" unused_baseline_target
expect_fail 'baseline duplicate id rejected' 'baseline 编号重复: B-01'
check_no_temp_db 'baseline duplicate id'

# 25) 不补 没有 baseline 条目 -> FAIL；STALE baseline -> FAIL
WS_NOT_IN_BASE="$(new_ws not-in-baseline)"
REPORT_NOT_IN_BASE="$(gen_report "$WS_NOT_IN_BASE" add)"
python3 - "$REPORT_NOT_IN_BASE" "$WS_NOT_IN_BASE/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md" <<'PY'
import sys
from pathlib import Path

report, baseline = Path(sys.argv[1]), Path(sys.argv[2])
text = report.read_text(encoding="utf-8").replace(
    "S-01\tcolumn:demo_mail.timeout\t补\t-",
    "S-01\tcolumn:demo_mail.timeout\t不补\t-",
)
report.write_text(text, encoding="utf-8")
baseline.write_text(
    "<!-- sql-baseline:start -->\n```tsv\n"
    "B-01\tcolumn:demo_mail.remark\t测试基线\tsince v2026.12\n"
    "```\n<!-- sql-baseline:end -->\n",
    encoding="utf-8",
)
PY
make_target not-in-baseline "$WS_NOT_IN_BASE"
run_gate "$WS_NOT_IN_BASE" "$REPORT_NOT_IN_BASE" "$TARGET_DB"
expect_fail '不补 without baseline rejected' '不补 decision not in baseline'
check_kept_and_drop '不补 without baseline'

WS_STALE="$(new_ws stale-baseline)"
REPORT_STALE="$(gen_report "$WS_STALE" add)"
python3 - "$REPORT_STALE" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8").replace(
    "column:demo_mail.timeout", "column:demo_mail.remark"
).replace(
    "确认编号: S-01, B-01", "确认编号: S-01, B-01, B-99"
)
path.write_text(text, encoding="utf-8")
PY
cat > "$WS_STALE/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md" <<'MD'
<!-- sql-baseline:start -->
```tsv
B-01	column:demo_mail.remark	测试基线	since v2026.12
B-99	column:demo_mail.stale_probe	测试基线	since v2026.12
```
<!-- sql-baseline:end -->
MD
make_target stale-baseline "$WS_STALE"
run_gate "$WS_STALE" "$REPORT_STALE" "$TARGET_DB"
expect_fail 'baseline without diff rejected' 'STALE B-99'
check_kept_and_drop 'baseline without diff'

# 26) 不补 有 baseline 条目 -> pass；no_diff=true 允许额外 baseline
WS_NOT_IN_BASE_OK="$(new_ws not-in-baseline-ok)"
REPORT_NOT_IN_BASE_OK="$(gen_report "$WS_NOT_IN_BASE_OK" add)"
python3 - "$REPORT_NOT_IN_BASE_OK" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8").replace(
    "S-01\tcolumn:demo_mail.timeout\t补\t-",
    "S-01\tcolumn:demo_mail.timeout\t不补\t-",
)
path.write_text(text, encoding="utf-8")
PY
make_target not-in-baseline-ok "$WS_NOT_IN_BASE_OK"
run_gate "$WS_NOT_IN_BASE_OK" "$REPORT_NOT_IN_BASE_OK" "$TARGET_DB"
expect_pass '不补 with baseline accepted'
check_dropped '不补 with baseline'

WS_NO_DIFF_BASE="$(new_ws no-diff-extra-baseline)"
REPORT_NO_DIFF_BASE="$(gen_report "$WS_NO_DIFF_BASE" no-diff)"
python3 - "$REPORT_NO_DIFF_BASE" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8").replace(
    "确认编号: B-01", "确认编号: B-01, B-99"
)
path.write_text(text, encoding="utf-8")
PY
cat > "$WS_NO_DIFF_BASE/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md" <<'MD'
<!-- sql-baseline:start -->
```tsv
B-01	column:demo_mail.timeout	测试基线	since v2026.12
B-99	column:demo_mail.stale_probe	历史回填	since v2026.11
```
<!-- sql-baseline:end -->
MD
make_target no-diff-extra-baseline "$WS_NO_DIFF_BASE"
run_gate "$WS_NO_DIFF_BASE" "$REPORT_NO_DIFF_BASE" "$TARGET_DB"
expect_pass 'no_diff true allows extra baseline'
check_dropped 'no_diff true extra baseline'

# 26b) baseline 的 scope: 对象命中报告批量 key -> pass
WS_SCOPE_BASE="$(new_ws scope-baseline)"
REPORT_SCOPE_BASE="$(gen_report "$WS_SCOPE_BASE" add)"
python3 - "$REPORT_SCOPE_BASE" "$WS_SCOPE_BASE/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md" <<'PY'
import sys
from pathlib import Path

report, baseline = Path(sys.argv[1]), Path(sys.argv[2])
text = report.read_text(encoding="utf-8")
text = text.replace(
    "S-01\tcolumn:demo_mail.timeout\t补\t-",
    "S-01\tcolumn:demo_mail.timeout\t不补\t-",
    1,
)
text = text.replace(
    "## 批量基线命中\n\n",
    "## 批量基线命中\n\nscope:tables#table~=shared_input_facts  4 条\n",
    1,
)
text = text.replace(
    "确认编号: S-01, B-01", "确认编号: S-01, B-01, B-99", 1
)
report.write_text(text, encoding="utf-8")

base = baseline.read_text(encoding="utf-8")
needle = "B-01\tcolumn:demo_mail.timeout\t测试基线\tsince v2026.12\n"
if needle not in base:
    raise SystemExit("baseline B-01 not found")
base = base.replace(
    needle,
    needle + "B-99\tscope:tables#table~=shared_input_facts\t测试批量基线\tsince v2026.12\n",
    1,
)
baseline.write_text(base, encoding="utf-8")
PY
make_target scope-baseline "$WS_SCOPE_BASE"
run_gate "$WS_SCOPE_BASE" "$REPORT_SCOPE_BASE" "$TARGET_DB"
expect_pass 'scope baseline batch key accepted'
check_dropped 'scope baseline batch key'

# 27) 人读表编号集合与决策 TSV 不一致 -> FAIL
WS_TABLE_IDS="$(new_ws table-id-mismatch)"
REPORT_TABLE_IDS="$(gen_report "$WS_TABLE_IDS" add)"
python3 - "$REPORT_TABLE_IDS" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
needle = "## 确认\n"
row = "| S-99 | `column:demo_mail.timeout` | 测试差异 | 测试分类 | 补 |\n\n"
text = text.replace(needle, row + needle, 1)
path.write_text(text, encoding="utf-8")
PY
run_gate "$WS_TABLE_IDS" "$REPORT_TABLE_IDS" unused_table_target
expect_fail 'table/TSV id mismatch rejected' 'report table ids != decision TSV ids'
check_no_temp_db 'table/TSV id mismatch'

# 28) do_check：FAIL / MANUAL 缺查询输出 / PASS
WS_DO_FAIL="$(new_ws do-check-fail)"
REPORT_DO_FAIL="$(gen_report "$WS_DO_FAIL" no-diff)"
python3 - "$REPORT_DO_FAIL" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8").replace("do_check: MANUAL", "do_check: FAIL", 1)
path.write_text(text, encoding="utf-8")
PY
run_gate "$WS_DO_FAIL" "$REPORT_DO_FAIL" unused_do_check_target
expect_fail 'do_check FAIL rejected' 'do_check: FAIL'
check_no_temp_db 'do_check FAIL'

WS_DO_MANUAL="$(new_ws do-check-manual-no-output)"
REPORT_DO_MANUAL="$(gen_report "$WS_DO_MANUAL" no-diff)"
python3 - "$REPORT_DO_MANUAL" <<'PY'
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = re.sub(r"(## 例外\n)(?:.|\n)*\Z", r"\1\n- do_check: MANUAL\n", text)
path.write_text(text, encoding="utf-8")
PY
run_gate "$WS_DO_MANUAL" "$REPORT_DO_MANUAL" unused_do_check_target
expect_fail 'do_check MANUAL without output rejected' 'do_check: MANUAL 需要 ## 例外 至少一行查询输出'
check_no_temp_db 'do_check MANUAL without output'

WS_DO_PASS="$(new_ws do-check-pass)"
REPORT_DO_PASS="$(gen_report "$WS_DO_PASS" no-diff)"
python3 - "$REPORT_DO_PASS" <<'PY'
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = re.sub(r"^do_check: MANUAL$", "do_check: PASS", text, count=1, flags=re.M)
path.write_text(text, encoding="utf-8")
PY
make_target do-check-pass "$WS_DO_PASS"
run_gate "$WS_DO_PASS" "$REPORT_DO_PASS" "$TARGET_DB"
expect_pass 'do_check PASS accepted'
check_dropped 'do_check PASS'

# 29) 未 --skip-mail 且无 SMOKE_PASSWORD -> BLOCKED exit 2
WS_MAIL="$(new_ws mail-prerequisite)"
REPORT_MAIL="$(gen_report "$WS_MAIL" no-diff)"
run_gate_no_mail_flag "$WS_MAIL" "$REPORT_MAIL" unused_mail_target
expect_blocked 'mail prerequisite blocked' 'SQL GATE BLOCKED: SMOKE_PASSWORD unset'
check_no_temp_db 'mail prerequisite'

# 30) 多决策 + 确认编号范围覆盖 -> pass
WS_MULTI_ADD="$(new_ws multi-add)"
REPORT_MULTI_ADD="$(gen_report "$WS_MULTI_ADD" multi-add)"
make_target multi-add "$WS_MULTI_ADD"
run_gate "$WS_MULTI_ADD" "$REPORT_MULTI_ADD" "$TARGET_DB"
expect_pass 'multi decision range covered'
assert_decision_count 2
check_dropped 'multi decision range'

# 31) --target-commit 与报告 meta 一致 -> pass；不一致 -> FAIL
WS_TARGET="$(new_ws target-commit)"
REPORT_TARGET="$(gen_report "$WS_TARGET" no-diff)"
python3 - "$REPORT_TARGET" <<'PY'
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = re.sub(r"^target_commit: unknown$", "target_commit: deadbeef", text, count=1, flags=re.M)
path.write_text(text, encoding="utf-8")
PY
make_target target-commit "$WS_TARGET"
run_gate "$WS_TARGET" "$REPORT_TARGET" "$TARGET_DB" --target-commit deadbeef
expect_pass 'gate target_commit match'
check_dropped 'gate target_commit match'
run_gate "$WS_TARGET" "$REPORT_TARGET" unused_target_target --target-commit cafebabe
expect_fail 'gate target_commit mismatch rejected' 'target_commit mismatch'
check_no_temp_db 'gate target_commit mismatch'


# 32) AUTO_INCREMENT 噪声：临时库与 target 计数不同，normalize 后 schema diff 仍为空
WS_AUTO="$(new_ws auto-increment-noise)"
REPORT_AUTO="$(gen_report "$WS_AUTO" no-diff)"
make_target auto-increment-noise "$WS_AUTO"
mysql_root "$TARGET_DB" -e 'ALTER TABLE `demo_mail` AUTO_INCREMENT = 424242;' \
  || die 'alter target auto_increment'
run_gate "$WS_AUTO" "$REPORT_AUTO" "$TARGET_DB"
expect_pass 'AUTO_INCREMENT noise normalized'
check_dropped 'AUTO_INCREMENT noise'

# 33) expected 值 URL 编码：A&B / A; B / 100%
write_encoded_fixture() {
  local ws="$1"
  cat > "$ws/yudao-boot-mini/sql/mysql/ruoyi-vue-pro.sql" <<'SQL'
CREATE TABLE `demo_mail` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `probe` varchar(32) NULL COMMENT '探针',
  `note` varchar(32) NULL COMMENT '分号探针',
  `pct` varchar(32) NULL COMMENT '百分号探针',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB COMMENT = '演示邮件';
INSERT INTO `demo_mail` (`id`, `probe`, `note`, `pct`) VALUES (1, 'fan', 'fan', 'fan');
CREATE TABLE `system_menu` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父编号',
  `name` varchar(64) NULL COMMENT '名称',
  `path` varchar(64) NULL COMMENT '路径',
  `permission` varchar(64) NULL COMMENT '权限',
  `type` int NOT NULL COMMENT '类型',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB COMMENT = '菜单';
SQL
  cat > "$ws/yudao-boot-mini/sql/mysql/fan-module-system.sql" <<'SQL'
CREATE TABLE `demo_mail` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `probe` varchar(32) NULL COMMENT '探针',
  `note` varchar(32) NULL COMMENT '分号探针',
  `pct` varchar(32) NULL COMMENT '百分号探针',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB COMMENT = '演示邮件';
INSERT INTO `demo_mail` (`id`, `probe`, `note`, `pct`) VALUES (1, 'A&B', 'A; B', '100%');
CREATE TABLE `system_menu` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父编号',
  `name` varchar(64) NULL COMMENT '名称',
  `path` varchar(64) NULL COMMENT '路径',
  `permission` varchar(64) NULL COMMENT '权限',
  `type` int NOT NULL COMMENT '类型',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB COMMENT = '菜单';
SQL
  : > "$ws/yudao-boot-mini/sql/mysql/fan-module-infra.sql"
  cat > "$ws/yudao-boot-mini/sql/mysql/fan-drop.sql" <<'SQL'
-- DROP TABLE IF EXISTS `demo_mail`;
-- DROP TABLE IF EXISTS `system_menu`;
SQL
}

WS_ENC="$(new_ws encoded-expected)"
write_encoded_fixture "$WS_ENC"
REPORT_ENC="$(gen_report "$WS_ENC" row-encoded-expected)"
make_target encoded-expected "$WS_ENC"
run_gate "$WS_ENC" "$REPORT_ENC" "$TARGET_DB"
expect_pass 'expected A&B / A; B / 100% unquoted'
check_dropped 'expected A&B / A; B / 100%'

WS_ENC_BAD="$(new_ws encoded-expected-bad)"
write_encoded_fixture "$WS_ENC_BAD"
REPORT_ENC_BAD="$(gen_report "$WS_ENC_BAD" row-encoded-expected-bad)"
make_target encoded-expected-bad "$WS_ENC_BAD"
run_gate "$WS_ENC_BAD" "$REPORT_ENC_BAD" "$TARGET_DB"
expect_fail 'encoded expected mismatch rejected' 'decision object not found'
check_kept_and_drop 'encoded expected mismatch'

# 34) parent_chain：同名不同父、错误父链、循环、超过 20 层
write_chain_fixture() {
  local ws="$1"
  cat > "$ws/yudao-boot-mini/sql/mysql/ruoyi-vue-pro.sql" <<'SQL'
CREATE TABLE `system_menu` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父编号',
  `name` varchar(64) NULL COMMENT '名称',
  `path` varchar(255) NULL COMMENT '路径',
  `permission` varchar(128) NULL COMMENT '权限',
  `type` int NOT NULL COMMENT '类型',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB COMMENT = '菜单';
CREATE TABLE `system_dept` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父编号',
  `name` varchar(64) NULL COMMENT '名称',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB COMMENT = '部门';
SQL
  {
    cat <<'SQL'
CREATE TABLE `system_menu` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父编号',
  `name` varchar(64) NULL COMMENT '名称',
  `path` varchar(255) NULL COMMENT '路径',
  `permission` varchar(128) NULL COMMENT '权限',
  `type` int NOT NULL COMMENT '类型',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB COMMENT = '菜单';
INSERT INTO `system_menu` (`id`, `parent_id`, `name`, `path`, `permission`, `type`) VALUES
  (1, 0, '系统管理', '/system', '', 1),
  (2, 1, '父A', '/system/parent-a', '', 2),
  (3, 1, '父B', '/system/parent-b', '', 2),
  (4, 2, '同名', 'child', '', 2),
  (5, 3, '同名', 'child', '', 2),
  (10, 11, '循环甲', 'cycle', '', 2),
  (11, 10, '循环乙', 'cycle2', '', 2);
INSERT INTO `system_menu` (`id`, `parent_id`, `name`, `path`, `permission`, `type`) VALUES
  (100, 0, '层00', '/system', '', 1),
  (101, 100, '层01', '/system', '', 2),
  (102, 101, '层02', '/system', '', 2),
  (103, 102, '层03', '/system', '', 2),
  (104, 103, '层04', '/system', '', 2),
  (105, 104, '层05', '/system', '', 2),
  (106, 105, '层06', '/system', '', 2),
  (107, 106, '层07', '/system', '', 2),
  (108, 107, '层08', '/system', '', 2),
  (109, 108, '层09', '/system', '', 2),
  (110, 109, '层10', '/system', '', 2),
  (111, 110, '层11', '/system', '', 2),
  (112, 111, '层12', '/system', '', 2),
  (113, 112, '层13', '/system', '', 2),
  (114, 113, '层14', '/system', '', 2),
  (115, 114, '层15', '/system', '', 2),
  (116, 115, '层16', '/system', '', 2),
  (117, 116, '层17', '/system', '', 2),
  (118, 117, '层18', '/system', '', 2),
  (119, 118, '层19', '/system', '', 2),
  (120, 119, '层20', '/system', '', 2),
  (121, 120, '层21', '/system', '', 2),
  (122, 121, '深层', 'deep', '', 2);
CREATE TABLE `system_dept` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父编号',
  `name` varchar(64) NULL COMMENT '名称',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB COMMENT = '部门';
INSERT INTO `system_dept` (`id`, `parent_id`, `name`) VALUES
  (1, 0, '总部'),
  (2, 1, '父A'),
  (3, 1, '父B'),
  (4, 2, '同名'),
  (5, 3, '同名');
SQL
  } > "$ws/yudao-boot-mini/sql/mysql/fan-module-system.sql"
  : > "$ws/yudao-boot-mini/sql/mysql/fan-module-infra.sql"
  cat > "$ws/yudao-boot-mini/sql/mysql/fan-drop.sql" <<'SQL'
-- DROP TABLE IF EXISTS `system_menu`;
-- DROP TABLE IF EXISTS `system_dept`;
SQL
}

run_chain_case() {
  local mode="$1" want="$2" name="$3" ws report
  ws="$(new_ws "$name")"
  write_chain_fixture "$ws"
  report="$(gen_report "$ws" "$mode")"
  make_target "$name" "$ws"
  run_gate "$ws" "$report" "$TARGET_DB"
  if [[ "$want" == pass ]]; then
    expect_pass "$name"
    check_dropped "$name"
  else
    expect_fail "$name" 'decision object not found'
    check_kept_and_drop "$name"
  fi
}

run_chain_case row-menu-chain-ok pass menu-same-name-correct-parent
run_chain_case row-menu-chain-bad fail menu-same-name-wrong-parent
run_chain_case row-menu-chain-cycle fail menu-parent-cycle
run_chain_case row-menu-chain-deep fail menu-parent-over-20-levels
run_chain_case row-dept-chain-ok pass dept-same-name-correct-parent
run_chain_case row-dept-chain-bad fail dept-same-name-wrong-parent

# 35) --check-do：解析 DO 字段并校验临时库列
write_do_fixture() {
  local ws="$1" missing="${2:-}"
  local dir="$ws/yudao-boot-mini/yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/demo"
  local extra=""
  mkdir -p "$dir" "$ws/yudao-boot-mini/yudao-module-infra/src/main/java"
  if [[ "$missing" == "missing" ]]; then
    extra='    private Integer timeout;
'
  fi
  cat > "$dir/DemoMailDO.java" <<JAVA
package cn.iocoder.yudao.module.system.dal.dataobject.demo;

import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;

@TableName(value = "demo_mail", autoResultMap = true)
public class DemoMailDO extends BaseDO {

    @TableId
    private Long id;

    @TableField(value = "remark")
    private String remarkText;

    @TableField(exist = false)
    private String ignored;

    private java.time.LocalDateTime createTime;

    private static final long serialVersionUID = 1L;
${extra}}
JAVA
}

WS_DO_OK="$(new_ws do-check-pass)"
write_do_fixture "$WS_DO_OK"
REPORT_DO_OK="$(gen_report "$WS_DO_OK" no-diff)"
python3 - "$REPORT_DO_OK" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8").replace("do_check: MANUAL", "do_check: PASS", 1)
path.write_text(text, encoding="utf-8")
PY
make_target do-check-pass "$WS_DO_OK"
run_gate "$WS_DO_OK" "$REPORT_DO_OK" "$TARGET_DB" --check-do
expect_pass '--check-do pass'
check_dropped '--check-do pass'

WS_DO_MISSING="$(new_ws do-check-missing-column)"
write_do_fixture "$WS_DO_MISSING" missing
REPORT_DO_MISSING="$(gen_report "$WS_DO_MISSING" no-diff)"
python3 - "$REPORT_DO_MISSING" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8").replace("do_check: MANUAL", "do_check: PASS", 1)
path.write_text(text, encoding="utf-8")
PY
make_target do-check-missing-column "$WS_DO_MISSING"
run_gate "$WS_DO_MISSING" "$REPORT_DO_MISSING" "$TARGET_DB" --check-do
expect_fail '--check-do missing column' 'do_check: FAIL'
grep -q 'missing column: demo_mail.timeout' "$GATE_LOG" \
  || die '--check-do did not report the missing column'
check_kept_and_drop '--check-do missing column'

WS_DO_MANUAL="$(new_ws do-check-manual-flag)"
write_do_fixture "$WS_DO_MANUAL"
REPORT_DO_MANUAL="$(gen_report "$WS_DO_MANUAL" no-diff)"
run_gate "$WS_DO_MANUAL" "$REPORT_DO_MANUAL" unused_do_check_flag --check-do
expect_fail '--check-do requires report PASS' 'do_check: --check-do 要求报告 meta 为 PASS'
check_no_temp_db '--check-do requires report PASS'


echo "SQL GATE CHECKS PASSED"
