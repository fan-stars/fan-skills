## 包结构地图

管理端控制器在 `controller.admin.${business}`，应用端在 `controller.app.${business}`。请求与响应 VO 放在对应 `vo` 包，名字用 `ReqVO`、`RespVO`。DO 在 `dal.dataobject`，MySQL Mapper 在 `dal.mysql`。Redis DAO 在 `dal.redis`，OAuth2 的 Redis DAO 在 `dal.redis.oauth2`。转换用 MapStruct，放在 `convert.${business}`。常量是 `interface`，放在 `enums`。跨模块契约放在 `framework.common.biz.${module}.${business}` 的 `*CommonApi`。出站 HTTP Interface 放在 `framework.${business}.rest`。

这些路径的正反例、检查命令和存量例外只写在 `f-boot-java`。

## 阅读与协作

### 规范地图

| 文件 | 放什么 | 不放什么 |
|---|---|---|
| 本文件 | 红线、地图、声明句 | 正反例和命令细节 |
| `f-boot-java` | Java 与后端细则、注释 | DDL 和号段表 |
| `f-boot-vue3` | Vue3 目录、契约与列表布局 | 后端错误码 |
| `f-boot-git` / `f-boot-format` / `f-boot-spec` | 分支与提交、格式化、OpenSpec 与计划 | 业务规则 |
| `.fan-skills/f-boot/project.yaml` | 本仓的包名、目录、分支、前缀 | 规则与判断 |
| `project.yaml` 的 `database.sqlReadme` | DDL、号段、自增 | Java 包名 |

### 阅读路由

| 要做的事 | 读 |
|---|---|
| 判断能不能做 | 本文件红线 |
| 写 Java、模块、SQL 接入、出站 | `f-boot-java`，然后 `.fan-skills/f-boot/project.yaml` |
| 写前端 | `f-boot-vue3`，然后同一 `project.yaml` |
| 检出和祖仓提交 | `f-workspace-git` |
| 分支、提交、格式化、codegen 核对、OpenSpec 与 superpowers 的 fan-base 约束 | `f-boot-git`、`f-boot-format`、`f-boot-java`、`f-boot-spec`，然后同一 `project.yaml` |
| DDL、号段、自增 | `project.yaml` 的 `database.sqlReadme` |
| 项目比 skill 更严的规则 | 同目录的 `constraints.md`（存在才读） |
| 当前未解决问题 | 同目录的 `known-issues.md`（存在才读） |

### 协作关系

写 Spec、写 superpower 计划或按计划改代码之前，先读完本文件红线，再读上表。写 Java、模块、SQL 接入、出站或消息读 `f-boot-java`，改表再读 `project.yaml` 的 `database.sqlReadme`。写前端读 `f-boot-vue3`。检出和祖仓提交读 `f-workspace-git`。分支拓扑读 `f-boot-git`，格式化读 `f-boot-format`，codegen 核对读 `f-boot-java`，OpenSpec 与 superpowers 的 fan-base 约束读 `f-boot-spec`。三份 skill 与 `project.yaml` 按上表读，读到哪份列哪份。未解决问题读 `known-issues.md`。

产物的 `## 3.0 元数据` 写：「本 spec 或 本 superpower 已遵循 [AGENTS.md](AGENTS.md) {agentsVersion}；如有冲突以 AGENTS.md 为准。」产物不在仓库根时，链接改成能打开本文件的相对路径。声明句下列出读过的文件和本次依据的规则编号。编号必须能在被点名的文件里找到。skill 与 `references/` 指全局安装路径；审阅者在无 skill 的机器上以本文件红线与 `project.yaml` 为最小可核验集。只有声明句、没有文件和编号，视为没有阅读。

### 使用方式

先读红线，再按阅读路由打开一章。不要把本文件抄进 Spec、计划或 `openspec/config.yaml`。

改代码之前确认四件事：

1. 这次改动有没有碰到 `{frameworkGlob}`。碰到了就先取得用户同意，除非只是新增 `*CommonApi` 和它的 DTO，或只改 `RestParamUtils`，或只在 `ServiceErrorCodeRange` 追加下一模块的第二段登记注释。
2. 这次改动是不是在 `project.yaml` 的 `git.branches.development` 或开发分支上写测试。测试只写匹配 `git.branches.featureTest` 的分支。
3. 表上有没有 `tenant_id`。有，DO 就继承 `TenantBaseDO`。
4. 格式化是不是只覆盖本次改动的文本。新开发的文件勾选 Optimize imports。上游文件不勾选。

红线中的项目字段在加载 `project.yaml` 后判定；没有 `project.yaml` 时本文件红线仅按句面含义适用，不猜测默认值。

做完以后用完成标准自检。细则里的正反例和命令不在本文件重复。

本文件不决定生产开关开不开，不记录 codegen 的修复方案，也不写 SQL 号段。那三件事分别在 `f-boot-java` 的 `NOTE-SEC-PROD-01`、本仓 `.fan-skills/f-boot/known-issues.md`，以及 `project.yaml` 的 `database.sqlReadme`。

基础 CRUD 的实体、Mapper、Service、Controller 只用 `f-base-codegen-mcp` 生成。生成之后按 `f-boot-java` 的「生成后 8 项核对」节看一遍，不假设生成器已经满足红线。

奥卡姆剃刀：能用一行说清的红线不写成一段。没有第二个调用方时，不在本文件发明新的抽象层。

代码能用一行写清就不要写成十行。优先用 JDK、Spring、Vue 3 与 Element Plus 已有能力。无关注释、冗余判断和防御性代码删掉。复杂条件、业务规则、边界值和依赖外部状态的方法内注释留下。空行只留逻辑分块，改动文本内不连续两行。

## 完成标准

- 本次改动的相对链接能打开。
- 红线编号在本文件里不重复。
- 新增 Java 能在 `f-boot-java` 找到对应规则编号。
- 新开发的 import 已格式化。上游文件的格式化只覆盖本次改动行，不重排原有 import。
- `project.yaml` 的 `git.branches.development` 与开发分支没有为本需求新增的测试源码。
- 未要求的行为不写，没有第二个调用方时不抽象。
