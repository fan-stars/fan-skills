---
name: f-workspace-git
description: 判断当前操作落在哪个 Git 仓、哪个检出、哪些路径，并在策略、授权和现场快照匹配后才写 Git。
requires: []
---

# f-workspace-git

写操作的执行入口。没有结构化策略决策时只返回现场查询，`decision=deny`，`reason_code=missing_policy_decision`，不改 Git。决策存在时先匹配授权，再复核项目根、声明仓根、HEAD、branch、refs、忽略规则摘要、占用状态和 path scope。任一字段不同就返回 `field/expected/actual` 并停止。祖仓写入若包含子仓路径、切换祖仓分支或创建祖仓 worktree，拒绝且不改 Git。

现场复核与写入由 `scripts/gate.py` 执行。本入口不推导 Boot 分支，不写规则文件。
