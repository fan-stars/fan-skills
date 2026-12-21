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

顺序是 `sync.py --prepare`，然后合并子智能体，然后只读审计子智能体，审计通过后才 `sync.py --apply`。`--prepare` 与 `--apply` 都带 `--workspace` 和 `--database-name`。

合并子智能体的材料只有两块，按这个顺序：`--prepare` 的完整标准输出，然后 `<rules>` 与磁盘上 `references/merge-prompt.md` 的全文。不附带当前对话。子智能体不写文件。

审计子智能体的材料按这个顺序：`--prepare` 的完整标准输出、合并三段全文、`references/audit-prompt.md` 全文。审计不写文件，不改三段。

标准输出含 `分段边界：` 时停，不调用审计，不调用 `--apply`，不把多段结果拼成一份文件。

合并返回值从第一个字符起就是 `<<<AGENTS>>>`，并且整段匹配 `scripts/sync.py` 的 `MODEL_RE`。三段之外不能有文字。父模型用这段正则检查，不裁剪。审计返回值必须匹配 `audit-prompt.md` 里的通过或失败标记。

合并格式不匹配、审计失败，或 `--apply` 返回 `校验失败`：把原来的 prepare 材料、上一轮三段和失败清单再交给一个新的合并子智能体。失败清单放在 `<apply-error>`，只放失败行，不是事实，不得写入 `AGENTS.md` 或 `openspec/config.yaml`。首次合并加审计算第 0 轮。失败后最多再调整 3 轮。第 3 轮调整后仍失败就停，不手改这两个文件。

没有子智能体工具时，父模型按同一份材料代行合并和审计，报告写 `子智能体不可用，父模型代行`。代行的合并返回值同样要匹配 `MODEL_RE`，代行的审计返回值同样要匹配审计标记。
