#!/usr/bin/env bash
set -uo pipefail
source "$(dirname "$0")/lib.sh"
WORKSPACE="${WORKSPACE:-$PWD}"; DO_FETCH=0
while [[ $# -gt 0 ]]; do case "$1" in
  --workspace) WORKSPACE="$2"; shift 2;;
  --fetch) DO_FETCH=1; shift;;
  --help) echo "usage: preflight.sh [--workspace DIR] [--fetch]"; exit 0;;
  *) die "unknown arg $1";;
esac; done
export WORKSPACE
fail=0
chk(){ local n="$1"; shift; if "$@"; then echo "PASS $n"; else echo "FAIL $n"; fail=1; fi; }
need git; need jq; need java; need node; need mvn; need corepack; need curl; need python3; need docker; need lsof

is_repo(){ local top real; top="$(git -C "$1" rev-parse --show-toplevel 2>/dev/null)" || return 1; real="$(cd "$1" 2>/dev/null && pwd -P)" || return 1; [[ -n "$top" && "$top" == "$real" ]]; }
is_clean(){ git -C "$1" rev-parse --is-inside-work-tree >/dev/null 2>&1 || return 1; [[ -z "$(git -C "$1" status --porcelain 2>/dev/null)" ]]; }
on_branch(){ git -C "$1" rev-parse --is-inside-work-tree >/dev/null 2>&1 || return 1; [[ "$(git -C "$1" branch --show-current 2>/dev/null)" == "$2" ]]; }
has_commit(){ [[ -d "$1" ]] || return 1; git -C "$1" cat-file -e "$2^{commit}" 2>/dev/null; }

chk "manifest" test -f "$WORKSPACE/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
chk "java 25" bash -c "java -version 2>&1 | head -1 | grep -q '25'"
chk "node engines" bash -c "node -e 'const [a,b,c]=process.versions.node.split(\".\").map(Number);const ge=(x,y,z)=>a>x||(a===x&&(b>y||(b===y&&c>=z)));process.exit((a===22?ge(22,22,1):ge(24,11,0))?0:1)'"
chk "mysql8" bash -c "docker ps --format '{{.Names}}' | grep -qx mysql8"
chk "redis" bash -c "docker ps --format '{{.Names}}' | grep -qx redis"

for repo in backend frontend; do
  path="$(manifest ".repos.$repo.path")"; branch="$(manifest ".repos.$repo.branch")"; target="$(manifest ".repos.$repo.target")"
  [[ -n "$path" && -n "$branch" && -n "$target" ]] || die "manifest repos.$repo.path/branch/target empty"
  dir="$WORKSPACE/$path"
  chk "$repo is repo" is_repo "$dir"
  chk "$repo clean" is_clean "$dir"
  chk "$repo branch" on_branch "$dir" "$branch"
  if [[ "$DO_FETCH" == 1 ]]; then git -C "$dir" fetch --all --prune --quiet || die "$repo fetch failed: $dir"; fi
  chk "$repo target" has_commit "$dir" "$target"
  remote="$(git -C "$dir" rev-parse --verify -q origin/master || true)"
  baseline="$(manifest ".repos.$repo.baseline")"
  baseline_full="$(git -C "$dir" rev-parse --verify -q "${baseline}^{commit}" || echo "$baseline")"
  if [[ -n "$remote" && "$remote" != "$baseline_full" ]]; then echo "WARN $repo origin/master != baseline; force push will overwrite remote"; fi
done

for f in "$WORKSPACE"/scripts/runtime/macos/config/yudao-server.env "$WORKSPACE"/scripts/runtime/macos/config/yudao-ui-admin-vue3.env; do
  [[ -f "$f" ]] && grep -qE '^(YUDAO_CAPTCHA_ENABLE|VITE_APP_CAPTCHA_ENABLE)=true' "$f" \
    && echo "WARN captcha enabled in $(basename "$f"); smoke/UI need it off"
done
for p in 48080 3666; do
  lsof -nP -iTCP:$p -sTCP:LISTEN >/dev/null 2>&1 && echo "WARN port $p busy; stop it before smoke/UI"
done

if [[ "$fail" -ne 0 ]]; then echo "PREFLIGHT FAILED"; exit 1; fi
echo "PREFLIGHT PASSED"
