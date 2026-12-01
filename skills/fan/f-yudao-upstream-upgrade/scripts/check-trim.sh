#!/usr/bin/env bash
# 按 manifest 校验两仓裁剪后的静态形态。
set -uo pipefail
export LC_ALL=C
while [[ $# -gt 0 ]]; do case "$1" in
  --workspace) WORKSPACE="$2"; shift 2;;
  --help) echo "usage: check-trim.sh [--workspace DIR]"; exit 0;;
  *) echo "unknown arg $1" >&2; exit 1;;
esac; done
ROOT="${WORKSPACE:-$PWD}"
MANIFEST="$ROOT/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
[[ -f "$MANIFEST" ]] || { echo "FAIL manifest missing: $MANIFEST"; echo "CHECK-TRIM FAILED"; exit 1; }
bpath="$(jq -r '.repos.backend.path // empty' "$MANIFEST")"
fpath="$(jq -r '.repos.frontend.path // empty' "$MANIFEST")"
[[ -n "$bpath" && -n "$fpath" ]] || { echo "FAIL repos.*.path missing in $MANIFEST"; echo "CHECK-TRIM FAILED"; exit 1; }
BOOT="$ROOT/$bpath"
VUE="$ROOT/$fpath"
fail=0

check() {
  local name="$1"; shift
  if "$@"; then echo "PASS $name"; else echo "FAIL $name"; fail=1; fi
}

check "boot no unmerged" bash -c "[[ \$(git -C '$BOOT' ls-files -u | wc -l | tr -d ' ') == 0 ]]"
check "boot no markers" bash -c "! grep -rqE '^(<<<<<<<|>>>>>>>)' --include='*.java' --include='*.xml' '$BOOT/yudao-framework' '$BOOT/yudao-module-system' '$BOOT/yudao-module-infra' '$BOOT/yudao-server'"
check "boot no script/" bash -c "[[ -z \"\$(git -C '$BOOT' ls-files 'script/*')\" ]]"
check "boot two modules" bash -c "[[ \$(grep -c '<module>yudao-module' '$BOOT/pom.xml') == 2 ]]"
pat="$(jq -r '.repos.backend.revisionPattern // empty' "$MANIFEST")"
[[ -n "$pat" ]] || { echo "FAIL boot revisionPattern missing"; echo "CHECK-TRIM FAILED"; exit 1; }
check "boot revision" bash -c "grep -qF \"$pat\" '$BOOT/pom.xml'"
check "boot no generator" bash -c "! grep -qE 'mybatis-plus-generator|velocity-engine-core|velocity.version' '$BOOT/yudao-dependencies/pom.xml'"
check "boot web-rest kept" bash -c "grep -q 'yudao-spring-boot-starter-web-rest' '$BOOT/yudao-dependencies/pom.xml'"
check "boot no codegen/demo/db" bash -c "[[ -z \"\$(git -C '$BOOT' ls-files \
  'yudao-module-infra/src/main/resources/codegen/**' \
  'yudao-module-infra/src/main/java/**/codegen/**' \
  'yudao-module-infra/src/main/java/**/demo/**' \
  'yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/controller/admin/db/**' \
  'yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/db/**' \
  'yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/dal/dataobject/db/**' \
  'yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/dal/mysql/db/**' \
  'yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/api/config/ConfigApi.java')\" ]]"

check "vue no unmerged" bash -c "[[ \$(git -C '$VUE' ls-files -u | wc -l | tr -d ' ') == 0 ]]"
check "vue views whitelist" bash -c "[[ \"\$(ls '$VUE/src/views' | sort | tr '\n' ' ')\" == 'Error Home IFrame Login Profile Redirect infra system ' ]]"
check "vue api whitelist" bash -c "[[ \"\$(ls '$VUE/src/api' | sort | tr '\n' ' ')\" == 'infra login system ' ]]"
check "vue no business components" bash -c "! ls '$VUE/src/components' | grep -qE '^(AppLinkInput|DiyEditor|ExcelImportForm|SimpleProcessDesignerV2|Tinyflow|bpmnProcessDesigner)$'"
check "vue no ai1 imports" bash -c "! grep -rqE \"@/(views|api)/ai1\" '$VUE/src'"

if [[ "$fail" -ne 0 ]]; then echo "CHECK-TRIM FAILED"; exit 1; fi
echo "CHECK-TRIM PASSED"
