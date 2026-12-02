#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=lib.sh
source "$(cd "$(dirname "$0")" && pwd)/lib.sh"

WORKSPACE=""
VERSION=""
COMMIT1_B=""
COMMIT1_F=""
COMMIT2_B=""
COMMIT2_F=""
SKIP_REASON=""
BACKUP=""
GATES=""
FW=""
PUSHED="no"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace) WORKSPACE="$2"; shift 2 ;;
    --version) VERSION="$2"; shift 2 ;;
    --backend-commit1) COMMIT1_B="$2"; shift 2 ;;
    --frontend-commit1) COMMIT1_F="$2"; shift 2 ;;
    --backend-commit2) COMMIT2_B="$2"; shift 2 ;;
    --frontend-commit2) COMMIT2_F="$2"; shift 2 ;;
    --skip-codegen-reason) SKIP_REASON="$2"; shift 2 ;;
    --backup) BACKUP="$2"; shift 2 ;;
    --gates-file) GATES="$2"; shift 2 ;;
    --fw01) FW="$2"; shift 2 ;;
    --pushed) PUSHED="$2"; shift 2 ;;
    --help|-h)
      echo "usage: record-release.sh --workspace DIR --version vYYYY.MM --backend-commit1 SHA --frontend-commit1 SHA [--backend-commit2 SHA] [--frontend-commit2 SHA] [--skip-codegen-reason TEXT] --backup NAME --gates-file TSV --fw01 yes|no [--pushed yes|no]"
      exit 0
      ;;
    *) die "unknown arg $1" ;;
  esac
done

[[ -n "$WORKSPACE" ]] || WORKSPACE="$(resolve_workspace)"
WORKSPACE="$(cd "$WORKSPACE" && pwd -P)"
[[ -n "$VERSION" ]] || die "--version required"
[[ "$VERSION" =~ ^v[0-9]{4}\.[0-9]{2}$ ]] || die "bad --version $VERSION"
[[ -n "$COMMIT1_B" && -n "$COMMIT1_F" ]] || die "commit1 hashes required"
[[ -n "$BACKUP" ]] || die "--backup required"
[[ -n "$GATES" && -f "$GATES" ]] || die "--gates-file required"
[[ -n "$FW" ]] || die "--fw01 required"

dir="$WORKSPACE/.fan-skills/f-yudao-mcp-upgrade"
mf="$dir/manifest.json"
[[ -f "$mf" ]] || die "manifest not found: $mf"
out="$dir/$VERSION.md"
[[ ! -e "$out" ]] || die "$out exists"

jget() { jq -r "$1 // empty" "$mf"; }
bbase="$(jget '.repos.backend.baseline')"
fbase="$(jget '.repos.frontend.baseline')"
btip="$(jget '.repos.backend.masterTip')"
ftip="$(jget '.repos.frontend.masterTip')"
bpath="$(jget '.repos.backend.path')"
fpath="$(jget '.repos.frontend.path')"
bhead="$(git -C "$WORKSPACE/$bpath" rev-parse HEAD 2>/dev/null || echo unknown)"
fhead="$(git -C "$WORKSPACE/$fpath" rev-parse HEAD 2>/dev/null || echo unknown)"

gates_table="$(awk -F'\t' '{print "| "$1" | "$2" | "$3" |"}' "$GATES")"

if [[ -n "$SKIP_REASON" ]]; then
  c2_b="skipped"
  c2_f="skipped"
else
  c2_b="${COMMIT2_B:-}"
  c2_f="${COMMIT2_F:-}"
fi

cat > "$out" <<MD
# $VERSION MCP 线升级台账

## 事实

| 项 | backend | frontend |
|---|---|---|
| baseline | $bbase | $fbase |
| masterTip | $btip | $ftip |
| HEAD | $bhead | $fhead |
| backup | $BACKUP | $BACKUP |
| commit1 | $COMMIT1_B | $COMMIT1_F |
| commit2 | $c2_b | $c2_f |

## 跳过提交 2

${SKIP_REASON:-（无）}

## RED-FW-01

$FW

## 门禁

| 门 | 结果 | 证据 |
|---|---|---|
$gates_table

## 推送

$PUSHED
MD

tmp="$(mktemp)"
jq --arg v "$VERSION" '.lastRelease=$v' "$mf" > "$tmp"
mv "$tmp" "$mf"
echo "wrote $out"
