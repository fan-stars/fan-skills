#!/usr/bin/env bash
set -euo pipefail
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
cleanup(){ local rc=$?; if [[ "$rc" -eq 0 ]]; then rm -rf "$TMP"; else echo "logs kept: $TMP" >&2; fi; }
trap cleanup EXIT
run(){ local ws="$1" repo="$2" log; log="$TMP/$repo.log"; local code=0; WORKSPACE="$ws" bash "$SKILL/scripts/prepare-merge.sh" --repo "$repo" >"$log" 2>&1 || code=$?; echo "$code"; }

FX="$TMP/fx"
bash "$SKILL/tests/make-fixture.sh" "$FX" >/dev/null
code=$(run "$FX" frontend)
[[ "$code" == 2 ]] || { echo "FAIL prepare-merge exit=$code, want 2"; exit 1; }
git -C "$FX/yudao-ui-admin-vue3" status --porcelain=v1 | grep -qE '^(DD|AU|UD|UA|AA|UU) ' \
  || { echo "FAIL no unmerged conflict left"; exit 1; }

FX2="$TMP/bad-target"
bash "$SKILL/tests/make-fixture.sh" "$FX2" >/dev/null
jq '.repos.backend.target="deadbeef"' "$FX2/.fan-skills/f-yudao-upstream-upgrade/manifest.json" > "$FX2/m.json" && mv "$FX2/m.json" "$FX2/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
code=$(run "$FX2" backend)
[[ "$code" == 1 ]] || { echo "FAIL bad target exit=$code, want 1"; exit 1; }
grep -q 'merge failed (bad target?)' "$TMP/backend.log" || { echo "FAIL bad target message"; exit 1; }

FX3="$TMP/no-trim"
bash "$SKILL/tests/make-fixture.sh" "$FX3" >/dev/null
jq 'del(.trim.backend)' "$FX3/.fan-skills/f-yudao-upstream-upgrade/manifest.json" > "$FX3/m.json" && mv "$FX3/m.json" "$FX3/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
code=$(run "$FX3" backend)
[[ "$code" == 1 ]] || { echo "FAIL missing trim exit=$code, want 1"; exit 1; }
grep -q 'trim.backend.deletePaths missing or empty' "$TMP/backend.log" || { echo "FAIL missing trim message"; exit 1; }

FX4="$TMP/extra-du"
bash "$SKILL/tests/make-fixture.sh" "$FX4" >/dev/null
git -C "$FX4/yudao-boot-mini" rm -q yudao-framework/keep.txt
git -C "$FX4/yudao-boot-mini" commit -q -m "local: drop framework file"
code=$(run "$FX4" backend)
[[ "$code" == 1 ]] || { echo "FAIL unexpected DU exit=$code, want 1"; exit 1; }
grep -q 'unexpected DU path outside trim' "$TMP/backend.log" || { echo "FAIL extra DU message"; exit 1; }

FX5="$TMP/workspace-arg"
bash "$SKILL/tests/make-fixture.sh" "$FX5" >/dev/null
code=0
bash "$SKILL/scripts/prepare-merge.sh" --workspace "$FX5" --repo frontend >"$TMP/ws.log" 2>&1 || code=$?
[[ "$code" == 2 ]] || { echo "FAIL --workspace exit=$code, want 2"; exit 1; }

bash "$SKILL/tests/record-release-checks.sh"

echo "== sql-diff =="
bash "$SKILL/tests/sql-diff-checks.sh"

echo "== sql-gate =="
bash "$SKILL/tests/sql-gate-checks.sh"

echo "== sql-followup =="
bash "$SKILL/tests/sql-followup-checks.sh"

echo "FIXTURE GATES PASSED"
