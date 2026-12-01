#!/usr/bin/env bash
set -uo pipefail
source "$(dirname "$0")/lib.sh"
WORKSPACE="${WORKSPACE:-$PWD}"; REPO="all"
while [[ $# -gt 0 ]]; do case "$1" in
  --workspace) WORKSPACE="$2"; shift 2;;
  --repo) REPO="$2"; shift 2;;
  --help) echo "usage: prepare-merge.sh [--workspace DIR] [--repo backend|frontend|all]"; exit 0;;
  *) die "unknown arg $1";;
esac; done
export WORKSPACE
[[ "$REPO" =~ ^(backend|frontend|all)$ ]] || die "bad --repo $REPO"
total=0
mlogs=()
cleanup(){ if [[ ${#mlogs[@]} -gt 0 ]]; then local f; for f in "${mlogs[@]}"; do [[ -f "$f" ]] && rm -f "$f"; done; fi; }
trap cleanup EXIT

merge_one(){
  local key="$1" path target dir stamp backup p n
  path="$(manifest ".repos.$key.path")"; target="$(manifest ".repos.$key.target")"
  : "${path:?path empty}"
  dir="$WORKSPACE/$path"
  [[ -d "$dir/.git" ]] || die "$dir is not a git repo"
  if [[ -n "$(git -C "$dir" status --porcelain)" ]]; then
    if git -C "$dir" rev-parse --verify -q MERGE_HEAD >/dev/null; then
      die "$dir dirty (合并中，放弃: git -C $dir merge --abort)"
    else
      die "$dir dirty (先提交或还原改动)"
    fi
  fi
  local tcount
  tcount="$(jq -r ".trim.$key.deletePaths | length" "$(manifest_file)" 2>/dev/null || echo 0)"
  [[ "$tcount" =~ ^[0-9]+$ && "$tcount" -gt 0 ]] || die "trim.$key.deletePaths missing or empty"
  stamp="$(date +%Y%m%d-%H%M%S)"; backup="backup/$stamp-pre-upgrade"
  git -C "$dir" branch "$backup" HEAD || die "$key backup branch exists: $backup"
  mlog="$(mktemp "${TMPDIR:-/tmp}/merge-$key.XXXXXX")" || die "mktemp failed for $key merge log"
  mlogs+=("$mlog")
  if ! git -C "$dir" merge --no-ff --no-commit "$target" >"$mlog" 2>&1; then
    if ! git -C "$dir" rev-parse --verify -q MERGE_HEAD >/dev/null; then
      cat "$mlog" >&2
      die "$key merge failed (bad target?)"
    fi
  fi
  if ! git -C "$dir" rev-parse --verify -q MERGE_HEAD >/dev/null; then
    cat "$mlog" >&2
    git -C "$dir" branch -D "$backup" >/dev/null 2>&1 || true
    die "$key merge produced no MERGE_HEAD (Already up to date?); refuse to trim without a merge"
  fi
  while IFS= read -r p; do
    [[ -z "$p" ]] && continue
    git -C "$dir" rm -r -f --ignore-unmatch "$p" >/dev/null || die "git rm failed: $p (如需放弃: git -C $dir merge --abort)"
  done < <(manifest ".trim.$key.deletePaths[]")
  while IFS= read -r p; do
    [[ -z "$p" ]] && continue
    local hit=0
    while IFS= read -r d; do
      [[ "$p" == "$d" || "$p" == "$d/"* ]] && hit=1
    done < <(manifest ".trim.$key.deletePaths[]")
    [[ "$hit" == 1 ]] || die "unexpected DU path outside trim: $p (如需放弃: git -C $dir merge --abort)"
  done < <(git -C "$dir" status --porcelain=v1 | awk '$1=="DU"{print $2}')
  n=$(git -C "$dir" status --porcelain=v1 | grep -cE '^(DD|AU|UD|UA|AA|UU)' || true)
  echo "$key backup=$backup unmerged=$n"
  git -C "$dir" status --porcelain=v1 | grep -E '^(DD|AU|UD|UA|AA|UU)' || true
  total=$((total + n))
}
[[ "$REPO" == all || "$REPO" == backend ]] && merge_one backend
[[ "$REPO" == all || "$REPO" == frontend ]] && merge_one frontend
[[ "$total" -gt 0 ]] && exit 2 || exit 0
