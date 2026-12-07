#!/usr/bin/env bash
# Task 1 的 RED 检查：夹具 + 期望脚本契约。scripts/sql-diff.py 由 Task 2 实现。
set -euo pipefail

SKILL="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(mktemp -d)"
cleanup(){
  local rc=$?
  if [[ "$rc" -eq 0 ]]; then
    rm -rf "$ROOT"
  else
    echo "logs kept: $ROOT" >&2
  fi
}
trap cleanup EXIT

chk(){ local name="$1"; shift; if "$@" >/dev/null 2>&1; then echo "PASS $name"; else echo "FAIL $name" >&2; exit 1; fi; }
die(){ echo "FAIL $*" >&2; exit 1; }

WS="$ROOT/ws"
bash "$SKILL/tests/sql-fixture.sh" "$WS"
REPORT="$WS/.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md"
BASELINE="$WS/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md"
DUPE_LOG="$ROOT/dupe.log"
BEFORE="$ROOT/before.sha"

# 断言决策 TSV 中某条决策的取值（sql-diff 不做 baseline 抑制；补/不补 覆盖与 STALE 由 sql-gate 负责）。
chk_decision(){
  local id="$1" obj="$2" want="$3" got
  got="$(awk -F'\t' -v id="$id" -v obj="$obj" '$1==id && $2==obj {print $3}' "$REPORT")"
  [[ "$got" == "$want" ]] || die "decision $id $obj = '${got}', want '$want'"
  echo "PASS decision $id $obj = $want"
}

# 取报告 sql-decisions 代码块内的数据行（不含围栏）。
tsv_rows(){
  local report="$1"
  awk '/sql-decisions:start/{f=1;next}/sql-decisions:end/{f=0}f' "$report" \
    | sed -n '/^```tsv$/,/^```$/p' | sed '1d;$d'
}

# Task 1 只建夹具：实现缺席时给出明确 RED，而不是 python 的 traceback。
if [[ ! -f "$SKILL/scripts/sql-diff.py" ]]; then
  echo "RED: scripts/sql-diff.py missing (Task 1 只建夹具，实现属 Task 2)" >&2
  exit 2
fi

hash_file(){
  local out=""
  if command -v shasum >/dev/null 2>&1; then
    out="$(shasum -a 256 "$1" | awk '{print $1}')"
  elif command -v sha256sum >/dev/null 2>&1; then
    out="$(sha256sum "$1" | awk '{print $1}')"
  fi
  [[ "$out" =~ ^[0-9a-f]{64}$ ]] || { echo "FAIL hash_file: bad digest for $1" >&2; return 1; }
  printf '%s\n' "$out"
}

# 全部输入 SQL + 基线的前后哈希快照；报告本身不算输入，故不纳入。
snapshot(){
  local out="$1" f digest
  : > "$out"
  for f in "$WS/yudao-boot-mini/sql/mysql/"*.sql "$BASELINE"; do
    [[ -f "$f" ]] || continue
    digest="$(hash_file "$f")" || die "snapshot: cannot hash $f"
    printf '%s  %s\n' "$digest" "${f#"$WS"/}" >> "$out"
  done
  [[ -s "$out" ]] || die "snapshot: empty $out"
}

run_diff(){ rm -f "$REPORT"; python3 "$SKILL/scripts/sql-diff.py" --workspace "$WS" --version v2026.12; }

assert_same(){
  local name="$1" a="$2" b="$3"
  if diff -u "$a" "$b"; then echo "PASS $name"; else die "$name"; fi
}

# 夹具创建后、第一次 run 之前的输入快照
snapshot "$BEFORE"

# 1) 正常路径：生成报告，含决策表 / 待确认标记 / 超时列差异
snapshot "$ROOT/run1.before"
run_diff
snapshot "$ROOT/run1.after"
chk 'report file created' test -f "$REPORT"
chk 'report has sql-decisions:start' grep -q 'sql-decisions:start' "$REPORT"
chk 'report reports column:demo_mail.timeout' grep -q 'column:demo_mail.timeout' "$REPORT"
chk_decision 'S-01' 'column:demo_mail.timeout' '待确认'
chk 'report marks 本次升级引入' grep -q '本次升级引入' "$REPORT"
chk 'report has sql-confirmation:start' grep -q 'sql-confirmation:start' "$REPORT"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$WS" --version v2026.12 \
  --baseline "$BASELINE" --force >"$ROOT/baseline-parse.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "empty baseline parse failed rc=$rc"
echo "PASS baseline parses as 4-column tsv (suppression/STALE gate-owned)"

chk 'report omits parent_id audit noise' bash -c '! grep -q "parent_id=" "$1"' _ "$REPORT"
chk 'report omits deleted_time audit noise' bash -c '! grep -q "deleted_time=" "$1"' _ "$REPORT"
chk 'five yudao_demo tables counted in batch' \
  test "$(grep -c '^scope:tables#table~=yudao_demo' "$REPORT")" = "5"
chk 'table count reconciles to upstream total' \
  grep -q '上游 7 张 = 共同 1 + 上游独有 1 + 范围外 5' "$REPORT"
python3 - "$REPORT" <<'PY'
import os
import sys

mode = os.stat(sys.argv[1]).st_mode & 0o777
raise SystemExit(0 if mode == 0o644 else 1)
PY
echo "PASS report mode is 0644"

# 1b) 机器契约：meta 冒号行、决策 TSV、确认块、五个区块
chk 'meta has target_commit colon line' grep -q '^target_commit: ' "$REPORT"
chk 'meta target_commit defaults to unknown' grep -qx 'target_commit: unknown' "$REPORT"
chk 'meta has do_check colon line' grep -q '^do_check: ' "$REPORT"
chk 'meta has no_diff colon line' grep -q '^no_diff: ' "$REPORT"
if sed -n '/sql-report-meta:start/,/sql-report-meta:end/p' "$REPORT" | grep -q '^```'; then
  die 'meta must be colon lines, not a tsv fence'
fi
echo "PASS meta uses colon lines"

# 1c) --target-commit：显式值优先；非法值 exit 1 且不改报告
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$WS" --version v2026.12 \
  --target-commit deadbeef --force >"$ROOT/target-commit.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "--target-commit exit=$rc"
chk 'meta uses explicit target_commit' grep -qx 'target_commit: deadbeef' "$REPORT"
before_bad_target="$(hash_file "$REPORT")"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$WS" --version v2026.12 \
  --target-commit XYZ --force >"$ROOT/bad-target-commit.log" 2>&1 || rc=$?
[[ "$rc" == 1 ]] || die "bad --target-commit exit=$rc, want 1"
grep -q -- '--target-commit' "$ROOT/bad-target-commit.log" || die 'bad target-commit message missing'
[[ "$(hash_file "$REPORT")" == "$before_bad_target" ]] || die 'bad target-commit overwrote report'
echo "PASS bad --target-commit rejected without overwrite"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$WS" --version v2026.12 \
  --force >"$ROOT/no-target-commit.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "reset target_commit exit=$rc"
chk 'meta target_commit resets to unknown' grep -qx 'target_commit: unknown' "$REPORT"

run1_rows="$(tsv_rows "$REPORT")"
[[ -n "$run1_rows" ]] || die 'decision TSV is empty'
first_row="$(printf '%s\n' "$run1_rows" | head -1)"
[[ "$first_row" == S-01$'\t'column:demo_mail.timeout$'\t'待确认$'\t'- ]] \
  || die "unexpected first decision row: $first_row"
printf '%s\n' "$run1_rows" | awk -F'\t' 'NF != 4 { exit 1 }' \
  || die 'decision TSV has non-4-column row'
if printf '%s\n' "$run1_rows" | grep -q '^编号'; then die 'decision TSV has header row'; fi
echo "PASS decision TSV no header, 4 columns, S-01 待确认"

for field in 确认人 确认时间 确认原话 确认编号; do
  chk "confirmation has $field colon line" grep -q "^$field: " "$REPORT"
done

for section in 事实 批量基线命中 逐条待确认 确认 例外; do
  chk "report has ## $section" grep -q "^## $section$" "$REPORT"
done

assert_same 'run1 did not mutate inputs (before/after)' "$ROOT/run1.before" "$ROOT/run1.after"

# 2) 重复自然键必须失败：同 id、remark 不同，整行去重看不出重复，只有自然键会
cp "$WS/yudao-boot-mini/sql/mysql/fan-module-system.sql" "$ROOT/fan.bak"
cat >> "$WS/yudao-boot-mini/sql/mysql/fan-module-system.sql" <<'SQL'
INSERT INTO `demo_mail` (`id`, `remark`) VALUES (1, 'dupe-a');
INSERT INTO `demo_mail` (`id`, `remark`) VALUES (1, 'dupe-b');
SQL
snapshot "$ROOT/dupe.before"
rm -f "$REPORT"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$WS" --version v2026.12 >"$DUPE_LOG" 2>&1 || rc=$?
[[ "$rc" == 1 ]] || die "duplicate natural key exit=$rc, want 1"
chk 'duplicate error message' grep -q 'duplicate natural key' "$DUPE_LOG"
[[ ! -f "$REPORT" ]] || die 'duplicate run left half-written report'
echo "PASS duplicate natural key rejected (exit 1)"
echo "PASS duplicate run left no report"
snapshot "$ROOT/dupe.after"
assert_same 'failed run did not mutate inputs' "$ROOT/dupe.before" "$ROOT/dupe.after"
mv "$ROOT/fan.bak" "$WS/yudao-boot-mini/sql/mysql/fan-module-system.sql"

# 3) 恢复后的正常路径：全流程结束时输入仍与夹具初始状态一致
snapshot "$ROOT/final.before"
run_diff >/dev/null
snapshot "$ROOT/final.after"
assert_same 'final run did not mutate inputs (before/after)' "$ROOT/final.before" "$ROOT/final.after"
assert_same 'inputs unchanged across whole check (sql + baseline, sha256)' "$BEFORE" "$ROOT/final.after"

# 4) baseline 只做 4 列/对象前缀校验；抑制、不补 覆盖与 STALE 由 sql-gate 负责
SCOPE_BASELINE="$ROOT/scope-baseline.md"
cat > "$SCOPE_BASELINE" <<'MD'
# scope 基线
<!-- sql-baseline:start -->
```tsv
B-01	scope:menus#component~=codegen	codegen 菜单不跟随	since v2026.11
```
<!-- sql-baseline:end -->
MD
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$WS" --version v2026.12 \
  --baseline "$SCOPE_BASELINE" --force >"$ROOT/scope.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "scope: baseline exit=$rc"
echo "PASS scope: baseline accepted (exit 0)"
chk_decision 'S-01' 'column:demo_mail.timeout' '待确认'
if grep -q 'STALE' "$REPORT"; then die 'sql-diff must not emit STALE; sql-gate owns baseline matching'; fi
echo "PASS scope: baseline leaves decisions unchanged (suppression gate-owned)"

# 5) --force 保留当前决策/确认块；旧对象无 diff 时移入 ## 例外 STALE
python3 - "$REPORT" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = text.replace(
    "S-01\tcolumn:demo_mail.timeout\t待确认\t-",
    "S-01\tcolumn:demo_mail.timeout\t不补\t-",
)
text = text.replace("确认人: \n", "确认人: 李四\n")
text = text.replace("确认编号: \n", "确认编号: S-01\n")
path.write_text(text, encoding="utf-8")
PY
cp "$REPORT" "$ROOT/report.before-force"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$WS" --version v2026.12 \
  --force >"$ROOT/force-keep.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "force keep exit=$rc"
chk_decision 'S-01' 'column:demo_mail.timeout' '不补'
chk 'confirmation preserved after --force' grep -q '^确认人: 李四$' "$REPORT"
chk 'force backup created' test -f "$REPORT.bak"
cmp -s "$REPORT.bak" "$ROOT/report.before-force" \
  || die 'force .bak does not match previous report'
echo "PASS --force writes .bak of previous report"
if [[ "$(grep -c '^S-01' <<<"$(tsv_rows "$REPORT")")" != "1" ]]; then
  die 'force keep changed decision TSV'
fi

FAN_SQL="$WS/yudao-boot-mini/sql/mysql/fan-module-system.sql"
python3 - "$FAN_SQL" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
needle = "  `remark` varchar(64) NULL COMMENT '备注',"
if needle not in text:
    raise SystemExit("remark column not found")
replacement = (
    "  `timeout` int NOT NULL DEFAULT 0 COMMENT 'SMTP读取超时，毫秒，0表示不限制',\n"
    + needle
)
text = text.replace(needle, replacement, 1)
text = text.replace(
    "INSERT INTO `demo_mail` (`id`, `remark`, `parent_id`, `deleted_time`) VALUES (1, 'upstream seed', 99, '2020-01-01 00:00:00');",
    "INSERT INTO `demo_mail` (`id`, `timeout`, `remark`, `parent_id`, `deleted_time`) VALUES (1, 0, 'upstream seed', 99, '2020-01-01 00:00:00');",
)
path.write_text(text, encoding="utf-8")
PY
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$WS" --version v2026.12 \
  --force >"$ROOT/force-stale.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "force stale exit=$rc"
grep -q '^no_diff: true$' "$REPORT" || die 'stale force run should be no_diff'
[[ -z "$(tsv_rows "$REPORT")" ]] || die 'no_diff report must have empty decision TSV'
chk 'confirmation preserved when no_diff' grep -q '^确认人: 李四$' "$REPORT"
if tsv_rows "$REPORT" | grep -q '^S-01'; then die 'stale decision must not stay in TSV'; fi
echo "PASS stale decision removed from decision TSV"
sed -n '/^## 例外$/,$p' "$REPORT" | grep -q 'STALE S-01' \
  || die 'stale decision missing from ## 例外'
echo "PASS old no-diff decision moved to ## 例外 STALE S-01"

# 5b) --force 保留同一对象旧第 4 列，不按本轮重算
EXPWS="$ROOT/force-expected-ws"
bash "$SKILL/tests/sql-fixture.sh" "$EXPWS"
python3 - "$EXPWS/yudao-boot-mini/sql/mysql/fan-module-system.sql" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
needle = "  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',"
if needle not in text:
    raise SystemExit("fan id column not found")
text = text.replace(
    needle,
    needle
    + "\n  `timeout` int NOT NULL DEFAULT 0 COMMENT 'SMTP读取超时，毫秒，0表示不限制',",
    1,
)
insert_needle = (
    "INSERT INTO `demo_mail` (`id`, `remark`, `parent_id`, `deleted_time`) "
    "VALUES (1, 'upstream seed', 99, '2020-01-01 00:00:00');"
)
if insert_needle not in text:
    raise SystemExit("fan insert not found")
text = text.replace(
    insert_needle,
    "INSERT INTO `demo_mail` (`id`, `timeout`, `remark`, `parent_id`, `deleted_time`) "
    "VALUES (1, 30, 'upstream seed', 99, '2020-01-01 00:00:00');",
)
path.write_text(text, encoding="utf-8")
PY
EXPREPORT="$EXPWS/.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md"
python3 "$SKILL/scripts/sql-diff.py" --workspace "$EXPWS" --version v2026.12 \
  >"$ROOT/force-expected-first.log" 2>&1 || die "force expected: first run failed"
grep -q $'S-01\trow:demo_mail#id=1\t待确认\ttimeout=0' "$EXPREPORT" \
  || die 'force expected: row decision missing'
python3 - "$EXPREPORT" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = "S-01\trow:demo_mail#id=1\t待确认\ttimeout=0"
new = "S-01\trow:demo_mail#id=1\t不补\ttimeout=777"
if old not in text:
    raise SystemExit("row decision not found")
path.write_text(text.replace(old, new), encoding="utf-8")
PY
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$EXPWS" --version v2026.12 \
  --force >"$ROOT/force-expected.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "force expected exit=$rc"
row="$(tsv_rows "$EXPREPORT" | awk -F'\t' '$1=="S-01"')"
[[ "$row" == $'S-01\trow:demo_mail#id=1\t不补\ttimeout=777' ]] \
  || die "force expected: 4th column recomputed: $row"
echo "PASS --force keeps previous expected value"

# 5c) --force 保留人读表人工分类与旧报告 scope 行；新报告已有同 key 不重复
FCLASSWS="$ROOT/force-class-ws"
bash "$SKILL/tests/sql-fixture.sh" "$FCLASSWS"
FCLASSREPORT="$FCLASSWS/.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md"
python3 "$SKILL/scripts/sql-diff.py" --workspace "$FCLASSWS" --version v2026.12 \
  >"$ROOT/force-class-first.log" 2>&1 || die "force class: first run failed"
grep -Eq '^\| S-01 \| `column:demo_mail\.timeout` \| .* \| 本次升级引入 \| 待确认 \|$' "$FCLASSREPORT" \
  || die 'force class: initial category missing'
python3 - "$FCLASSREPORT" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
needle = "| 本次升级引入 |"
if needle not in text:
    raise SystemExit("initial category not found")
text = text.replace(needle, "| 本仓有意差异 |", 1)
batch_needle = "## 批量基线命中\n\n"
if batch_needle not in text:
    raise SystemExit("batch section not found")
text = text.replace(
    batch_needle,
    batch_needle
    + "scope:tables#table~=system_robot_group  4 条\n"
    + "scope:tables#table~=yudao_demo01_contact  1 条\n",
    1,
)
path.write_text(text, encoding="utf-8")
PY
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$FCLASSWS" --version v2026.12 \
  --force >"$ROOT/force-class.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "force class exit=$rc"
grep -Eq '^\| S-01 \| `column:demo_mail\.timeout` \| .* \| 本仓有意差异 \| 待确认 \|$' "$FCLASSREPORT" \
  || die 'force class: manual category not preserved'
[[ "$(grep -c '^scope:tables#table~=system_robot_group  4 条$' "$FCLASSREPORT")" == "1" ]] \
  || die 'force class: robot scope not preserved once'
[[ "$(grep -c '^scope:tables#table~=yudao_demo01_contact  1 条$' "$FCLASSREPORT")" == "1" ]] \
  || die 'force class: generated scope duplicated'
echo "PASS --force keeps manual category and batch scope"

# 6) --force 坏块：标记不完整 / 坏 TSV 必须 exit 1 且不覆盖
BADWS="$ROOT/bad-ws"
bash "$SKILL/tests/sql-fixture.sh" "$BADWS"
BADREPORT="$BADWS/.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md"
python3 "$SKILL/scripts/sql-diff.py" --workspace "$BADWS" --version v2026.12 \
  >/dev/null 2>&1
cp "$BADREPORT" "$ROOT/bad-report.orig"
python3 - "$BADREPORT" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = text.replace("<!-- sql-decisions:end -->\n", "")
path.write_text(text, encoding="utf-8")
PY
cp "$BADREPORT" "$ROOT/bad-before"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$BADWS" --version v2026.12 \
  --force >"$ROOT/bad-block.log" 2>&1 || rc=$?
[[ "$rc" == 1 ]] || die "bad block exit=$rc, want 1"
cmp -s "$BADREPORT" "$ROOT/bad-before" || die 'bad block overwrote report'
[[ ! -f "$BADREPORT.bak" ]] || die 'bad block left a backup'
grep -q '标记不完整' "$ROOT/bad-block.log" || die 'bad block message missing'
echo "PASS --force bad block rejected without overwrite"

cp "$ROOT/bad-report.orig" "$BADREPORT"
python3 - "$BADREPORT" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = text.replace(
    "S-01\tcolumn:demo_mail.timeout\t待确认\t-",
    "S-01\tbroken",
)
path.write_text(text, encoding="utf-8")
PY
cp "$BADREPORT" "$ROOT/bad-before"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$BADWS" --version v2026.12 \
  --force >"$ROOT/bad-tsv.log" 2>&1 || rc=$?
[[ "$rc" == 1 ]] || die "bad tsv exit=$rc, want 1"
cmp -s "$BADREPORT" "$ROOT/bad-before" || die 'bad tsv overwrote report'
grep -q '不是 4 列' "$ROOT/bad-tsv.log" || die 'bad tsv message missing'
echo "PASS --force bad TSV rejected without overwrite"

# 3 列 baseline 必须拒绝
cp "$ROOT/bad-report.orig" "$BADREPORT"
cat > "$ROOT/three-col-baseline.md" <<'MD'
<!-- sql-baseline:start -->
```tsv
B-01	table:demo_mail	原因
```
<!-- sql-baseline:end -->
MD
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$BADWS" --version v2026.12 \
  --baseline "$ROOT/three-col-baseline.md" --force >"$ROOT/three-col.log" 2>&1 || rc=$?
[[ "$rc" == 1 ]] || die "3-column baseline exit=$rc, want 1"
grep -q '4 列' "$ROOT/three-col.log" || die '3-column baseline message missing'
echo "PASS 3-column baseline rejected"

# 7) BOM 上游可解析；空/截断上游必须 exit 1
BOMWS="$ROOT/bom-ws"
bash "$SKILL/tests/sql-fixture.sh" "$BOMWS"
python3 - "$BOMWS/yudao-boot-mini/sql/mysql/ruoyi-vue-pro.sql" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
PY
BOMREPORT="$BOMWS/.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$BOMWS" --version v2026.12 \
  >"$ROOT/bom.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "BOM upstream exit=$rc"
grep -q 'column:demo_mail.timeout' "$BOMREPORT" || die 'BOM report missing decision'
echo "PASS BOM upstream parsed"

EMPTYWS="$ROOT/empty-ws"
bash "$SKILL/tests/sql-fixture.sh" "$EMPTYWS"
: > "$EMPTYWS/yudao-boot-mini/sql/mysql/ruoyi-vue-pro.sql"
EMPTYREPORT="$EMPTYWS/.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$EMPTYWS" --version v2026.12 \
  >"$ROOT/empty.log" 2>&1 || rc=$?
[[ "$rc" == 1 ]] || die "empty upstream exit=$rc, want 1"
[[ ! -f "$EMPTYREPORT" ]] || die 'empty upstream left a report'
grep -q 'system_/infra_' "$ROOT/empty.log" || die 'empty upstream message missing'
echo "PASS empty upstream rejected"

TRUNCWS="$ROOT/trunc-ws"
bash "$SKILL/tests/sql-fixture.sh" "$TRUNCWS"
printf 'CREATE TABLE `system_broken` (\n' \
  > "$TRUNCWS/yudao-boot-mini/sql/mysql/ruoyi-vue-pro.sql"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$TRUNCWS" --version v2026.12 \
  >"$ROOT/trunc.log" 2>&1 || rc=$?
[[ "$rc" == 1 ]] || die "truncated upstream exit=$rc, want 1"
echo "PASS truncated upstream rejected"

# 8) 敏感列统一 ***（含 api_key / JSON apiKey / tencent.lbs.key）
SENS="$ROOT/sensitive-ws"
mkdir -p "$SENS/yudao-boot-mini/sql/mysql" \
         "$SENS/.fan-skills/f-yudao-upstream-upgrade/sql"
cat > "$SENS/yudao-boot-mini/sql/mysql/ruoyi-vue-pro.sql" <<'SQL'
CREATE TABLE `demo_mail` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `password` varchar(64) NULL COMMENT '密码',
  `passwd` varchar(64) NULL COMMENT '旧密码',
  `pwd` varchar(64) NULL COMMENT 'pwd',
  `secret` varchar(64) NULL COMMENT '密钥',
  `api_key` varchar(64) NULL COMMENT 'API KEY',
  `accessKey` varchar(64) NULL COMMENT 'AK',
  `accessSecret` varchar(64) NULL COMMENT 'SK',
  `config` varchar(255) NULL COMMENT 'JSON',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父编号',
  `deleted_time` datetime NULL COMMENT '删除时间',
  `remark` varchar(64) NULL COMMENT '备注',
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB COMMENT = '演示邮件';
INSERT INTO `demo_mail` (`id`, `password`, `passwd`, `pwd`, `secret`, `api_key`, `accessKey`, `accessSecret`, `config`, `parent_id`, `deleted_time`, `remark`) VALUES (1, 'up-pass', 'up-passwd', 'up-pwd', 'up-secret', 'up-api-key', 'up-ak', 'up-as', '{"apiKey":"up-json-secret"}', 0, NULL, 'same');
CREATE TABLE `infra_config` (
  `config_key` varchar(128) NOT NULL,
  `value` varchar(255) NOT NULL,
  `remark` varchar(64) NULL,
  PRIMARY KEY (`config_key`)
) ENGINE = InnoDB;
INSERT INTO `infra_config` (`config_key`, `value`, `remark`) VALUES ('tencent.lbs.key', 'up-tencent-secret', 'tencent secret');
SQL
cat > "$SENS/yudao-boot-mini/sql/mysql/fan-module-system.sql" <<'SQL'
CREATE TABLE `demo_mail` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `password` varchar(64) NULL COMMENT '密码',
  `passwd` varchar(64) NULL COMMENT '旧密码',
  `pwd` varchar(64) NULL COMMENT 'pwd',
  `secret` varchar(64) NULL COMMENT '密钥',
  `api_key` varchar(64) NULL COMMENT 'API KEY',
  `accessKey` varchar(64) NULL COMMENT 'AK',
  `accessSecret` varchar(64) NULL COMMENT 'SK',
  `config` varchar(255) NULL COMMENT 'JSON',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父编号',
  `deleted_time` datetime NULL COMMENT '删除时间',
  `remark` varchar(64) NULL COMMENT '备注',
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB COMMENT = '演示邮件';
INSERT INTO `demo_mail` (`id`, `password`, `passwd`, `pwd`, `secret`, `api_key`, `accessKey`, `accessSecret`, `config`, `parent_id`, `deleted_time`, `remark`) VALUES (1, 'fan-pass', 'fan-passwd', 'fan-pwd', 'fan-secret', 'fan-api-key', 'fan-ak', 'fan-as', '{"apiKey":"fan-json-secret"}', 9, '2020-01-01 00:00:00', 'same');
CREATE TABLE `infra_config` (
  `config_key` varchar(128) NOT NULL,
  `value` varchar(255) NOT NULL,
  `remark` varchar(64) NULL,
  PRIMARY KEY (`config_key`)
) ENGINE = InnoDB;
INSERT INTO `infra_config` (`config_key`, `value`, `remark`) VALUES ('tencent.lbs.key', 'fan-tencent-secret', 'tencent secret');
SQL
for f in fan-module-infra.sql quartz.sql fan-drop.sql; do
  : > "$SENS/yudao-boot-mini/sql/mysql/$f"
done
cat > "$SENS/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md" <<'MD'
<!-- sql-baseline:start -->
```tsv
```
<!-- sql-baseline:end -->
MD
SREPORT="$SENS/.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md"
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$SENS" --version v2026.12 \
  >"$ROOT/sensitive.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "sensitive fixture exit=$rc"
for field in password passwd pwd secret api_key accessKey accessSecret; do
  chk "sensitive $field redacted" grep -q "$field=\*\*\*" "$SREPORT"
done
chk 'sensitive JSON apiKey redacted' grep -q 'apiKey%22%3A%22%2A%2A%2A' "$SREPORT"
chk 'sensitive tencent.lbs.key value redacted' \
  bash -c 'grep -q "config_key=tencent.lbs.key" "$1" && grep -q "value=\*\*\*" "$1"' _ "$SREPORT"
if grep -qE 'up-pass|fan-pass|up-passwd|fan-passwd|up-pwd|fan-pwd|up-secret|fan-secret|up-api-key|fan-api-key|up-ak|fan-ak|up-as|fan-as|up-json-secret|fan-json-secret|up-tencent-secret|fan-tencent-secret' "$SREPORT"; then
  die 'sensitive values leaked into report'
fi
if grep -qE 'parent_id=|deleted_time=' "$SREPORT"; then
  die 'audit columns leaked into sensitive report decisions'
fi
echo "PASS sensitive values redacted to ***"

# 5c) 输入统计按文件：共享表同时在 system/infra 时，merge 不能把 infra 行算进 system
FACTWS="$ROOT/input-facts-ws"
bash "$SKILL/tests/sql-fixture.sh" "$FACTWS"
cat >> "$FACTWS/yudao-boot-mini/sql/mysql/fan-module-system.sql" <<'SQL'

CREATE TABLE `shared_input_facts` (
  `id` bigint NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '共享输入统计';
INSERT INTO `shared_input_facts` (`id`) VALUES (1);
SQL
cat >> "$FACTWS/yudao-boot-mini/sql/mysql/fan-module-infra.sql" <<'SQL'

CREATE TABLE `shared_input_facts` (
  `id` bigint NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '共享输入统计';
INSERT INTO `shared_input_facts` (`id`) VALUES (1);
SQL
FACTREPORT="$FACTWS/.fan-skills/f-yudao-upstream-upgrade/sql/v2026.13.md"
python3 "$SKILL/scripts/sql-diff.py" --workspace "$FACTWS" --version v2026.13 \
  >"$ROOT/input-facts.log" 2>&1 || die "input facts fixture exit=$?"
grep -q '`fan-module-system.sql`：表 2 张、INSERT 行 2' "$FACTREPORT" \
  || die 'input facts: system file counted merged infra rows'
grep -q '`fan-module-infra.sql`：表 1 张、INSERT 行 1' "$FACTREPORT" \
  || die 'input facts: infra file count wrong'
echo "PASS input facts are per-file"


# 9) expected 的 URL 编码、parent_chain 与 --force 归一化
ENCWS="$ROOT/encoded-expected-ws"
mkdir -p "$ENCWS/yudao-boot-mini/sql/mysql" \
         "$ENCWS/.fan-skills/f-yudao-upstream-upgrade/sql"
cat > "$ENCWS/yudao-boot-mini/sql/mysql/ruoyi-vue-pro.sql" <<'SQL'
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
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB COMMENT = '菜单';
INSERT INTO `system_menu` (`id`, `parent_id`, `name`, `path`, `permission`, `type`, `sort`) VALUES
  (1, 0, '系统管理', '/system', '', 1, 0),
  (2, 1, '菜单', 'child', '', 2, 0),
  (3, 2, '新增', 'new', 'perm', 3, 0);
SQL
cat > "$ENCWS/yudao-boot-mini/sql/mysql/fan-module-system.sql" <<'SQL'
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
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB COMMENT = '菜单';
INSERT INTO `system_menu` (`id`, `parent_id`, `name`, `path`, `permission`, `type`, `sort`) VALUES
  (1, 0, '系统管理', '/system', '', 1, 0),
  (2, 1, '菜单', 'child', '', 2, 0);
SQL
: > "$ENCWS/yudao-boot-mini/sql/mysql/fan-module-infra.sql"
: > "$ENCWS/yudao-boot-mini/sql/mysql/quartz.sql"
: > "$ENCWS/yudao-boot-mini/sql/mysql/fan-drop.sql"
cat > "$ENCWS/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md" <<'MD'
<!-- sql-baseline:start -->
```tsv
```
<!-- sql-baseline:end -->
MD
ENCREPORT="$ENCWS/.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md"
python3 "$SKILL/scripts/sql-diff.py" --workspace "$ENCWS" --version v2026.12 \
  >"$ROOT/encoded.log" 2>&1 || die "encoded expected fixture exit=$?"
row="$(tsv_rows "$ENCREPORT" | awk -F'\t' '$2=="row:demo_mail#id=1"')"
[[ "$row" == $'S-01\trow:demo_mail#id=1\t待确认\tprobe=A%26B&note=A%3B%20B&pct=100%25' ]] \
  || die "encoded expected mismatch: $row"
echo "PASS expected &/;/% URL-encoded with & separator"
python3 - "$ENCREPORT" <<'PY'
import sys
from pathlib import Path
from urllib.parse import quote

text = Path(sys.argv[1]).read_text(encoding="utf-8")
if "row:system_menu#type=3&parent_chain=系统管理/菜单&name=新增&path=new&permission=perm" not in text:
    raise SystemExit("parent_chain object was re-encoded; baseline object must stay raw")
want = "type=3&parent_chain={}&name={}&path=new&permission=perm".format(
    quote("系统管理/菜单", safe=""), quote("新增", safe="")
)
rows = [
    line for line in text.splitlines()
    if line.startswith("S-") and "\trow:system_menu#type=3" in line
]
if not rows or not rows[0].endswith("\t" + want):
    raise SystemExit("parent_chain expected not encoded: {!r}".format(rows))
PY
echo "PASS parent_chain object raw and expected URL-encoded"

# --force 把旧 `; ` 格式与裸值归一到 `&` + URL 编码，决策本身不变
python3 - "$ENCREPORT" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = "S-01\trow:demo_mail#id=1\t待确认\tprobe=A%26B&note=A%3B%20B&pct=100%25"
new = "S-01\trow:demo_mail#id=1\t不补\tprobe=A&B; note=plain; pct=100%"
if old not in text:
    raise SystemExit("encoded decision row not found")
path.write_text(text.replace(old, new), encoding="utf-8")
PY
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$ENCWS" --version v2026.12 \
  --force >"$ROOT/encoded-force.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "encoded force exit=$rc"
row="$(tsv_rows "$ENCREPORT" | awk -F'\t' '$2=="row:demo_mail#id=1"')"
[[ "$row" == $'S-01\trow:demo_mail#id=1\t不补\tprobe=A%26B&note=plain&pct=100%25' ]] \
  || die "force did not canonicalize expected: $row"
echo "PASS --force keeps decision and canonicalizes old expected"

# --force 按文档重写 ## 事实 / ## 例外（人工说明需重新回填）
python3 - "$ENCREPORT" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = text.replace("## 事实\n\n", "## 事实\n\n- 手工事实探针\n", 1)
text = text.replace("## 例外\n\n无。", "## 例外\n\n- 手工例外探针", 1)
path.write_text(text, encoding="utf-8")
PY
rc=0
python3 "$SKILL/scripts/sql-diff.py" --workspace "$ENCWS" --version v2026.12 \
  --force >"$ROOT/encoded-facts.log" 2>&1 || rc=$?
[[ "$rc" == 0 ]] || die "encoded facts force exit=$rc"
if grep -q '手工事实探针\|手工例外探针' "$ENCREPORT"; then
  die '--force must regenerate facts/exceptions, not keep stale manual text'
fi
echo "PASS --force rewrites facts/exceptions (decisions/confirmation kept)"

echo "SQL DIFF CHECKS PASSED"
