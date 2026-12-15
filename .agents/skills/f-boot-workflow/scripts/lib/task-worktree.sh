#!/usr/bin/env bash
# 任务检出范围。用法：task_worktree_repos <workspace>
# stdout：当前 <子仓>/.worktrees/<segment>/ 检出根（物理路径），一行。
# 子仓路径含 /.worktrees/<非空段>/ 时返回 0；当前目录正好是 .worktrees 容器时返回 2。
# 退出码：0 在任务检出内；1 不在任务检出内；2 在容器路径或检出根不可用。
task_worktree_repos() {
  local cwd_logical=$PWD cwd_phys wt_probe wt_rest wt_segment top
  cwd_phys=$(pwd -P)
  for wt_probe in "$cwd_phys" "$cwd_logical"; do
    if [[ "$wt_probe" == */.worktrees/* ]]; then
      wt_rest=${wt_probe#*/.worktrees/}
      wt_segment=${wt_rest%%/*}
      [[ -n "$wt_segment" ]] || return 2
      top=$(git rev-parse --show-toplevel 2>/dev/null) || return 2
      printf '%s\n' "$top"
      return 0
    fi
  done
  if [[ "$cwd_phys" == */.worktrees || "$cwd_logical" == */.worktrees ]]; then
    return 2
  fi
  return 1
}
