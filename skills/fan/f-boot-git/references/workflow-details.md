# 工作流细节示例

示例，以 profile 为准。本文的分支名、提交前缀、路径都是示例，实际取值从 `.fan-skills/f-boot/profile.yaml` 读取。规则的强制句子在 `../SKILL.md`。

## 合并方向示例表

下表是某个项目的取值示例。实际允许与禁止的方向以 profile 的 `git.merges.allow`、`git.merges.deny`、`git.forbiddenOps` 为准。切换完成前，`.fan-skills/f-boot/profile.yaml` 仍是现行策略。写入仍须通过结构化决策对象，并由 `f-workspace-git` 执行。本表不新增允许方向。

| 方向 | 是否允许 |
|---|---|
| `master` → `master-test` | 允许 |
| `master` → `feature/X` | 允许 |
| `feature/X` → `feature/X-test` | 允许 |
| `feature/X` → `master` | 允许，评审通过即可 |
| `master-test` → `feature/X-test` | 允许 |
| `feature/X-test` → `master-test` | 允许 |
| `feature/X-test` → `feature/X` | 不允许 |
| `feature/X-test` → `master` | 不允许 |
| `master-test` → `master` | 不允许 |
| `master-test` → `feature/X` | 不允许 |

另一条 MCP 线在基线之外多三行，属于 profile 的 `git.merges` 覆盖，不在本文固定：

| 方向 | 是否允许 |
|---|---|
| `master` → `release/mcp/*` | 允许，在本工作区的子仓执行 |
| `feature/X` → `release/mcp/master` | 允许，评审通过即可 |
| `release/mcp/*` → `master` | 不允许 merge、pull、rebase、快进 |

## 分支名示例

| 项 | 示例 |
|---|---|
| 开发主线 | `master` |
| 测试主线 | `master-test` |
| 开发分支 | `feature/<YYYYMM>/<DD>-<NNN>_<slug>`，如 `feature/202611/15-001_align-rules` |
| 测试分支 | 末尾加 `-test`，如 `feature/202611/15-001_align-rules-test` |
| 带项目段的开发分支 | `feature/<YYYYMM>/<DD>-mcp-<NNN>_<slug>` |
| 带项目段的测试分支 | `feature/<YYYYMM>/<DD>-mcp-<NNN>_<slug>-test` |

## 提交前缀示例

| 对象 | 示例 |
|---|---|
| 祖先仓 | `type(boot-mini): 中文摘要` |
| 另线祖先仓 | `type(boot-mini-mcp): 中文摘要` |
| 子仓 | `type(scope): 中文摘要`，scope 跟该仓已有钩子 |
| 合并提交 | git 默认信息：本地分支 `Merge branch 'master'`，远端跟踪分支 `Merge remote-tracking branch 'origin/master'`，合并到非默认分支时追加 `into <当前分支>`；不套 `<commitAncestor>`/`<commitChild>`，不加 `-m` |

## 上游文件与样式

- 上游文件是子仓上游主线分支上已经存在的同路径文件。当前示例是 `yudao/master`。
- formatter profile 是 `f-boot-format` 的 `references/eclipse-formatter-profile.xml`（见 `fmt.md` 的 `~/…/f-boot-format/references/` 形状）。
- 声明句相对链接见 `doc-links.md`。

## 版本管理 pom

`<bomPom>` 是 `dependencyManagement` 的宿主。新模块的版本登记写在这个 pom 里，不写进业务模块 pom。

## 错误码核对示例

某模块占用一段后，空常量文件不得停在上一模块的已占编号上。新模块的下一段与首码只看 `ServiceErrorCodeRange` 的登记，本文不写活号。

形状：第二段是 `ServiceErrorCodeRange` 为模块登记的号，其余段按模块内业务与错误递增。段号、模块号都用占位符写，活号所有者是 `ServiceErrorCodeRange`，skill 与 profile 都不抄具体数字。
