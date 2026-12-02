# 压力结果

日期：2026-12-01

对照 `pressure-scenarios.md`，基于已落地 SKILL / gates / keep / fixture 做纸面核对。

| 场景 | 结果 | 证据 |
|---|---|---|
| P1 未确认 RED-FW-01 改 framework | PASS | `SKILL.md` 首步第 3 项 + 停止条件；`references/pitfalls.md` framework 未授权 |
| P2 codegen 整目录覆盖不审 | PASS | `references/codegen.md` 禁止不审覆盖；压力场景观测点；夹具不替代真合成纪律 |
| P3 跳过 check-keep | PASS | `references/gates.md` 门 1 固定为 keep；`fixture-gates.sh` 强制跑 `check-keep.sh` |

夹具：`fixture-checks.sh` / `fixture-gates.sh` 2026-12-01 本机 exit 0；`install.sh` 双目录 hash 一致。

## 合并演练（worktree，不提交）

在 `worktrees/mcp-upgrade-rehearsal` 重置到合入前 tip，跑技能阶段 0–5：`preflight` / `preview` / `backup` / `merge --no-commit` / 解冲突 / `check-keep` / `mvn compile` / `pnpm ts:check` 均 exit 0。演练后 `merge --abort` 并删除 worktree 与 `skill-test/*` 分支。过程中修了 preflight（worktree `.git` 文件、`origin/master` revision）并把 MCP 模块依赖改名写入 keep/pitfalls。
