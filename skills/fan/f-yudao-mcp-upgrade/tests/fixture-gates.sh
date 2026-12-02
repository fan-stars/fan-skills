#!/usr/bin/env bash
# 夹具门：不跑真 compile/UI。
set -euo pipefail
SKILL_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FIX="${1:-/tmp/yudao-mcp-upgrade-fixture}"

bash "$SKILL_ROOT/tests/make-fixture.sh" "$FIX"

export MCP_UPGRADE_FIXTURE=1
bash "$SKILL_ROOT/scripts/check-keep.sh" --workspace "$FIX"
# preflight in fixture mode should PASS (skips fetch tip equality hard path partially)
bash "$SKILL_ROOT/scripts/preflight.sh" --workspace "$FIX"
unset MCP_UPGRADE_FIXTURE

# hard tip gate: wrong masterTip must BLOCKED (real fetch path, no fixture skip)
man="$FIX/.fan-skills/f-yudao-mcp-upgrade/manifest.json"
tmp="$(mktemp)"
jq '.repos.backend.masterTip="0000000000000000000000000000000000000000"' "$man" > "$tmp"
mv "$tmp" "$man"
if bash "$SKILL_ROOT/scripts/preflight.sh" --workspace "$FIX"; then
  echo "FAIL expected BLOCKED on tip mismatch" >&2
  exit 1
fi
echo "PASS preflight BLOCKED on tip mismatch"
# restore tip for any later consumers
boot_tip="$(git -C "$FIX/yudao-boot-mini" rev-parse origin/master)"
tmp="$(mktemp)"
jq --arg t "$boot_tip" '.repos.backend.masterTip=$t' "$man" > "$tmp"
mv "$tmp" "$man"

bash "$SKILL_ROOT/scripts/install.sh" --help >/dev/null
bash "$SKILL_ROOT/scripts/install.sh"

echo "FIXTURE-GATES PASSED"
