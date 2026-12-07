#!/usr/bin/env bash
# fan SQL 跟进提交形状检查：纯 git 夹具，不依赖 MySQL。
# 覆盖三种形态：merge + fan SQL 提交（first-parent=2）、无差异分支（first-parent=1）、
# 7 个普通 first-parent 提交后又 merge（实际 8，不套固定值 2）。
set -euo pipefail
ROOT="$(mktemp -d)"
trap 'rm -rf "$ROOT"' EXIT
git -C "$ROOT" init -q -b master
git -C "$ROOT" config user.email fixture@example.com
git -C "$ROOT" config user.name fixture
echo base > "$ROOT/base.txt"
git -C "$ROOT" add -A && git -C "$ROOT" commit -q -m baseline
BASE="$(git -C "$ROOT" rev-parse HEAD)"
git -C "$ROOT" checkout -q -b upstream
echo up > "$ROOT/up.txt"
git -C "$ROOT" add -A && git -C "$ROOT" commit -q -m upstream
git -C "$ROOT" checkout -q master
git -C "$ROOT" merge -q --no-ff upstream -m "merge: upstream"
echo sql > "$ROOT/fan.sql"
git -C "$ROOT" add -A && git -C "$ROOT" commit -q -m "fix(sql): fan SQL"
COUNT="$(git -C "$ROOT" rev-list --count --first-parent "$BASE"..HEAD)"
[[ "$COUNT" == 2 ]] || { echo "FAIL first-parent=$COUNT want 2"; exit 1; }
[[ "$(git -C "$ROOT" rev-list --parents -n1 HEAD~1 | wc -w | tr -d ' ')" == 3 ]] || { echo "FAIL HEAD~1 not merge"; exit 1; }
[[ "$(git -C "$ROOT" rev-list --parents -n1 HEAD | wc -w | tr -d ' ')" == 2 ]] || { echo "FAIL HEAD not normal"; exit 1; }
echo "PASS first-parent=2, merge+sql"
# 无差异分支：回到 merge 提交，first-parent = 1
git -C "$ROOT" checkout -q HEAD~1
[[ "$(git -C "$ROOT" rev-list --count --first-parent "$BASE"..HEAD)" == 1 ]] || { echo "FAIL no-diff first-parent"; exit 1; }
echo "PASS no-diff first-parent=1"

# 形态三：base 之后 7 个普通提交，再合入一个旁支提交。
# 断言记录实际 first-parent=8，不把「有 fan SQL 提交」硬编码成 2。
LONG="$ROOT/long"
git -C "$ROOT" init -q -b master "$LONG"
git -C "$LONG" config user.email fixture@example.com
git -C "$LONG" config user.name fixture
echo base > "$LONG/base.txt"
git -C "$LONG" add -A && git -C "$LONG" commit -q -m baseline
LONG_BASE="$(git -C "$LONG" rev-parse HEAD)"
git -C "$LONG" branch side
for i in 1 2 3 4 5 6 7; do
  echo "step $i" > "$LONG/step-$i.txt"
  git -C "$LONG" add -A && git -C "$LONG" commit -q -m "step $i"
done
git -C "$LONG" checkout -q side
echo side > "$LONG/side.txt"
git -C "$LONG" add -A && git -C "$LONG" commit -q -m "side"
git -C "$LONG" checkout -q master
git -C "$LONG" merge -q --no-ff side -m "merge: later"
LONG_COUNT="$(git -C "$LONG" rev-list --count --first-parent "$LONG_BASE"..HEAD)"
[[ "$LONG_COUNT" == 8 ]] || { echo "FAIL long first-parent=$LONG_COUNT want 8 (7 commits + merge)"; exit 1; }
[[ "$(git -C "$LONG" rev-list --parents -n1 HEAD | wc -w | tr -d ' ')" == 3 ]] || { echo "FAIL long HEAD not merge"; exit 1; }
[[ "$(git -C "$LONG" rev-list --parents -n1 HEAD~1 | wc -w | tr -d ' ')" == 2 ]] || { echo "FAIL long HEAD~1 not normal"; exit 1; }
echo "PASS long first-parent=8, 7 commits + later merge"
echo "SQL FOLLOWUP CHECKS PASSED"
