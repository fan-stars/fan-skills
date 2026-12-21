---
name: f-boot-core
description: 读取 Boot 项目事实的入口。共享调用契约在本文件，字段契约在 references 与 scripts。
requires:
  - f-workspace-git
---

# f-boot-core

共享调用契约：

- 依赖只写在各入口 frontmatter 的 `requires`，值是 catalog 技能名。运行前解析传递闭包，输出 `resolved_skills` 与 `excluded_skills`。
- 缺少依赖、未知技能、循环依赖或版本不兼容时，不可拆分的写动作停止，不回退旧规则正文。只读诊断可以继续。
- 项目事实只读 `.fan-skills/f-boot/project.yaml`。未解决问题只读同目录的 `known-issues.md`；文件不存在就当没有未决缺口。
- `database.sqlReadme` 与 `frontend.catalogFile` 先相对工作区根、再相对对应子仓根解析；工作区根没有同名文件不算缺失。
- Git 写入交给 `f-workspace-git`。顺序是策略 decision、授权匹配、现场复核。没有结构化策略决策时 `decision=deny`，`reason_code=missing_policy_decision`。

写代码、写计划或写回文件之前读 references/behavior.md。
