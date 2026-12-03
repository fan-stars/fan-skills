#!/usr/bin/env bash
set -euo pipefail
SKILL_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
fail=0
command -v rg >/dev/null || { echo "FAIL rg missing from PATH"; exit 1; }
need() { [[ -f "$1" ]] || { echo "FAIL missing $1"; fail=1; }; }
need "$SKILL_ROOT/SKILL.md"
need "$SKILL_ROOT/scripts/preflight.sh"
need "$SKILL_ROOT/scripts/check-keep.sh"
need "$SKILL_ROOT/scripts/install.sh"
need "$SKILL_ROOT/tests/make-fixture.sh"
# 禁词：项目专有套件名（字面 mcp + - + test，避免本文件自命中）
pat="$(printf '%s-%s' mcp test)"
if rg -n --hidden -g '!tests/red-baseline.md' -g '!tests/fixture-checks.sh' -- "$pat" "$SKILL_ROOT"; then
  echo "FAIL forbidden suite literal in skill tree"
  fail=1
else
  echo "PASS no forbidden suite literal"
fi
# SSOT：仅 ~/.agents 或 ~/.cursor 全局技能目录
case "$SKILL_ROOT" in
  */.agents/skills/f-yudao-mcp-upgrade|*/.cursor/skills/f-yudao-mcp-upgrade) ;;
  *) echo "FAIL SSOT must be ~/.agents or ~/.cursor skill dir: $SKILL_ROOT" >&2; exit 1 ;;
esac
# 反例：模板 package 仍用原始 businessName，不变量脚本必须失败
FIX="$(mktemp -d)"
trap 'rm -rf "$FIX"' EXIT
mkdir -p "$FIX/.fan-skills/f-yudao-mcp-upgrade" \
  "$FIX/yudao-boot-mini/yudao-module-infra/src/main/resources/codegen/java/dal"
printf '%s\n' '# fixture' > "$FIX/AGENTS.md"
cat > "$FIX/.fan-skills/f-yudao-mcp-upgrade/manifest.json" << 'JSON'
{
  "repos": { "backend": { "path": "yudao-boot-mini" } },
  "codegen": {
    "mcpOnly": [],
    "invariants": {
      "businessNamePackageJavaPackageLines": 2,
      "baseDOSimpleNameTemplates": 2,
      "hardcodedBaseDoTemplates": 0,
      "exportEnableTemplates": 19,
      "keySequenceGuardTemplates": 2,
      "colWidthTemplates": 3,
      "cnIdevExcelTemplates": 0,
      "fesodAnnotationTemplates": 3,
      "doImportDedupeTemplates": 0,
      "doImportBigDecimalTemplates": 0,
      "apiListResultFilterTemplates": 0,
      "apiNullableOptionalTemplates": 0,
      "datetimeFormTemplates": 0
    }
  }
}
JSON
printf '%s\n' 'package ${table.businessName};' > "$FIX/yudao-boot-mini/yudao-module-infra/src/main/resources/codegen/java/dal/do.vm"
out=$(bash "$SKILL_ROOT/scripts/check-codegen-invariants.sh" --workspace "$FIX" 2>&1) && {
  echo "FAIL negative fixture was accepted"
  fail=1
}
if [[ "$out" == *"FAIL I-01"* ]]; then
  echo "PASS negative fixture rejected by I-01"
else
  echo "FAIL negative fixture did not fail on I-01"
  fail=1
fi
if [[ "$out" == *"ERROR:"* ]]; then
  echo "FAIL negative fixture failed on a missing key or tool, not on an assertion"
  fail=1
else
  echo "PASS negative fixture failed on assertions"
fi
exit "$fail"
