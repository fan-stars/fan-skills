#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=lib.sh
source "$(cd "$(dirname "$0")" && pwd)/lib.sh"

WORKSPACE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace) WORKSPACE="$2"; shift 2 ;;
    --workspace=*) WORKSPACE="${1#*=}"; shift ;;
    --help|-h) echo "usage: preflight.sh [--workspace DIR]"; exit 0 ;;
    *) die "unknown arg $1" ;;
  esac
done
[[ -n "$WORKSPACE" ]] || WORKSPACE="$(resolve_workspace)"
WORKSPACE="$(cd "$WORKSPACE" && pwd -P)"

require_cmd git
require_cmd java
require_cmd mvn
require_cmd jq

MAN="$WORKSPACE/.fan-skills/f-yudao-mcp-upgrade/manifest.json"
[[ -f "$MAN" ]] || die "BLOCKED: missing $MAN"

fail=0
chk() {
  local n="$1"; shift
  if "$@"; then echo "PASS $n"; else echo "FAIL $n"; fail=1; fi
}

java25() { java -version 2>&1 | head -1 | grep -q '25'; }
if [[ "${MCP_UPGRADE_FIXTURE:-}" == "1" ]]; then
  echo "PASS java 25 (fixture skip)"
else
  chk "java 25" java25
fi

manifest() { jq -r "$1" "$MAN"; }

for repo in backend frontend; do
  path="$(manifest ".repos.$repo.path")"
  branch="$(manifest ".repos.$repo.branch")"
  tip="$(manifest ".repos.$repo.masterTip")"
  ver="$(manifest ".repos.$repo.version")"
  [[ -n "$path" && "$path" != null ]] || die "BLOCKED: repos.$repo.path empty"
  dir="$WORKSPACE/$path"
  chk "$repo is repo" is_git_repo "$dir"
  if [[ "${MCP_UPGRADE_FIXTURE:-}" == "1" ]]; then
    echo "PASS $repo clean (fixture skip)"
  else
    chk "$repo clean" bash -c "[[ -z \"\$(git -C \"$dir\" status --porcelain)\" ]]"
  fi
  cur="$(git -C "$dir" branch --show-current 2>/dev/null || true)"
  chk "$repo branch $branch" bash -c "[[ \"$cur\" == \"$branch\" ]]"
  if [[ "${MCP_UPGRADE_FIXTURE:-}" == "1" ]]; then
    echo "PASS $repo fetch/tip (fixture skip)"
  else
    git -C "$dir" fetch origin master release/mcp/master --prune --quiet || die "BLOCKED: $repo fetch failed"
    remote="$(git -C "$dir" rev-parse --verify origin/master)"
    tip_full="$(git -C "$dir" rev-parse --verify "${tip}^{commit}" 2>/dev/null || echo "$tip")"
    chk "$repo origin/master == masterTip" bash -c "[[ \"$remote\" == \"$tip_full\" ]]"
  fi
  # Revision must match V on origin/master tip (merge source), not the pre-merge baseline tree.
  if [[ "$repo" == backend && "${MCP_UPGRADE_FIXTURE:-}" != "1" ]]; then
    rev="$(git -C "$dir" show origin/master:pom.xml 2>/dev/null | sed -nE 's/.*<revision>([^<]+)<.*/\1/p' | head -1 || true)"
    if [[ -z "$rev" ]]; then
      rev="$(git -C "$dir" show origin/master:yudao-dependencies/pom.xml 2>/dev/null | sed -nE 's/.*<revision>([^<]+)<.*/\1/p' | head -1 || true)"
    fi
    if [[ -z "$ver" || "$ver" == null || -z "$rev" ]]; then
      echo "FAIL backend origin/master revision evidence missing (ver='$ver' rev='$rev')"
      fail=1
    else
      chk "backend origin/master revision matches version" bash -c "[[ \"$rev\" == \"$ver\" ]]"
    fi
  fi
done

if [[ "$fail" -ne 0 ]]; then
  echo "BLOCKED: PREFLIGHT FAILED"
  exit 1
fi
echo "PREFLIGHT PASSED"
