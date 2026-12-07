#!/usr/bin/env bash
# record-release.sh 用例：成功生成（旧 8 参数缺省“无” / 三参数 / 空串归一化 / SQL 已 amend 进 merge）、
# --help，以及失败用例：坏 version、路径穿越、缺必填参数、缺 gates、缺 manifest、台账已存在、非法 manifest。
set -uo pipefail
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
cleanup(){ local rc=$?; if [[ "$rc" -eq 0 ]]; then rm -rf "$TMP"; else echo "logs kept: $TMP" >&2; fi; }
trap cleanup EXIT
fail=0
command -v shasum >/dev/null 2>&1 || { echo "FAIL missing command: shasum" >&2; exit 1; }
SCRIPT="$SKILL/scripts/record-release.sh"
ARGS=(--backend-commit aaaa --frontend-commit cccc --backend-diff '1 file changed' --frontend-diff '2 files changed' --backend-conflicts '1/0' --frontend-conflicts '2/1')
LAST_CODE=0; LAST_LOG="$TMP/last.log"

mk(){
  mkdir -p "$1/.fan-skills/f-yudao-upstream-upgrade"
  jq -n '{repos:{backend:{path:"yudao-boot-mini",branch:"master",baseline:"aaaa",target:"bbbb",version:"2026.12-jdk25-SNAPSHOT",revisionPattern:"<revision>2026.12-jdk25-SNAPSHOT</revision>"},frontend:{path:"yudao-ui-admin-vue3",branch:"master",baseline:"cccc",target:"dddd",version:"2026.12-snapshot"}},lastRelease:"v2026.11"}' > "$1/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
  printf '静态\tPASS\tCHECK-TRIM PASSED（13/13）\n' > "$1/gates.tsv"
}
hashm(){ local f="$1/.fan-skills/f-yudao-upstream-upgrade/manifest.json"; if [[ -f "$f" ]]; then shasum -a 256 "$f" | awk '{print $1}'; else echo MISSING; fi; }
run(){ LAST_CODE=0; bash "$SCRIPT" --workspace "$1" --version "$2" --gates-file "$3" "${@:4}" >"$LAST_LOG" 2>&1 || LAST_CODE=$?; }
leftovers(){ ls -A "$1/.fan-skills/f-yudao-upstream-upgrade" 2>/dev/null | grep -E '^\.(manifest|release)\.' || true; }
wrote(){ grep -q '^wrote ' "$LAST_LOG"; }

expect_fail(){
  local name="$1" ws="$2" ver="$3" gatesf="$4"; shift 4
  local h ok=1
  h="$(hashm "$ws")"
  run "$ws" "$ver" "$gatesf" "$@"
  [[ "$LAST_CODE" == 1 ]] || ok=0
  [[ "$(hashm "$ws")" == "$h" ]] || ok=0
  [[ -z "$(leftovers "$ws")" ]] || ok=0
  if wrote; then ok=0; fi
  if [[ "$ok" == 1 ]]; then echo "PASS $name"; else echo "FAIL $name (exit=$LAST_CODE)"; sed -n 1,6p "$LAST_LOG"; fail=1; fi
}

ws="$TMP/ok"; mk "$ws"
run "$ws" v2026.12 "$ws/gates.tsv" "${ARGS[@]}"
ok_ledger="$ws/.fan-skills/f-yudao-upstream-upgrade/v2026.12.md"
if [[ "$LAST_CODE" == 0 && -f "$ok_ledger" ]] \
  && grep -q '^## 门禁' "$ok_ledger" \
  && grep -q '| 静态 | PASS |' "$ok_ledger" \
  && grep -q '^## fan SQL 跟随' "$ok_ledger" \
  && grep -qxF '| 提交 | aaaa | cccc |' "$ok_ledger" \
  && grep -qxF '| fan SQL 提交 | 无 | - |' "$ok_ledger" \
  && grep -qxF '| fan SQL diff | 无 | - |' "$ok_ledger" \
  && grep -qxF '| SQL 报告 | 无 | - |' "$ok_ledger" \
  && grep -qxF '| 报告 | 无 |' "$ok_ledger" \
  && grep -qxF '| 提交 | 无 |' "$ok_ledger" \
  && [[ "$(jq -r '.lastRelease' "$ws/.fan-skills/f-yudao-upstream-upgrade/manifest.json")" == v2026.12 ]] \
  && wrote; then
  echo "PASS good release writes ledger + lastRelease"
else
  echo "FAIL good release (exit=$LAST_CODE)"; sed -n 1,10p "$LAST_LOG"; fail=1
fi

# 显式传三个可选参数：fan SQL 提交 / diff / 报告落进事实表与 fan SQL 跟随节。
ws="$TMP/sql"; mk "$ws"
SQLARGS=(--backend-sql-commit beef --backend-sql-diff '3 files changed, 10 insertions(+), 2 deletions(-)' --sql-report '.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md')
run "$ws" v2026.12 "$ws/gates.tsv" "${ARGS[@]}" "${SQLARGS[@]}"
sql_ledger="$ws/.fan-skills/f-yudao-upstream-upgrade/v2026.12.md"
if [[ "$LAST_CODE" == 0 && -f "$sql_ledger" ]] \
  && grep -q '^## fan SQL 跟随' "$sql_ledger" \
  && grep -qxF '| fan SQL 提交 | beef | - |' "$sql_ledger" \
  && grep -qxF '| fan SQL diff | 3 files changed, 10 insertions(+), 2 deletions(-) | - |' "$sql_ledger" \
  && grep -qxF '| SQL 报告 | .fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md | - |' "$sql_ledger" \
  && grep -qxF '| 报告 | .fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md |' "$sql_ledger" \
  && grep -qxF '| 提交 | beef |' "$sql_ledger" \
  && [[ "$(jq -r '.lastRelease' "$ws/.fan-skills/f-yudao-upstream-upgrade/manifest.json")" == v2026.12 ]] \
  && wrote; then
  echo "PASS fan SQL flags written to ledger"
else
  echo "FAIL fan SQL flags (exit=$LAST_CODE)"; sed -n 1,12p "$LAST_LOG"; fail=1
fi

# 显式传空串：归一化为“无”，三行事实都写“无”。
ws="$TMP/empty-sql"; mk "$ws"
run "$ws" v2026.12 "$ws/gates.tsv" "${ARGS[@]}" --backend-sql-commit "" --backend-sql-diff "" --sql-report ""
empty_ledger="$ws/.fan-skills/f-yudao-upstream-upgrade/v2026.12.md"
if [[ "$LAST_CODE" == 0 && -f "$empty_ledger" ]] \
  && grep -qxF '| fan SQL 提交 | 无 | - |' "$empty_ledger" \
  && grep -qxF '| fan SQL diff | 无 | - |' "$empty_ledger" \
  && grep -qxF '| SQL 报告 | 无 | - |' "$empty_ledger"; then
  echo "PASS empty fan SQL flags normalized to 无"
else
  echo "FAIL empty fan SQL flags (exit=$LAST_CODE)"; sed -n 1,12p "$LAST_LOG"; fail=1
fi

# SQL 已 amend 进 merge：只传 --sql-report，台账 fan SQL 提交/diff 记“无”，报告保留路径。
ws="$TMP/sql-in-merge"; mk "$ws"
run "$ws" v2026.12 "$ws/gates.tsv" "${ARGS[@]}" --sql-report '.fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md'
merge_ledger="$ws/.fan-skills/f-yudao-upstream-upgrade/v2026.12.md"
if [[ "$LAST_CODE" == 0 && -f "$merge_ledger" ]] \
  && grep -qxF '| fan SQL 提交 | 无 | - |' "$merge_ledger" \
  && grep -qxF '| fan SQL diff | 无 | - |' "$merge_ledger" \
  && grep -qxF '| SQL 报告 | .fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md | - |' "$merge_ledger" \
  && grep -qxF '| 报告 | .fan-skills/f-yudao-upstream-upgrade/sql/v2026.12.md |' "$merge_ledger"; then
  echo "PASS SQL amended into merge keeps report path"
else
  echo "FAIL SQL amended into merge (exit=$LAST_CODE)"; sed -n 1,12p "$LAST_LOG"; fail=1
fi

# --help 必须列出三个可选参数；退出码 0。
help_log="$TMP/help.log"; help_code=0
bash "$SCRIPT" --help >"$help_log" 2>&1 || help_code=$?
if [[ "$help_code" == 0 ]] \
  && grep -q -- '--backend-sql-commit' "$help_log" \
  && grep -q -- '--backend-sql-diff' "$help_log" \
  && grep -q -- '--sql-report' "$help_log"; then
  echo "PASS help lists optional fan SQL flags"
else
  echo "FAIL help lists optional fan SQL flags (exit=$help_code)"; sed -n 1,6p "$help_log"; fail=1
fi

ws="$TMP/bad-version"; mk "$ws"; expect_fail "reject v2026.1" "$ws" v2026.1 "$ws/gates.tsv" "${ARGS[@]}"
ws="$TMP/no-v"; mk "$ws"; expect_fail "reject 2026.12" "$ws" 2026.12 "$ws/gates.tsv" "${ARGS[@]}"

# 缺一个必填参数（--backend-diff）：exit 1、manifest 不变、无临时文件残留。
ws="$TMP/no-backend-diff"; mk "$ws"
h="$(hashm "$ws")"; LAST_CODE=0
bash "$SCRIPT" --workspace "$ws" --version v2026.12 --gates-file "$ws/gates.tsv" \
  --backend-commit aaaa --frontend-commit cccc --frontend-diff '2 files changed' \
  --backend-conflicts '1/0' --frontend-conflicts '2/1' >"$LAST_LOG" 2>&1 || LAST_CODE=$?
if [[ "$LAST_CODE" == 1 && "$(hashm "$ws")" == "$h" && -z "$(leftovers "$ws")" ]] \
  && ! wrote && grep -q -- '--backend-diff required' "$LAST_LOG"; then
  echo "PASS missing required --backend-diff"
else
  echo "FAIL missing required --backend-diff (exit=$LAST_CODE)"; sed -n 1,6p "$LAST_LOG"; fail=1
fi
ws="$TMP/traversal"; mk "$ws"; expect_fail "reject path traversal" "$ws" 'v2026.12/../../etc' "$ws/gates.tsv" "${ARGS[@]}"
ws="$TMP/dotdot"; mk "$ws"; expect_fail "reject dotdot" "$ws" 'v2026.12/..' "$ws/gates.tsv" "${ARGS[@]}"
ws="$TMP/no-gates"; mk "$ws"; expect_fail "missing gates" "$ws" v2026.12 "$ws/nope.tsv" "${ARGS[@]}"
ws="$TMP/empty-gates"; mk "$ws"; : > "$ws/gates.tsv"; expect_fail "empty gates" "$ws" v2026.12 "$ws/gates.tsv" "${ARGS[@]}"
ws="$TMP/no-manifest"; mkdir -p "$ws/.fan-skills/f-yudao-upstream-upgrade"; printf '静态\tPASS\tx\n' > "$ws/gates.tsv"
expect_fail "missing manifest" "$ws" v2026.12 "$ws/gates.tsv" "${ARGS[@]}"
ws="$TMP/bad-json"; mk "$ws"; printf '{bad json\n' > "$ws/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
expect_fail "invalid manifest json" "$ws" v2026.12 "$ws/gates.tsv" "${ARGS[@]}"
ws="$TMP/no-field"; mk "$ws"; jq 'del(.repos.frontend.version)' "$ws/.fan-skills/f-yudao-upstream-upgrade/manifest.json" > "$ws/m.json" && mv "$ws/m.json" "$ws/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
expect_fail "missing manifest field" "$ws" v2026.12 "$ws/gates.tsv" "${ARGS[@]}"

ws="$TMP/exists"; mk "$ws"; printf 'old ledger\n' > "$ws/.fan-skills/f-yudao-upstream-upgrade/v2026.12.md"
h="$(hashm "$ws")"; run "$ws" v2026.12 "$ws/gates.tsv" "${ARGS[@]}"
if [[ "$LAST_CODE" == 1 && "$(hashm "$ws")" == "$h" && "$(cat "$ws/.fan-skills/f-yudao-upstream-upgrade/v2026.12.md")" == 'old ledger' ]] && ! wrote; then
  echo "PASS existing ledger refused"
else
  echo "FAIL existing ledger refused (exit=$LAST_CODE)"; sed -n 1,6p "$LAST_LOG"; fail=1
fi

ws="$TMP/symlink"; mk "$ws"; victim="$TMP/victim.md"; printf 'victim\n' > "$victim"
ln -s "$victim" "$ws/.fan-skills/f-yudao-upstream-upgrade/v2026.12.md"
h="$(hashm "$ws")"; run "$ws" v2026.12 "$ws/gates.tsv" "${ARGS[@]}"
if [[ "$LAST_CODE" == 1 && "$(hashm "$ws")" == "$h" && "$(cat "$victim")" == 'victim' && -L "$ws/.fan-skills/f-yudao-upstream-upgrade/v2026.12.md" ]] && ! wrote; then
  echo "PASS symlinked ledger not followed"
else
  echo "FAIL symlinked ledger not followed (exit=$LAST_CODE)"; sed -n 1,6p "$LAST_LOG"; fail=1
fi

if [[ "$fail" -ne 0 ]]; then echo "RECORD-RELEASE CHECKS FAILED"; exit 1; fi
echo "RECORD-RELEASE CHECKS PASSED"
