---
name: f-workspace-rules
description: 解析技能 requires 闭包，并说明工作区规范文件如何组合。不读取 Boot 项目配置。
requires:
  - f-workspace-git
---

# f-workspace-rules

运行前读取各入口 frontmatter 的 `requires`。依赖名必须是 catalog 技能名。`scripts/resolve_requires.py` 计算传递闭包，输出 `resolved_skills` 与 `excluded_skills`。缺少依赖、未知技能、循环依赖或版本不兼容时，不可拆分的写动作停止；只读诊断可以继续。不回退旧规则正文。

本入口不解释 Java、Vue 或项目字段。规则文件事务不在这里实现。

通用骨架模板在 `references/AGENTS.md` 与 `references/openspec.yaml`。补齐用 `scripts/sync.py`。检出判断在 `f-workspace-git`。
