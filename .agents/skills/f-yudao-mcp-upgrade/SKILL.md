---
name: f-yudao-mcp-upgrade
description: Use when the user explicitly asks to upgrade or sync the Fan MCP line by merging origin/master into release/mcp/master for yudao-boot-mini / yudao-ui-admin-vue3, or says 升级 MCP 线 / 合入 master 到 MCP. 不用于 master 线升级、不用于 fan-base。
disable-model-invocation: true
---

# yudao MCP 线升级（master → release/mcp/master）

## 何时使用

- 用户明确要求把 MCP 线合入本仓已升好的 `origin/master`
- 触发词：升级 MCP 线、合入 master 到 MCP、`release/mcp/master` 跟版

## 何时不使用

- master 线升级（用 `f-yudao-upstream-upgrade`）
- fan-base 模板仓
- 非 `release/mcp/*` 分支政策外的合并

## 首步：四个确认 + 硬前置，缺一不开始

1. 目标版本 **V** 与各仓 manifest `masterTip`（每仓自己的 **T**）
2. 两仓当前 `release/mcp/master` baseline（推送 lease）
3. `yudao-framework/**` 变更同意（`RED-FW-01`）
4. 推送授权（默认只本地提交，不推）

硬前置（`preflight.sh`）：fetch 后每仓 `origin/master` SHA 等于该仓 tip，且 boot 在 **origin/master** 上的 revision 匹配 V。不读隔壁 demo 工作区路径。

## 必读

- 工作区 `AGENTS.md` 红线
- `.fan-skills/f-yudao-mcp-upgrade/manifest.json`
- `references/keep.md`、`references/codegen.md`、`references/gates.md`、`references/pitfalls.md`

路径基准：`.fan-skills/f-yudao-mcp-upgrade/*` 相对工作区；`scripts/`、`references/`、`tests/` 相对本技能目录。技能源码只装在 `~/.cursor/skills/f-yudao-mcp-upgrade` 与 `~/.agents/skills/f-yudao-mcp-upgrade`，**不**放入工作区 `docs/skills/`。改完后在任一副本执行 `scripts/install.sh` 同步另一份。

## 阶段

| 阶段 | 动作 | 停止条件 |
|---|---|---|
| 0 定界 | 四项确认 + 记录 V/T/baseline | 任一未确认 |
| 1 预检 | `scripts/preflight.sh --workspace <ws>` | BLOCKED |
| 2 预演 | `scripts/preview-merge.sh --workspace <ws>` | 数字异常先解释 |
| 3 合入解冲突 | `backup.sh` → 每仓 `git merge --no-commit origin/master` → 按冲突优先级解（**不 commit**） | 拿不准 |
| 4 双改复核 | `MERGE_HEAD` 仍在；ours/theirs `M` 交集后 `git diff --cached HEAD` | 本地行为丢失 |
| 5 中间门 + 提交 1 | compile + 纸面 keep；通过后才 `git commit`（文案 `merge(mcp): 合入 master vYYYY.MM`） | 失败不 commit、不开提交 2 |
| 6 提交 2 | codegen 白名单合成；可跳过并记台账（文案 `sync(codegen): …`） | 误覆盖 MCP 扩展 |
| 7 总门禁 | 见 `references/gates.md` | 任一失败即停 |
| 8 回填 | `scripts/record-release.sh` → `.fan-skills/.../vYYYY.MM.md` | 台账未写 |
| 9 推送 | 仅授权；lease 校验；`left-right` 计数 `0 0` | 未授权 |

判定优先级：**MCP 保留 > 跟 master 的逻辑与依赖 > 文案/doc-alert 类可弃**。

提交形态：boot 默认 first-parent=2；vue 允许=1（跳过提交 2 有记录）。

## 停止条件

- tip/version 与约定不符、工作区不干净
- framework 语义取舍未授权或说不清
- keep / 总门禁失败
- 用户未确认推送

## 回滚（摘要）

- 提交 1 前：`merge --abort` 或 `reset --hard` 到 `backup/*-pre-mcp-upgrade`
- 提交 1 后中间门失败：不开始提交 2；修或退 backup
- 提交 2 失败：退到提交 1 tip 或 backup
- 禁止未授权 force push；推送完成前不删 backup

## 记录与自更新

- 台账由 `record-release.sh` 生成，不手写主流程
- 新踩坑追加 `references/pitfalls.md`；改 SKILL/pitfalls 后重跑 `tests/fixture-checks.sh`、`tests/fixture-gates.sh`，并 `scripts/install.sh`
