#!/usr/bin/env bash
# 任务检出范围。用法：task_worktree_repos <workspace>
# stdout：每行一个 git 根（物理路径），按 slug 去重。
# 退出码：0 在任务检出内且至少有一个检出；1 不在任务检出内；2 在任务检出内但没有检出。
#
# 不用固定层级枚举：paths.backendRoot 可以是 repos/backend 这样的嵌套路径。
# 同时比较逻辑路径与物理路径：.tmp 可能是符号链接，只比较 pwd -P 会把任务检出当成主检出。
task_worktree_repos() {
  local ws=$1 ws_phys cwd_logical cwd_phys slug dir slug_dir slug_phys seen top top_phys found=0
  ws_phys=$(cd "$ws" && pwd -P) || return 1
  cwd_logical=$PWD
  cwd_phys=$(pwd -P)

  local rest
  if [[ "$cwd_phys" == "$ws_phys"/.tmp/.worktree/* ]]; then
    rest=${cwd_phys#"$ws_phys"/.tmp/.worktree/}
    dir=$ws_phys/.tmp/.worktree
  elif [[ "$cwd_logical" == "$ws"/.tmp/.worktree/* ]]; then
    rest=${cwd_logical#"$ws"/.tmp/.worktree/}
    dir=$ws/.tmp/.worktree
  elif [[ "$cwd_phys" == "$ws_phys/.tmp/.worktree" || "$cwd_phys" == "$ws_phys/.tmp" ]] \
      || [[ "$cwd_logical" == "$ws/.tmp/.worktree" || "$cwd_logical" == "$ws/.tmp" ]]; then
    # 在 .tmp 或 .worktree 本身：没有 slug，不能退化成主检出
    return 2
  else
    return 1
  fi

  slug=${rest%%/*}
  [[ -n "$slug" ]] || return 2
  slug_dir="$dir/$slug"
  [[ -d "$slug_dir" ]] || return 2
  slug_phys=$(cd "$slug_dir" && pwd -P) || return 2

  seen=" "
  while IFS= read -r top; do
    [[ -n "$top" ]] || continue
    top_phys=$(cd "$top" && pwd -P) || continue
    # 只收 slug 自己的检出
    [[ "$top_phys" == "$slug_phys"/* ]] || continue
    case "$seen" in *" $top_phys "*) continue ;; esac
    seen="$seen$top_phys "
    printf '%s\n' "$top_phys"
    found=1
  done < <(
    # 任意深度找 worktree 的 .git（worktree 的 .git 是文件）
    while IFS= read -r entry; do
      candidate=$(dirname "$entry")
      if git -C "$candidate" rev-parse --git-dir >/dev/null 2>&1; then
        git -C "$candidate" rev-parse --show-toplevel 2>/dev/null
      fi
    done < <(find "$slug_phys" -name .git -print 2>/dev/null)
  )
  [[ "$found" -eq 1 ]] || return 2
  return 0
}
