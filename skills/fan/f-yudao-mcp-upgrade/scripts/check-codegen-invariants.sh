#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=lib.sh
source "$(cd "$(dirname "$0")" && pwd)/lib.sh"

WORKSPACE=""
REF=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace) WORKSPACE="$2"; shift 2 ;;
    --workspace=*) WORKSPACE="${1#*=}"; shift ;;
    --ref) REF="$2"; shift 2 ;;
    --ref=*) REF="${1#*=}"; shift ;;
    --help|-h) echo "usage: check-codegen-invariants.sh [--workspace DIR] [--ref GIT_REF]"; exit 0 ;;
    *) die "unknown arg $1" ;;
  esac
done
[[ -n "$WORKSPACE" ]] || WORKSPACE="$(resolve_workspace)"
WORKSPACE="$(cd "$WORKSPACE" && pwd -P)"
require_cmd git
require_cmd rg
require_cmd jq

MAN="$WORKSPACE/.fan-skills/f-yudao-mcp-upgrade/manifest.json"
[[ -f "$MAN" ]] || die "missing $MAN"
BOOT="$WORKSPACE/$(jq -r '.repos.backend.path' "$MAN")"
[[ -d "$BOOT" ]] || die "missing backend at $BOOT"

if [[ -n "$REF" ]]; then
  git -C "$BOOT" rev-parse --verify --quiet "$REF" >/dev/null || die "bad ref $REF"
fi

fail=0
ok()  { echo "PASS $1"; }
bad() { echo "FAIL $1 (got $2, want $3)"; fail=1; }
chk() { [[ "$2" == "$3" ]] && ok "$1" || bad "$1" "$2" "$3"; }

count_files() { # $1=ERE $2=path under backend
  local pattern=$1 rel=$2 out
  if [[ -n "$REF" ]]; then
    out=$(git -C "$BOOT" grep -l -E "$pattern" "$REF" -- "$rel" 2>/dev/null || true)
  else
    out=$(rg -l -e "$pattern" "$BOOT/$rel" 2>/dev/null || true)
  fi
  if [[ -z "$out" ]]; then
    echo 0
  else
    printf '%s\n' "$out" | wc -l | tr -d ' '
  fi
}

want() { jq -r ".codegen.invariants[\"$1\"] // empty" "$MAN"; }

need_count() { # $1=label $2=key $3=pattern $4=path
  local v
  v=$(want "$2")
  [[ -n "$v" ]] || die "manifest missing codegen.invariants.$2"
  chk "$1" "$(count_files "$3" "$4")" "$v"
}

need_count "I-01 java package lines using businessName" \
  businessNamePackageJavaPackageLines '^package .*businessName\}' \
  'yudao-module-infra/src/main/resources/codegen/java'
need_count "I-02 extends baseDOSimpleName" \
  baseDOSimpleNameTemplates 'extends \$\{baseDOSimpleName\}' \
  'yudao-module-infra/src/main/resources/codegen'
need_count "I-02 hardcoded extends BaseDO" \
  hardcodedBaseDoTemplates 'extends BaseDO' \
  'yudao-module-infra/src/main/resources/codegen'
need_count "I-04 exportEnable vm files" \
  exportEnableTemplates 'exportEnable' \
  'yudao-module-infra/src/main/resources/codegen'
need_count "I-05 KeySequence guard vm files" \
  keySequenceGuardTemplates "dbType\\.name\\(\\) != 'MYSQL'" \
  'yudao-module-infra/src/main/resources/codegen'
need_count "I-06 colWidth vm files" \
  colWidthTemplates 'colWidth' \
  'yudao-module-infra/src/main/resources/codegen'
need_count "I-09 cn.idev.excel vm files" \
  cnIdevExcelTemplates 'cn\.idev\.excel' \
  'yudao-module-infra/src/main/resources/codegen'
need_count "I-09 fesod annotation vm files" \
  fesodAnnotationTemplates 'org\.apache\.fesod\.sheet\.annotation' \
  'yudao-module-infra/src/main/resources/codegen'
need_count "I-11 DO import dedupe" \
  doImportDedupeTemplates 'importLocalDateTime' \
  'yudao-module-infra/src/main/resources/codegen/java/dal'
need_count "I-11b DO BigDecimal import dedupe" \
  doImportBigDecimalTemplates 'importBigDecimal' \
  'yudao-module-infra/src/main/resources/codegen/java/dal'
need_count "I-12 vue3 api list result filter" \
  apiListResultFilterTemplates 'listOperationResult' \
  'yudao-module-infra/src/main/resources/codegen/vue3/api'
need_count "I-13 vue3 api nullable suffix" \
  apiNullableOptionalTemplates 'nullSuffix' \
  'yudao-module-infra/src/main/resources/codegen/vue3/api'
need_count "I-14 vue3 datetime form" \
  datetimeFormTemplates 'type="datetime"' \
  'yudao-module-infra/src/main/resources/codegen/vue3/views'

while IFS= read -r p; do
  [[ -z "$p" || "$p" == null ]] && continue
  if [[ -n "$REF" ]]; then
    git -C "$BOOT" cat-file -e "$REF:$p" 2>/dev/null && ok "I-07 $p" || bad "I-07 $p" missing present
  else
    [[ -f "$BOOT/$p" ]] && ok "I-07 $p" || bad "I-07 $p" missing present
  fi
done < <(jq -r '.codegen.mcpOnly[]?' "$MAN")

pair() { # $1=label $2=java ERE $3=vm ERE
  local b r
  if [[ -n "$REF" ]]; then
    b=$(git -C "$BOOT" grep -l -E "$2" "$REF" -- '*.java' 2>/dev/null | wc -l | tr -d ' ' || true)
    r=$(git -C "$BOOT" grep -l -E "$3" "$REF" -- '*.vm' 2>/dev/null | wc -l | tr -d ' ' || true)
  else
    b=$(rg -l -e "$2" "$BOOT" --glob '*.java' 2>/dev/null | wc -l | tr -d ' ' || true)
    r=$(rg -l -e "$3" "$BOOT" --glob '*.vm' 2>/dev/null | wc -l | tr -d ' ' || true)
  fi
  b=${b:-0}
  r=${r:-0}
  if [[ "$b" -gt 0 && "$r" -gt 0 ]]; then
    ok "I-08 $1 pairing (bind=$b readers=$r)"
  else
    bad "I-08 $1 pairing" "bind=$b,readers=$r" "both>0"
  fi
}
pair "codegenHelper" 'new CodegenHelper\(\)' 'codegenHelper'
pair "baseDOSimpleName" 'baseDOSimpleName' 'baseDOSimpleName'

# I-10：子表 DO 的 package 与落盘目录都跟主表。
# package 用 table.businessNamePackage；目录占位符用 ${table.businessName}（引擎再 normalizeToPath）。
vm_rel='yudao-module-infra/src/main/resources/codegen/java/dal/do_sub.vm'
eng_rel='yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen/inner/CodegenEngine.java'
if [[ -n "$REF" ]]; then
  pkg=$(git -C "$BOOT" show "$REF:$vm_rel" 2>/dev/null | sed -n '3p' || true)
  path=$(git -C "$BOOT" show "$REF:$eng_rel" 2>/dev/null | rg -n 'dal/do_sub' -A 1 | rg 'javaModuleImplMainFilePath' || true)
elif [[ -f "$BOOT/$vm_rel" && -f "$BOOT/$eng_rel" ]]; then
  pkg=$(sed -n '3p' "$BOOT/$vm_rel")
  path=$(rg -n 'dal/do_sub' -A 1 "$BOOT/$eng_rel" | rg 'javaModuleImplMainFilePath' || true)
else
  pkg=""
  path=""
fi
ok_pkg=0
ok_path=0
[[ "$pkg" == *'${table.moduleName}'* && "$pkg" == *'${table.businessNamePackage}'* && "$pkg" != *'subTable.businessNamePackage'* ]] && ok_pkg=1
[[ "$path" == *'dal/dataobject/${table.businessName}/${subTable.className}DO'* ]] && ok_path=1
if [[ $ok_pkg -eq 1 && $ok_path -eq 1 ]]; then
  ok "I-10 sub DO follows master package and directory"
else
  bad "I-10 sub DO follows master package and directory" "package_master=$ok_pkg,path_master=$ok_path" "both 1"
fi

[[ $fail -eq 0 ]] && echo "CODEGEN-INVARIANTS PASSED" || { echo "CODEGEN-INVARIANTS FAILED"; exit 1; }
