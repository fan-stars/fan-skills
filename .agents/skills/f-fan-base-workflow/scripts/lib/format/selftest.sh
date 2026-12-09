#!/usr/bin/env bash
# Eclipse JDT 3.41.0 + impsort 1.13.0 格式化驱动的自测（设计 §7）。
# 覆盖：A/B/C 档、no-change、解析失败、纯删除、staged、相邻 hunk、离线、
#       check 正反例、幂等、rename、多文件部分失败、javadoc import、Java 25 语法。
# 用例 12/13 属 Task 15，不在此脚本。
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
skill=$(cd "$here/../../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# 隔离缓存，避免污染 ~/.cache；同时让离线用例有独立空缓存根。
export FAN_BASE_CACHE_ROOT="$work/cache"
export FAN_BASE_FORMATTER_DIR="$work/driver-cache"
export GIT_AUTHOR_NAME=selftest
export GIT_AUTHOR_EMAIL=selftest@example.com
export GIT_COMMITTER_NAME=selftest
export GIT_COMMITTER_EMAIL=selftest@example.com

cp=$("$here/../ensure-eclipse.sh"):$("$here/../ensure-impsort.sh")
mkdir -p "$work/driver"
javac -cp "$cp" -d "$work/driver" "$here"/*.java
profile="$here/../../../references/eclipse-formatter-profile.xml"

run() { java -cp "$work/driver:$cp" FormatDriver "$@"; }
ok() { echo "PASS: $1"; }
fail() { echo "FAIL: $1"; exit 1; }

same() { # desc expected actual
  if diff -u "$2" "$3" >"$work/diff.txt" 2>&1; then
    ok "$1"
  else
    echo "--- diff for $1 ---" >&2
    cat "$work/diff.txt" >&2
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

check_rc() { # desc expected actual
  if [[ "$2" == "$3" ]]; then
    ok "$1"
  else
    fail "$1 (want exit $2, got $3)"
  fi
}

# 建一个隔离工作区：ws 为祖先仓，ws/repo 为 backendRoot 子仓。
new_ws() {
  local root="$work/$1"
  mkdir -p "$root/ws/.fan-skills/f-fan-base" "$root/ws/repo/src/fixture"
  printf 'paths:\n  backendRoot: repo\n' > "$root/ws/.fan-skills/f-fan-base/profile.yaml"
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

# case 1：A 档，新文件全量格式化 + import 排序。
mkdir -p "$work/case1"
cp "$here/fixtures/A.java" "$work/case1/A.java"
if out=$(run --mode new --profile "$profile" "$work/case1/A.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case1.out"
check_rc "case1 A new exit" 0 "$rc"
same "case1 A golden" "$here/fixtures/golden/A.java" "$work/case1/A.java"

# case 4：已格式化行 -> no-change，无 diff。
if out=$(run --mode new --profile "$profile" "$work/case1/A.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case4.out"
check_rc "case4 no-change exit" 0 "$rc"
contains "case4 no-change output" "no-change" "$work/case4.out"
same "case4 idempotent" "$here/fixtures/golden/A.java" "$work/case1/A.java"

# case 5：未闭合块 -> exit 2 且 reason=parse。
mkdir -p "$work/case5"
cp "$here/fixtures/parse-error.java" "$work/case5/ParseError.java"
if out=$(run --mode new --profile "$profile" "$work/case5/ParseError.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case5.out"
check_rc "case5 unclosed block exit" 2 "$rc"
contains "case5 reason=parse" "reason=parse" "$work/case5.out"

# case 16：javadoc-only import 不被 removeUnused 误删。
mkdir -p "$work/case16"
cp "$here/fixtures/javadoc.java" "$work/case16/Javadoc.java"
if out=$(run --mode new --profile "$profile" "$work/case16/Javadoc.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case16.out"
check_rc "case16 javadoc exit" 0 "$rc"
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
if out=$(run --mode new --profile "$profile" "$work/case17/Java25.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case17.out"
check_rc "case17 java25 exit" 0 "$rc"
same "case17 java25 golden" "$here/fixtures/golden/java25.java" "$work/case17/Java25.java"
if grep -q '} catch (Exception _) {' "$work/case17/Java25.java"; then
  ok "case17 anonymous catch kept"
else
  fail "case17 anonymous catch kept"
fi
if out=$(run --mode check --tier a --profile "$profile" "$work/case17/Java25.java" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case17.check.out"
check_rc "case17 check exit" 0 "$rc"

# case 2：B 档（无 yudao/master），只格式化改动语句，import 排序。
root=$(new_ws case2)
seed "$root" "src/fixture/B.java" "B.base.java"
commit_repo "$root"
cp "$here/fixtures/B.java" "$root/ws/repo/src/fixture/B.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case2.out"
check_rc "case2 B modified exit" 0 "$rc"
contains "case2 format-ok" "format-ok" "$work/case2.out"
same "case2 B golden" "$here/fixtures/golden/B.java" "$root/ws/repo/src/fixture/B.java"
if git -C "$root/ws/repo" diff --quiet HEAD; then
  ok "case2 back to canonical after changed statements"
else
  fail "case2 back to canonical after changed statements"
fi

# case 11：同一文件第二次运行无 diff。
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case11.out"
check_rc "case11 idempotent exit" 0 "$rc"
contains "case11 format-ok" "format-ok" "$work/case11.out"
same "case11 idempotent content" "$here/fixtures/golden/B.java" "$root/ws/repo/src/fixture/B.java"

# case 3：C 档（上游文件），只格式化改动语句，import 段零改动。
root=$(new_ws case3)
seed "$root" "src/fixture/C.java" "C.base.java"
commit_repo "$root"
git -C "$root/ws/repo" branch yudao/master HEAD
cp "$here/fixtures/C.java" "$root/ws/repo/src/fixture/C.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case3.out"
check_rc "case3 C upstream exit" 0 "$rc"
contains "case3 upstream mode" "upstream" "$work/case3.out"
same "case3 C golden" "$here/fixtures/golden/C.java" "$root/ws/repo/src/fixture/C.java"
if diff -u <(grep '^import ' "$here/fixtures/C.java") \
           <(grep '^import ' "$root/ws/repo/src/fixture/C.java") >"$work/case3.imports" 2>&1; then
  ok "case3 import segment untouched"
else
  cat "$work/case3.imports" >&2
  fail "case3 import segment untouched"
fi

# case 6：纯删除 hunk（+c,0）跳过，退出 0。
root=$(new_ws case6)
seed "$root" "src/fixture/Deletion.java" "deletion.base.java"
commit_repo "$root"
git -C "$root/ws/repo" branch yudao/master HEAD
cp "$here/fixtures/deletion.java" "$root/ws/repo/src/fixture/Deletion.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case6.out"
check_rc "case6 pure deletion exit" 0 "$rc"
contains "case6 skip message" "skip: no changed lines" "$work/case6.out"
same "case6 deletion untouched" "$here/fixtures/deletion.java" "$root/ws/repo/src/fixture/Deletion.java"

# case 7：staged 改动被识别并处理。
root=$(new_ws case7)
seed "$root" "src/fixture/Staged.java" "staged.base.java"
commit_repo "$root"
cp "$here/fixtures/staged.java" "$root/ws/repo/src/fixture/Staged.java"
git -C "$root/ws/repo" add src/fixture/Staged.java
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case7.out"
check_rc "case7 staged exit" 0 "$rc"
contains "case7 format-ok" "format-ok" "$work/case7.out"
same "case7 staged golden" "$here/fixtures/golden/staged.java" "$root/ws/repo/src/fixture/Staged.java"

# case 8：两个相邻 hunk（中间夹一行未改）一次调用，不抛异常、不漂移。
root=$(new_ws case8)
seed "$root" "src/fixture/Adjacent.java" "adjacent.base.java"
commit_repo "$root"
cp "$here/fixtures/adjacent.java" "$root/ws/repo/src/fixture/Adjacent.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case8.out"
check_rc "case8 adjacent hunks exit" 0 "$rc"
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
check_rc "case9 offline exit" 2 "$rc"
contains "case9 cache root in message" "$root/empty-cache" "$work/case9.out"

# case 10：check 正例（0 / check-ok）与反例（1 / import-sort）。
root=$(new_ws case10ok)
seed "$root" "src/fixture/CheckOk.java" "check-ok.java"
if out=$(run_check "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case10ok.out"
check_rc "case10 check positive exit" 0 "$rc"
contains "case10 check-ok" "check-ok" "$work/case10ok.out"

root=$(new_ws case10bad)
seed "$root" "src/fixture/CheckBad.java" "check-bad.java"
if out=$(run_check "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case10bad.out"
check_rc "case10 check negative exit" 1 "$rc"
contains "case10 import-sort" "::import-sort:" "$work/case10bad.out"

# case 14：rename 改一行，不整文件重排；按旧路径判档为 upstream。
root=$(new_ws case14)
seed "$root" "src/fixture/RenameOld.java" "rename.base.java"
commit_repo "$root"
git -C "$root/ws/repo" branch yudao/master HEAD
git -C "$root/ws/repo" mv src/fixture/RenameOld.java src/fixture/RenameNew.java
cp "$here/fixtures/rename.java" "$root/ws/repo/src/fixture/RenameNew.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case14.out"
check_rc "case14 rename exit" 0 "$rc"
contains "case14 rename uses upstream tier" "upstream" "$work/case14.out"
same "case14 rename golden" "$here/fixtures/golden/rename.java" "$root/ws/repo/src/fixture/RenameNew.java"
if git -C "$root/ws/repo" diff HEAD -M -U0 | grep -q '^@@'; then
  fail "case14 rename did not reformat whole file"
else
  ok "case14 rename did not reformat whole file"
fi

# case 15：多文件部分失败；第二个已写，总退出 2。
root=$(new_ws case15)
cat >"$root/ws/repo/src/fixture/Bad.java" <<'JAVA'
package fixture;

public class Bad {
    static void run() {
        if (true) {
            System.out.println("truncated");
JAVA
cp "$here/fixtures/multi-good.java" "$root/ws/repo/src/fixture/MultiGood.java"
if out=$(run_fmt "$root" 2>&1); then rc=0; else rc=$?; fi
printf '%s\n' "$out" >"$work/case15.out"
check_rc "case15 partial failure exit" 2 "$rc"
contains "case15 reason=parse" "reason=parse" "$work/case15.out"
contains "case15 second file processed" "$(printf 'MultiGood.java\tnew\tchanged')" "$work/case15.out"
same "case15 second file written" "$here/fixtures/golden/multi-good.java" "$root/ws/repo/src/fixture/MultiGood.java"

echo "ALL PASS"
