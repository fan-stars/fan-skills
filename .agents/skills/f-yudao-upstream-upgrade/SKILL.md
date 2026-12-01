---
name: f-yudao-upstream-upgrade
description: Use when the user explicitly asks to upgrade the Fan master-line yudao-boot-mini / yudao-ui-admin-vue3 to a new upstream vYYYY.MM release (e.g. v2026.12), or to merge yudao upstream into the master line. 触发词：升级 yudao 到 vYYYY.MM、合并上游 yudao、master 线升级、同步 yudao 新版本。
disable-model-invocation: true
---

# yudao 上游升级（master 线）

## 何时使用

- 用户明确要求把 master 线升级到上游新版本
- 不用于 MCP 线（`release/mcp/*`）、不用于 fan-base 模板仓

## 首步：四个确认，缺一不开始

1. 目标版本与两个 target 提交
2. 两个 baseline 提交与两个 `origin/master` tip（推送 lease 基线）
3. `yudao-framework/**` 变更同意（`RED-FW-01`）
4. 推送授权（默认只本地提交，不推）

## 必读

- 工作区 `AGENTS.md` 与其红线
- `.fan-skills/f-yudao-upstream-upgrade/README.md`、`.fan-skills/f-yudao-upstream-upgrade/manifest.json`
- `references/whitelist.md`、`references/pitfalls.md`、`references/gates.md`

路径基准：`.fan-skills/f-yudao-upstream-upgrade/*` 相对工作区；`scripts/`、`references/`、`tests/` 相对技能目录。

## 阶段

| 阶段 | 动作 | 停止条件 |
|---|---|---|
| 0 定界 | 四项确认，写进本轮记录 | 任一未确认 |
| 1 预检 | `scripts/preflight.sh --workspace <ws> --fetch` | 环境不满足记 BLOCKED |
| 2 预演 | `scripts/preview-merge.sh --workspace <ws> --repo all` | 数字异常先解释 |
| 3 合并裁剪 | `scripts/prepare-merge.sh --workspace <ws> --repo all`（脚本先建 `backup/<stamp>-pre-upgrade`） | 清单外冲突 / merge 异常 |
| 4 解冲突 | 按 `.fan-skills/f-yudao-upstream-upgrade/README.md` 的冲突优先级逐条；记录决策；framework 只解冲突、不整目录 checkout | 拿不准 |
| 5 双改复核 | 同一仓 `ours`/`theirs` 的 `M` 列表 `comm -12` 求交集后逐文件 `git diff --cached HEAD`（两仓各一次） | 本地行为丢失 |
| 6 五道门 | `scripts/check-trim.sh --workspace <ws>` → 编译 → 构建 → `scripts/smoke-api.sh` → `scripts/ui-smoke.py` | 任一失败即停 |
| 7 单提交 | 一个 merge 提交；失败只允许 `--amend`；`rev-list --count --first-parent <backup>..HEAD` = 1 | first-parent ≠ 1 |
| 8 回填 | `scripts/record-release.sh ...`（flags 见 `--help`） | 台账未写 |
| 9 推送 | lease 基线未变、用户确认、推送后 `git rev-list --left-right --count HEAD...origin/master` = `0 0` | 未授权 |

判定优先级：**裁剪 > 本仓自有 > 上游逻辑 > 文案**。

## 停止条件

- 目标提交不存在、远端基线已变、工作区不干净
- 出现 manifest 之外的裁剪路径
- 冲突涉及 framework 语义取舍
- 用户未确认推送

## 记录与自更新

- 台账由 `scripts/record-release.sh` 生成 `.fan-skills/f-yudao-upstream-upgrade/vYYYY.MM.md`，不手写
- 新踩坑追加 `references/pitfalls.md`；每次修改 SKILL/pitfalls 必须按 `references/gates.md` 「夹具边界」重跑 `tests/fixture-checks.sh` 与 `tests/fixture-gates.sh`，并跑 `scripts/install.sh` 同步两份安装副本
