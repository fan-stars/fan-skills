#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=lib.sh
source "$(cd "$(dirname "$0")" && pwd)/lib.sh"

WORKSPACE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace) WORKSPACE="$2"; shift 2 ;;
    --workspace=*) WORKSPACE="${1#*=}"; shift ;;
    --help|-h) echo "usage: check-keep.sh [--workspace DIR]"; exit 0 ;;
    *) die "unknown arg $1" ;;
  esac
done
[[ -n "$WORKSPACE" ]] || WORKSPACE="$(resolve_workspace)"
WORKSPACE="$(cd "$WORKSPACE" && pwd -P)"
require_cmd git
require_cmd jq
require_cmd rg

MAN="$WORKSPACE/.fan-skills/f-yudao-mcp-upgrade/manifest.json"
[[ -f "$MAN" ]] || die "missing $MAN"
fail=0
pass() { echo "PASS $1"; }
failmsg() { echo "FAIL $1"; fail=1; }

boot_path="$(jq -r '.repos.backend.path' "$MAN")"
vue_path="$(jq -r '.repos.frontend.path' "$MAN")"
BOOT="$WORKSPACE/$boot_path"
VUE="$WORKSPACE/$vue_path"

# path exists entries in keep.paths
while IFS= read -r p; do
  [[ -z "$p" || "$p" == null ]] && continue
  if [[ -e "$WORKSPACE/$p" ]]; then pass "keep path $p"; else failmsg "keep path $p"; fi
done < <(jq -r '.keep.paths[]?' "$MAN")

# yaml keys in application.yaml
yaml="$BOOT/yudao-server/src/main/resources/application.yaml"
[[ -f "$yaml" ]] || yaml="$(find "$BOOT" -path '*/resources/application.yaml' 2>/dev/null | head -1 || true)"
yaml_has_key() {
  local key="$1" file="$2"
  if [[ "$key" == *.* ]]; then
    local part
    IFS=. read -ra parts <<< "$key"
    for part in "${parts[@]}"; do
      rg -q "^[[:space:]]*${part}:" "$file" || return 1
    done
    return 0
  fi
  rg -q --fixed-strings "$key" "$file"
}
if [[ -n "${yaml:-}" && -f "$yaml" ]]; then
  while IFS= read -r key; do
    [[ -z "$key" || "$key" == null ]] && continue
    if yaml_has_key "$key" "$yaml"; then pass "yaml $key"; else failmsg "yaml $key"; fi
  done < <(jq -r '.keep.yamlKeys[]?' "$MAN")
else
  failmsg "application.yaml not found"
fi

# module-mcp in root pom + server wiring
root_pom="$BOOT/pom.xml"
if [[ -f "$root_pom" ]] && rg -q 'yudao-module-mcp' "$root_pom"; then
  pass "root pom module-mcp"
else
  failmsg "root pom module-mcp"
fi
server_pom="$BOOT/yudao-server/pom.xml"
if [[ -f "$server_pom" ]] && rg -q 'yudao-module-mcp' "$server_pom"; then
  pass "server pom module-mcp"
else
  failmsg "server pom module-mcp"
fi

# infra keep: generator + velocity
infra_pom="$BOOT/yudao-module-infra/pom.xml"
if [[ -f "$infra_pom" ]] && rg -q 'mybatis-plus-generator' "$infra_pom"; then
  pass "infra pom mybatis-plus-generator"
else
  failmsg "infra pom mybatis-plus-generator"
fi
if [[ -f "$infra_pom" ]] && rg -q 'velocity-engine-core' "$infra_pom"; then
  pass "infra pom velocity-engine-core"
else
  failmsg "infra pom velocity-engine-core"
fi

# MCP starter groupId must match spring-ai BOM (rehearsal: cn.iocoder.spring-ai)
mcp_pom="$BOOT/yudao-module-mcp/pom.xml"
deps_pom="$BOOT/yudao-dependencies/pom.xml"
if [[ -f "$mcp_pom" && -f "$deps_pom" ]]; then
  bom_gid="$(rg -n 'spring-ai-bom' -B3 "$deps_pom" | rg '<groupId>' | tail -1 | sed -E 's/.*<groupId>([^<]+)<.*/\1/' || true)"
  mcp_gid="$(rg -n 'spring-ai-starter-mcp-server-webmvc' -B2 "$mcp_pom" | rg '<groupId>' | tail -1 | sed -E 's/.*<groupId>([^<]+)<.*/\1/' || true)"
  if [[ -n "$bom_gid" && -n "$mcp_gid" && "$bom_gid" == "$mcp_gid" ]]; then
    pass "mcp spring-ai groupId matches BOM ($mcp_gid)"
  elif [[ -z "$bom_gid" || -z "$mcp_gid" ]]; then
    echo "WARN mcp spring-ai groupId check skipped (missing bom/mcp coords)"
  else
    failmsg "mcp spring-ai groupId ($mcp_gid) != BOM ($bom_gid)"
  fi
fi

# mcpOnly files
while IFS= read -r p; do
  [[ -z "$p" || "$p" == null ]] && continue
  if [[ -f "$BOOT/$p" ]]; then pass "mcpOnly $p"; else failmsg "mcpOnly $p"; fi
done < <(jq -r '.codegen.mcpOnly[]?' "$MAN")

# conflict markers
for dir in "$BOOT" "$VUE"; do
  if [[ -d "$dir" ]] && rg -l '^<<<<<<<' "$dir" --glob '*.java' --glob '*.vue' --glob '*.ts' --glob '*.xml' --glob '*.yaml' 2>/dev/null | head -1 | grep -q .; then
    failmsg "conflict markers in $dir"
  else
    pass "no conflict markers $(basename "$dir")"
  fi
done

if [[ "$fail" -ne 0 ]]; then
  echo "CHECK-KEEP FAILED"
  exit 1
fi
echo "CHECK-KEEP PASSED"
