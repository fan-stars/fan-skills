---
name: f-boot-core
description: 读取并校验 Boot 项目事实。按 schemaVersion 2 检查 project.yaml，并按操作返回最小字段。
requires:
  - f-workspace-git
---

# f-boot-core

`references/project-schema-v2.yaml` 是字段契约。`scripts/check-project.py` 校验配置，诊断写到 stderr。`scripts/resolve-project.py` 只返回 `read-facts`、`format`、`git-read`、`git-write` 或 `rules-sync` 所需字段，以及工作区根和声明仓根。策略序列化字段只有 `where`。

共享调用契约：

- 依赖只写在各入口 frontmatter 的 `requires`，值是 catalog 技能名。运行前解析传递闭包，输出 `resolved_skills` 与 `excluded_skills`。
- 缺少依赖、未知技能、循环依赖或版本不兼容时，不可拆分的写动作停止，不回退旧规则正文。只读诊断可以继续。
- Git 写入交给 `f-workspace-git`。顺序是策略 decision、授权匹配、现场复核。没有结构化策略决策时 `decision=deny`，`reason_code=missing_policy_decision`。
