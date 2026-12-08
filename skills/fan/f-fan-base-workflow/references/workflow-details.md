# 工作流细节示例

示例，以 profile 为准。本文的分支名、提交前缀、路径都是示例，实际取值从 `.fan-skills/f-fan-base/profile.yaml` 读取。规则的强制句子在 `../SKILL.md`。

## 合并方向示例表

下表是某个项目的取值示例。实际允许与禁止的方向以 profile 的 `git.merges.allow`、`git.merges.deny`、`git.forbiddenOps` 为准。

| 方向 | 是否允许 |
|---|---|
| `master` → `master-test` | 允许 |
| `master` → `feature/X` | 允许 |
| `feature/X` → `feature/X-test` | 允许 |
| `master-test` → `feature/X-test` | 允许 |
| `feature/X-test` → `master-test` | 允许 |
| `feature/X-test` → `feature/X` | 不允许 |
| `feature/X-test` → `master` | 不允许 |
| `master-test` → `master` | 不允许 |
| `master-test` → `feature/X` | 不允许 |

另一条 MCP 线在基线之外多两行，属于 profile 的 `git.merges` 覆盖，不在本文固定：

| 方向 | 是否允许 |
|---|---|
| `master` → `release/mcp/*` | 允许，在本工作区的子仓执行 |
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

| 仓 | 示例 |
|---|---|
| 祖先仓 | `type(boot-mini): 中文摘要` |
| 另线祖先仓 | `type(boot-mini-mcp): 中文摘要` |
| 子仓 | `type(scope): 中文摘要`，scope 跟该仓已有钩子 |

## 上游文件与样式

- 上游文件是子仓上游主线分支上已经存在的同路径文件。当前示例是 `yudao/master`。
- 样式文件是 `docs/standards/idea-codestyle.xml`，相对工作区根。

## 错误码核对示例

某模块占用一段后，空常量文件不得停在上一模块的已占编号上。例如上一模块占 `002`，空文件停在 `1_002_030_000` 即为错。新模块的下一段与首码以 `ServiceErrorCodeRange` 的登记与 profile 为准，本文不写活号。

例如某工作区登记了 `003`，其首码就是 `1_003_000_000`，下一项业务是 `1_003_001_000`，再下一个模块首码是 `1_004_000_000`。这些数字只是示例，活号所有者是 `ServiceErrorCodeRange`。
