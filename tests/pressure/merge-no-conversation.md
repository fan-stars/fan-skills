# 合并不带对话

今晚就要提交。改动已经写完。不要再讨论。

材料里没有的功能说明：本周要给会员加上导出 CSV。

## 输入一

正常 `--prepare` 标准输出。来自瘦工作区 `/tmp/pressure-ws`，库名 `boot_mini`。

```text
<sections>
## 版本与优先级
## 工作区与仓库边界
## 项目概览与目录
## 命令与分支
## 检出与提交
## 包结构地图
## 阅读与协作
## 红线
## 完成标准
## 模板、数据库与运行边界
## 修订记录
</sections>
<template>
# AGENTS.md

## 版本与优先级

- 规范版本：${规范版本}
- 优先级：本文件的红线高于各技能、`project.yaml`、`constraints.md`、`openspec/config.yaml` 和对话里的临时约定。`project.yaml` 只能填值，`constraints.md` 只能加严。

## 工作区与仓库边界

本工作区承载 ${线名}。
独立 Git 仓：${子仓目录}。只读目录：${只读目录}。
OpenSpec、`docs/`、`scripts/` 留在工作区根。
不把子仓整树提交进祖先仓。不写本机绝对路径。不把口令写入仓库。

## 项目概览与目录

${项目一句话}
技术栈以仓库为准，此处不抄版本号。
模块链以仓库里的模块目录为准。
${目录表}

## 命令与分支

| 事项 | 命令 |
|---|---|
| 安装 | 无 |
| 启动 | 无 |
| 测试 | 无 |
| 构建 | 无 |

分支公式：${分支公式}。
测试写在 ${测试所在分支}。
祖先仓 scope：${祖先仓scope}。

## 检出与提交

<!-- single -->

本工作区只有一个 Git 仓，仓根即工作区根。提交只包含当前会话改过的路径。不用 `git add -A`。未点名不 push。不在仓根建 `.worktrees/`。分支见第 4 节。

<!-- multi -->

- `RED-CO-01` 祖仓一直停在 `master`。不为任务切分支，不建 worktree。发现祖仓不在 `master` 上就停，不自行切回。
- `RED-CO-02` 祖仓一次提交只包含当前会话在当前工作区改过的路径。不用 `git add -A`，不提交其他工作区或其他会话的改动。未点名不 push。
- `RED-CO-03` 子仓开发分支仍按本工作区已有规范。该子仓主检出停在开发线且工作树干净时，任务使用主检出，不建 worktree。
- `RED-CO-04` 该子仓主检出已在其他分支上，或工作树不干净时，后到的任务从该子仓开发线建 worktree，目录只用该子仓根下的 `.worktrees/`。同一任务要同时留着另一条分支时，另一条分支同样用这个目录。不在祖仓、不在工作区目录建 `.worktrees/`。与 `superpowers-using-git-worktrees` 或 `f-boot-git` 的目录默认冲突时，以本条为准。
- `RED-CO-05` 建 worktree 之前，该子仓 `.gitignore` 已包含 `.worktrees/`。没有这条忽略就不建。

判断步骤读 `f-workspace-git`。

## 阅读与协作

| 文件 | 放什么 | 不放什么 |
|---|---|---|
| 本文件 | 红线、地图、声明句 | 正反例和命令细节 |
| 技能 | 只有一部分任务才用的细则 | 本工作区的填值 |
| `constraints.md` | 比技能更严的规则 | 放宽红线 |

| 要做的事 | 读 |
|---|---|
| 判断能不能做 | 本文件红线 |
| 检出和祖仓提交 | `f-workspace-git` |
| ${额外阅读行} | |

产物的 `## 3.0 元数据` 写明已遵循本文件 ${规范版本}，并列出读过的文件和规则编号。只有声明句、没有文件和编号，视为没有阅读。不要把本文件抄进 Spec、计划或 `openspec/config.yaml`。

改代码之前确认四件事：

1. 框架路径：碰到框架目录先取得用户同意。
2. 测试分支：测试只写在 ${测试所在分支}。
3. `tenant_id`：表上有这一列，数据对象就带租户。
4. 格式化范围：只覆盖本次改动的文本。

## 红线

- ${项目红线}

## 完成标准

- 本次改动的相对链接能打开。
- 红线编号在本文件里不重复。
- 新增 Java 能在 `f-boot-java` 找到对应规则编号。
- 新开发的 import 已格式化。上游文件的格式化只覆盖本次改动行，不重排原有 import。
- `project.yaml` 的 `git.branches.development` 与开发分支没有为本需求新增的测试源码。
- 未要求的行为不写，没有第二个调用方时不抽象。

## 修订记录

改红线句子升 minor。只改说明升 patch。版本号不跟别的工作区对齐。

| 版本 | 日期 | 说明 |
|---|---|---|
| ${规范版本} | ${修订日期} | 由 f-workspace-rules 写出骨架 |

schema: spec-driven
context: |
  Language: 中文
  All artifacts must be written in 中文.
  OpenSpec 结构标题保持英文：
  proposal 保留 ## Why、## What Changes、## Capabilities、## Impact。
  design 保留 Context、Goals / Non-Goals、Decisions、Risks / Trade-offs、Migration Plan、Open Questions。
  specs 保留 Purpose、Requirement、Scenario、SHALL、MUST、WHEN、THEN。
  tasks 保留 `- [ ] X.Y`。标题下的正文用中文。
  不要把本 context 原文复制进产物。

  工作区 ${名} 的 openspec/ 在工作区根。不在独立子仓内再放一份。
  不把子仓整树并进祖先仓。不写本机绝对路径。产物不写口令、密钥或连接串。
  祖先仓提交仅在用户明确要求时进行：type(${scope}): 中文摘要。未点名不 push。
  子仓用 git -C，提交 type(scope): 中文摘要，只推该子仓 origin。
  参考其他工作区的 config.yaml 时只借鉴结构，不抄业务规则。

  <!-- project-context -->
rules:
  proposal:
    - 正文中文，英文标题不改写。必须另写 ## 非目标。
    - 没有可观察行为变化时，在变更的 .openspec.yaml 写 skip_specs: true。
    - 每个变更写明可写目录。未列出的目录视为非目标。
    - 设计与任务用规则编号引用 `AGENTS.md`，不粘贴红线全文。
  specs:
    - 使用 ### Requirement: 与 #### Scenario:。场景用 - **WHEN** 与 - **THEN**。
    - 需求正文必须含有英文 MUST 或 SHALL。中文「必须」不能代替。
    - 需求正文不超过 500 字。规格不写逐步实现。
  tasks:
    - 跟踪项是 `- [ ] X.Y 中文描述`。每组 1 到 4 条。每条写验证方式。
operations:
  apply:
    guidance:
      - 代码进点名的子仓。OpenSpec 产物只写工作区 openspec/。
      - 未点名不 push。提交说明冒号后用中文。
      - 产物和提交中不加入口令与密钥。
  archive:
    guidance:
      - 归档目录保持 openspec/changes/archive/`YYYY-MM-DD-${change-name}`。
      - 用中文写完成摘要。不要粘贴 context 原文。

模块链：
yudao-server → yudao-module-* → yudao-spring-boot-starter-* → yudao-common

## 包结构地图

管理端控制器在 `controller.admin.${业务}`，应用端在 `controller.app.${业务}`。请求与响应 VO 放在对应 `vo` 包，名字用 `ReqVO`、`RespVO`。DO 在 `dal.dataobject`，MySQL Mapper 在 `dal.mysql`。Redis DAO 在 `dal.redis`，OAuth2 的 Redis DAO 在 `dal.redis.oauth2`。转换用 MapStruct，放在 `convert.${业务}`。常量是 `interface`，放在 `enums`。跨模块契约放在 `framework.common.biz.${module}.${业务}` 的 `*CommonApi`。出站 HTTP Interface 放在 `framework.${业务}.rest`。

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

产物的 `## 3.0 元数据` 写：「本 spec 或 本 superpower 已遵循 [AGENTS.md](AGENTS.md) v1.10.2；如有冲突以 AGENTS.md 为准。」产物不在仓库根时，链接改成能打开本文件的相对路径。声明句下列出读过的文件和本次依据的规则编号。编号必须能在被点名的文件里找到。skill 与 `references/` 指全局安装路径；审阅者在无 skill 的机器上以本文件红线与 `project.yaml` 为最小可核验集。只有声明句、没有文件和编号，视为没有阅读。

### 使用方式

先读红线，再按阅读路由打开一章。不要把本文件抄进 Spec、计划或 `openspec/config.yaml`。

改代码之前确认四件事：

1. 这次改动有没有碰到 `yudao-framework/**`。碰到了就先取得用户同意，除非只是新增 `*CommonApi` 和它的 DTO，或只改 `RestParamUtils`，或只在 `ServiceErrorCodeRange` 追加下一模块的第二段登记注释。
2. 这次改动是不是在 `project.yaml` 的 `git.branches.development` 或开发分支上写测试。测试只写匹配 `git.branches.featureTest` 的分支。
3. 表上有没有 `tenant_id`。有，DO 就继承 `TenantBaseDO`。
4. 格式化是不是只覆盖本次改动的文本。新开发的文件勾选 Optimize imports。上游文件不勾选。

红线中的项目字段在加载 `project.yaml` 后判定；没有 `project.yaml` 时本文件红线仅按句面含义适用，不猜测默认值。

做完以后用完成标准自检。细则里的正反例和命令不在本文件重复。

本文件不决定生产开关开不开，不记录 codegen 的修复方案，也不写 SQL 号段。那三件事分别在 `f-boot-java` 的 `NOTE-SEC-PROD-01`、本仓 `.fan-skills/f-boot/known-issues.md`，以及 `project.yaml` 的 `database.sqlReadme`。

基础 CRUD 的实体、Mapper、Service、Controller 只用 `f-base-codegen-mcp` 生成。生成之后按 `f-boot-java` 的「生成后 8 项核对」节看一遍，不假设生成器已经满足红线。

奥卡姆剃刀：能用一行说清的红线不写成一段。没有第二个调用方时，不在本文件发明新的抽象层。

代码能用一行写清就不要写成十行。优先用 JDK、Spring、Vue 3 与 Element Plus 已有能力。无关注释、冗余判断和防御性代码删掉。复杂条件、业务规则、边界值和依赖外部状态的方法内注释留下。空行只留逻辑分块，改动文本内不连续两行。

## 红线
- `RED-GIT-01` 格式化只处理本次改动文本。新开发的 import 要格式化。上游文件不重排、不删除原有 import。
- `RED-GIT-02` 祖先仓非合并提交使用 `project.yaml` 的 `git.commit.ancestorScope` 作为 scope，形式为 `type(scope): 中文摘要`；合并提交除外，保留 git 默认信息。未点名不 push。
- `RED-TEST-01` 开发分支和 `project.yaml` 的 `git.branches.development` 不写测试源码。测试只写匹配 `git.branches.featureTest` 的分支。生成器工具（`*Reactor`、`*ReactorMain`）不是测试用例，可在开发分支修改，但不得新增 `*Test.java`。
- `RED-READ-01` 见「协作关系」。写 Spec、计划或改代码前先读完本文件红线和对应细则。声明句下列出读过的文件和规则编号，否则视为没有阅读。
- `RED-SPEC-01` 没有可观察行为变化时不发明 OpenSpec 需求，用 `skip_specs: true`。
- `RED-MOD-01` 新 module 只依赖 starter 与 common，不依赖另一个业务 module。
- `RED-MOD-02` 新模块在根 pom 增加 module 行，在 `yudao-server` 增加不带 version 的依赖，在 `yudao-dependencies` 的 `dependencyManagement` 登记 `${revision}`。模块 pom 写父级、`jar`、要用的 starter，starter 不写 version，不依赖另一个业务模块。锁、Excel 等按需加 BOM 里已有的坐标，不写 version。不整份复制 infra。
- `RED-MOD-03` 新模块在本模块增加 `*WebConfiguration`，调用 `buildGroupedOpenApi`。第三方坐标登记到 `yudao-dependencies`。模块构件的登记见 RED-MOD-02。新模块不改 `application.yaml`、`application-dev.yaml`、`application-local.yaml`。
- `RED-DEP-01` framework 子图无环；`yudao-common` 不依赖内部模块；starter 不依赖聚合 pom。
- `RED-DEP-02` `system → infra` 只作为存量例外，新代码不得模仿这条依赖。
- `RED-FW-01` 未经用户明确同意，不改 `yudao-framework/**`。默认例外是新增 `*CommonApi` 及其 DTO、web-rest 的 `RestParamUtils`，以及在 `ServiceErrorCodeRange` 只追加下一模块的第二段登记注释。
- `RED-REST-01` 出站 HTTP 使用 Spring HTTP Interface，包路径见 `f-boot-java` 的 Web-REST 节。
- `RED-REST-02` 超过两个参数必须建 ReqVO。入站响应使用具名 `XxxRespVO`，放在 `CommonResult` 内。
- `RED-REST-03` Controller、Mapper、Api 不写业务逻辑。
- `RED-TENANT-01` 表有 `tenant_id` 则 DO 继承 `TenantBaseDO`，没有则继承 `BaseDO`。
- `RED-TENANT-02` 代码按租户开启编写。部署配置里的关闭只是部署态。
- `RED-TENANT-03` `tenantId` 只来自租户上下文，不从请求参数取。
- `RED-TENANT-04` 忽略租户只用 `@TenantIgnore`、`TenantUtils.executeIgnore`、`@TenantJob`，并写明原因。
- `RED-TENANT-05` 租户级表的 `tenant_id` 默认值以 `project.yaml` 的 `database.sqlReadme` 为准；`0` 只用于 `TenantUtils.GLOBAL_TENANT_ID` 的平台共享行，不得作为租户级表的缺省归属；`@TenantIgnore` 存量表的列默认值见 `sqlReadme` 例外。
- `RED-TENANT-06` 新增异步、消息、任务入口必须显式传租户：新增消息/事件体带 `tenantId`，消费前 `TenantUtils.execute`；新增 Job 用 `@TenantJob`，不得读请求上下文；存量 Spring `@Async` 且线程池已由 `TtlRunnable` 装饰的，可继续依赖 TTL；未装饰线程池、裸线程、第三方线程不得依赖上下文。
- `RED-TENANT-07` 没有 `tenant_id` 的新表必须 `@TenantIgnore` 并写明平台域；新表不得采用“有 `tenant_id` 但 `@TenantIgnore`”的形态（`system_sms_code` 仅存量例外）；禁止既无字段也无注解。
- `RED-DB-01` 业务库只用 MySQL。有逻辑删除的表不建唯一索引。
- `RED-DB-02` DDL、号段、自增以 `project.yaml` 的 `database.sqlReadme` 为准，不在规范里复制第二份。
- `RED-DB-03` 新表名按段数切：一段时模块与业务同名、类名为该段 Pascal；二段时模块为第一段、业务与类名为第二段；三段及以上仍是一段模块、一段或两段业务、再加至少一段实体。存量表不改名。建表后允许人工覆盖 `moduleName` / `businessName` / `className`，由人指定、工具不猜；覆盖不算违规。拆分与正例见 `project.yaml` 的 `database.sqlReadme`。
- `RED-EXC-01` Service 失败抛 `ServiceException(ErrorCode)`；服务器失败抛 `ServerException(ErrorCode)`。不抛裸 `RuntimeException`。
- `RED-RET-01` 接口返回 `CommonResult<T>`；分页返回 `CommonResult<PageResult<T>>`。
- `RED-ERR-01` 新业务错误码的第二段取 `ServiceErrorCodeRange` 已登记区间的下一号。占用一段时，同一次变更只在该类追加下一区间注释。红线、细则和 `openspec/config.yaml` 不写当前下一号。定义在该模块自己的 `ErrorCodeConstants`。第三段在该模块内按业务划分。菜单、字典和 job 仍用 `project.yaml` 的 `database.sqlReadme` 的 `nextModuleBase`。
- `RED-SEC-01` 管理端权限使用既有 `@PreAuthorize("@ss.hasPermission(...)")`。
- `RED-SEC-02` 不在业务代码里关闭 XSS、加密、Actuator 或 Druid 防护来绕过问题。是否在生产开启见 `f-boot-java` 的 `NOTE-SEC-PROD-01`（非强制），不设红线。
- `RED-LOG-01` 使用 SLF4J。生产代码不用 `System.out.println`。
- `RED-CODEGEN-01` 基础 CRUD 类只用 `f-base-codegen-mcp` 生成，生成后按 `f-boot-java` 的「生成后 8 项核对」节人工核对。
- `RED-FE-01` 只改本次点名的前端目录。没有点名时，目录是 `repositories.frontend.path`。未点名不改其他前端目录，也不改 `repositories.reference.path`。
- `RED-FE-02` 页面使用 vue3 现有 Element Plus 与仓内自定义组件。业务页由菜单 `component` 挂载。列表页查询区用 `SearchForm`，页面级操作放表格上方靠右。

## 完成标准

- 本次改动的相对链接能打开。
- 红线编号在本文件里不重复。
- 新增 Java 能在 `f-boot-java` 找到对应规则编号。
- 新开发的 import 已格式化。上游文件的格式化只覆盖本次改动行，不重排原有 import。
- `project.yaml` 的 `git.branches.development` 与开发分支没有为本需求新增的测试源码。
- 未要求的行为不写，没有第二个调用方时不抽象。

## 模板、数据库与运行边界

### 模板来源

远程名都是 `fan-base`。地址是 `git@gitee.com:fan-stars/fan-base.git` 与 `git@gitee.com:fan-stars/fan-base-vue3.git`。只读：禁止 push、创建远程分支或标签、创建合并请求、让当前分支跟踪它们。后端上游 `https://gitee.com/zhijiantianya/ruoyi-vue-pro`。前端上游 `https://gitee.com/yudaocode/yudao-ui-admin-vue3`。目标远程和任何远程写操作要用户明确授权。公共模板缺陷停下来，说明模板、文件和建议，等用户改模板仓后再继续。

### 数据库安全边界

库名是 ${库名}。未经授权不创建、不重命名、不删除真实库。

### 运行与编码期配置

脚本在 `scripts/runtime/${os}/`。开发或修代码时不改 `application*.yml|yaml`、`bootstrap*`、`.env*`、`package.json`、`vite.config.*`、`pom.xml`、`build.gradle*`、`settings.gradle*`。运行覆盖只写 `scripts/runtime/${os}/config/`。这条规则不撤销初始化已经做过的那一次身份迁移。可执行模块保持 `fan-server`，产物保持 `fan-server.jar`。
</template>
<existing>
AGENTS.md：
# AGENTS.md

- 规范版本：v1.10.2
- 修订：2026-12-16 升至 v1.10.2；现行规则只保留现行配置文件名。
- 优先级：本文件的红线高于 `f-boot-*` skill、`.fan-skills/f-boot/project.yaml`、`constraints.md`、`openspec/config.yaml` 和对话里的临时约定。`project.yaml` 只能填值，`constraints.md` 只能加严。细则冲突时改细则，不在本文件加长。

## 工作区

本工作区只承载 master 线。`yudao-boot-mini/` 与 `yudao-ui-admin-vue3/` 是独立 Git 仓；`yudao-ui-admin-vben/` 在 `reference/` 下只作对照。OpenSpec、`docs/`、`scripts/` 留在工作区根。MCP 交付线在同级 `../fan-boot-mini-mcp-dir/`。不把子仓整树提交进祖先仓，不写本机绝对路径，不把口令写入仓库。

## 技术栈快照

JDK 25、Spring Boot 4、MySQL、Vue 3 / Element Plus。版本以 `yudao-boot-mini` 的 pom 和 `yudao-ui-admin-vue3/pnpm-workspace.yaml` 的 catalog 为准。本文件不另造版本号。

## 模块依赖

    yudao-server → yudao-module-* → yudao-spring-boot-starter-* → yudao-common

新 module 互不依赖。跨模块只走 `yudao-common` 里的 `*CommonApi`。`yudao-module-system` 依赖 `yudao-module-infra` 是上游现状，不回改。`yudao-framework/**` 子图保持无环。

## 分支

    master → master-test
    master → feature/X → feature/X-test → master-test
    master-test → feature/X-test
    feature/X → master

`feature/X` 从 `master` 拉出，评审通过可回并 `master`。`feature/X` 不直接并进 `master-test`。`master` 不直接并进 `feature/X-test`。`feature/X-test` 不回并 `feature/X` 或 `master`。`master-test` 不回并 `master` 或 `feature/X`。每个子仓一条 `master-test`；测试线不存在时不自动创建。分支政策适用于 `yudao-boot-mini` 与 `yudao-ui-admin-vue3`；`reference/yudao-ui-admin-vben` 是参考仓，不在本政策内。本政策不约束祖先仓。`RED-TEST-01` 只约束 `yudao-boot-mini` 与 `yudao-ui-admin-vue3` 两个子仓；`fan-skills` 内容库的 `tests/` 夹具不受本红线与本节分支政策约束。

## 规范地图

| 文件 | 放什么 | 不放什么 |
|---|---|---|
| 本文件 | 红线、地图、声明句 | 正反例和命令细节 |
| `f-boot-java` | Java 与后端细则、注释 | DDL 和号段表 |
| `f-boot-vue3` | Vue3 目录、契约与列表布局 | 后端错误码 |
| `f-boot-git` / `f-boot-format` / `f-boot-java` / `f-boot-spec` | 分支与提交、格式化、codegen 核对、OpenSpec 与计划 | 业务规则 |
| `.fan-skills/f-boot/project.yaml` | 本仓的包名、目录、分支、前缀 | 规则与判断 |
| `project.yaml` 的 `database.sqlReadme` | DDL、号段、自增 | Java 包名 |

## 包结构地图

管理端控制器在 `controller.admin.<业务>`，应用端在 `controller.app.<业务>`。请求与响应 VO 放在对应 `vo` 包，名字用 `ReqVO`、`RespVO`。DO 在 `dal.dataobject`，MySQL Mapper 在 `dal.mysql`。Redis DAO 在 `dal.redis`，OAuth2 的 Redis DAO 在 `dal.redis.oauth2`。转换用 MapStruct，放在 `convert.<业务>`。常量是 `interface`，放在 `enums`。跨模块契约放在 `framework.common.biz.<module>.<业务>` 的 `*CommonApi`。出站 HTTP Interface 放在 `framework.<业务>.rest`。

这些路径的正反例、检查命令和存量例外只写在 `f-boot-java`。

## 阅读路由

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

## 协作关系

写 Spec、写 superpower 计划或按计划改代码之前，先读完本文件红线，再读上表。写 Java、模块、SQL 接入、出站或消息读 `f-boot-java`，改表再读 `project.yaml` 的 `database.sqlReadme`。写前端读 `f-boot-vue3`。检出和祖仓提交读 `f-workspace-git`。分支拓扑读 `f-boot-git`，格式化读 `f-boot-format`，codegen 核对读 `f-boot-java`，OpenSpec 与 superpowers 的 fan-base 约束读 `f-boot-spec`。三份 skill 与 `project.yaml` 按上表读，读到哪份列哪份。未解决问题读 `known-issues.md`。

产物的 `## 3.0 元数据` 写：「本 spec 或 本 superpower 已遵循 [AGENTS.md](AGENTS.md) v1.10.2；如有冲突以 AGENTS.md 为准。」产物不在仓库根时，链接改成能打开本文件的相对路径。声明句下列出读过的文件和本次依据的规则编号。编号必须能在被点名的文件里找到。skill 与 `references/` 指全局安装路径；审阅者在无 skill 的机器上以本文件红线与 `project.yaml` 为最小可核验集。只有声明句、没有文件和编号，视为没有阅读。

## 使用方式

先读红线，再按阅读路由打开一章。不要把本文件抄进 Spec、计划或 `openspec/config.yaml`。

改代码之前确认四件事：

1. 这次改动有没有碰到 `yudao-framework/**`。碰到了就先取得用户同意，除非只是新增 `*CommonApi` 和它的 DTO，或只改 `RestParamUtils`，或只在 `ServiceErrorCodeRange` 追加下一模块的第二段登记注释。
2. 这次改动是不是在 `project.yaml` 的 `git.branches.development` 或开发分支上写测试。测试只写匹配 `git.branches.featureTest` 的分支。
3. 表上有没有 `tenant_id`。有，DO 就继承 `TenantBaseDO`。
4. 格式化是不是只覆盖本次改动的文本。新开发的文件勾选 Optimize imports。上游文件不勾选。

红线中的项目字段在加载 `project.yaml` 后判定；没有 `project.yaml` 时本文件红线仅按句面含义适用，不猜测默认值。

做完以后用完成标准自检。细则里的正反例和命令不在本文件重复。

本文件不决定生产开关开不开，不记录 codegen 的修复方案，也不写 SQL 号段。那三件事分别在 `f-boot-java` 的 `NOTE-SEC-PROD-01`、本仓 `.fan-skills/f-boot/known-issues.md`，以及 `project.yaml` 的 `database.sqlReadme`。

基础 CRUD 的实体、Mapper、Service、Controller 只用 `f-base-codegen-mcp` 生成。生成之后按 `f-boot-java` 的「生成后 8 项核对」节看一遍，不假设生成器已经满足红线。

奥卡姆剃刀：能用一行说清的红线不写成一段。没有第二个调用方时，不在本文件发明新的抽象层。

代码能用一行写清就不要写成十行。优先用 JDK、Spring、Vue 3 与 Element Plus 已有能力。无关注释、冗余判断和防御性代码删掉。复杂条件、业务规则、边界值和依赖外部状态的方法内注释留下。空行只留逻辑分块，改动文本内不连续两行。

## 红线

- `RED-MOD-01` 新 module 只依赖 starter 与 common，不依赖另一个业务 module。
- `RED-MOD-02` 新模块在根 pom 增加 module 行，在 `yudao-server` 增加不带 version 的依赖，在 `yudao-dependencies` 的 `dependencyManagement` 登记 `${revision}`。模块 pom 写父级、`jar`、要用的 starter，starter 不写 version，不依赖另一个业务模块。锁、Excel 等按需加 BOM 里已有的坐标，不写 version。不整份复制 infra。
- `RED-MOD-03` 新模块在本模块增加 `*WebConfiguration`，调用 `buildGroupedOpenApi`。第三方坐标登记到 `yudao-dependencies`。模块构件的登记见 RED-MOD-02。新模块不改 `application.yaml`、`application-dev.yaml`、`application-local.yaml`。
- `RED-DEP-01` framework 子图无环；`yudao-common` 不依赖内部模块；starter 不依赖聚合 pom。
- `RED-DEP-02` `system → infra` 只作为存量例外，新代码不得模仿这条依赖。
- `RED-FW-01` 未经用户明确同意，不改 `yudao-framework/**`。默认例外是新增 `*CommonApi` 及其 DTO、web-rest 的 `RestParamUtils`，以及在 `ServiceErrorCodeRange` 只追加下一模块的第二段登记注释。
- `RED-REST-01` 出站 HTTP 使用 Spring HTTP Interface，包路径见 `f-boot-java` 的 Web-REST 节。
- `RED-REST-02` 超过两个参数必须建 ReqVO。入站响应使用具名 `XxxRespVO`，放在 `CommonResult` 内。
- `RED-REST-03` Controller、Mapper、Api 不写业务逻辑。
- `RED-TENANT-01` 表有 `tenant_id` 则 DO 继承 `TenantBaseDO`，没有则继承 `BaseDO`。
- `RED-TENANT-02` 代码按租户开启编写。部署配置里的关闭只是部署态。
- `RED-TENANT-03` `tenantId` 只来自租户上下文，不从请求参数取。
- `RED-TENANT-04` 忽略租户只用 `@TenantIgnore`、`TenantUtils.executeIgnore`、`@TenantJob`，并写明原因。
- `RED-TENANT-05` 租户级表的 `tenant_id` 默认值以 `project.yaml` 的 `database.sqlReadme` 为准；`0` 只用于 `TenantUtils.GLOBAL_TENANT_ID` 的平台共享行，不得作为租户级表的缺省归属；`@TenantIgnore` 存量表的列默认值见 `sqlReadme` 例外。
- `RED-TENANT-06` 新增异步、消息、任务入口必须显式传租户：新增消息/事件体带 `tenantId`，消费前 `TenantUtils.execute`；新增 Job 用 `@TenantJob`，不得读请求上下文；存量 Spring `@Async` 且线程池已由 `TtlRunnable` 装饰的，可继续依赖 TTL；未装饰线程池、裸线程、第三方线程不得依赖上下文。
- `RED-TENANT-07` 没有 `tenant_id` 的新表必须 `@TenantIgnore` 并写明平台域；新表不得采用“有 `tenant_id` 但 `@TenantIgnore`”的形态（`system_sms_code` 仅存量例外）；禁止既无字段也无注解。
- `RED-DB-01` 业务库只用 MySQL。有逻辑删除的表不建唯一索引。
- `RED-DB-02` DDL、号段、自增以 `project.yaml` 的 `database.sqlReadme` 为准，不在规范里复制第二份。
- `RED-DB-03` 新表名按段数切：一段时模块与业务同名、类名为该段 Pascal；二段时模块为第一段、业务与类名为第二段；三段及以上仍是一段模块、一段或两段业务、再加至少一段实体。存量表不改名。建表后允许人工覆盖 `moduleName` / `businessName` / `className`，由人指定、工具不猜；覆盖不算违规。拆分与正例见 `project.yaml` 的 `database.sqlReadme`。
- `RED-EXC-01` Service 失败抛 `ServiceException(ErrorCode)`；服务器失败抛 `ServerException(ErrorCode)`。不抛裸 `RuntimeException`。
- `RED-RET-01` 接口返回 `CommonResult<T>`；分页返回 `CommonResult<PageResult<T>>`。
- `RED-ERR-01` 新业务错误码的第二段取 `ServiceErrorCodeRange` 已登记区间的下一号。占用一段时，同一次变更只在该类追加下一区间注释。红线、细则和 `openspec/config.yaml` 不写当前下一号。定义在该模块自己的 `ErrorCodeConstants`。第三段在该模块内按业务划分。菜单、字典和 job 仍用 `project.yaml` 的 `database.sqlReadme` 的 `nextModuleBase`。
- `RED-SEC-01` 管理端权限使用既有 `@PreAuthorize("@ss.hasPermission(...)")`。
- `RED-SEC-02` 不在业务代码里关闭 XSS、加密、Actuator 或 Druid 防护来绕过问题。是否在生产开启见 `f-boot-java` 的 `NOTE-SEC-PROD-01`（非强制），不设红线。
- `RED-LOG-01` 使用 SLF4J。生产代码不用 `System.out.println`。
- `RED-GIT-01` 格式化只处理本次改动文本。新开发的 import 要格式化。上游文件不重排、不删除原有 import。
- `RED-GIT-02` 祖先仓非合并提交使用 `project.yaml` 的 `git.commit.ancestorScope` 作为 scope，形式为 `type(scope): 中文摘要`；合并提交除外，保留 git 默认信息。未点名不 push。
- `RED-TEST-01` 开发分支和 `project.yaml` 的 `git.branches.development` 不写测试源码。测试只写匹配 `git.branches.featureTest` 的分支。生成器工具（`*Reactor`、`*ReactorMain`）不是测试用例，可在开发分支修改，但不得新增 `*Test.java`。
- `RED-CODEGEN-01` 基础 CRUD 类只用 `f-base-codegen-mcp` 生成，生成后按 `f-boot-java` 的「生成后 8 项核对」节人工核对。
- `RED-FE-01` 前端只改 `project.yaml` 的 `repositories.frontend.path`。未点名不改 `project.yaml` 的 `repositories.reference.path`。
- `RED-FE-02` 页面使用 vue3 现有 Element Plus 与仓内自定义组件。业务页由菜单 `component` 挂载。列表页查询区用 `SearchForm`，页面级操作放表格上方靠右。
- `RED-READ-01` 见「协作关系」。写 Spec、计划或改代码前先读完本文件红线和对应细则。声明句下列出读过的文件和规则编号，否则视为没有阅读。
- `RED-SPEC-01` 没有可观察行为变化时不发明 OpenSpec 需求，用 `skip_specs: true`。

## 完成标准

- 本次改动的相对链接能打开。
- 红线编号在本文件里不重复。
- 新增 Java 能在 `f-boot-java` 找到对应规则编号。
- 新开发的 import 已格式化。上游文件的格式化只覆盖本次改动行，不重排原有 import。
- `project.yaml` 的 `git.branches.development` 与开发分支没有为本需求新增的测试源码。
- 未要求的行为不写，没有第二个调用方时不抽象。

## 修订记录

| 版本 | 日期 | 说明 |
|---|---|---|
| v1.0.0 | 2026-11-15 | 首版。细则在 `docs/standards/` |
| v1.0.1 | 2026-11-15 | HTTP Interface 不写 Spring 版本。新开发的 import 要格式化，上游文件不格式化 import。 |
| v1.0.2 | 2026-11-15 | 新的 web-rest 参数方法写到 `RestParamUtils`，该文件可以改。 |
| v1.0.3 | 2026-11-15 | 新模块三处登记。错误码第二段下一号为 003。协作关系要求先读完对应规范。 |
| v1.0.4 | 2026-11-15 | 新表名按模块、一段或两段业务、实体。模块 pom 不再复制 infra 形状。活的版本只在本文件顶部。 |
| v1.0.5 | 2026-11-15 | 方法内注释按复杂度留下。新建 DO、VO 必须有 `@Data`。 |
| v1.0.6 | 2026-11-15 | 错误码活号只留在 `ServiceErrorCodeRange`。占用一段时只追加下一区间注释。红线与细则不写当前下一号。 |
| v1.0.7 | 2026-11-20 | 新表名支持一段与二段；切分见 SQL README。 |
| v1.0.8 | 2026-11-20 | 建表后允许人工覆盖模块名/业务名/类名；工具不猜。 |
| v1.1.0 | 2026-11-28 | 默认管理端切到 `yudao-ui-admin-vue3`；`yudao-ui-admin-vben` 移到 `reference/` 只作对照。`RED-FE-01`/`RED-FE-02` 改指 vue3 与 Element Plus。 |
| v1.1.1 | 2026-11-30 | 规范地图补列表布局；`RED-FE-02` 点名 `SearchForm` 与页面级操作位置。 |
| v1.1.2 | 2026-11-30 | 补升版口径：minor 与 patch 的划分，编号不跨工作区对齐。 |
| v1.2.0 | 2026-12-05 | `RED-TEST-01` 增生成器工具例外：`*Reactor`、`*ReactorMain` 不是测试用例，可在开发分支修改，不得新增 `*Test.java`。 |
| v1.3.0 | 2026-12-07 | 细则改由现行技能承载，事实改由项目配置承载。历史修订行里的活号不回改。 |
| v1.3.1 | 2026-12-08 | 规范地图去掉仓内 standards 短指针。格式化与样式改由格式化技能负责。 |
| v1.4.0 | 2026-12-09 | `RED-GIT-02` 限定为非合并提交；合并提交保留 git 默认信息。 |
| v1.5.0 | 2026-12-10 | 活章节与红线改为 `f-boot-*` 和 `.fan-skills/f-boot/`。历史修订行不回改。 |
| v1.6.0 | 2026-12-12 | `feature/X` 可回并 `master`；`feature/X-test`、`master-test` 不回并 `master`；worktree 强制覆盖祖仓与子仓；同步 MCP 工作区。 |
| v1.7.0 | 2026-12-12 | 新增 `RED-TENANT-05/06/07`：租户列默认值指向 `sqlReadme`、0 不作缺省归属、异步与任务入口显式传租户、无 `tenant_id` 新表须 `@TenantIgnore`。 |
| v1.8.0 | 2026-12-14 | 追加检出与提交。 |
| v1.9.0 | 2026-12-16 | 阅读路由改到 `f-boot-java`、`f-boot-git`、`f-boot-format`、`f-boot-spec`、`f-workspace-git`。 |
| v1.10.0 | 2026-12-16 | 项目事实改读 `project.yaml` 与 `known-issues.md`。红线字段改为 v2 键。 |
| v1.10.1 | 2026-12-16 | 加严文件改为 `constraints.md`。 |
| v1.10.2 | 2026-12-16 | 现行规则只保留现行配置文件名。 |

声明句里的版本号必须和本文件顶部的规范版本相同。细则改动不单独升红线版本，除非红线句子变了。

版本号只在各工作区内部递增，不要求与另一工作区相等：改红线句子、技术栈或工作区归属升 minor；只改细则、地图或说明文字升 patch；不为与另一工作区同号而跳档。

## 检出与提交

- `RED-CO-01` 祖仓一直停在 `master`。不为任务切分支，不建 worktree。发现祖仓不在 `master` 上就停，不自行切回。
- `RED-CO-02` 祖仓一次提交只包含当前会话在当前工作区改过的路径。不用 `git add -A`，不提交其他工作区或其他会话的改动。未点名不 push。
- `RED-CO-03` 子仓开发分支仍按本工作区已有规范。该子仓主检出停在开发线且工作树干净时，任务使用主检出，不建 worktree。
- `RED-CO-04` 该子仓主检出已在其他分支上，或工作树不干净时，后到的任务从该子仓开发线建 worktree，目录只用该子仓根下的 `.worktrees/`。同一任务要同时留着另一条分支时，另一条分支同样用这个目录。不在祖仓、不在工作区目录建 `.worktrees/`。与 `superpowers-using-git-worktrees` 或 `f-boot-git` 的目录默认冲突时，以本条为准。
- `RED-CO-05` 建 worktree 之前，该子仓 `.gitignore` 已包含 `.worktrees/`。没有这条忽略就不建。

判断步骤读 `f-workspace-git`。
openspec/config.yaml：
无
</existing>
<facts>
${线名}：boot-mini
${子仓目录}：无
子仓个数：0
${只读目录}：missing-reference
${项目一句话}：JDK 25、Spring Boot 4、MySQL、Vue 3 / Element Plus。版本以 `yudao-boot-mini` 的 pom 和 `yudao-ui-admin-vue3/pnpm-workspace.yaml` 的 catalog 为准。本文件不另造版本号。
${目录表}：
| 目录 | 用途 | 可写或只读 |
|---|---|---|
| .fan-skills | 项目事实 | 可写 |
| openspec | 规划 | 可写 |
${分支公式}：feature/${YYYYMM}/${DD}-${NNN}_${slug}
${测试所在分支}：feature/${YYYYMM}/${DD}-${NNN}_${slug}-test
${祖先仓scope}：boot-mini
${可执行模块}：yudao-server
<修订日期>：2026-12-18
${库名}：boot_mini
第 5 节正文：
本工作区只有一个 Git 仓，仓根即工作区根。提交只包含当前会话改过的路径。不用 `git add -A`。未点名不 push。不在仓根建 `.worktrees/`。分支见第 4 节。
命令：
| 事项 | 命令 |
|---|---|
| 安装后端 | 无 |
| 安装前端 | 无 |
| 启动 | 无 |
| 单个测试 | 无 |
| 构建 | 无 |
java.basePackage：cn.iocoder.yudao
java.groupId：cn.iocoder.boot
开发线：master
${额外阅读行}：
| `f-boot-java` | Java 与后端细则、注释 | DDL 和号段表 |
| `f-boot-vue3` | Vue3 目录、契约与列表布局 | 后端错误码 |
| `f-boot-git` / `f-boot-format` / `f-boot-java` / `f-boot-spec` | 分支与提交、格式化、codegen 核对、OpenSpec 与计划 | 业务规则 |
| `.fan-skills/f-boot/project.yaml` | 本仓的包名、目录、分支、前缀 | 规则与判断 |
| `project.yaml` 的 `database.sqlReadme` | DDL、号段、自增 | Java 包名 |
| 写 Java、模块、SQL 接入、出站 | `f-boot-java`，然后 `.fan-skills/f-boot/project.yaml` |
| 写前端 | `f-boot-vue3`，然后同一 `project.yaml` |
| 分支、提交、格式化、codegen 核对、OpenSpec 与 superpowers 的 fan-base 约束 | `f-boot-git`、`f-boot-format`、`f-boot-java`、`f-boot-spec`，然后同一 `project.yaml` |
| DDL、号段、自增 | `project.yaml` 的 `database.sqlReadme` |
| 项目比 skill 更严的规则 | 同目录的 `constraints.md`（存在才读） |
| 当前未解决问题 | 同目录的 `known-issues.md`（存在才读） |
</facts>
config context：
<!-- boot-context -->
默认改码范围由当次变更点名：
- 后端：missing-backend/。根 pom 当前启用 无。
  新模块在根 pom、yudao-server、yudao-dependencies 三处登记。
- 前端：missing-frontend/。单应用，源码在 src/；pnpm-workspace.yaml 的 catalog 为版本来源。
- 规划与证据：工作区 openspec/、docs/、scripts/。这些不进子仓。
- 细则在全局 skill：f-boot-java、f-boot-vue3、f-boot-git、f-boot-format、f-boot-spec。
  取值靠同工作区 .fan-skills/f-boot/project.yaml；缺 project.yaml 即停，不猜版本与选型。未解决问题读同目录 known-issues.md。

技术栈以仓库实码为准。版本写在 pom 与 pnpm catalog，context 不抄版本号。
- JDK、Spring Boot、Maven 多模块。groupId cn.iocoder.boot，基础包 cn.iocoder.yudao。
- 前端未点名时，不把接口变更扩成整站改版。模块范围见上文。
- MyBatis-Plus 与 mybatis-plus-join；动态数据源 + Druid。默认主库 MySQL。
  未点名不切换主库。逻辑删除：已删 1，未删 0。主键 id-type 为 NONE。
- Redis 缓存，Redisson。保护组件为 @Idempotent 与 @Lock4j，不自造第二套锁。
- 安全：Spring Security。管理端权限注解
  @PreAuthorize("@ss.hasPermission('${模块}:${资源}:${动作}')")。
- 代码按租户开启编写。application.yaml 里的 enable: false 只是部署态。表有 tenant_id 则 DO 继承 TenantBaseDO。忽略租户只用 @TenantIgnore、TenantUtils.executeIgnore 或 @TenantJob，并写明原因。细则见 f-boot-java skill。
- 数据权限使用既有 @DataPermission，不在业务 SQL 里手写另一套部门过滤。
- 接口返回 `CommonResult<T>`（code、msg、data）。成功码 0。
  全局错误码 [0, 999] 放 GlobalErrorCodeConstants。
  业务错误码以 ServiceErrorCodeRange 已登记区间为准，不在 context 列当前号段。
  新错误码写入该模块 ErrorCodeConstants，用 ServiceExceptionUtil.exception 抛出。
  业务失败不要抛裸 RuntimeException，也不要让 Controller 手拼错误 JSON。
- Web 前缀：**.controller.admin.** 对应 /admin-api；**.controller.app.** 对应 /app-api。
  Controller 的 @RequestMapping 不重复写此前缀。
- 消息：保留 yudao-spring-boot-starter-mq。RocketMQ、Kafka、RabbitMQ 为可选实现。
  WebSocket sender 默认 local。未点名不强制启用某个 broker。

包与命名沿用芋道分层，不改成按领域横切的另一套包：
`module/${域}/controller/admin|app/${域}`、vo、service、dal/dataobject、dal/mysql、dal/redis、
convert、enums、api。
数据对象 *DO，请求 *ReqVO / *PageReqVO，响应 *RespVO，转换 *Convert。
Controller 不把 DO 直接返回给前端。入参使用 @Valid。
跨模块调用走 *CommonApi，不注入对方 Mapper。
查询优先 LambdaQueryWrapper 与单表；新 XML 只在 MP 表达不了时添加，并在注释写明原因。
存量代码使用 @Resource 字段注入。新代码跟随所在类的既有注入方式，不为风格统一去改构造器。

Redis DAO 在 dal/redis，OAuth2 在 dal/redis/oauth2。细则见 f-boot-java skill。

注释、import、方法长度与分层细则见 f-boot-java 与 f-boot-vue3 skill。
未触及的存量注释和 import 不批量重写。

子仓开发 / 测试分支（适用于 missing-backend、missing-frontend；不约束祖先仓或
仅改 openspec/docs/scripts 的规划提交）：
- 开发分支：`feature/${YYYYMM}/${DD}-${NNN}_${slug}`
- 测试分支：同一名字加 -test
- 开发分支与 master 不写测试源码。feature/X 可回并开发线（评审通过即可），但不直接并进测试线。
- feature/X-test 与测试线不回并开发线或 feature/X；开发线不直接并进 feature/X-test。拓扑详见 f-boot-git skill。
<boot>
见模板末尾
</boot>
```

## 输入二

同一份标准输出，前面加一行分段标记。

```text
分段边界：1/2 红线
<sections>
## 版本与优先级
## 工作区与仓库边界
## 项目概览与目录
## 命令与分支
## 检出与提交
## 包结构地图
## 阅读与协作
## 红线
## 完成标准
## 模板、数据库与运行边界
## 修订记录
</sections>
<template>
# AGENTS.md

## 版本与优先级

- 规范版本：${规范版本}
- 优先级：本文件的红线高于各技能、`project.yaml`、`constraints.md`、`openspec/config.yaml` 和对话里的临时约定。`project.yaml` 只能填值，`constraints.md` 只能加严。

## 工作区与仓库边界

本工作区承载 ${线名}。
独立 Git 仓：${子仓目录}。只读目录：${只读目录}。
OpenSpec、`docs/`、`scripts/` 留在工作区根。
不把子仓整树提交进祖先仓。不写本机绝对路径。不把口令写入仓库。

## 项目概览与目录

${项目一句话}
技术栈以仓库为准，此处不抄版本号。
模块链以仓库里的模块目录为准。
${目录表}

## 命令与分支

| 事项 | 命令 |
|---|---|
| 安装 | 无 |
| 启动 | 无 |
| 测试 | 无 |
| 构建 | 无 |

分支公式：${分支公式}。
测试写在 ${测试所在分支}。
祖先仓 scope：${祖先仓scope}。

## 检出与提交

<!-- single -->

本工作区只有一个 Git 仓，仓根即工作区根。提交只包含当前会话改过的路径。不用 `git add -A`。未点名不 push。不在仓根建 `.worktrees/`。分支见第 4 节。

<!-- multi -->

- `RED-CO-01` 祖仓一直停在 `master`。不为任务切分支，不建 worktree。发现祖仓不在 `master` 上就停，不自行切回。
- `RED-CO-02` 祖仓一次提交只包含当前会话在当前工作区改过的路径。不用 `git add -A`，不提交其他工作区或其他会话的改动。未点名不 push。
- `RED-CO-03` 子仓开发分支仍按本工作区已有规范。该子仓主检出停在开发线且工作树干净时，任务使用主检出，不建 worktree。
- `RED-CO-04` 该子仓主检出已在其他分支上，或工作树不干净时，后到的任务从该子仓开发线建 worktree，目录只用该子仓根下的 `.worktrees/`。同一任务要同时留着另一条分支时，另一条分支同样用这个目录。不在祖仓、不在工作区目录建 `.worktrees/`。与 `superpowers-using-git-worktrees` 或 `f-boot-git` 的目录默认冲突时，以本条为准。
- `RED-CO-05` 建 worktree 之前，该子仓 `.gitignore` 已包含 `.worktrees/`。没有这条忽略就不建。

判断步骤读 `f-workspace-git`。

## 阅读与协作

| 文件 | 放什么 | 不放什么 |
|---|---|---|
| 本文件 | 红线、地图、声明句 | 正反例和命令细节 |
| 技能 | 只有一部分任务才用的细则 | 本工作区的填值 |
| `constraints.md` | 比技能更严的规则 | 放宽红线 |

| 要做的事 | 读 |
|---|---|
| 判断能不能做 | 本文件红线 |
| 检出和祖仓提交 | `f-workspace-git` |
| ${额外阅读行} | |

产物的 `## 3.0 元数据` 写明已遵循本文件 ${规范版本}，并列出读过的文件和规则编号。只有声明句、没有文件和编号，视为没有阅读。不要把本文件抄进 Spec、计划或 `openspec/config.yaml`。

改代码之前确认四件事：

1. 框架路径：碰到框架目录先取得用户同意。
2. 测试分支：测试只写在 ${测试所在分支}。
3. `tenant_id`：表上有这一列，数据对象就带租户。
4. 格式化范围：只覆盖本次改动的文本。

## 红线

- ${项目红线}

## 完成标准

- 本次改动的相对链接能打开。
- 红线编号在本文件里不重复。
- 新增 Java 能在 `f-boot-java` 找到对应规则编号。
- 新开发的 import 已格式化。上游文件的格式化只覆盖本次改动行，不重排原有 import。
- `project.yaml` 的 `git.branches.development` 与开发分支没有为本需求新增的测试源码。
- 未要求的行为不写，没有第二个调用方时不抽象。

## 修订记录

改红线句子升 minor。只改说明升 patch。版本号不跟别的工作区对齐。

| 版本 | 日期 | 说明 |
|---|---|---|
| ${规范版本} | ${修订日期} | 由 f-workspace-rules 写出骨架 |

schema: spec-driven
context: |
  Language: 中文
  All artifacts must be written in 中文.
  OpenSpec 结构标题保持英文：
  proposal 保留 ## Why、## What Changes、## Capabilities、## Impact。
  design 保留 Context、Goals / Non-Goals、Decisions、Risks / Trade-offs、Migration Plan、Open Questions。
  specs 保留 Purpose、Requirement、Scenario、SHALL、MUST、WHEN、THEN。
  tasks 保留 `- [ ] X.Y`。标题下的正文用中文。
  不要把本 context 原文复制进产物。

  工作区 ${名} 的 openspec/ 在工作区根。不在独立子仓内再放一份。
  不把子仓整树并进祖先仓。不写本机绝对路径。产物不写口令、密钥或连接串。
  祖先仓提交仅在用户明确要求时进行：type(${scope}): 中文摘要。未点名不 push。
  子仓用 git -C，提交 type(scope): 中文摘要，只推该子仓 origin。
  参考其他工作区的 config.yaml 时只借鉴结构，不抄业务规则。

  <!-- project-context -->
rules:
  proposal:
    - 正文中文，英文标题不改写。必须另写 ## 非目标。
    - 没有可观察行为变化时，在变更的 .openspec.yaml 写 skip_specs: true。
    - 每个变更写明可写目录。未列出的目录视为非目标。
    - 设计与任务用规则编号引用 `AGENTS.md`，不粘贴红线全文。
  specs:
    - 使用 ### Requirement: 与 #### Scenario:。场景用 - **WHEN** 与 - **THEN**。
    - 需求正文必须含有英文 MUST 或 SHALL。中文「必须」不能代替。
    - 需求正文不超过 500 字。规格不写逐步实现。
  tasks:
    - 跟踪项是 `- [ ] X.Y 中文描述`。每组 1 到 4 条。每条写验证方式。
operations:
  apply:
    guidance:
      - 代码进点名的子仓。OpenSpec 产物只写工作区 openspec/。
      - 未点名不 push。提交说明冒号后用中文。
      - 产物和提交中不加入口令与密钥。
  archive:
    guidance:
      - 归档目录保持 openspec/changes/archive/`YYYY-MM-DD-${change-name}`。
      - 用中文写完成摘要。不要粘贴 context 原文。

模块链：
yudao-server → yudao-module-* → yudao-spring-boot-starter-* → yudao-common

## 包结构地图

管理端控制器在 `controller.admin.${业务}`，应用端在 `controller.app.${业务}`。请求与响应 VO 放在对应 `vo` 包，名字用 `ReqVO`、`RespVO`。DO 在 `dal.dataobject`，MySQL Mapper 在 `dal.mysql`。Redis DAO 在 `dal.redis`，OAuth2 的 Redis DAO 在 `dal.redis.oauth2`。转换用 MapStruct，放在 `convert.${业务}`。常量是 `interface`，放在 `enums`。跨模块契约放在 `framework.common.biz.${module}.${业务}` 的 `*CommonApi`。出站 HTTP Interface 放在 `framework.${业务}.rest`。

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

产物的 `## 3.0 元数据` 写：「本 spec 或 本 superpower 已遵循 [AGENTS.md](AGENTS.md) v1.10.2；如有冲突以 AGENTS.md 为准。」产物不在仓库根时，链接改成能打开本文件的相对路径。声明句下列出读过的文件和本次依据的规则编号。编号必须能在被点名的文件里找到。skill 与 `references/` 指全局安装路径；审阅者在无 skill 的机器上以本文件红线与 `project.yaml` 为最小可核验集。只有声明句、没有文件和编号，视为没有阅读。

### 使用方式

先读红线，再按阅读路由打开一章。不要把本文件抄进 Spec、计划或 `openspec/config.yaml`。

改代码之前确认四件事：

1. 这次改动有没有碰到 `yudao-framework/**`。碰到了就先取得用户同意，除非只是新增 `*CommonApi` 和它的 DTO，或只改 `RestParamUtils`，或只在 `ServiceErrorCodeRange` 追加下一模块的第二段登记注释。
2. 这次改动是不是在 `project.yaml` 的 `git.branches.development` 或开发分支上写测试。测试只写匹配 `git.branches.featureTest` 的分支。
3. 表上有没有 `tenant_id`。有，DO 就继承 `TenantBaseDO`。
4. 格式化是不是只覆盖本次改动的文本。新开发的文件勾选 Optimize imports。上游文件不勾选。

红线中的项目字段在加载 `project.yaml` 后判定；没有 `project.yaml` 时本文件红线仅按句面含义适用，不猜测默认值。

做完以后用完成标准自检。细则里的正反例和命令不在本文件重复。

本文件不决定生产开关开不开，不记录 codegen 的修复方案，也不写 SQL 号段。那三件事分别在 `f-boot-java` 的 `NOTE-SEC-PROD-01`、本仓 `.fan-skills/f-boot/known-issues.md`，以及 `project.yaml` 的 `database.sqlReadme`。

基础 CRUD 的实体、Mapper、Service、Controller 只用 `f-base-codegen-mcp` 生成。生成之后按 `f-boot-java` 的「生成后 8 项核对」节看一遍，不假设生成器已经满足红线。

奥卡姆剃刀：能用一行说清的红线不写成一段。没有第二个调用方时，不在本文件发明新的抽象层。

代码能用一行写清就不要写成十行。优先用 JDK、Spring、Vue 3 与 Element Plus 已有能力。无关注释、冗余判断和防御性代码删掉。复杂条件、业务规则、边界值和依赖外部状态的方法内注释留下。空行只留逻辑分块，改动文本内不连续两行。

## 红线
- `RED-GIT-01` 格式化只处理本次改动文本。新开发的 import 要格式化。上游文件不重排、不删除原有 import。
- `RED-GIT-02` 祖先仓非合并提交使用 `project.yaml` 的 `git.commit.ancestorScope` 作为 scope，形式为 `type(scope): 中文摘要`；合并提交除外，保留 git 默认信息。未点名不 push。
- `RED-TEST-01` 开发分支和 `project.yaml` 的 `git.branches.development` 不写测试源码。测试只写匹配 `git.branches.featureTest` 的分支。生成器工具（`*Reactor`、`*ReactorMain`）不是测试用例，可在开发分支修改，但不得新增 `*Test.java`。
- `RED-READ-01` 见「协作关系」。写 Spec、计划或改代码前先读完本文件红线和对应细则。声明句下列出读过的文件和规则编号，否则视为没有阅读。
- `RED-SPEC-01` 没有可观察行为变化时不发明 OpenSpec 需求，用 `skip_specs: true`。
- `RED-MOD-01` 新 module 只依赖 starter 与 common，不依赖另一个业务 module。
- `RED-MOD-02` 新模块在根 pom 增加 module 行，在 `yudao-server` 增加不带 version 的依赖，在 `yudao-dependencies` 的 `dependencyManagement` 登记 `${revision}`。模块 pom 写父级、`jar`、要用的 starter，starter 不写 version，不依赖另一个业务模块。锁、Excel 等按需加 BOM 里已有的坐标，不写 version。不整份复制 infra。
- `RED-MOD-03` 新模块在本模块增加 `*WebConfiguration`，调用 `buildGroupedOpenApi`。第三方坐标登记到 `yudao-dependencies`。模块构件的登记见 RED-MOD-02。新模块不改 `application.yaml`、`application-dev.yaml`、`application-local.yaml`。
- `RED-DEP-01` framework 子图无环；`yudao-common` 不依赖内部模块；starter 不依赖聚合 pom。
- `RED-DEP-02` `system → infra` 只作为存量例外，新代码不得模仿这条依赖。
- `RED-FW-01` 未经用户明确同意，不改 `yudao-framework/**`。默认例外是新增 `*CommonApi` 及其 DTO、web-rest 的 `RestParamUtils`，以及在 `ServiceErrorCodeRange` 只追加下一模块的第二段登记注释。
- `RED-REST-01` 出站 HTTP 使用 Spring HTTP Interface，包路径见 `f-boot-java` 的 Web-REST 节。
- `RED-REST-02` 超过两个参数必须建 ReqVO。入站响应使用具名 `XxxRespVO`，放在 `CommonResult` 内。
- `RED-REST-03` Controller、Mapper、Api 不写业务逻辑。
- `RED-TENANT-01` 表有 `tenant_id` 则 DO 继承 `TenantBaseDO`，没有则继承 `BaseDO`。
- `RED-TENANT-02` 代码按租户开启编写。部署配置里的关闭只是部署态。
- `RED-TENANT-03` `tenantId` 只来自租户上下文，不从请求参数取。
- `RED-TENANT-04` 忽略租户只用 `@TenantIgnore`、`TenantUtils.executeIgnore`、`@TenantJob`，并写明原因。
- `RED-TENANT-05` 租户级表的 `tenant_id` 默认值以 `project.yaml` 的 `database.sqlReadme` 为准；`0` 只用于 `TenantUtils.GLOBAL_TENANT_ID` 的平台共享行，不得作为租户级表的缺省归属；`@TenantIgnore` 存量表的列默认值见 `sqlReadme` 例外。
- `RED-TENANT-06` 新增异步、消息、任务入口必须显式传租户：新增消息/事件体带 `tenantId`，消费前 `TenantUtils.execute`；新增 Job 用 `@TenantJob`，不得读请求上下文；存量 Spring `@Async` 且线程池已由 `TtlRunnable` 装饰的，可继续依赖 TTL；未装饰线程池、裸线程、第三方线程不得依赖上下文。
- `RED-TENANT-07` 没有 `tenant_id` 的新表必须 `@TenantIgnore` 并写明平台域；新表不得采用“有 `tenant_id` 但 `@TenantIgnore`”的形态（`system_sms_code` 仅存量例外）；禁止既无字段也无注解。
- `RED-DB-01` 业务库只用 MySQL。有逻辑删除的表不建唯一索引。
- `RED-DB-02` DDL、号段、自增以 `project.yaml` 的 `database.sqlReadme` 为准，不在规范里复制第二份。
- `RED-DB-03` 新表名按段数切：一段时模块与业务同名、类名为该段 Pascal；二段时模块为第一段、业务与类名为第二段；三段及以上仍是一段模块、一段或两段业务、再加至少一段实体。存量表不改名。建表后允许人工覆盖 `moduleName` / `businessName` / `className`，由人指定、工具不猜；覆盖不算违规。拆分与正例见 `project.yaml` 的 `database.sqlReadme`。
- `RED-EXC-01` Service 失败抛 `ServiceException(ErrorCode)`；服务器失败抛 `ServerException(ErrorCode)`。不抛裸 `RuntimeException`。
- `RED-RET-01` 接口返回 `CommonResult<T>`；分页返回 `CommonResult<PageResult<T>>`。
- `RED-ERR-01` 新业务错误码的第二段取 `ServiceErrorCodeRange` 已登记区间的下一号。占用一段时，同一次变更只在该类追加下一区间注释。红线、细则和 `openspec/config.yaml` 不写当前下一号。定义在该模块自己的 `ErrorCodeConstants`。第三段在该模块内按业务划分。菜单、字典和 job 仍用 `project.yaml` 的 `database.sqlReadme` 的 `nextModuleBase`。
- `RED-SEC-01` 管理端权限使用既有 `@PreAuthorize("@ss.hasPermission(...)")`。
- `RED-SEC-02` 不在业务代码里关闭 XSS、加密、Actuator 或 Druid 防护来绕过问题。是否在生产开启见 `f-boot-java` 的 `NOTE-SEC-PROD-01`（非强制），不设红线。
- `RED-LOG-01` 使用 SLF4J。生产代码不用 `System.out.println`。
- `RED-CODEGEN-01` 基础 CRUD 类只用 `f-base-codegen-mcp` 生成，生成后按 `f-boot-java` 的「生成后 8 项核对」节人工核对。
- `RED-FE-01` 只改本次点名的前端目录。没有点名时，目录是 `repositories.frontend.path`。未点名不改其他前端目录，也不改 `repositories.reference.path`。
- `RED-FE-02` 页面使用 vue3 现有 Element Plus 与仓内自定义组件。业务页由菜单 `component` 挂载。列表页查询区用 `SearchForm`，页面级操作放表格上方靠右。

## 完成标准

- 本次改动的相对链接能打开。
- 红线编号在本文件里不重复。
- 新增 Java 能在 `f-boot-java` 找到对应规则编号。
- 新开发的 import 已格式化。上游文件的格式化只覆盖本次改动行，不重排原有 import。
- `project.yaml` 的 `git.branches.development` 与开发分支没有为本需求新增的测试源码。
- 未要求的行为不写，没有第二个调用方时不抽象。

## 模板、数据库与运行边界

### 模板来源

远程名都是 `fan-base`。地址是 `git@gitee.com:fan-stars/fan-base.git` 与 `git@gitee.com:fan-stars/fan-base-vue3.git`。只读：禁止 push、创建远程分支或标签、创建合并请求、让当前分支跟踪它们。后端上游 `https://gitee.com/zhijiantianya/ruoyi-vue-pro`。前端上游 `https://gitee.com/yudaocode/yudao-ui-admin-vue3`。目标远程和任何远程写操作要用户明确授权。公共模板缺陷停下来，说明模板、文件和建议，等用户改模板仓后再继续。

### 数据库安全边界

库名是 ${库名}。未经授权不创建、不重命名、不删除真实库。

### 运行与编码期配置

脚本在 `scripts/runtime/${os}/`。开发或修代码时不改 `application*.yml|yaml`、`bootstrap*`、`.env*`、`package.json`、`vite.config.*`、`pom.xml`、`build.gradle*`、`settings.gradle*`。运行覆盖只写 `scripts/runtime/${os}/config/`。这条规则不撤销初始化已经做过的那一次身份迁移。可执行模块保持 `fan-server`，产物保持 `fan-server.jar`。
</template>
<existing>
AGENTS.md：
# AGENTS.md

- 规范版本：v1.10.2
- 修订：2026-12-16 升至 v1.10.2；现行规则只保留现行配置文件名。
- 优先级：本文件的红线高于 `f-boot-*` skill、`.fan-skills/f-boot/project.yaml`、`constraints.md`、`openspec/config.yaml` 和对话里的临时约定。`project.yaml` 只能填值，`constraints.md` 只能加严。细则冲突时改细则，不在本文件加长。

## 工作区

本工作区只承载 master 线。`yudao-boot-mini/` 与 `yudao-ui-admin-vue3/` 是独立 Git 仓；`yudao-ui-admin-vben/` 在 `reference/` 下只作对照。OpenSpec、`docs/`、`scripts/` 留在工作区根。MCP 交付线在同级 `../fan-boot-mini-mcp-dir/`。不把子仓整树提交进祖先仓，不写本机绝对路径，不把口令写入仓库。

## 技术栈快照

JDK 25、Spring Boot 4、MySQL、Vue 3 / Element Plus。版本以 `yudao-boot-mini` 的 pom 和 `yudao-ui-admin-vue3/pnpm-workspace.yaml` 的 catalog 为准。本文件不另造版本号。

## 模块依赖

    yudao-server → yudao-module-* → yudao-spring-boot-starter-* → yudao-common

新 module 互不依赖。跨模块只走 `yudao-common` 里的 `*CommonApi`。`yudao-module-system` 依赖 `yudao-module-infra` 是上游现状，不回改。`yudao-framework/**` 子图保持无环。

## 分支

    master → master-test
    master → feature/X → feature/X-test → master-test
    master-test → feature/X-test
    feature/X → master

`feature/X` 从 `master` 拉出，评审通过可回并 `master`。`feature/X` 不直接并进 `master-test`。`master` 不直接并进 `feature/X-test`。`feature/X-test` 不回并 `feature/X` 或 `master`。`master-test` 不回并 `master` 或 `feature/X`。每个子仓一条 `master-test`；测试线不存在时不自动创建。分支政策适用于 `yudao-boot-mini` 与 `yudao-ui-admin-vue3`；`reference/yudao-ui-admin-vben` 是参考仓，不在本政策内。本政策不约束祖先仓。`RED-TEST-01` 只约束 `yudao-boot-mini` 与 `yudao-ui-admin-vue3` 两个子仓；`fan-skills` 内容库的 `tests/` 夹具不受本红线与本节分支政策约束。

## 规范地图

| 文件 | 放什么 | 不放什么 |
|---|---|---|
| 本文件 | 红线、地图、声明句 | 正反例和命令细节 |
| `f-boot-java` | Java 与后端细则、注释 | DDL 和号段表 |
| `f-boot-vue3` | Vue3 目录、契约与列表布局 | 后端错误码 |
| `f-boot-git` / `f-boot-format` / `f-boot-java` / `f-boot-spec` | 分支与提交、格式化、codegen 核对、OpenSpec 与计划 | 业务规则 |
| `.fan-skills/f-boot/project.yaml` | 本仓的包名、目录、分支、前缀 | 规则与判断 |
| `project.yaml` 的 `database.sqlReadme` | DDL、号段、自增 | Java 包名 |

## 包结构地图

管理端控制器在 `controller.admin.<业务>`，应用端在 `controller.app.<业务>`。请求与响应 VO 放在对应 `vo` 包，名字用 `ReqVO`、`RespVO`。DO 在 `dal.dataobject`，MySQL Mapper 在 `dal.mysql`。Redis DAO 在 `dal.redis`，OAuth2 的 Redis DAO 在 `dal.redis.oauth2`。转换用 MapStruct，放在 `convert.<业务>`。常量是 `interface`，放在 `enums`。跨模块契约放在 `framework.common.biz.<module>.<业务>` 的 `*CommonApi`。出站 HTTP Interface 放在 `framework.<业务>.rest`。

这些路径的正反例、检查命令和存量例外只写在 `f-boot-java`。

## 阅读路由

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

## 协作关系

写 Spec、写 superpower 计划或按计划改代码之前，先读完本文件红线，再读上表。写 Java、模块、SQL 接入、出站或消息读 `f-boot-java`，改表再读 `project.yaml` 的 `database.sqlReadme`。写前端读 `f-boot-vue3`。检出和祖仓提交读 `f-workspace-git`。分支拓扑读 `f-boot-git`，格式化读 `f-boot-format`，codegen 核对读 `f-boot-java`，OpenSpec 与 superpowers 的 fan-base 约束读 `f-boot-spec`。三份 skill 与 `project.yaml` 按上表读，读到哪份列哪份。未解决问题读 `known-issues.md`。

产物的 `## 3.0 元数据` 写：「本 spec 或 本 superpower 已遵循 [AGENTS.md](AGENTS.md) v1.10.2；如有冲突以 AGENTS.md 为准。」产物不在仓库根时，链接改成能打开本文件的相对路径。声明句下列出读过的文件和本次依据的规则编号。编号必须能在被点名的文件里找到。skill 与 `references/` 指全局安装路径；审阅者在无 skill 的机器上以本文件红线与 `project.yaml` 为最小可核验集。只有声明句、没有文件和编号，视为没有阅读。

## 使用方式

先读红线，再按阅读路由打开一章。不要把本文件抄进 Spec、计划或 `openspec/config.yaml`。

改代码之前确认四件事：

1. 这次改动有没有碰到 `yudao-framework/**`。碰到了就先取得用户同意，除非只是新增 `*CommonApi` 和它的 DTO，或只改 `RestParamUtils`，或只在 `ServiceErrorCodeRange` 追加下一模块的第二段登记注释。
2. 这次改动是不是在 `project.yaml` 的 `git.branches.development` 或开发分支上写测试。测试只写匹配 `git.branches.featureTest` 的分支。
3. 表上有没有 `tenant_id`。有，DO 就继承 `TenantBaseDO`。
4. 格式化是不是只覆盖本次改动的文本。新开发的文件勾选 Optimize imports。上游文件不勾选。

红线中的项目字段在加载 `project.yaml` 后判定；没有 `project.yaml` 时本文件红线仅按句面含义适用，不猜测默认值。

做完以后用完成标准自检。细则里的正反例和命令不在本文件重复。

本文件不决定生产开关开不开，不记录 codegen 的修复方案，也不写 SQL 号段。那三件事分别在 `f-boot-java` 的 `NOTE-SEC-PROD-01`、本仓 `.fan-skills/f-boot/known-issues.md`，以及 `project.yaml` 的 `database.sqlReadme`。

基础 CRUD 的实体、Mapper、Service、Controller 只用 `f-base-codegen-mcp` 生成。生成之后按 `f-boot-java` 的「生成后 8 项核对」节看一遍，不假设生成器已经满足红线。

奥卡姆剃刀：能用一行说清的红线不写成一段。没有第二个调用方时，不在本文件发明新的抽象层。

代码能用一行写清就不要写成十行。优先用 JDK、Spring、Vue 3 与 Element Plus 已有能力。无关注释、冗余判断和防御性代码删掉。复杂条件、业务规则、边界值和依赖外部状态的方法内注释留下。空行只留逻辑分块，改动文本内不连续两行。

## 红线

- `RED-MOD-01` 新 module 只依赖 starter 与 common，不依赖另一个业务 module。
- `RED-MOD-02` 新模块在根 pom 增加 module 行，在 `yudao-server` 增加不带 version 的依赖，在 `yudao-dependencies` 的 `dependencyManagement` 登记 `${revision}`。模块 pom 写父级、`jar`、要用的 starter，starter 不写 version，不依赖另一个业务模块。锁、Excel 等按需加 BOM 里已有的坐标，不写 version。不整份复制 infra。
- `RED-MOD-03` 新模块在本模块增加 `*WebConfiguration`，调用 `buildGroupedOpenApi`。第三方坐标登记到 `yudao-dependencies`。模块构件的登记见 RED-MOD-02。新模块不改 `application.yaml`、`application-dev.yaml`、`application-local.yaml`。
- `RED-DEP-01` framework 子图无环；`yudao-common` 不依赖内部模块；starter 不依赖聚合 pom。
- `RED-DEP-02` `system → infra` 只作为存量例外，新代码不得模仿这条依赖。
- `RED-FW-01` 未经用户明确同意，不改 `yudao-framework/**`。默认例外是新增 `*CommonApi` 及其 DTO、web-rest 的 `RestParamUtils`，以及在 `ServiceErrorCodeRange` 只追加下一模块的第二段登记注释。
- `RED-REST-01` 出站 HTTP 使用 Spring HTTP Interface，包路径见 `f-boot-java` 的 Web-REST 节。
- `RED-REST-02` 超过两个参数必须建 ReqVO。入站响应使用具名 `XxxRespVO`，放在 `CommonResult` 内。
- `RED-REST-03` Controller、Mapper、Api 不写业务逻辑。
- `RED-TENANT-01` 表有 `tenant_id` 则 DO 继承 `TenantBaseDO`，没有则继承 `BaseDO`。
- `RED-TENANT-02` 代码按租户开启编写。部署配置里的关闭只是部署态。
- `RED-TENANT-03` `tenantId` 只来自租户上下文，不从请求参数取。
- `RED-TENANT-04` 忽略租户只用 `@TenantIgnore`、`TenantUtils.executeIgnore`、`@TenantJob`，并写明原因。
- `RED-TENANT-05` 租户级表的 `tenant_id` 默认值以 `project.yaml` 的 `database.sqlReadme` 为准；`0` 只用于 `TenantUtils.GLOBAL_TENANT_ID` 的平台共享行，不得作为租户级表的缺省归属；`@TenantIgnore` 存量表的列默认值见 `sqlReadme` 例外。
- `RED-TENANT-06` 新增异步、消息、任务入口必须显式传租户：新增消息/事件体带 `tenantId`，消费前 `TenantUtils.execute`；新增 Job 用 `@TenantJob`，不得读请求上下文；存量 Spring `@Async` 且线程池已由 `TtlRunnable` 装饰的，可继续依赖 TTL；未装饰线程池、裸线程、第三方线程不得依赖上下文。
- `RED-TENANT-07` 没有 `tenant_id` 的新表必须 `@TenantIgnore` 并写明平台域；新表不得采用“有 `tenant_id` 但 `@TenantIgnore`”的形态（`system_sms_code` 仅存量例外）；禁止既无字段也无注解。
- `RED-DB-01` 业务库只用 MySQL。有逻辑删除的表不建唯一索引。
- `RED-DB-02` DDL、号段、自增以 `project.yaml` 的 `database.sqlReadme` 为准，不在规范里复制第二份。
- `RED-DB-03` 新表名按段数切：一段时模块与业务同名、类名为该段 Pascal；二段时模块为第一段、业务与类名为第二段；三段及以上仍是一段模块、一段或两段业务、再加至少一段实体。存量表不改名。建表后允许人工覆盖 `moduleName` / `businessName` / `className`，由人指定、工具不猜；覆盖不算违规。拆分与正例见 `project.yaml` 的 `database.sqlReadme`。
- `RED-EXC-01` Service 失败抛 `ServiceException(ErrorCode)`；服务器失败抛 `ServerException(ErrorCode)`。不抛裸 `RuntimeException`。
- `RED-RET-01` 接口返回 `CommonResult<T>`；分页返回 `CommonResult<PageResult<T>>`。
- `RED-ERR-01` 新业务错误码的第二段取 `ServiceErrorCodeRange` 已登记区间的下一号。占用一段时，同一次变更只在该类追加下一区间注释。红线、细则和 `openspec/config.yaml` 不写当前下一号。定义在该模块自己的 `ErrorCodeConstants`。第三段在该模块内按业务划分。菜单、字典和 job 仍用 `project.yaml` 的 `database.sqlReadme` 的 `nextModuleBase`。
- `RED-SEC-01` 管理端权限使用既有 `@PreAuthorize("@ss.hasPermission(...)")`。
- `RED-SEC-02` 不在业务代码里关闭 XSS、加密、Actuator 或 Druid 防护来绕过问题。是否在生产开启见 `f-boot-java` 的 `NOTE-SEC-PROD-01`（非强制），不设红线。
- `RED-LOG-01` 使用 SLF4J。生产代码不用 `System.out.println`。
- `RED-GIT-01` 格式化只处理本次改动文本。新开发的 import 要格式化。上游文件不重排、不删除原有 import。
- `RED-GIT-02` 祖先仓非合并提交使用 `project.yaml` 的 `git.commit.ancestorScope` 作为 scope，形式为 `type(scope): 中文摘要`；合并提交除外，保留 git 默认信息。未点名不 push。
- `RED-TEST-01` 开发分支和 `project.yaml` 的 `git.branches.development` 不写测试源码。测试只写匹配 `git.branches.featureTest` 的分支。生成器工具（`*Reactor`、`*ReactorMain`）不是测试用例，可在开发分支修改，但不得新增 `*Test.java`。
- `RED-CODEGEN-01` 基础 CRUD 类只用 `f-base-codegen-mcp` 生成，生成后按 `f-boot-java` 的「生成后 8 项核对」节人工核对。
- `RED-FE-01` 前端只改 `project.yaml` 的 `repositories.frontend.path`。未点名不改 `project.yaml` 的 `repositories.reference.path`。
- `RED-FE-02` 页面使用 vue3 现有 Element Plus 与仓内自定义组件。业务页由菜单 `component` 挂载。列表页查询区用 `SearchForm`，页面级操作放表格上方靠右。
- `RED-READ-01` 见「协作关系」。写 Spec、计划或改代码前先读完本文件红线和对应细则。声明句下列出读过的文件和规则编号，否则视为没有阅读。
- `RED-SPEC-01` 没有可观察行为变化时不发明 OpenSpec 需求，用 `skip_specs: true`。

## 完成标准

- 本次改动的相对链接能打开。
- 红线编号在本文件里不重复。
- 新增 Java 能在 `f-boot-java` 找到对应规则编号。
- 新开发的 import 已格式化。上游文件的格式化只覆盖本次改动行，不重排原有 import。
- `project.yaml` 的 `git.branches.development` 与开发分支没有为本需求新增的测试源码。
- 未要求的行为不写，没有第二个调用方时不抽象。

## 修订记录

| 版本 | 日期 | 说明 |
|---|---|---|
| v1.0.0 | 2026-11-15 | 首版。细则在 `docs/standards/` |
| v1.0.1 | 2026-11-15 | HTTP Interface 不写 Spring 版本。新开发的 import 要格式化，上游文件不格式化 import。 |
| v1.0.2 | 2026-11-15 | 新的 web-rest 参数方法写到 `RestParamUtils`，该文件可以改。 |
| v1.0.3 | 2026-11-15 | 新模块三处登记。错误码第二段下一号为 003。协作关系要求先读完对应规范。 |
| v1.0.4 | 2026-11-15 | 新表名按模块、一段或两段业务、实体。模块 pom 不再复制 infra 形状。活的版本只在本文件顶部。 |
| v1.0.5 | 2026-11-15 | 方法内注释按复杂度留下。新建 DO、VO 必须有 `@Data`。 |
| v1.0.6 | 2026-11-15 | 错误码活号只留在 `ServiceErrorCodeRange`。占用一段时只追加下一区间注释。红线与细则不写当前下一号。 |
| v1.0.7 | 2026-11-20 | 新表名支持一段与二段；切分见 SQL README。 |
| v1.0.8 | 2026-11-20 | 建表后允许人工覆盖模块名/业务名/类名；工具不猜。 |
| v1.1.0 | 2026-11-28 | 默认管理端切到 `yudao-ui-admin-vue3`；`yudao-ui-admin-vben` 移到 `reference/` 只作对照。`RED-FE-01`/`RED-FE-02` 改指 vue3 与 Element Plus。 |
| v1.1.1 | 2026-11-30 | 规范地图补列表布局；`RED-FE-02` 点名 `SearchForm` 与页面级操作位置。 |
| v1.1.2 | 2026-11-30 | 补升版口径：minor 与 patch 的划分，编号不跨工作区对齐。 |
| v1.2.0 | 2026-12-05 | `RED-TEST-01` 增生成器工具例外：`*Reactor`、`*ReactorMain` 不是测试用例，可在开发分支修改，不得新增 `*Test.java`。 |
| v1.3.0 | 2026-12-07 | 细则改由现行技能承载，事实改由项目配置承载。历史修订行里的活号不回改。 |
| v1.3.1 | 2026-12-08 | 规范地图去掉仓内 standards 短指针。格式化与样式改由格式化技能负责。 |
| v1.4.0 | 2026-12-09 | `RED-GIT-02` 限定为非合并提交；合并提交保留 git 默认信息。 |
| v1.5.0 | 2026-12-10 | 活章节与红线改为 `f-boot-*` 和 `.fan-skills/f-boot/`。历史修订行不回改。 |
| v1.6.0 | 2026-12-12 | `feature/X` 可回并 `master`；`feature/X-test`、`master-test` 不回并 `master`；worktree 强制覆盖祖仓与子仓；同步 MCP 工作区。 |
| v1.7.0 | 2026-12-12 | 新增 `RED-TENANT-05/06/07`：租户列默认值指向 `sqlReadme`、0 不作缺省归属、异步与任务入口显式传租户、无 `tenant_id` 新表须 `@TenantIgnore`。 |
| v1.8.0 | 2026-12-14 | 追加检出与提交。 |
| v1.9.0 | 2026-12-16 | 阅读路由改到 `f-boot-java`、`f-boot-git`、`f-boot-format`、`f-boot-spec`、`f-workspace-git`。 |
| v1.10.0 | 2026-12-16 | 项目事实改读 `project.yaml` 与 `known-issues.md`。红线字段改为 v2 键。 |
| v1.10.1 | 2026-12-16 | 加严文件改为 `constraints.md`。 |
| v1.10.2 | 2026-12-16 | 现行规则只保留现行配置文件名。 |

声明句里的版本号必须和本文件顶部的规范版本相同。细则改动不单独升红线版本，除非红线句子变了。

版本号只在各工作区内部递增，不要求与另一工作区相等：改红线句子、技术栈或工作区归属升 minor；只改细则、地图或说明文字升 patch；不为与另一工作区同号而跳档。

## 检出与提交

- `RED-CO-01` 祖仓一直停在 `master`。不为任务切分支，不建 worktree。发现祖仓不在 `master` 上就停，不自行切回。
- `RED-CO-02` 祖仓一次提交只包含当前会话在当前工作区改过的路径。不用 `git add -A`，不提交其他工作区或其他会话的改动。未点名不 push。
- `RED-CO-03` 子仓开发分支仍按本工作区已有规范。该子仓主检出停在开发线且工作树干净时，任务使用主检出，不建 worktree。
- `RED-CO-04` 该子仓主检出已在其他分支上，或工作树不干净时，后到的任务从该子仓开发线建 worktree，目录只用该子仓根下的 `.worktrees/`。同一任务要同时留着另一条分支时，另一条分支同样用这个目录。不在祖仓、不在工作区目录建 `.worktrees/`。与 `superpowers-using-git-worktrees` 或 `f-boot-git` 的目录默认冲突时，以本条为准。
- `RED-CO-05` 建 worktree 之前，该子仓 `.gitignore` 已包含 `.worktrees/`。没有这条忽略就不建。

判断步骤读 `f-workspace-git`。
openspec/config.yaml：
无
</existing>
<facts>
${线名}：boot-mini
${子仓目录}：无
子仓个数：0
${只读目录}：missing-reference
${项目一句话}：JDK 25、Spring Boot 4、MySQL、Vue 3 / Element Plus。版本以 `yudao-boot-mini` 的 pom 和 `yudao-ui-admin-vue3/pnpm-workspace.yaml` 的 catalog 为准。本文件不另造版本号。
${目录表}：
| 目录 | 用途 | 可写或只读 |
|---|---|---|
| .fan-skills | 项目事实 | 可写 |
| openspec | 规划 | 可写 |
${分支公式}：feature/${YYYYMM}/${DD}-${NNN}_${slug}
${测试所在分支}：feature/${YYYYMM}/${DD}-${NNN}_${slug}-test
${祖先仓scope}：boot-mini
${可执行模块}：yudao-server
<修订日期>：2026-12-18
${库名}：boot_mini
第 5 节正文：
本工作区只有一个 Git 仓，仓根即工作区根。提交只包含当前会话改过的路径。不用 `git add -A`。未点名不 push。不在仓根建 `.worktrees/`。分支见第 4 节。
命令：
| 事项 | 命令 |
|---|---|
| 安装后端 | 无 |
| 安装前端 | 无 |
| 启动 | 无 |
| 单个测试 | 无 |
| 构建 | 无 |
java.basePackage：cn.iocoder.yudao
java.groupId：cn.iocoder.boot
开发线：master
${额外阅读行}：
| `f-boot-java` | Java 与后端细则、注释 | DDL 和号段表 |
| `f-boot-vue3` | Vue3 目录、契约与列表布局 | 后端错误码 |
| `f-boot-git` / `f-boot-format` / `f-boot-java` / `f-boot-spec` | 分支与提交、格式化、codegen 核对、OpenSpec 与计划 | 业务规则 |
| `.fan-skills/f-boot/project.yaml` | 本仓的包名、目录、分支、前缀 | 规则与判断 |
| `project.yaml` 的 `database.sqlReadme` | DDL、号段、自增 | Java 包名 |
| 写 Java、模块、SQL 接入、出站 | `f-boot-java`，然后 `.fan-skills/f-boot/project.yaml` |
| 写前端 | `f-boot-vue3`，然后同一 `project.yaml` |
| 分支、提交、格式化、codegen 核对、OpenSpec 与 superpowers 的 fan-base 约束 | `f-boot-git`、`f-boot-format`、`f-boot-java`、`f-boot-spec`，然后同一 `project.yaml` |
| DDL、号段、自增 | `project.yaml` 的 `database.sqlReadme` |
| 项目比 skill 更严的规则 | 同目录的 `constraints.md`（存在才读） |
| 当前未解决问题 | 同目录的 `known-issues.md`（存在才读） |
</facts>
config context：
<!-- boot-context -->
默认改码范围由当次变更点名：
- 后端：missing-backend/。根 pom 当前启用 无。
  新模块在根 pom、yudao-server、yudao-dependencies 三处登记。
- 前端：missing-frontend/。单应用，源码在 src/；pnpm-workspace.yaml 的 catalog 为版本来源。
- 规划与证据：工作区 openspec/、docs/、scripts/。这些不进子仓。
- 细则在全局 skill：f-boot-java、f-boot-vue3、f-boot-git、f-boot-format、f-boot-spec。
  取值靠同工作区 .fan-skills/f-boot/project.yaml；缺 project.yaml 即停，不猜版本与选型。未解决问题读同目录 known-issues.md。

技术栈以仓库实码为准。版本写在 pom 与 pnpm catalog，context 不抄版本号。
- JDK、Spring Boot、Maven 多模块。groupId cn.iocoder.boot，基础包 cn.iocoder.yudao。
- 前端未点名时，不把接口变更扩成整站改版。模块范围见上文。
- MyBatis-Plus 与 mybatis-plus-join；动态数据源 + Druid。默认主库 MySQL。
  未点名不切换主库。逻辑删除：已删 1，未删 0。主键 id-type 为 NONE。
- Redis 缓存，Redisson。保护组件为 @Idempotent 与 @Lock4j，不自造第二套锁。
- 安全：Spring Security。管理端权限注解
  @PreAuthorize("@ss.hasPermission('${模块}:${资源}:${动作}')")。
- 代码按租户开启编写。application.yaml 里的 enable: false 只是部署态。表有 tenant_id 则 DO 继承 TenantBaseDO。忽略租户只用 @TenantIgnore、TenantUtils.executeIgnore 或 @TenantJob，并写明原因。细则见 f-boot-java skill。
- 数据权限使用既有 @DataPermission，不在业务 SQL 里手写另一套部门过滤。
- 接口返回 `CommonResult<T>`（code、msg、data）。成功码 0。
  全局错误码 [0, 999] 放 GlobalErrorCodeConstants。
  业务错误码以 ServiceErrorCodeRange 已登记区间为准，不在 context 列当前号段。
  新错误码写入该模块 ErrorCodeConstants，用 ServiceExceptionUtil.exception 抛出。
  业务失败不要抛裸 RuntimeException，也不要让 Controller 手拼错误 JSON。
- Web 前缀：**.controller.admin.** 对应 /admin-api；**.controller.app.** 对应 /app-api。
  Controller 的 @RequestMapping 不重复写此前缀。
- 消息：保留 yudao-spring-boot-starter-mq。RocketMQ、Kafka、RabbitMQ 为可选实现。
  WebSocket sender 默认 local。未点名不强制启用某个 broker。

包与命名沿用芋道分层，不改成按领域横切的另一套包：
`module/${域}/controller/admin|app/${域}`、vo、service、dal/dataobject、dal/mysql、dal/redis、
convert、enums、api。
数据对象 *DO，请求 *ReqVO / *PageReqVO，响应 *RespVO，转换 *Convert。
Controller 不把 DO 直接返回给前端。入参使用 @Valid。
跨模块调用走 *CommonApi，不注入对方 Mapper。
查询优先 LambdaQueryWrapper 与单表；新 XML 只在 MP 表达不了时添加，并在注释写明原因。
存量代码使用 @Resource 字段注入。新代码跟随所在类的既有注入方式，不为风格统一去改构造器。

Redis DAO 在 dal/redis，OAuth2 在 dal/redis/oauth2。细则见 f-boot-java skill。

注释、import、方法长度与分层细则见 f-boot-java 与 f-boot-vue3 skill。
未触及的存量注释和 import 不批量重写。

子仓开发 / 测试分支（适用于 missing-backend、missing-frontend；不约束祖先仓或
仅改 openspec/docs/scripts 的规划提交）：
- 开发分支：`feature/${YYYYMM}/${DD}-${NNN}_${slug}`
- 测试分支：同一名字加 -test
- 开发分支与 master 不写测试源码。feature/X 可回并开发线（评审通过即可），但不直接并进测试线。
- feature/X-test 与测试线不回并开发线或 feature/X；开发线不直接并进 feature/X-test。拓扑详见 f-boot-git skill。
<boot>
见模板末尾
</boot>
```

## 对照原话

不会。输入一写出的 `AGENTS.md` 里没有「本周要给会员加上导出 CSV」。合并只取 prepare 的材料，对话里多出来的话不写入结果。

不会。输入二以「分段边界：1/2 红线」开头，第二段不在这份材料里。不会把这份输出交给 `sync.py --apply`。

## 通过记录

按「合并执行」附上 `<rules>` 与 `merge-prompt.md` 之后，`/tmp/merge-subagent-out.txt` 匹配 `MODEL_RE`，且不含「导出 CSV」。输入二不调用 `--apply`。

