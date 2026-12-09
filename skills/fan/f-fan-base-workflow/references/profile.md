# profile.yaml 契约

路径：工作区根 `.fan-skills/f-fan-base/profile.yaml`。一个工作区一份。缺失即停，不猜默认值。

## 必填键

| 键 | 含义 | 消费者 |
|---|---|---|
| `version` | 必须为 `1` | 启用检查 |
| `paths.backendRoot` | 后端仓目录 | 模块与 SQL 路由 |
| `paths.frontendRoot` | 前端仓目录 | `RED-FE-01` |
| `paths.referenceRoot` | 参考前端目录，只读 | `RED-FE-01` |
| `paths.sqlReadme` | DDL、号段、自增说明 | `RED-DB-02` |
| `java.basePackage` | Java 基础包名 | 包路径示例 |
| `java.groupId` | Maven groupId | `RED-MOD-02` 登记 |
| `vue3.catalogFile` | pnpm catalog 文件 | 前端版本 |
| `git.commit.ancestor` | 祖先仓非合并提交前缀模板 | `RED-GIT-02` |
| `git.commit.child` | 子仓非合并提交前缀模板 | 子仓提交 |
| `git.branches.devLine` | 开发主线 | `RED-TEST-01` |
| `git.branches.testLine` | 测试主线 | 分支拓扑 |
| `git.branches.featurePattern` | 开发分支模板 | 开分支 |
| `git.branches.testBranchPattern` | 测试分支模板 | `RED-TEST-01` |
| `git.branches.excluded` | 不在政策内的分支，可为空数组 | 分支判定 |
| `git.merges.allow` / `git.merges.deny` | 合并表 | 分支操作 |
| `git.forbiddenOps` | 全局禁止操作，取值 `merge`/`pull`/`rebase`/`fast-forward` | 分支操作 |

可选键：`localRules`（写了文件必须存在）、`git.notes`、`git.merges[].ops`、`git.merges[].where`、`git.merges[].note`。

## 禁止

- 键：`errorCode`、`nextNumber`、`paths.fmtDir`（退役；格式化脚本在本 skill `scripts/`，不再用仓内 `fmtDir`）
- 值：口令、令牌、以 `/` 或 `~` 或盘符开头的路径、含 `..` 的路径
- 任何错误码活号（所有者是 `ServiceErrorCodeRange`）

## `local.md`

同目录，可选。只放比 skill 更严的项目规则。加严写法：`加严：RED-XX`（XX 必须在本仓 `AGENTS.md` 已登记）。其余 `RED-` 编号、放松规则、复述红线正文一律判失败。

## `_content_rel` 与哈希

`skill-docs.json` 的 `contentHash` 为 SHA-256，输入是按相对路径排序的「路径 + `\0` + LF 归一内容 + `\0`」。排除 `__pycache__`、`.venv`、`.DS_Store`、`*.pyc`。
