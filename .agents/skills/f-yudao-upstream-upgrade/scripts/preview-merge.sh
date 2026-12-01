#!/usr/bin/env bash
set -uo pipefail
source "$(dirname "$0")/lib.sh"
WORKSPACE="${WORKSPACE:-$PWD}"; REPO="all"
while [[ $# -gt 0 ]]; do case "$1" in
  --workspace) WORKSPACE="$2"; shift 2;;
  --repo) REPO="$2"; shift 2;;
  --help) echo "usage: preview-merge.sh [--workspace DIR] [--repo backend|frontend|all]"; exit 0;;
  *) die "unknown arg $1";;
esac; done
export WORKSPACE
[[ "$REPO" =~ ^(backend|frontend|all)$ ]] || die "bad --repo $REPO"
wt=""; wt_repo=""; plog=""
cleanup(){
  if [[ -n "${wt:-}" ]]; then
    git -C "${wt_repo:-}" worktree remove --force "$wt" >/dev/null 2>&1 || true
    rm -rf "$wt"
    wt=""
  fi
  if [[ -n "${plog:-}" && -f "$plog" ]]; then rm -f "$plog"; fi
  plog=""
}
trap cleanup EXIT

preview_one(){
  local key="$1" path target dir n
  path="$(manifest ".repos.$key.path")"; target="$(manifest ".repos.$key.target")"
  : "${path:?path empty}"
  dir="$WORKSPACE/$path"
  [[ -d "$dir/.git" ]] || die "$key repo not found: $dir"
  git -C "$dir" rev-parse --verify -q "$target^{commit}" >/dev/null || die "$key bad target: $target (not a commit)"
  wt="$(mktemp -d "${TMPDIR:-/tmp}/yudao-preview-$key.XXXXXX")" || die "mktemp failed for $key worktree"
  wt_repo="$dir"
  plog="$(mktemp "${TMPDIR:-/tmp}/yudao-preview-$key-log.XXXXXX")" || die "mktemp failed for $key log"
  if ! git -C "$dir" worktree add --detach "$wt" HEAD >"$plog" 2>&1; then
    cat "$plog" >&2
    die "$key worktree add failed: $dir"
  fi
  if ! git -C "$wt" merge --no-ff --no-commit "$target" >"$plog" 2>&1; then
    if ! git -C "$wt" rev-parse --verify -q MERGE_HEAD >/dev/null; then
      cat "$plog" >&2
      die "$key preview merge failed (bad target?)"
    fi
  fi
  n=$(git -C "$wt" status --porcelain=v1 | grep -cE '^(DD|AU|UD|UA|AA|UU)' || true)
  echo "$key conflicts_before_trim=$n"
  git -C "$wt" status --porcelain=v1 | grep -E '^(DD|AU|UD|UA|AA|UU)' || true
  cleanup
}
if [[ "$REPO" == all || "$REPO" == backend ]]; then preview_one backend; fi
if [[ "$REPO" == all || "$REPO" == frontend ]]; then preview_one frontend; fi
exit 0
