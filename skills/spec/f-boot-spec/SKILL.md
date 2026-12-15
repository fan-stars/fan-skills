---
name: f-boot-spec
description: 把项目要求用于提案、设计、任务和计划。中文是设计与计划正文语言。
requires:
  - f-boot-core
---

# f-boot-spec

项目事实由 `f-boot-core` 读取。本入口提供 Boot 专属追溯、决策来源及开发/测试分支计划约束。调用现有 OpenSpec、Superpowers 流程，不另建生命周期，不修改工作区骨架。

## 必须

- `RED-SPEC-01` 没有可观察行为变化时不发明 OpenSpec 需求，用 `skip_specs: true`。

## OpenSpec 与 superpowers

两套技能互不感知。当次用哪一套由用户决定。同时使用时遵守下列各条：

1. 可观察行为只写 OpenSpec。没有行为变化时 `skip_specs: true`。
2. superpowers 计划头部写对应变更、需求依据、设计依据、边界例外。需求依据没有时写「无」。
3. 计划引用设计决策编号，不把规范正文再抄一遍。
4. `tasks.md` 是任务完成状态。计划里的复选框只是步骤痕迹。
5. 变更建立之后，`design.md` 是决策来源。`docs/superpowers/specs/` 只保留预研，并注明已经并入哪一份 design。
6. 归档是完成信号。计划不要求必须使用某一套技能。
7. 计划头可以有 Goal、Architecture、Tech Stack、Spec、Global Constraints、Review Focus。第 2 条的对应变更、需求依据、设计依据、边界例外仍然要有。
8. 计划里的文件边界跟随现有分层：controller、service、dal。不按「按职责拆、不要按技术层拆」另起包。
9. 开发分支和 `<devLine>` 的验证写编译、检索、容器或手工结果。失败测试只写在 `<testBranchPattern>` 匹配的分支。计划里的提交步服从 `RED-GIT-02`。祖先仓按里程碑提交：设计自检通过、计划写完、OpenSpec 提案/设计/任务收齐、归档完成。未点名不提交、不 push。
10. 子仓并发检出只用该子仓根下已忽略的 `.worktrees/`。祖仓不建检出、不切分支。做完后的去向仍按该工作区已有分支拓扑。测试线不回主线。收尾技能给出的「合并回基线」不能越过拓扑。
11. 可观察行为仍只写 OpenSpec。`docs/superpowers/specs/` 在变更建立前是预研；变更的 `design.md` 建立之后是决策来源。用户要 OpenSpec 时，写实现计划之前先有变更。

声明句与文档链接（D12）：工作区内用相对本文件的 markdown 链接；全局 skill 默认只写名称，若必须链安装副本只用 `~/…`；禁止裸路径充作已读、禁止 `/` 开头本机绝对路径。正反例见 `references/doc-links.md`。

Native 规格若要 TDD，测试写在 `<testBranchPattern>` 匹配的分支，不写在开发分支。

## 参考

| 文件 | 内容 |
|---|---|
| `references/doc-links.md` | D12 声明句相对链接正反例 |
