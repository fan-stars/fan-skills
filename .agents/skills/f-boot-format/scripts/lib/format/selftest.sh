#!/usr/bin/env bash
# Eclipse JDT 3.41.0 + impsort 1.13.0 格式化驱动的自测（设计 §7）。
# 覆盖：A/B/C 档、no-change、解析失败、纯删除、staged、相邻 hunk、离线、
#       check 正反例、幂等、rename、多文件部分失败、javadoc import、Java 25 语法。
# 用例 12/13 属 Task 15，不在此脚本。
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
skill=$(cd "$here/../../.." && pwd)
work=$(mktemp -d)

# 隔离用户 git 配置（commit.gpgsign / core.hooksPath / 全局 hooks 等）。
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_CONFIG_NOSYSTEM=1

# 默认隔离缓存；调用方显式传入时复用（配合 FAN_BASE_OFFLINE=1 可离线跑）。
export FAN_BASE_CACHE_ROOT="${FAN_BASE_CACHE_ROOT:-$work/cache}"
export FAN_BASE_FORMATTER_DIR="$work/driver-cache"
export GIT_AUTHOR_NAME=selftest
export GIT_AUTHOR_EMAIL=selftest@example.com
export GIT_COMMITTER_NAME=selftest
export GIT_COMMITTER_EMAIL=selftest@example.com

keep_work=0
cleanup() {
  if [[ "$keep_work" == "1" ]]; then
    echo "work dir kept: $work" >&2
  else
    rm -rf "$work"
  fi
}
trap cleanup EXIT

classpath=$("$here/../ensure-eclipse.sh"):$("$here/../ensure-impsort.sh")
mkdir -p "$work/driver"
javac -cp "$classpath" -d "$work/driver" "$here"/*.java
formatter_profile="$here/../../../references/eclipse-formatter-profile.xml"

run() { java -cp "$work/driver:$classpath" FormatDriver "$@"; }
ok() { echo "PASS: $1"; }
fail() {
  echo "FAIL: $1" >&2
  keep_work=1
  exit 1
}

same() { # desc expected actual
  if diff -u "$2" "$3" >"$work/diff.$1.txt" 2>&1; then
    ok "$1"
  else
    echo "--- diff for $1 ---" >&2
    cat "$work/diff.$1.txt" >&2
    fail "$1"
  fi
}

contains() { # desc needle file
  if grep -Fq -- "$2" "$3"; then
    ok "$1"
  else
    echo "--- output for $1 ---" >&2
    cat "$3" >&2
    fail "$1"
  fi
}

check_rc() { # desc expected actual [captured-output]
  if [[ "$2" == "$3" ]]; then
    ok "$1"
    return 0
  fi
  if [[ -n "${4:-}" && -f "$4" ]]; then
    echo "--- captured output ($4) ---" >&2
    cat "$4" >&2
  fi
  fail "$1 (want exit $2, got $3)"
}

# 建一个隔离工作区：ws 为祖先仓，ws/repo 为 backendRoot 子仓。
new_ws() {
  local root="$work/$1"
  mkdir -p "$root/ws/.fan-skills/f-boot" "$root/ws/repo/src/fixture"
  printf 'schemaVersion: 2\nrepositories:\n  backend:\n    path: repo\n' > "$root/ws/.fan-skills/f-boot/project.yaml"
  git -C "$root/ws" init -q -b master
  git -C "$root/ws/repo" init -q -b master
  git -C "$root/ws" commit -q --allow-empty -m base
  git -C "$root/ws/repo" commit -q --allow-empty -m base
  printf '%s\n' "$root"
}

seed() { # root relpath fixture
  local dst="$1/ws/repo/$2"
  mkdir -p "$(dirname "$dst")"
  cp "$here/fixtures/$3" "$dst"
}

commit_repo() {
  git -C "$1/ws/repo" add -A
  git -C "$1/ws/repo" commit -q -m "${2:-base}"
}

run_fmt() { ( cd "$1/ws/repo" && bash "$skill/scripts/format-changed.sh" ); }
run_check() { ( cd "$1/ws/repo" && bash "$skill/scripts/check-changed.sh" ); }

# ============================================================================
# 驱动直调用：A 档 / no-change / 解析失败 / import / Java 25
# ============================================================================

# case 1：A 档，新文件全量格式化 + import 排序。
mkdir -p "$work/case1"
cp "$here/fixtures/A.java" "$work/case1/A.java"
if out=$(run --mode new --profile "$formatter_profile" "$work/case1/A.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case1.out"
check_rc "case1 A new exit" 0 "$rc" "$work/case1.out"
contains "case1 only changed line" "$(printf 'A.java\tnew\tchanged')" "$work/case1.out"
if grep -q 'reason=' "$work/case1.out"; then
  fail "case1 no parse failure"
else
  ok "case1 no parse failure"
fi
same "case1 A golden" "$here/fixtures/golden/A.java" "$work/case1/A.java"

# case 4：已格式化行 -> no-change，无 diff。
if out=$(run --mode new --profile "$formatter_profile" "$work/case1/A.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case4.out"
check_rc "case4 no-change exit" 0 "$rc" "$work/case4.out"
contains "case4 no-change line" "$(printf 'A.java\tnew\tno-change')" "$work/case4.out"
if grep -q 'reason=' "$work/case4.out"; then
  fail "case4 no parse failure"
else
  ok "case4 no parse failure"
fi
same "case4 idempotent" "$here/fixtures/golden/A.java" "$work/case1/A.java"

# case 5：未闭合块 -> exit 2 且 reason=parse。
mkdir -p "$work/case5"
cp "$here/fixtures/parse-error.java" "$work/case5/ParseError.java"
if out=$(run --mode new --profile "$formatter_profile" "$work/case5/ParseError.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case5.out"
check_rc "case5 unclosed block exit" 2 "$rc" "$work/case5.out"
contains "case5 reason=parse" "reason=parse" "$work/case5.out"

# case 16：javadoc-only import 不被 removeUnused 误删。
mkdir -p "$work/case16"
cp "$here/fixtures/javadoc.java" "$work/case16/Javadoc.java"
if out=$(run --mode new --profile "$formatter_profile" "$work/case16/Javadoc.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case16.out"
check_rc "case16 javadoc exit" 0 "$rc" "$work/case16.out"
same "case16 javadoc golden" "$here/fixtures/golden/javadoc.java" "$work/case16/Javadoc.java"
if grep -q '^import java.util.List;$' "$work/case16/Javadoc.java"; then
  ok "case16 javadoc-referenced import kept"
else
  fail "case16 javadoc-referenced import kept"
fi
if grep -q '^import java.util.Map;$' "$work/case16/Javadoc.java"; then
  fail "case16 unused import removed"
else
  ok "case16 unused import removed"
fi

# case 17：Java 25 匿名 catch + impsort 排序。
mkdir -p "$work/case17"
cp "$here/fixtures/java25.java" "$work/case17/Java25.java"
if out=$(run --mode new --profile "$formatter_profile" "$work/case17/Java25.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case17.out"
check_rc "case17 java25 exit" 0 "$rc" "$work/case17.out"
contains "case17 only changed line" "$(printf 'Java25.java\tnew\tchanged')" "$work/case17.out"
same "case17 java25 golden" "$here/fixtures/golden/java25.java" "$work/case17/Java25.java"
if grep -q '} catch (Exception _) {' "$work/case17/Java25.java"; then
  ok "case17 anonymous catch kept"
else
  fail "case17 anonymous catch kept"
fi
if out=$(run --mode check --tier a "$work/case17/Java25.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case17.check.out"
check_rc "case17 check exit" 0 "$rc" "$work/case17.check.out"
if [[ -z "$out" ]]; then
  ok "case17 check no violations"
else
  fail "case17 check no violations"
fi

# ============================================================================
# 入口端到端：B 档（modified）
# ============================================================================

# case 2：B 档（yudao/master 存在但不含该路径），只格式化改动语句，import 排序。
root=$(new_ws case2)
seed "$root" "src/fixture/B.java" "B.base.java"
commit_repo "$root"
# B 档需要 ref 存在、但旧路径不在其中：用空 tree 的 commit 造 yudao/master。
empty_tree=$(git -C "$root/ws/repo" hash-object -t tree /dev/null)
upstream_sha=$(git -C "$root/ws/repo" commit-tree "$empty_tree" -m "upstream without fixture")
git -C "$root/ws/repo" update-ref refs/heads/yudao/master "$upstream_sha"
if git -C "$root/ws/repo" rev-parse --verify --quiet yudao/master >/dev/null; then
  ok "case2 yudao ref exists"
else
  fail "case2 yudao ref exists"
fi
if git -C "$root/ws/repo" cat-file -e "yudao/master:src/fixture/B.java" 2>/dev/null; then
  fail "case2 yudao ref omits fixture path"
else
  ok "case2 yudao ref omits fixture path"
fi
cp "$here/fixtures/B.java" "$root/ws/repo/src/fixture/B.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case2.out"
check_rc "case2 B modified exit" 0 "$rc" "$work/case2.out"
contains "case2 format-ok" "format-ok" "$work/case2.out"
contains "case2 modified mode" "modified" "$work/case2.out"
same "case2 B golden" "$here/fixtures/golden/B.java" "$root/ws/repo/src/fixture/B.java"
if grep -Fq 'System.out.println( total );' "$root/ws/repo/src/fixture/B.java"; then
  ok "case2 out-of-hunk statement untouched"
else
  fail "case2 out-of-hunk statement untouched"
fi
if git -C "$root/ws/repo" diff --quiet HEAD; then
  ok "case2 working tree equals committed baseline"
else
  fail "case2 working tree equals committed baseline"
fi
# 自检：全量格式化必须改掉 hunk 外那条非 canonical 语句，否则上面的断言没有判别力。
cp "$here/fixtures/B.java" "$work/case2.new.java"
if out=$(run --mode new --profile "$formatter_profile" "$work/case2.new.java" 2>&1); then rc=0; else rc=$?; fi
check_rc "case2 new mode exit" 0 "$rc"
if cmp -s "$here/fixtures/golden/B.java" "$work/case2.new.java"; then
  fail "case2 new mode differs from range golden"
else
  ok "case2 new mode differs from range golden"
fi
if grep -Fq 'System.out.println(total);' "$work/case2.new.java"; then
  ok "case2 new mode canonicalizes out-of-hunk statement"
else
  fail "case2 new mode canonicalizes out-of-hunk statement"
fi

# case 11：同一文件第二次运行无 diff。
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case11.out"
check_rc "case11 idempotent exit" 0 "$rc" "$work/case11.out"
contains "case11 format-ok" "format-ok" "$work/case11.out"
same "case11 idempotent content" "$here/fixtures/golden/B.java" "$root/ws/repo/src/fixture/B.java"
if grep -Fq 'System.out.println( total );' "$root/ws/repo/src/fixture/B.java"; then
  ok "case11 out-of-hunk statement still untouched"
else
  fail "case11 out-of-hunk statement still untouched"
fi

# ============================================================================
# 入口端到端：无 yudao/master 的回归（已跟踪文件一律 upstream）
# ============================================================================

# case 2b：无 ref 时入口必须按 upstream 处理，import 段逐字节不变，check 立即为绿。
root=$(new_ws case2b)
seed "$root" "src/fixture/D.java" "D.base.java"
commit_repo "$root"
cp "$here/fixtures/D.java" "$root/ws/repo/src/fixture/D.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case2b.out"
check_rc "case2b no-ref exit" 0 "$rc" "$work/case2b.out"
contains "case2b upstream mode" "upstream" "$work/case2b.out"
same "case2b D golden" "$here/fixtures/golden/D.java" "$root/ws/repo/src/fixture/D.java"
if diff -u <(grep '^import ' "$here/fixtures/D.base.java") \
           <(grep '^import ' "$root/ws/repo/src/fixture/D.java") >"$work/case2b.imports" 2>&1; then
  ok "case2b import segment untouched"
else
  cat "$work/case2b.imports" >&2
  fail "case2b import segment untouched"
fi
if out=$(run_check "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case2b.check.out"
check_rc "case2b check exit" 0 "$rc" "$work/case2b.check.out"
contains "case2b check-ok" "check-ok" "$work/case2b.check.out"
if grep -q ':tab:' "$work/case2b.check.out"; then
  fail "case2b historical tab outside changed lines"
else
  ok "case2b historical tab outside changed lines"
fi

# case 2c：B 档历史 tab 只跳过改动行；color.diff=always 下 --no-color 仍取到区间。
root=$(new_ws case2c)
seed "$root" "src/fixture/E.java" "E.base.java"
commit_repo "$root"
empty_tree=$(git -C "$root/ws/repo" hash-object -t tree /dev/null)
upstream_sha=$(git -C "$root/ws/repo" commit-tree "$empty_tree" -m "upstream without fixture")
git -C "$root/ws/repo" update-ref refs/heads/yudao/master "$upstream_sha"
git -C "$root/ws/repo" config color.diff always
cp "$here/fixtures/E.java" "$root/ws/repo/src/fixture/E.java"
# 改动行之外的 tab 不应被 check 报出。
if out=$(run_check "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case2c.check.out"
check_rc "case2c historical tab check exit" 0 "$rc" "$work/case2c.check.out"
contains "case2c historical tab check-ok" "check-ok" "$work/case2c.check.out"
if grep -q ':tab:' "$work/case2c.check.out"; then
  fail "case2c historical tab outside changed lines"
else
  ok "case2c historical tab outside changed lines"
fi
# color.diff=always 时 format 仍必须取到 range 并写回。
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case2c.out"
check_rc "case2c color format exit" 0 "$rc" "$work/case2c.out"
contains "case2c color format changed" "changed" "$work/case2c.out"
if grep -q 'skip:' "$work/case2c.out"; then
  fail "case2c color format did not skip"
else
  ok "case2c color format did not skip"
fi
same "case2c E golden" "$here/fixtures/golden/E.java" "$root/ws/repo/src/fixture/E.java"
# 改动行加 tab 后，check 仍应报出行级 tab。
python3 - "$root/ws/repo/src/fixture/E.java" <<'PYEOF'
import sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
assert '        System.out.println(total);' in s
p.write_text(s.replace('        System.out.println(total);', '        System.out.println(\ttotal);'))
PYEOF
if out=$(run_check "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case2c.tab.out"
check_rc "case2c color tab exit" 1 "$rc" "$work/case2c.tab.out"
contains "case2c color tab rule" ":tab:" "$work/case2c.tab.out"

# ============================================================================
# 入口端到端：C 档（upstream）
# ============================================================================

# case 3：C 档（上游文件），只格式化改动语句，import 段零改动。
root=$(new_ws case3)
seed "$root" "src/fixture/C.java" "C.base.java"
commit_repo "$root"
git -C "$root/ws/repo" branch yudao/master HEAD
cp "$here/fixtures/C.java" "$root/ws/repo/src/fixture/C.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case3.out"
check_rc "case3 C upstream exit" 0 "$rc" "$work/case3.out"
contains "case3 upstream mode" "upstream" "$work/case3.out"
same "case3 C golden" "$here/fixtures/golden/C.java" "$root/ws/repo/src/fixture/C.java"
if grep -Fq 'System.out.println( total );' "$root/ws/repo/src/fixture/C.java"; then
  ok "case3 out-of-hunk statement untouched"
else
  fail "case3 out-of-hunk statement untouched"
fi
if diff -u <(grep '^import ' "$here/fixtures/C.java") \
           <(grep '^import ' "$root/ws/repo/src/fixture/C.java") >"$work/case3.imports" 2>&1; then
  ok "case3 import segment untouched"
else
  cat "$work/case3.imports" >&2
  fail "case3 import segment untouched"
fi
# 自检：全量格式化必须与 upstream 的范围输出不同（import 会排序、sentinel 会 canonical 化）。
cp "$here/fixtures/C.java" "$work/case3.new.java"
if out=$(run --mode new --profile "$formatter_profile" "$work/case3.new.java" 2>&1); then rc=0; else rc=$?; fi
check_rc "case3 new mode exit" 0 "$rc"
if cmp -s "$here/fixtures/golden/C.java" "$work/case3.new.java"; then
  fail "case3 new mode differs from range golden"
else
  ok "case3 new mode differs from range golden"
fi

# case 3b：C 档只交换已有 import 顺序 -> import-reordered。
mkdir -p "$work/case3b/old/fixture" "$work/case3b/cur/fixture"
cp "$here/fixtures/C.reordered.base.java" "$work/case3b/old/fixture/CReordered.java"
cp "$here/fixtures/C.reordered.java" "$work/case3b/cur/fixture/CReordered.java"
if out=$(cd "$work/case3b/cur" && run --mode check --tier c --old-dir "$work/case3b/old" \
    fixture/CReordered.java 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case3b.out"
check_rc "case3b import-reordered exit" 1 "$rc" "$work/case3b.out"
contains "case3b import-reordered rule" "::import-reordered:" "$work/case3b.out"
if grep -q '::import-removed:' "$work/case3b.out"; then
  fail "case3b reordered is not removed"
else
  ok "case3b reordered is not removed"
fi

# case 3c：C 档删除一个已有 import -> import-removed。
mkdir -p "$work/case3c/old/fixture" "$work/case3c/cur/fixture"
cp "$here/fixtures/C.removed.base.java" "$work/case3c/old/fixture/CRemoved.java"
cp "$here/fixtures/C.removed.java" "$work/case3c/cur/fixture/CRemoved.java"
if out=$(cd "$work/case3c/cur" && run --mode check --tier c --old-dir "$work/case3c/old" \
    fixture/CRemoved.java 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case3c.out"
check_rc "case3c import-removed exit" 1 "$rc" "$work/case3c.out"
contains "case3c import-removed rule" "::import-removed:" "$work/case3c.out"
if grep -q '::import-reordered:' "$work/case3c.out"; then
  fail "case3c removed is not reordered"
else
  ok "case3c removed is not reordered"
fi

# case 3d：C 档只新增 import -> 不报。
mkdir -p "$work/case3d/old/fixture" "$work/case3d/cur/fixture"
cp "$here/fixtures/C.added.base.java" "$work/case3d/old/fixture/CAdded.java"
cp "$here/fixtures/C.added.java" "$work/case3d/cur/fixture/CAdded.java"
if out=$(cd "$work/case3d/cur" && run --mode check --tier c --old-dir "$work/case3d/old" \
    fixture/CAdded.java 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case3d.out"
check_rc "case3d import-added exit" 0 "$rc" "$work/case3d.out"
if [[ -z "$out" ]]; then
  ok "case3d import-added no report"
else
  cat "$work/case3d.out" >&2
  fail "case3d import-added no report"
fi

# case 6：纯删除 hunk（+c,0）跳过，退出 0。
root=$(new_ws case6)
seed "$root" "src/fixture/Deletion.java" "deletion.base.java"
commit_repo "$root"
git -C "$root/ws/repo" branch yudao/master HEAD
cp "$here/fixtures/deletion.java" "$root/ws/repo/src/fixture/Deletion.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case6.out"
check_rc "case6 pure deletion exit" 0 "$rc" "$work/case6.out"
contains "case6 skip message" "skip: no changed lines" "$work/case6.out"
same "case6 deletion untouched" "$here/fixtures/deletion.java" "$root/ws/repo/src/fixture/Deletion.java"

# case 6b：非语句行（注解）改动 -> skip: not a statement，文件不动。
root=$(new_ws case6b)
seed "$root" "src/fixture/AnnotationOnly.java" "annotation.base.java"
commit_repo "$root"
git -C "$root/ws/repo" branch yudao/master HEAD
cp "$here/fixtures/annotation.java" "$root/ws/repo/src/fixture/AnnotationOnly.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case6b.out"
check_rc "case6b annotation skip exit" 0 "$rc" "$work/case6b.out"
contains "case6b not a statement" "skip: not a statement" "$work/case6b.out"
if grep -q 'skip: no changed lines' "$work/case6b.out"; then
  fail "case6b not reported as no changed lines"
else
  ok "case6b not reported as no changed lines"
fi
same "case6b annotation untouched" "$here/fixtures/annotation.java" "$root/ws/repo/src/fixture/AnnotationOnly.java"

# ============================================================================
# 入口端到端：staged / 相邻 hunk / 离线 / check
# ============================================================================

# case 7：staged 改动被识别并处理。
root=$(new_ws case7)
seed "$root" "src/fixture/Staged.java" "staged.base.java"
commit_repo "$root"
cp "$here/fixtures/staged.java" "$root/ws/repo/src/fixture/Staged.java"
git -C "$root/ws/repo" add src/fixture/Staged.java
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case7.out"
check_rc "case7 staged exit" 0 "$rc" "$work/case7.out"
contains "case7 format-ok" "format-ok" "$work/case7.out"
same "case7 staged golden" "$here/fixtures/golden/staged.java" "$root/ws/repo/src/fixture/Staged.java"

# case 8：两个相邻 hunk（中间夹一行未改）一次调用，不抛异常、不漂移。
root=$(new_ws case8)
seed "$root" "src/fixture/Adjacent.java" "adjacent.base.java"
commit_repo "$root"
cp "$here/fixtures/adjacent.java" "$root/ws/repo/src/fixture/Adjacent.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case8.out"
check_rc "case8 adjacent hunks exit" 0 "$rc" "$work/case8.out"
contains "case8 format-ok" "format-ok" "$work/case8.out"
same "case8 adjacent golden" "$here/fixtures/golden/adjacent.java" "$root/ws/repo/src/fixture/Adjacent.java"
if grep -q 'Exception' "$work/case8.out"; then
  fail "case8 no exception in output"
else
  ok "case8 no exception in output"
fi

# case 9：离线 + 空缓存根 -> exit 2，提示缓存根。
root=$(new_ws case9)
mkdir -p "$root/empty-cache"
cp "$here/fixtures/multi-good.java" "$root/ws/repo/src/fixture/MultiGood.java"
if out=$(cd "$root/ws/repo" && FAN_BASE_OFFLINE=1 FAN_BASE_CACHE_ROOT="$root/empty-cache" \
    bash "$skill/scripts/format-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case9.out"
check_rc "case9 offline exit" 2 "$rc" "$work/case9.out"
contains "case9 cache root in message" "$root/empty-cache" "$work/case9.out"

# case 10：check 正例（0 / check-ok）与反例（1 / import-sort）。
root=$(new_ws case10ok)
seed "$root" "src/fixture/CheckOk.java" "check-ok.java"
if out=$(run_check "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case10ok.out"
check_rc "case10 check positive exit" 0 "$rc" "$work/case10ok.out"
contains "case10 check-ok" "check-ok" "$work/case10ok.out"

root=$(new_ws case10bad)
seed "$root" "src/fixture/CheckBad.java" "check-bad.java"
if out=$(run_check "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case10bad.out"
check_rc "case10 check negative exit" 1 "$rc" "$work/case10bad.out"
contains "case10 import-sort" "::import-sort:" "$work/case10bad.out"

# case 10c：A 档 tab + 无末尾换行恰好 2 条，不重复。
root=$(new_ws case10c)
printf 'package fixture;\n\npublic class CheckTab {\n    static int run() {\n        int value =\t1;\n        return value;\n    }\n}' \
  >"$root/ws/repo/src/fixture/CheckTab.java"
if out=$(run_check "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case10c.out"
check_rc "case10c tab+eof exit" 1 "$rc" "$work/case10c.out"
contains "case10c tab rule" ":tab:" "$work/case10c.out"
contains "case10c eof rule" ":eof-newline:" "$work/case10c.out"
if [[ "$(wc -l <"$work/case10c.out")" -eq 2 ]]; then
  ok "case10c exactly two violations"
else
  cat "$work/case10c.out" >&2
  fail "case10c exactly two violations"
fi

# ============================================================================
# 入口端到端：rename / 多文件部分失败
# ============================================================================

# case 14：rename 改一行，不整文件重排；按旧路径判档为 upstream。
root=$(new_ws case14)
seed "$root" "src/fixture/RenameOld.java" "rename.base.java"
commit_repo "$root"
git -C "$root/ws/repo" branch yudao/master HEAD
git -C "$root/ws/repo" mv src/fixture/RenameOld.java src/fixture/RenameNew.java
cp "$here/fixtures/rename.java" "$root/ws/repo/src/fixture/RenameNew.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case14.out"
check_rc "case14 rename exit" 0 "$rc" "$work/case14.out"
contains "case14 rename uses upstream tier" "upstream" "$work/case14.out"
same "case14 rename golden" "$here/fixtures/golden/rename.java" "$root/ws/repo/src/fixture/RenameNew.java"
if grep -Fq 'return  total + counts.size();' "$root/ws/repo/src/fixture/RenameNew.java"; then
  ok "case14 out-of-hunk statement untouched"
else
  fail "case14 out-of-hunk statement untouched"
fi
# format 按旧路径判 C 档；check 也必须按旧路径判 C，不能按新路径落 B 档。
if out=$(run_check "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case14.check.out"
check_rc "case14 check exit" 0 "$rc" "$work/case14.check.out"
contains "case14 check-ok" "check-ok" "$work/case14.check.out"
if grep -q '::import-sort:' "$work/case14.check.out"; then
  fail "case14 rename tier c import-sort"
else
  ok "case14 rename tier c import-sort"
fi
# sentinel 与 HEAD 不同，因此应恰好有 1 条 hunk（只含 sentinel），改动语句本身应已回到 canonical。
git -C "$root/ws/repo" diff HEAD -M -U0 >"$work/case14.diff" 2>&1
hunk_count=$(grep -c '^@@' "$work/case14.diff" || true)
if [[ "$hunk_count" -eq 1 ]] \
    && grep -Fq '+        return  total + counts.size();' "$work/case14.diff" \
    && ! grep -Fq 'int total' "$work/case14.diff"; then
  ok "case14 rename did not reformat whole file"
else
  cat "$work/case14.diff" >&2
  fail "case14 rename did not reformat whole file"
fi
# 自检：全量格式化必须改掉 hunk 外那条非 canonical 语句。
cp "$here/fixtures/rename.java" "$work/case14.new.java"
if out=$(run --mode new --profile "$formatter_profile" "$work/case14.new.java" 2>&1); then rc=0; else rc=$?; fi
check_rc "case14 new mode exit" 0 "$rc"
if cmp -s "$here/fixtures/golden/rename.java" "$work/case14.new.java"; then
  fail "case14 new mode differs from range golden"
else
  ok "case14 new mode differs from range golden"
fi

# case 15：多文件部分失败；第二个已写，总退出 2。
root=$(new_ws case15)
cp "$here/fixtures/parse-error.java" "$root/ws/repo/src/fixture/Bad.java"
cp "$here/fixtures/multi-good.java" "$root/ws/repo/src/fixture/MultiGood.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case15.out"
check_rc "case15 partial failure exit" 2 "$rc" "$work/case15.out"
contains "case15 reason=parse" "reason=parse" "$work/case15.out"
contains "case15 second file processed" "$(printf 'MultiGood.java\tnew\tchanged')" "$work/case15.out"
same "case15 second file written" "$here/fixtures/golden/multi-good.java" "$root/ws/repo/src/fixture/MultiGood.java"

# case 18：符号链接一律跳过，不把链接替换成普通文件。
mkdir -p "$work/case18"
printf 'package fixture;\n\npublic class Target {\n    static int run( ) { return  1 ; }\n}\n' >"$work/case18/Target.java"
cp "$work/case18/Target.java" "$work/case18/Target.expected"
ln -s Target.java "$work/case18/Link.java"
if out=$(run --mode new --profile "$formatter_profile" "$work/case18/Link.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case18.out"
check_rc "case18 symlink exit" 0 "$rc" "$work/case18.out"
contains "case18 symlink skip" "skip: symlink" "$work/case18.out"
if [[ -L "$work/case18/Link.java" ]]; then
  ok "case18 symlink still a link"
else
  fail "case18 symlink still a link"
fi
same "case18 target untouched" "$work/case18/Target.expected" "$work/case18/Target.java"

# case 19：非 ASCII + 空格路径的已跟踪改动 + 未跟踪文件，format/check 都不能静默跳过。
root=$(new_ws case19)
seed "$root" "src/中 文/A.java" "D.base.java"
commit_repo "$root"
cp "$here/fixtures/D.java" "$root/ws/repo/src/中 文/A.java"
printf 'package fixture;\n\npublic class B {\n    static int run( ) { return  1+1 ; }\n}\n' \
  >"$root/ws/repo/src/中 文/B.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case19.out"
check_rc "case19 unicode format exit" 0 "$rc" "$work/case19.out"
contains "case19 tracked changed" "$(printf 'A.java\tupstream\tchanged')" "$work/case19.out"
contains "case19 untracked changed" "$(printf 'B.java\tnew\tchanged')" "$work/case19.out"
if grep -q 'reason=' "$work/case19.out"; then
  fail "case19 no parse failure"
else
  ok "case19 no parse failure"
fi
printf 'package fixture;\n\npublic class B {\n    static int run() {\n        int value =\t1;\n        return value;\n    }\n}\n' \
  >"$root/ws/repo/src/中 文/B.java"
if out=$(run_check "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case19.check.out"
check_rc "case19 unicode check exit" 1 "$rc" "$work/case19.check.out"
contains "case19 unicode tab" ":tab:" "$work/case19.check.out"
contains "case19 unicode path" "B.java" "$work/case19.check.out"
if grep -q '^check-ok$' "$work/case19.check.out"; then
  fail "case19 check is not false green"
else
  ok "case19 check is not false green"
fi

# case 20：写回失败必须是 reason=write，而不是 reason=parse；原文件不能被改。
# root 能写 555 目录，无法构造写失败，跳过。
if [[ "$EUID" -eq 0 ]]; then
  ok "case20 write failure (root cannot be blocked, skipped)"
else
mkdir -p "$work/case20/ro"
cp "$here/fixtures/A.java" "$work/case20/ro/A.java"
cp "$here/fixtures/A.java" "$work/case20/A.expected"
chmod 555 "$work/case20/ro"
if out=$(run --mode new --profile "$formatter_profile" "$work/case20/ro/A.java" 2>&1); then rc=0; else rc=$?; fi
chmod 755 "$work/case20/ro"
printf '%s\n' "$out" >"$work/case20.out"
check_rc "case20 write failure exit" 2 "$rc" "$work/case20.out"
contains "case20 reason=write" "reason=write" "$work/case20.out"
if grep -q 'reason=parse' "$work/case20.out"; then
  fail "case20 write is not parse"
else
  ok "case20 write is not parse"
fi
same "case20 original untouched" "$work/case20/A.expected" "$work/case20/ro/A.java"
fi

# ============================================================================
# 回归：祖先仓隔离 / 解析门 / old-dir / 驱动缓存 / 退出码 / 驱动选项
# ============================================================================

# case 21：从 ws 根跑且两边都无 yudao/master，绝不能退回祖先仓改工作区外文件。
root=$work/case21
mkdir -p "$root/ws/.fan-skills/f-boot" "$root/ws/repo/src/fixture" "$root/other"
printf 'schemaVersion: 2\nrepositories:\n  backend:\n    path: repo\n' >"$root/ws/.fan-skills/f-boot/project.yaml"
git -C "$root" init -q -b master
git -C "$root/ws/repo" init -q -b master
cat >"$root/ws/repo/src/fixture/Backend.java" <<'JAVA'
package fixture;

public class Backend {
    static int run() {
        int value = 1;
        return value;
    }
}
JAVA
git -C "$root/ws/repo" add -A
git -C "$root/ws/repo" commit -q -m base
cp "$root/ws/repo/src/fixture/Backend.java" "$work/case21/Backend.expected"
python3 - "$root/ws/repo/src/fixture/Backend.java" <<'PYEOF'
import sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
assert '        int value = 1;' in s
p.write_text(s.replace('        int value = 1;', '        int value=1 ;'))
PYEOF
cat >"$root/other/Unrelated.java" <<'JAVA'
package other;

public class Unrelated {
    static int run( ) { return  1 ; }
}
JAVA
cp "$root/other/Unrelated.java" "$work/case21/Unrelated.expected"
if out=$(cd "$root/ws" && bash "$skill/scripts/format-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case21.out"
check_rc "case21 backend-only exit" 0 "$rc" "$work/case21.out"
contains "case21 backend changed" "$(printf 'Backend.java\tupstream\tchanged')" "$work/case21.out"
same "case21 external untouched" "$work/case21/Unrelated.expected" "$root/other/Unrelated.java"
if grep -q 'Unrelated.java' "$work/case21.out"; then
  fail "case21 output does not mention outside file"
else
  ok "case21 output does not mention outside file"
fi

# case 22：new 档坏语法也必须 reason=parse exit 2。
mkdir -p "$work/case22"
cp "$here/fixtures/syntax-error.java" "$work/case22/SyntaxError.java"
if out=$(run --mode new --profile "$formatter_profile" "$work/case22/SyntaxError.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case22.out"
check_rc "case22 new syntax exit" 2 "$rc" "$work/case22.out"
contains "case22 reason=parse" "reason=parse" "$work/case22.out"
same "case22 syntax file untouched" "$here/fixtures/syntax-error.java" "$work/case22/SyntaxError.java"

# case 23：old-dir 创建失败不得静默 check-ok。
root=$(new_ws case23)
seed "$root" "src/fixture/D.java" "D.base.java"
commit_repo "$root"
cp "$here/fixtures/D.java" "$root/ws/repo/src/fixture/D.java"
if out=$(cd "$root/ws/repo" && FAN_CHECK_OLD_DIR="$work/does-not-exist" bash "$skill/scripts/check-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case23.out"
check_rc "case23 old-dir failure exit" 2 "$rc" "$work/case23.out"
contains "case23 old-dir message" "old-dir" "$work/case23.out"
if grep -q '^check-ok$' "$work/case23.out"; then
  fail "case23 not false green"
else
  ok "case23 not false green"
fi

# case 24：驱动缓存键含 javac -version；空目录/中断编译不能被当作已编译。
real_javac=$(command -v javac)
mkdir -p "$work/case24/bin" "$work/case24/cache"
cat >"$work/case24/bin/javac" <<'SH'
#!/usr/bin/env bash
echo used >>"$MARKER"
if [[ "${1:-}" == "-version" ]]; then
  echo "javac 9.9.9-fake"
  exit 0
fi
exec "$REAL_JAVAC" "$@"
SH
chmod +x "$work/case24/bin/javac"
fake_version="javac 9.9.9-fake"
expected_hash=$( { printf '%s\n' "$fake_version"; cat "$here"/*.java; } | shasum -a 256 | awk '{print $1}')
mkdir -p "$work/case24/cache/$expected_hash"
# 半成品：只有 class、没有 .ok，必须重新编译。
: >"$work/case24/cache/$expected_hash/FormatDriver.class"
root=$(new_ws case24)
cp "$here/fixtures/A.java" "$root/ws/repo/src/fixture/A.java"
if out=$(cd "$root/ws/repo" && PATH="$work/case24/bin:$PATH" MARKER="$work/case24/marker" \
    REAL_JAVAC="$real_javac" FAN_BASE_FORMATTER_DIR="$work/case24/cache" \
    bash "$skill/scripts/format-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case24.out"
check_rc "case24 fake javac exit" 0 "$rc" "$work/case24.out"
if [[ -f "$work/case24/cache/$expected_hash/.ok" ]] \
    && [[ -f "$work/case24/cache/$expected_hash/FormatDriver.class" ]]; then
  ok "case24 cache key includes javac version"
else
  cat "$work/case24.out" >&2
  fail "case24 cache key includes javac version"
fi
if [[ -f "$work/case24/marker" ]]; then
  ok "case24 compile invoked javac"
else
  fail "case24 compile invoked javac"
fi

# case 25：驱动返回 2 必须是环境错误 exit 2，而不是 import-check 违规 exit 1。
root=$(new_ws case25)
seed "$root" "src/fixture/D.java" "D.base.java"
commit_repo "$root"
cp "$here/fixtures/D.java" "$root/ws/repo/src/fixture/D.java"
mkdir -p "$work/case25/bin"
cat >"$work/case25/bin/java" <<'SH'
#!/usr/bin/env bash
exit 2
SH
chmod +x "$work/case25/bin/java"
if out=$(cd "$root/ws/repo" && PATH="$work/case25/bin:$PATH" bash "$skill/scripts/check-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case25.out"
check_rc "case25 driver failure exit" 2 "$rc" "$work/case25.out"
contains "case25 import-check message" "import-check: driver failed" "$work/case25.out"
if grep -q '^check-ok$' "$work/case25.out"; then
  fail "case25 driver failure not green"
else
  ok "case25 driver failure not green"
fi

# ============================================================================
# 驱动选项 / 区间过大 / import 规则补齐
# ============================================================================

# case 26：--dry-run / --stdout 不写回。
mkdir -p "$work/case26"
cp "$here/fixtures/A.java" "$work/case26/dry.java"
cp "$here/fixtures/A.java" "$work/case26/stdout.java"
if out=$(run --mode new --dry-run --profile "$formatter_profile" "$work/case26/dry.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case26.dry.out"
check_rc "case26 dry-run exit" 0 "$rc" "$work/case26.dry.out"
contains "case26 dry-run changed" "changed" "$work/case26.dry.out"
same "case26 dry-run no write" "$here/fixtures/A.java" "$work/case26/dry.java"
if out=$(run --mode new --stdout --profile "$formatter_profile" "$work/case26/stdout.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case26.stdout.out"
check_rc "case26 stdout exit" 0 "$rc" "$work/case26.stdout.out"
contains "case26 stdout content" "counts.put(name, counts.getOrDefault(name, 0) + 1);" "$work/case26.stdout.out"
same "case26 stdout no write" "$here/fixtures/A.java" "$work/case26/stdout.java"

# case 27：>4000 字符区间走 skip: range too large，且文件不动。
root=$(new_ws case27)
cat >"$root/ws/repo/src/fixture/Huge.java" <<'JAVA'
package fixture;

public class Huge {
    static int run() {
        String value = "short";
        return value;
    }
}
JAVA
commit_repo "$root"
python3 - "$root/ws/repo/src/fixture/Huge.java" <<'PYEOF'
import sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
assert 'String value = "short";' in s
p.write_text(s.replace('String value = "short";', 'String value = "' + 'a' * 4100 + '";'))
PYEOF
cp "$root/ws/repo/src/fixture/Huge.java" "$work/case27/Huge.expected"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case27.out"
check_rc "case27 huge range exit" 0 "$rc" "$work/case27.out"
contains "case27 range too large" "skip: range too large" "$work/case27.out"
if grep -q 'skip: not a statement' "$work/case27.out"; then
  fail "case27 not reported as not-a-statement"
else
  ok "case27 not reported as not-a-statement"
fi
same "case27 huge untouched" "$work/case27/Huge.expected" "$root/ws/repo/src/fixture/Huge.java"

# case 28：import-duplicate。
mkdir -p "$work/case28/fixture"
cat >"$work/case28/fixture/Dup.java" <<'JAVA'
package fixture;

import java.util.List;
import java.util.List;

public class Dup {
    static int run(List<String> values) {
        return values.size();
    }
}
JAVA
if out=$(cd "$work/case28" && run --mode check --tier a fixture/Dup.java 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case28.out"
check_rc "case28 duplicate exit" 1 "$rc" "$work/case28.out"
contains "case28 import-duplicate" "::import-duplicate:" "$work/case28.out"

# case 29：A/B/C 三档 import-wildcard。
mkdir -p "$work/case29/a/fixture" "$work/case29/b/old/fixture" "$work/case29/b/cur/fixture" \
         "$work/case29/c/old/fixture" "$work/case29/c/cur/fixture"
cat >"$work/case29/a/fixture/W.java" <<'JAVA'
package fixture;

import java.util.*;

public class W {
    static int run(List<String> values) {
        return values.size();
    }
}
JAVA
cat >"$work/case29/b/old/fixture/W.java" <<'JAVA'
package fixture;

import java.util.List;

public class W {
    static int run(List<String> values) {
        return values.size();
    }
}
JAVA
cp "$work/case29/a/fixture/W.java" "$work/case29/b/cur/fixture/W.java"
cp "$work/case29/b/old/fixture/W.java" "$work/case29/c/old/fixture/W.java"
cp "$work/case29/a/fixture/W.java" "$work/case29/c/cur/fixture/W.java"
if out=$(cd "$work/case29/a" && run --mode check --tier a fixture/W.java 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case29a.out"
check_rc "case29 A wildcard exit" 1 "$rc" "$work/case29a.out"
contains "case29 A import-wildcard" "::import-wildcard:" "$work/case29a.out"
if out=$(cd "$work/case29/b/cur" && run --mode check --tier b --old-dir "$work/case29/b/old" fixture/W.java 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case29b.out"
check_rc "case29 B wildcard exit" 1 "$rc" "$work/case29b.out"
contains "case29 B import-wildcard" "::import-wildcard:" "$work/case29b.out"
if out=$(cd "$work/case29/c/cur" && run --mode check --tier c --old-dir "$work/case29/c/old" fixture/W.java 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case29c.out"
check_rc "case29 C wildcard exit" 1 "$rc" "$work/case29c.out"
contains "case29 C import-wildcard" "::import-wildcard:" "$work/case29c.out"

# case 30：move 失败时 finally 必须清理 .fmt*.tmp。
if command -v chflags >/dev/null 2>&1; then
  mkdir -p "$work/case30"
  cp "$here/fixtures/A.java" "$work/case30/A.java"
  chflags uchg "$work/case30/A.java"
  if out=$(run --mode new --profile "$formatter_profile" "$work/case30/A.java" 2>&1); then rc=0; else rc=$?; fi
  chflags nouchg "$work/case30/A.java"
  printf '%s\n' "$out" >"$work/case30.out"
  check_rc "case30 immutable move exit" 2 "$rc" "$work/case30.out"
  contains "case30 reason=write" "reason=write" "$work/case30.out"
  if find "$work/case30" -maxdepth 1 -name '.fmt*.tmp' | grep -q .; then
    find "$work/case30" -maxdepth 1 -name '.fmt*.tmp' >&2
    fail "case30 temp file cleaned"
  else
    ok "case30 temp file cleaned"
  fi
else
  ok "case30 temp file cleaned (chflags unavailable, skipped)"
fi

# case 31：workspace 不在 git 仓时明确 exit 2，不无声退出 1。
mkdir -p "$work/case31/ws/.fan-skills/f-boot" "$work/case31/ws/repo"
printf 'schemaVersion: 2\nrepositories:\n  backend:\n    path: repo\n' >"$work/case31/ws/.fan-skills/f-boot/project.yaml"
if out=$(cd "$work/case31/ws" && bash "$skill/scripts/check-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case31.out"
check_rc "case31 no git exit" 2 "$rc" "$work/case31.out"
contains "case31 no git message" "no git repository for checks" "$work/case31.out"
if grep -q '^check-ok$' "$work/case31.out"; then
  fail "case31 no silent check-ok"
else
  ok "case31 no silent check-ok"
fi

# case 32：没有 Java 改动时忽略 FAN_CHECK_OLD_DIR。
root=$(new_ws case32)
if out=$(cd "$root/ws/repo" && FAN_CHECK_OLD_DIR="$work/does-not-exist" \
    bash "$skill/scripts/check-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case32.out"
check_rc "case32 no-java exit" 0 "$rc" "$work/case32.out"
contains "case32 no-java check-ok" "check-ok" "$work/case32.out"
if grep -q 'old-dir missing' "$work/case32.out"; then
  fail "case32 old-dir ignored without Java changes"
else
  ok "case32 old-dir ignored without Java changes"
fi

# case 33：数组初始化花括号间距（196/234/289 三键回归，golden 由 IDEA 默认 scheme 生成）。
mkdir -p "$work/case33"
cp "$here/fixtures/arrayinit.java" "$work/case33/ArrayInit.java"
if out=$(run --mode new --profile "$formatter_profile" "$work/case33/ArrayInit.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case33.out"
check_rc "case33 arrayinit exit" 0 "$rc" "$work/case33.out"
same "case33 arrayinit golden" "$here/fixtures/golden/arrayinit.java" "$work/case33/ArrayInit.java"

# case 34：子仓 .worktrees 检出内，从该检出根执行必须正确处理当前子仓。
root=$work/case34
mkdir -p "$root/ws/.fan-skills/f-boot" "$root/ws/repo/src/fixture"
printf 'schemaVersion: 2\nrepositories:\n  backend:\n    path: repo\n' >"$root/ws/.fan-skills/f-boot/project.yaml"
git -C "$root/ws" init -q -b master
git -C "$root/ws/repo" init -q -b master
git -C "$root/ws" commit -q --allow-empty -m base
git -C "$root/ws/repo" commit -q --allow-empty -m base
slug_dir="$root/ws/repo/.worktrees/wt"
git -C "$root/ws/repo" worktree add -q -b task-branch "$slug_dir" master
mkdir -p "$slug_dir/src/fixture"
# 子仓检出里的未格式化新文件
printf 'class P { int  x ; }\n' >"$slug_dir/src/fixture/P.java"
if out=$(cd "$slug_dir" && bash "$skill/scripts/format-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case34a.out"
check_rc "case34 slug-root format exit" 0 "$rc" "$work/case34a.out"
if grep -q 'int  x' "$slug_dir/src/fixture/P.java"; then
  fail "case34 slug-root format reached child checkout"
else
  ok "case34 slug-root format reached child checkout"
fi
if [[ -e "$root/ws/repo/src/fixture/P.java" ]]; then
  fail "case34 main checkout untouched"
else
  ok "case34 main checkout untouched"
fi
# 子仓检出里的违规文件必须报出来
printf 'class B {\tint y; } \n' >"$slug_dir/src/fixture/Bad.java"
if out=$(cd "$slug_dir" && bash "$skill/scripts/check-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case34b.out"
check_rc "case34 checkout check exit" 1 "$rc" "$work/case34b.out"
contains "case34 child violation seen" "Bad.java" "$work/case34b.out"

# case 35：backendRoot 可嵌套，且 .worktrees 仓路径可经符号链接访问。
for variant in nested symlink; do
  root=$work/case35-$variant
  if [[ "$variant" == "symlink" ]]; then
    mkdir -p "$root/ws/.fan-skills/f-boot" "$root/elsewhere"
    ln -s "$root/elsewhere" "$root/ws/repo"
    backend_rel=repo
  else
    mkdir -p "$root/ws/.fan-skills/f-boot" "$root/ws/repos/backend"
    backend_rel=repos/backend
  fi
  printf 'schemaVersion: 2\nrepositories:\n  backend:\n    path: %s\n' "$backend_rel" >"$root/ws/.fan-skills/f-boot/project.yaml"
  git -C "$root/ws" init -q -b master
  git -C "$root/ws/$backend_rel" init -q -b master
  git -C "$root/ws" commit -q --allow-empty -m base
  git -C "$root/ws/$backend_rel" commit -q --allow-empty -m base
  slug_dir="$root/ws/$backend_rel/.worktrees/wt"
  mkdir -p "$slug_dir"
  git -C "$root/ws/$backend_rel" worktree add -q -b "task-$variant" "$slug_dir" master
  mkdir -p "$slug_dir/src"
  printf 'class Cv {\tint v = 1; } \n' >"$slug_dir/src/Cv.java"
  if out=$(cd "$slug_dir" && bash "$skill/scripts/check-changed.sh" 2>&1); then rc=0; else rc=$?; fi
  printf '%s\n' "$out" >"$work/case35-$variant.out"
  check_rc "case35 $variant check exit" 1 "$rc" "$work/case35-$variant.out"
  contains "case35 $variant child seen" "Cv.java" "$work/case35-$variant.out"
  printf 'class Mn {  int v ; }\n' >"$slug_dir/src/Mn.java"
  if out=$(cd "$slug_dir" && bash "$skill/scripts/format-changed.sh" 2>&1); then rc=0; else rc=$?; fi
  printf '%s\n' "$out" >"$work/case35-$variant.fmt.out"
  check_rc "case35 $variant format exit" 0 "$rc" "$work/case35-$variant.fmt.out"
  if [[ -e "$root/ws/$backend_rel/src/Mn.java" ]]; then
    fail "case35 $variant main mutated"
  else
    ok "case35 $variant main untouched"
  fi
done

# case 36：cwd 在 .worktrees 容器本身时不能退化成主检出。
root=$work/case36
mkdir -p "$root/ws/.fan-skills/f-boot" "$root/ws/repo/src/fixture"
printf 'schemaVersion: 2\nrepositories:\n  backend:\n    path: repo\n' >"$root/ws/.fan-skills/f-boot/project.yaml"
git -C "$root/ws" init -q -b master
git -C "$root/ws/repo" init -q -b master
git -C "$root/ws" commit -q --allow-empty -m base
git -C "$root/ws/repo" commit -q --allow-empty -m base
mkdir -p "$root/ws/repo/.worktrees"
for dir in "$root/ws/repo/.worktrees"; do
  rc=0
  (cd "$dir" && bash "$skill/scripts/check-changed.sh") >/dev/null 2>&1 || rc=$?
  check_rc "case36 $(basename "$dir") exit" 2 "$rc"
done

# case 37：cwd 在 .worktrees 中间层（本身不是 worktree）时退出 2，不回退主检出。
root=$work/case37
mkdir -p "$root/ws/.fan-skills/f-boot" "$root/ws/repo/src"
printf 'schemaVersion: 2\nrepositories:\n  backend:\n    path: repo\n' >"$root/ws/.fan-skills/f-boot/project.yaml"
git -C "$root/ws" init -q -b master
git -C "$root/ws/repo" init -q -b master
git -C "$root/ws" commit -q --allow-empty -m base
git -C "$root/ws/repo" commit -q --allow-empty -m base
printf 'class Mid { int  x ; }\n' >"$root/ws/repo/src/Mid.java"
mid="$root/ws/repo/.worktrees/mcp-e2e"
mkdir -p "$mid"
if out=$(cd "$mid" && bash "$skill/scripts/check-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case37.out"
check_rc "case37 intermediate check exit" 2 "$rc" "$work/case37.out"
contains "case37 intermediate no checkout" "task worktree has no git checkout" "$work/case37.out"
if grep -q 'Mid.java' "$work/case37.out" || grep -q 'check-ok' "$work/case37.out"; then
  fail "case37 primary not active"
else
  ok "case37 primary not active"
fi
if out=$(cd "$mid" && bash "$skill/scripts/format-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case37.fmt.out"
check_rc "case37 intermediate format exit" 2 "$rc" "$work/case37.fmt.out"
if grep -q 'int  x' "$root/ws/repo/src/Mid.java"; then
  ok "case37 primary file untouched"
else
  fail "case37 primary file untouched"
fi
slug="$root/ws/repo/.worktrees/feature/202612/15-001-slug"
git -C "$root/ws/repo" worktree add -q -b task-nested "$slug" master
mkdir -p "$slug/src"
printf 'class Nest {\tint n; } \n' >"$slug/src/Nest.java"
if out=$(cd "$slug" && bash "$skill/scripts/check-changed.sh" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case37b.out"
check_rc "case37 nested check exit" 1 "$rc" "$work/case37b.out"
contains "case37 nested child seen" "Nest.java" "$work/case37b.out"

echo "ALL PASS"
