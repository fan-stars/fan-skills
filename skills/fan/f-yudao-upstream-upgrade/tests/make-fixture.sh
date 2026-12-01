#!/usr/bin/env bash
# 造最小升级工作区：两个 git 仓 + bare remote + manifest。
set -euo pipefail
ROOT="${1:-/tmp/yudao-upgrade-fixture}"
created=0
if [[ ! -d "$ROOT" ]]; then mkdir -p "$ROOT"; created=1; fi
ROOT="$(cd "$ROOT" && pwd -P)"
if [[ "$ROOT" == "/" || "$ROOT" == "$HOME" ]]; then echo "refuse ROOT=$ROOT" >&2; exit 1; fi
if [[ "$created" == 0 && -n "$(ls -A "$ROOT" 2>/dev/null)" && ! -f "$ROOT/.fixture-root" ]]; then
  echo "refuse: $ROOT is not a fixture root" >&2; exit 1
fi
rm -rf "$ROOT"; mkdir -p "$ROOT"/{.fan-skills/f-yudao-upstream-upgrade,remotes}
touch "$ROOT/.fixture-root"

init_repo(){
  git -C "$1" init -q -b master
  git -C "$1" config user.email fixture@example.com
  git -C "$1" config user.name fixture
  git -C "$1" config commit.gpgsign false
}

boot="$ROOT/yudao-boot-mini"
mkdir -p "$boot"
init_repo "$boot"
mkdir -p "$boot/yudao-module-system" \
         "$boot/yudao-module-infra/src/main/java/demo/api/config" \
         "$boot/yudao-module-infra/src/main/java/demo/controller/admin" \
         "$boot/yudao-module-infra/src/main/resources" \
         "$boot/yudao-framework"
echo system > "$boot/yudao-module-system/keep.txt"
cat > "$boot/pom.xml" <<'XML'
<project><modules>
  <module>yudao-module-system</module>
  <module>yudao-module-infra</module>
</modules></project>
XML
cat > "$boot/yudao-module-infra/src/main/java/demo/JobRespVO.java" <<'JAVA'
package demo;
public class JobRespVO {
    private String a1;
    private String a2;
    private String a3;
    private String handlerParam;
    private String z1;
    private String z2;
    private String z3;
}
JAVA
cat > "$boot/yudao-framework/keep.txt" <<'EOF'
local wording
EOF
cat > "$boot/yudao-module-infra/src/main/java/demo/api/config/ConfigApi.java" <<'JAVA'
package demo.api.config;
public interface ConfigApi { String get(String key); }
JAVA
cat > "$boot/yudao-module-infra/src/main/java/demo/api/config/ConfigApiImpl.java" <<'JAVA'
package demo.api.config;
public class ConfigApiImpl { public String get(String key) { return null; } }
JAVA
git -C "$boot" add -A && git -C "$boot" commit -q -m baseline
git -C "$boot" checkout -q -b upstream

mkdir -p "$boot/script/jenkins" \
         "$boot/yudao-module-infra/src/main/resources/codegen" \
         "$boot/yudao-module-infra/src/main/java/demo/controller/admin/codegen" \
         "$boot/yudao-module-infra/src/main/java/demo/controller/admin/demo" \
         "$boot/yudao-module-infra/src/main/java/demo/controller/admin/db" \
         "$boot/yudao-framework/new"
cat > "$boot/script/jenkins/Jenkinsfile" <<'EOF'
pipeline { agent any }
EOF
cat > "$boot/yudao-module-infra/src/main/resources/codegen/Template.java" <<'EOF'
class Template {}
EOF
for d in codegen demo db; do
  cat > "$boot/yudao-module-infra/src/main/java/demo/controller/admin/$d/C.java" <<EOF
package demo.controller.admin.$d;
public class C {}
EOF
done
cat > "$boot/yudao-module-infra/src/main/java/demo/api/config/ConfigApi.java" <<'JAVA'
package demo.api.config;
public interface ConfigApi { String get(String key); String put(String key, String value); }
JAVA
cat > "$boot/yudao-framework/new/NewStarter.txt" <<'EOF'
upstream starter
EOF
cat > "$boot/yudao-framework/keep.txt" <<'EOF'
upstream wording
EOF
python3 - "$boot" <<'PY'
import sys
p=sys.argv[1]+'/yudao-module-infra/src/main/java/demo/JobRespVO.java'
s=open(p).read(); old='    private String a1;\n'
assert old in s, 'anchor a1 missing'
open(p,'w').write(s.replace(old, '    private String paramShape;\n'+old, 1))
PY
git -C "$boot" add -A && git -C "$boot" commit -q -m "upstream v2026.12"
git -C "$boot" checkout -q master
echo "local wording v2" > "$boot/yudao-framework/keep.txt"
python3 - "$boot" <<'PY'
import sys
p=sys.argv[1]+'/yudao-module-infra/src/main/java/demo/JobRespVO.java'
s=open(p).read(); old='    private String z3;\n'
assert old in s, 'anchor z3 missing'
open(p,'w').write(s.replace(old, old+'    private String paramShape;\n', 1))
PY
git -C "$boot" add -A && git -C "$boot" commit -q -m "local: paramShape + wording"
git init -q --bare "$ROOT/remotes/boot.git"
git -C "$boot" remote add origin "$ROOT/remotes/boot.git"
git -C "$boot" push -q -u origin master
git -C "$boot" rev-parse master > "$ROOT/expected-boot.sha"

vue="$ROOT/yudao-ui-admin-vue3"
mkdir -p "$vue"
init_repo "$vue"
mkdir -p "$vue/src/views/ai1/mcp" "$vue/src/views/infra" "$vue/src/views/system" \
         "$vue/src/api/ai1" "$vue/src/api/infra" "$vue/src/api/login" "$vue/src/api/system" \
         "$vue/src/components/ExcelImportForm" "$vue/src/router/modules"
for v in Error Home IFrame Login Profile Redirect infra system report; do
  mkdir -p "$vue/src/views/$v"; echo "$v" > "$vue/src/views/$v/.keep"
done
for a in infra login system report; do mkdir -p "$vue/src/api/$a"; echo "$a" > "$vue/src/api/$a/.keep"; done
echo old > "$vue/src/api/ai1/.keep"
cat > "$vue/src/views/ai1/mcp/index.vue" <<'EOF'
<template><div>mcp</div></template>
EOF
cat > "$vue/src/components/ExcelImportForm/index.vue" <<'EOF'
<template><div>excel</div></template>
EOF
cat > "$vue/src/router/modules/remaining.ts" <<'EOF'
export default [{ path: '/old' }]
EOF
git -C "$vue" add -A && git -C "$vue" commit -q -m baseline
git -C "$vue" checkout -q -b upstream
mkdir -p "$vue/src/views/ai1/mcp/my"
git -C "$vue" mv src/views/ai1/mcp/index.vue src/views/ai1/mcp/my/index.vue
cat >> "$vue/src/router/modules/remaining.ts" <<'EOF'
export const report = [{ path: '/report' }]
EOF
git -C "$vue" add -A && git -C "$vue" commit -q -m "upstream rename + report"
git -C "$vue" checkout -q master
mkdir -p "$vue/src/views/system/robot"
git -C "$vue" mv src/views/ai1/mcp/index.vue src/views/system/robot/index.vue
git -C "$vue" rm -r -q src/api/ai1
git -C "$vue" rm -r -q src/components/ExcelImportForm
cat >> "$vue/src/router/modules/remaining.ts" <<'EOF'
export const robot = [{ path: '/system/robot' }]
EOF
git -C "$vue" add -A && git -C "$vue" commit -q -m "local: robot rename"
git init -q --bare "$ROOT/remotes/vue.git"
git -C "$vue" remote add origin "$ROOT/remotes/vue.git"
git -C "$vue" push -q -u origin master
git -C "$vue" rev-parse master > "$ROOT/expected-vue.sha"

jq -n \
  --arg bb "$(cat "$ROOT/expected-boot.sha")" \
  --arg vb "$(cat "$ROOT/expected-vue.sha")" \
  '{repos: {
      backend: {path: "yudao-boot-mini", branch: "master", baseline: $bb, target: "upstream", version: "2026.12-jdk25-SNAPSHOT", revisionPattern: "<revision>2026.12-jdk25-SNAPSHOT</revision>"},
      frontend: {path: "yudao-ui-admin-vue3", branch: "master", baseline: $vb, target: "upstream", version: "2026.12-snapshot"}
    },
    trim: {
      backend: {deletePaths: ["script", "yudao-module-infra/src/main/resources/codegen", "yudao-module-infra/src/main/java/demo/controller/admin/codegen", "yudao-module-infra/src/main/java/demo/controller/admin/demo", "yudao-module-infra/src/main/java/demo/controller/admin/db", "yudao-module-infra/src/main/java/demo/api/config/ConfigApi.java"]},
      frontend: {deletePaths: ["src/views/ai1", "src/api/ai1", "src/views/report", "src/api/report", "src/components/ExcelImportForm"]}
    },
    lastRelease: "v2026.11"}' > "$ROOT/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
cat > "$ROOT/.fan-skills/f-yudao-upstream-upgrade/README.md" <<'MD'
夹具规则：只保留 system/infra；删除 script、codegen、demo、db、report、ConfigApi.java；ConfigApiImpl 保留。
framework 已同意：只解冲突，不整目录 checkout，保留本仓文案。
夹具只验合并/裁剪/单提交/推送门；五道门在真仓执行（K-10）。
MD
echo "fixture ready: $ROOT"
