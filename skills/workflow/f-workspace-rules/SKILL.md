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

## 合并执行

顺序是 `sync.py --prepare`，然后一个新的子智能体，然后 `sync.py --apply`。`--apply` 带 `--workspace` 和 `--database-name`。

子智能体的材料只有两块，按这个顺序：`--prepare` 的完整标准输出，然后 `<rules>` 与磁盘上 `references/merge-prompt.md` 的全文。不附带当前对话。子智能体不写文件。

标准输出含 `分段边界：` 时停，不调用 `--apply`，不把多段结果拼成一份文件。

返回值从第一个字符起就是 `<<<AGENTS>>>`，并且整段匹配 `scripts/sync.py` 的 `MODEL_RE`。三段之外不能有文字。父模型用这段正则检查，不裁剪。

不匹配，或 `--apply` 返回 `校验失败`：把原来的两块材料再交给一个新的子智能体，末尾只追加 `<apply-error>`。这块只放校验失败的那一行，不是事实，不得写入 `AGENTS.md` 或 `openspec/config.yaml`。只重试一次。第二次仍失败就停，不手改这两个文件。

没有子智能体工具时，父模型按同一份材料代行，报告写 `子智能体不可用，父模型代行`。代行的返回值同样要匹配 `MODEL_RE`。
