---
name: f-boot-git
description: 判断本项目允许哪个分支做什么。解释角色、分支公式、测试线、合并和提交政策。
requires:
  - f-boot-core
  - f-workspace-git
---

# f-boot-git

项目事实由 `f-boot-core` 读取 `.fan-skills/f-boot/project.yaml`。没有这份 v2 文件就停止。不读 `profile.yaml`。必填键见 `references/profile.md`，缺键即停。

向 `f-workspace-git` 要现场信息。返回明确允许或拒绝及原因之后，才交给通用层执行。

## 必须

- `RED-GIT-02` 祖先仓非合并提交用 `git.commit.ancestorScope` 作为 scope，形式为 `type(scope): 中文摘要`；合并提交保留 git 默认信息；未点名不 push。
- `RED-TEST-01` 开发分支与 `git.branches.development` 不写测试，测试只写匹配 `git.branches.featureTest` 的分支。

## 占位符

| 占位符 | 来源 |
|---|---|
| `<devLine>` | `git.branches.development` |
| `<testLine>` | `git.branches.testing` |
| `<featurePattern>` | `git.branches.feature` |
| `<testBranchPattern>` | `git.branches.featureTest` |
| `<excluded>` | `git.branches.excluded`，可为空 |
| `<commitAncestor>` | `git.commit.ancestorScope` |
| `<commitChild>` | 子仓 `type(scope): 中文摘要` |

## 分支拓扑

    <devLine> ──────────────┬──────────────> <testLine>
                            │
                            └──> <featurePattern>
                                     │
                                     ├──> <testBranchPattern> <── <testLine>
                                     │         │
                                     │         └──merge──> <testLine>
                                     │
                                     └──merge──> <devLine>

合并方向以 `project.yaml` 的 `git.policy` 为准：`allow` 列出的才允许，`deny` 列出的操作一律禁止。`git.branches.excluded` 里的分支不在本政策内。不读 `profile.yaml`。写入仍须通过结构化决策对象，并由 `f-workspace-git` 执行。不新增允许方向。

`<featurePattern>` 不写测试源码，不新增 `src/test` 下的 `*Test.java`。测试只写在 `<testBranchPattern>`。`<devLine>` 不接收任何 test 分支的内容。每个子仓各自一条 `<testLine>`。祖先仓的规划提交不受这张表约束。

分支名按 `<featurePattern>`，slug 内部只用 `-`。测试分支按 `<testBranchPattern>`。合入时机由当次决定，仓库不提供自动合并。具体方向的示例表见 `references/workflow-details.md`。

## 提交

祖先仓用 `<commitAncestor>`，形如 `type(scope): 中文摘要`。子仓用 `<commitChild>`，scope 跟该仓已有钩子。合并提交不套这两个模板：不加 `-m`/`--message`，用 `git merge <ref>` 或 `git commit --no-edit` 保留 `MERGE_MSG`；远端跟踪分支如 `Merge remote-tracking branch 'origin/master'`，本地分支如 `Merge branch 'master'`；合并到非默认分支时 git 会追加 `into <当前分支>`，以 git 实际生成为准。未点名不 push。口令不进提交。

## 工作树

检出与祖仓提交范围以 `f-workspace-git` 的 `RED-CO-01` 至 `RED-CO-05` 为准。

## 完成与回滚

完成前跑过该任务写明的命令。文档用 Git 还原。子仓注释改动单独提交，便于单独还原。不产生运行时数据变更。

## 参考

| 文件 | 内容 |
|---|---|
| `references/profile.md` | profile 契约与必填键 |
| `references/workflow-details.md` | 合并方向示例、上游分支、提交前缀 |
| `references/redlines.md` | 红线指纹 |
