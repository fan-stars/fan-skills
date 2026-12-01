#!/usr/bin/env bash
set -uo pipefail
ROOT="${1:?fixture root}"
boot="$ROOT/yudao-boot-mini"; vue="$ROOT/yudao-ui-admin-vue3"
fail=0
chk(){ local n="$1"; shift; if "$@"; then echo "PASS $n"; else echo "FAIL $n"; fail=1; fi; }
backup_of(){ git -C "$1" for-each-ref --sort=-refname --format='%(refname:short)' refs/heads/backup | head -1; }
boot_backup=$(backup_of "$boot"); vue_backup=$(backup_of "$vue")

chk "boot backup" test -n "$boot_backup"
chk "vue backup" test -n "$vue_backup"
chk "boot script removed" test ! -d "$boot/script"
chk "boot codegen removed" test ! -d "$boot/yudao-module-infra/src/main/resources/codegen"
chk "boot codegen controller removed" test ! -d "$boot/yudao-module-infra/src/main/java/demo/controller/admin/codegen"
chk "boot demo controller removed" test ! -d "$boot/yudao-module-infra/src/main/java/demo/controller/admin/demo"
chk "boot db controller removed" test ! -d "$boot/yudao-module-infra/src/main/java/demo/controller/admin/db"
chk "boot impl kept" test -f "$boot/yudao-module-infra/src/main/java/demo/api/config/ConfigApiImpl.java"
chk "boot interface removed" test ! -f "$boot/yudao-module-infra/src/main/java/demo/api/config/ConfigApi.java"
chk "boot system kept" test -f "$boot/yudao-module-system/keep.txt"
chk "boot framework new kept" test -f "$boot/yudao-framework/new/NewStarter.txt"
chk "vue ai1 removed" test ! -d "$vue/src/views/ai1"
chk "vue api ai1 removed" test ! -d "$vue/src/api/ai1"
chk "vue excel import removed" test ! -d "$vue/src/components/ExcelImportForm"
chk "vue report views removed" test ! -d "$vue/src/views/report"
chk "vue report api removed" test ! -d "$vue/src/api/report"
chk "vue api kept" test -f "$vue/src/api/infra/.keep"
chk "vue robot kept" test -f "$vue/src/views/system/robot/index.vue"
chk "vue robot route kept" grep -q '/system/robot' "$vue/src/router/modules/remaining.ts"
chk "boot framework kept" grep -qx 'local wording v2' "$boot/yudao-framework/keep.txt"
chk "boot one commit" test "$(git -C "$boot" rev-list --count --first-parent "$boot_backup"..HEAD)" = 1
chk "vue one commit" test "$(git -C "$vue" rev-list --count --first-parent "$vue_backup"..HEAD)" = 1
no_report(){ ! grep -q '/report' "$1"; }
no_markers(){ ! grep -rqE --exclude-dir=.git '^(<<<<<<<|=======$|>>>>>>>)' "$1"; }
chk "boot no markers" no_markers "$boot"
chk "vue no markers" no_markers "$vue"
chk "vue report route removed" no_report "$vue/src/router/modules/remaining.ts"
chk "boot merge commit" test "$(git -C "$boot" rev-list --parents -n1 HEAD | wc -w | tr -d ' ')" = 3
chk "vue merge commit" test "$(git -C "$vue" rev-list --parents -n1 HEAD | wc -w | tr -d ' ')" = 3
chk "boot backup baseline" test "$(git -C "$boot" rev-parse "$boot_backup")" = "$(cat "$ROOT/expected-boot.sha")"
chk "vue backup baseline" test "$(git -C "$vue" rev-parse "$vue_backup")" = "$(cat "$ROOT/expected-vue.sha")"

chk "boot one paramShape" test "$(grep -o paramShape "$boot/yudao-module-infra/src/main/java/demo/JobRespVO.java" | wc -l | tr -d ' ')" = 1
chk "boot remote unchanged" test "$(git -C "$ROOT/remotes/boot.git" rev-parse master)" = "$(cat "$ROOT/expected-boot.sha")"
chk "vue remote unchanged" test "$(git -C "$ROOT/remotes/vue.git" rev-parse master)" = "$(cat "$ROOT/expected-vue.sha")"
chk "ledger written" test -f "$ROOT/.fan-skills/f-yudao-upstream-upgrade/v2026.12.md"
chk "ledger gates" grep -q '^## 门禁' "$ROOT/.fan-skills/f-yudao-upstream-upgrade/v2026.12.md"

if [[ "$fail" -ne 0 ]]; then echo "FIXTURE CHECKS FAILED"; exit 1; fi
echo "FIXTURE CHECKS PASSED"
