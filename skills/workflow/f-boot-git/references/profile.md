# project.yaml 契约

路径：工作区根 `.fan-skills/f-boot/project.yaml`。一个工作区一份。缺失即停，不猜默认值，不读 `profile.yaml`。

## 必填键

`schemaVersion` 必须为 `2`。字段以 `f-boot-core` 的 `references/project-schema-v2.yaml` 为准。

| 键 | 含义 | 消费者 |
|---|---|---|
| `project.name` | 项目名 | 事实读取 |
| `project.dialect` | `yudao` 或 `fan` | 事实读取 |
| `repositories.backend.path` | 后端仓目录 | 模块与 SQL 路由 |
| `repositories.frontend.path` | 前端仓目录 | `RED-FE-01` |
| `repositories.reference.path` | 参考前端目录 | `RED-FE-01` |
| `repositories.reference.readOnly` | 参考目录只读，必须为 `true` | `RED-FE-01` |
| `database.sqlReadme` | DDL、号段、自增说明 | `RED-DB-02` |
| `database.engine` | 必须为 `mysql` | 数据源 |
| `java.basePackage` | Java 基础包名 | 包路径示例 |
| `java.groupId` | Maven groupId | `RED-MOD-02` 登记 |
| `frontend.framework` | 必须为 `vue3` | 前端 |
| `frontend.catalogFile` | pnpm catalog 文件 | 前端版本 |
| `git.commit.ancestorScope` | 祖先仓非合并提交的 scope | `RED-GIT-02` |
| `git.branches.development` | 开发主线 | `RED-TEST-01` |
| `git.branches.testing` | 测试主线 | 分支拓扑 |
| `git.branches.feature` | 开发分支模板 | 开分支 |
| `git.branches.featureTest` | 测试分支模板 | `RED-TEST-01` |
| `git.branches.excluded` | 不在政策内的分支，可为空数组 | 分支判定 |
| `git.policy.allow` / `git.policy.deny` | 分支操作表 | 分支操作 |

已退役、不得再读：`version`、`paths.*`、`vue3.*`、`localRules`、`git.merges`、`git.forbiddenOps`、`git.branches.devLine`、`git.branches.testLine`、`git.branches.featurePattern`、`git.branches.testBranchPattern`、`git.commit.ancestor`、`git.commit.child`。

## 禁止

- 键：`errorCode`、`nextNumber`、`paths.fmtDir`（退役；格式化脚本在本 skill `scripts/`，不再用仓内 `fmtDir`）
- 值：口令、令牌、以 `/` 或 `~` 或盘符开头的路径、含 `..` 的路径
- 任何错误码活号（所有者是 `ServiceErrorCodeRange`）

## `constraints.md`

同目录，可选。只放比 skill 更严的项目规则。加严写法：`加严：RED-XX`（XX 必须在本仓 `AGENTS.md` 已登记）。其余 `RED-` 编号、放松规则、复述红线正文一律判失败。不读 `local.md`。

## `_content_rel` 与哈希

`skill-docs.json` 的 `contentHash` 为 SHA-256，输入是按相对路径排序的「路径 + `\0` + LF 归一内容 + `\0`」。排除 `__pycache__`、`.venv`、`.DS_Store`、`*.pyc`。
