#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/lib.sh"
# 三种形态：SQL 已 amend 进 merge（不传 --backend-sql-commit/--backend-sql-diff，只传 --sql-report）；
# 完全无 SQL 差异（三者都不传）；有独立 fan SQL 提交（--backend-sql-commit=HEAD、
# --backend-sql-diff=merge..HEAD、--sql-report=<path>）。
# 提交语义：--backend-commit 取 merge 提交（有独立 fan SQL 提交时为 HEAD~1）；
# --backend-diff 为 baseline..merge，--backend-sql-diff 为 merge..fan SQL。
WORKSPACE="${WORKSPACE:-$PWD}"; V=""; BC=""; FC=""; BD=""; FD=""; BCF=""; FCF=""; GATES=""
while [[ $# -gt 0 ]]; do case "$1" in
  --workspace) WORKSPACE="$2"; shift 2;;
  --version) V="$2"; shift 2;;
  --backend-commit) BC="$2"; shift 2;;
  --frontend-commit) FC="$2"; shift 2;;
  --backend-diff) BD="$2"; shift 2;;
  --frontend-diff) FD="$2"; shift 2;;
  --backend-conflicts) BCF="$2"; shift 2;;
  --frontend-conflicts) FCF="$2"; shift 2;;
  --gates-file) GATES="$2"; shift 2;;
  --backend-sql-commit) BSC="$2"; shift 2;;
  --backend-sql-diff) BSD="$2"; shift 2;;
  --sql-report) SR="$2"; shift 2;;
  --help) echo "usage: record-release.sh [--workspace DIR] --version vYYYY.MM --backend-commit SHA --frontend-commit SHA --backend-diff TEXT --frontend-diff TEXT --backend-conflicts N/N --frontend-conflicts N/N --gates-file TSV [--backend-sql-commit SHA|无] [--backend-sql-diff TEXT|无] [--sql-report PATH|无]"; exit 0;;
  *) die "unknown arg $1";;
esac; done
# 三个可选参数未传（或传空）时统一写“无”，不产生独立 fan SQL 提交。
BSC="${BSC:-无}"; BSD="${BSD:-无}"; SR="${SR:-无}"
export WORKSPACE
for v in V BC FC BD FD BCF FCF GATES; do
  if [[ -n "${!v}" ]]; then continue; fi
  case "$v" in
    V) opt=--version;; BC) opt=--backend-commit;; FC) opt=--frontend-commit;;
    BD) opt=--backend-diff;; FD) opt=--frontend-diff;;
    BCF) opt=--backend-conflicts;; FCF) opt=--frontend-conflicts;;
    GATES) opt=--gates-file;;
    *) opt="--$v";;
  esac
  die "$opt required"
done
[[ "$V" =~ ^v[0-9]{4}\.[0-9]{2}$ ]] || die "bad --version $V (expect vYYYY.MM; no slash or ..)"
dir="$WORKSPACE/.fan-skills/f-yudao-upstream-upgrade"
mf="$dir/manifest.json"
[[ -f "$mf" ]] || die "manifest not found: $mf"
[[ -f "$GATES" && -r "$GATES" ]] || die "gates file not found: $GATES"
[[ -s "$GATES" ]] || die "gates file empty: $GATES"
out="$dir/$V.md"
if [[ -e "$out" || -L "$out" ]]; then die "$out exists"; fi

jget(){ local v; v="$(jq -r "$1 // empty" "$mf")" || die "manifest read failed: $1 ($mf)"; if [[ -z "$v" || "$v" == null ]]; then die "manifest value missing: $1"; fi; printf '%s\n' "$v"; }
bbase="$(jget '.repos.backend.baseline')"; fbase="$(jget '.repos.frontend.baseline')"
btarget="$(jget '.repos.backend.target')"; ftarget="$(jget '.repos.frontend.target')"
bver="$(jget '.repos.backend.version')"; fver="$(jget '.repos.frontend.version')"
gates_table="$(awk -F'\t' '{print "| "$1" | "$2" | "$3" |"}' "$GATES")" || die "gates read failed: $GATES"

tmp_m="$(mktemp "$dir/.manifest.XXXXXX")" || die "mktemp failed in $dir"
tmp_o="$(mktemp "$dir/.release.XXXXXX")" || die "mktemp failed in $dir"
cleanup(){ rm -f "$tmp_m" "$tmp_o"; }
trap cleanup EXIT

cat > "$tmp_o" <<MD || die "write failed: $tmp_o"
# $V 升级台账

## 事实

| 项 | backend | frontend |
|---|---|---|
| baseline | $bbase | $fbase |
| target | $btarget | $ftarget |
| 版本 | $bver | $fver |
| diff 统计 | $BD | $FD |
| 冲突（裁剪前/后） | $BCF | $FCF |
| 提交 | $BC | $FC |
| fan SQL 提交 | $BSC | - |
| fan SQL diff | $BSD | - |
| SQL 报告 | $SR | - |

## 门禁

| 门 | 结果 | 证据 |
|---|---|---|
$gates_table

## fan SQL 跟随

| 项 | 值 |
|---|---|
| 报告 | $SR |
| 决策 | 全部不补 / 已补历史 N 项（事实） |
| 提交 | $BSC |

## 增量决策

| 编号 | 决策 | 原因 |
|---|---|---|

## 新踩坑

## 例外
MD

jq --arg v "$V" '.lastRelease=$v' "$mf" > "$tmp_m" || die "manifest update failed: $mf"
mv "$tmp_m" "$mf" || die "manifest replace failed: $mf"
mv "$tmp_o" "$out" || die "ledger replace failed: $out"
echo "wrote $out"
