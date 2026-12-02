#!/usr/bin/env bash
# 造最小 MCP 升级夹具：双假仓 + manifest/keep。
set -euo pipefail
ROOT="${1:-/tmp/yudao-mcp-upgrade-fixture}"
created=0
if [[ ! -d "$ROOT" ]]; then mkdir -p "$ROOT"; created=1; fi
ROOT="$(cd "$ROOT" && pwd -P)"
if [[ "$ROOT" == "/" || "$ROOT" == "$HOME" ]]; then echo "refuse ROOT=$ROOT" >&2; exit 1; fi
if [[ "$created" == 0 && -n "$(ls -A "$ROOT" 2>/dev/null)" && ! -f "$ROOT/.fixture-root" ]]; then
  echo "refuse: $ROOT is not a fixture root" >&2
  exit 1
fi
rm -rf "$ROOT"
mkdir -p "$ROOT"/{.fan-skills/f-yudao-mcp-upgrade,remotes}
touch "$ROOT/.fixture-root"
# minimal AGENTS so resolve_workspace works if scripts run against fixture as workspace
echo '# fixture' > "$ROOT/AGENTS.md"

init_repo() {
  git -C "$1" init -q -b release/mcp/master
  git -C "$1" config user.email fixture@example.com
  git -C "$1" config user.name fixture
  git -C "$1" config commit.gpgsign false
}

boot="$ROOT/yudao-boot-mini"
mkdir -p "$boot/yudao-module-mcp" \
  "$boot/yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen/inner" \
  "$boot/yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/framework/codegen" \
  "$boot/yudao-server/src/main/resources" \
  "$boot/yudao-dependencies"
init_repo "$boot"
cat > "$boot/pom.xml" <<'XML'
<project>
  <revision>2026.11-jdk25-SNAPSHOT</revision>
  <modules>
    <module>yudao-module-mcp</module>
    <module>yudao-module-infra</module>
  </modules>
</project>
XML
cat > "$boot/yudao-dependencies/pom.xml" <<'XML'
<project>
  <revision>2026.11-jdk25-SNAPSHOT</revision>
  <dependencyManagement>
    <dependencies>
      <dependency>
        <groupId>cn.iocoder.spring-ai</groupId>
        <artifactId>spring-ai-bom</artifactId>
        <version>2.1.0-jdk25-preview</version>
        <type>pom</type>
        <scope>import</scope>
      </dependency>
    </dependencies>
  </dependencyManagement>
</project>
XML
cat > "$boot/yudao-module-mcp/pom.xml" <<'XML'
<project>
  <dependencies>
    <dependency>
      <groupId>cn.iocoder.spring-ai</groupId>
      <artifactId>spring-ai-starter-mcp-server-webmvc</artifactId>
    </dependency>
  </dependencies>
</project>
XML
cat > "$boot/yudao-server/pom.xml" <<'XML'
<project>
  <dependencies>
    <dependency>
      <artifactId>yudao-module-mcp</artifactId>
    </dependency>
  </dependencies>
</project>
XML
cat > "$boot/yudao-module-infra/pom.xml" <<'XML'
<project>
  <dependencies>
    <dependency>
      <artifactId>mybatis-plus-generator</artifactId>
    </dependency>
    <dependency>
      <groupId>org.apache.velocity</groupId>
      <artifactId>velocity-engine-core</artifactId>
    </dependency>
  </dependencies>
</project>
XML
cat > "$boot/yudao-server/src/main/resources/application.yaml" <<'YAML'
spring:
  ai:
    mcp:
      server:
        enabled: true
yudao:
  codegen:
    base-package: cn.iocoder.yudao
security:
  permit-all:
    - /mcp
YAML
# mcpOnly stubs
mkdir -p "$boot/yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen/bo"
touch "$boot/yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/framework/codegen/CodegenBusinessNameUtils.java"
touch "$boot/yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen/bo/CodegenMenuPlan.java"
for f in CodegenCallOptions CodegenCallOptionsHolder CodegenColumnSync CodegenMenuPlanBuilder; do
  touch "$boot/yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen/inner/${f}.java"
done
echo keep > "$boot/yudao-module-mcp/keep.txt"
git -C "$boot" add -A
git -C "$boot" commit -qm "fixture boot"

vue="$ROOT/yudao-ui-admin-vue3"
mkdir -p "$vue/src/views/infra/codegen" "$vue/src/api/infra/codegen"
init_repo "$vue"
echo "export {}" > "$vue/src/api/infra/codegen/index.ts"
echo "<template>codegen</template>" > "$vue/src/views/infra/codegen/index.vue"
git -C "$vue" add -A
git -C "$vue" commit -qm "fixture vue"

boot_tip="$(git -C "$boot" rev-parse HEAD)"
vue_tip="$(git -C "$vue" rev-parse HEAD)"
# fake origin/master same as HEAD for fixture preflight skip path
git -C "$boot" remote add origin "$ROOT/remotes/boot.git"
git -C "$vue" remote add origin "$ROOT/remotes/vue.git"
git init --bare -q "$ROOT/remotes/boot.git"
git init --bare -q "$ROOT/remotes/vue.git"
git -C "$boot" push -q origin HEAD:master HEAD:release/mcp/master 2>/dev/null || {
  git -C "$boot" push -q origin HEAD:refs/heads/master
  git -C "$boot" push -q origin HEAD:refs/heads/release/mcp/master
}
git -C "$vue" push -q origin HEAD:refs/heads/master
git -C "$vue" push -q origin HEAD:refs/heads/release/mcp/master
git -C "$boot" fetch -q origin
git -C "$vue" fetch -q origin

mcp1="yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/framework/codegen/CodegenBusinessNameUtils.java"
mcp2="yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen/bo/CodegenMenuPlan.java"
mcp3="yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen/inner/CodegenCallOptions.java"
mcp4="yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen/inner/CodegenCallOptionsHolder.java"
mcp5="yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen/inner/CodegenColumnSync.java"
mcp6="yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen/inner/CodegenMenuPlanBuilder.java"

cat > "$ROOT/.fan-skills/f-yudao-mcp-upgrade/manifest.json" <<JSON
{
  "repos": {
    "backend": {
      "path": "yudao-boot-mini",
      "branch": "release/mcp/master",
      "baseline": "$boot_tip",
      "masterTip": "$(git -C "$boot" rev-parse origin/master)",
      "yudaoTip": "$boot_tip",
      "version": "2026.11-jdk25-SNAPSHOT"
    },
    "frontend": {
      "path": "yudao-ui-admin-vue3",
      "branch": "release/mcp/master",
      "baseline": "$vue_tip",
      "masterTip": "$(git -C "$vue" rev-parse origin/master)",
      "yudaoTip": "$vue_tip",
      "version": "2026.11-snapshot"
    }
  },
  "keep": {
    "paths": ["yudao-boot-mini/yudao-module-mcp"],
    "yamlKeys": ["spring.ai.mcp", "/mcp", "yudao.codegen"]
  },
  "codegen": {
    "whitelist": {
      "backend": ["yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/service/codegen"],
      "frontend": ["src/api/infra/codegen", "src/views/infra/codegen"]
    },
    "mcpOnly": ["$mcp1", "$mcp2", "$mcp3", "$mcp4", "$mcp5", "$mcp6"]
  },
  "lastRelease": null
}
JSON

echo "fixture ready: $ROOT"
