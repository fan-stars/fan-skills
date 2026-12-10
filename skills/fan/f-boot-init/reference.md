# f-boot-init 参考

## Maven

只改受版本控制的 `pom.xml`。`.flattened-pom.xml` 留给 `package`。

每个 `cn.fanstars.base` 改为 `MAVEN_GROUP_ID`。包括根工程、`fan-dependencies` 自己的 `groupId`、父坐标、`dependency` 与 `dependencyManagement`。父 `artifactId` 和根 `artifactId` 的 `fan-base` 改为 `PROJECT_NAME`。模块 `artifactId` 不动。其他 `groupId` 不动。

数据库缺省只改这三处的 `fan_base`：

- `application-fan-local.yaml` 的 `${FAN_DB_NAME:fan_base}`
- `application-fan-dev.yaml` 的 `${FAN_DB_NAME:fan_base}`
- `docker/docker-compose.yaml` 的 `${FAN_DB_NAME:-fan_base}`

`container_name: fan-base` 改为 `PROJECT_NAME`。`ARGS` 里的 `--spring.application.name=fan-base` 改为 `PROJECT_NAME`。`application.yaml` 的 `spring.application.name` 保持 `fan-server`。

SQL 注释、初始化脚本和当前文档里作为本项目库名出现的 `fan_base` 同样改为 `DATABASE_NAME`。口令、主机、端口不动。

前端 `package.json` 的 `name` 改为 `FRONTEND_DIR`。`scripts/deploy-fan/deploy-config-*.json` 的 `app_name` 同样改。`remote_dir` 只替换末段模板目录名。

残留检索 `fan-base`、`fan_base`、`cn.fanstars.base`、`fan-base-vue3`。排除 `.git`、`target`、`node_modules`、`dist`、日志和缓存。远程 URL、远程名 `fan-base`、pom 里的模板主页、Java 包名、模块 `artifactId` 留着。

## 红线整句

新 `AGENTS.md` 的红线用下面全文，不再去执行时所在工作区现抄。`RED-MOD-02`、`RED-MOD-03`、`RED-DEP-01`、`RED-FW-01` 已换成 `fan-server`、`fan-dependencies`、`fan-common`、`fan-framework/**`。其余子弹与来源 v1.3.1 逐字相同。

「使用方式」第 1 条写成：这次改动有没有碰到 `fan-framework/**`。碰到了就先取得用户同意，除非只是新增 `*CommonApi` 和它的 DTO，或只改 `RestParamUtils`，或只在 `ServiceErrorCodeRange` 追加下一模块的第二段登记注释。

工作区写 `BACKEND_DIR` 与 `FRONTEND_DIR`。不写 MCP 同级目录，不写 vben。模块链是 `fan-server → fan-module-* → fan-framework-* → fan-common`。分支段两处子仓名都换成这两个目录，包括「RED-TEST-01 只约束」。删除 vben 参考仓分句。`- RED-TEST-01` 子弹保持下面这一句。

- `RED-MOD-01` 新 module 只依赖 starter 与 common，不依赖另一个业务 module。
- `RED-MOD-02` 新模块在根 pom 增加 module 行，在 `fan-server` 增加不带 version 的依赖，在 `fan-dependencies` 的 `dependencyManagement` 登记 `${revision}`。模块 pom 写父级、`jar`、要用的 starter，starter 不写 version，不依赖另一个业务模块。锁、Excel 等按需加 BOM 里已有的坐标，不写 version。不整份复制 infra。
- `RED-MOD-03` 新模块在本模块增加 `*WebConfiguration`，调用 `buildGroupedOpenApi`。第三方坐标登记到 `fan-dependencies`。模块构件的登记见 RED-MOD-02。新模块不改 `application.yaml`、`application-dev.yaml`、`application-local.yaml`。
- `RED-DEP-01` framework 子图无环；`fan-common` 不依赖内部模块；starter 不依赖聚合 pom。
- `RED-DEP-02` `system → infra` 只作为存量例外，新代码不得模仿这条依赖。
- `RED-FW-01` 未经用户明确同意，不改 `fan-framework/**`。默认例外是新增 `*CommonApi` 及其 DTO、web-rest 的 `RestParamUtils`，以及在 `ServiceErrorCodeRange` 只追加下一模块的第二段登记注释。
- `RED-REST-01` 出站 HTTP 使用 Spring HTTP Interface，包路径见 `f-fan-base-backend` 的 Web-REST 节。
- `RED-REST-02` 超过两个参数必须建 ReqVO。入站响应使用具名 `XxxRespVO`，放在 `CommonResult` 内。
- `RED-REST-03` Controller、Mapper、Api 不写业务逻辑。
- `RED-TENANT-01` 表有 `tenant_id` 则 DO 继承 `TenantBaseDO`，没有则继承 `BaseDO`。
- `RED-TENANT-02` 代码按租户开启编写。部署配置里的关闭只是部署态。
- `RED-TENANT-03` `tenantId` 只来自租户上下文，不从请求参数取。
- `RED-TENANT-04` 忽略租户只用 `@TenantIgnore`、`TenantUtils.executeIgnore`、`@TenantJob`，并写明原因。
- `RED-DB-01` 业务库只用 MySQL。有逻辑删除的表不建唯一索引。
- `RED-DB-02` DDL、号段、自增以 profile 的 `paths.sqlReadme` 为准，不在规范里复制第二份。
- `RED-DB-03` 新表名按段数切：一段时模块与业务同名、类名为该段 Pascal；二段时模块为第一段、业务与类名为第二段；三段及以上仍是一段模块、一段或两段业务、再加至少一段实体。存量表不改名。建表后允许人工覆盖 `moduleName` / `businessName` / `className`，由人指定、工具不猜；覆盖不算违规。拆分与正例见 profile 的 `paths.sqlReadme`。
- `RED-EXC-01` Service 失败抛 `ServiceException(ErrorCode)`；服务器失败抛 `ServerException(ErrorCode)`。不抛裸 `RuntimeException`。
- `RED-RET-01` 接口返回 `CommonResult<T>`；分页返回 `CommonResult<PageResult<T>>`。
- `RED-ERR-01` 新业务错误码的第二段取 `ServiceErrorCodeRange` 已登记区间的下一号。占用一段时，同一次变更只在该类追加下一区间注释。红线、细则和 `openspec/config.yaml` 不写当前下一号。定义在该模块自己的 `ErrorCodeConstants`。第三段在该模块内按业务划分。菜单、字典和 job 仍用 profile 的 `paths.sqlReadme` 的 `nextModuleBase`。
- `RED-SEC-01` 管理端权限使用既有 `@PreAuthorize("@ss.hasPermission(...)")`。
- `RED-SEC-02` 不在业务代码里关闭 XSS、加密、Actuator 或 Druid 防护来绕过问题。是否在生产开启见 `f-fan-base-backend` 的 `NOTE-SEC-PROD-01`（非强制），不设红线。
- `RED-LOG-01` 使用 SLF4J。生产代码不用 `System.out.println`。
- `RED-GIT-01` 格式化只处理本次改动文本。新开发的 import 要格式化。上游文件不重排、不删除原有 import。
- `RED-GIT-02` 祖先仓提交使用 profile 的 `git.commit.ancestor` 模板。未点名不 push。
- `RED-TEST-01` 开发分支和 profile 的 `git.branches.devLine` 不写测试源码。测试只写匹配 `git.branches.testBranchPattern` 的分支。生成器工具（`*Reactor`、`*ReactorMain`）不是测试用例，可在开发分支修改，但不得新增 `*Test.java`。
- `RED-CODEGEN-01` 基础 CRUD 类只用 `f-base-codegen-mcp` 生成，生成后按 `f-fan-base-workflow` 的「生成后 8 项核对」节人工核对。
- `RED-FE-01` 前端只改 profile 的 `paths.frontendRoot`。未点名不改 profile 的 `paths.referenceRoot`。
- `RED-FE-02` 页面使用 vue3 现有 Element Plus 与仓内自定义组件。业务页由菜单 `component` 挂载。列表页查询区用 `SearchForm`，页面级操作放表格上方靠右。
- `RED-READ-01` 见「协作关系」。写 Spec、计划或改代码前先读完本文件红线和对应细则。声明句下列出读过的文件和规则编号，否则视为没有阅读。
- `RED-SPEC-01` 没有可观察行为变化时不发明 OpenSpec 需求，用 `skip_specs: true`。

## 红线后三节

红线之后按下面三节整段写入。只把 `DATABASE_NAME` 换成当次库名。不要缩成一句，不要省略上游地址、禁止的远程写操作，或编码期冻结的文件名单。

### 模板来源

远程名都是 `fan-base`。地址是 `git@gitee.com:fan-stars/fan-base.git` 与 `git@gitee.com:fan-stars/fan-base-vue3.git`。只读：禁止 push、创建远程分支或标签、创建合并请求、让当前分支跟踪它们。后端上游 `https://gitee.com/zhijiantianya/ruoyi-vue-pro`。前端上游 `https://gitee.com/yudaocode/yudao-ui-admin-vue3`。目标远程和任何远程写操作要用户明确授权。公共模板缺陷停下来，说明模板、文件和建议，等用户改模板仓后再继续。

### 数据库安全边界

库名是 `DATABASE_NAME`。未经授权不创建、不重命名、不删除真实库。

### 运行与编码期配置

脚本在 `scripts/runtime/<os>/`。开发或修代码时不改 `application*.yml|yaml`、`bootstrap*`、`.env*`、`package.json`、`vite.config.*`、`pom.xml`、`build.gradle*`、`settings.gradle*`。运行覆盖只写 `scripts/runtime/<os>/config/`。这条规则不撤销初始化已经做过的那一次身份迁移。可执行模块保持 `fan-server`，产物保持 `fan-server.jar`。

## OpenSpec

仅当 `openspec/config.yaml` 不存在时创建。不调用 `openspec init`，不预置 `openspec/specs/` 或 `openspec/changes/`。用下面骨架。尖括号占位换成当次事实：`PROJECT_NAME`、`BACKEND_DIR`、`FRONTEND_DIR`、`MAVEN_GROUP_ID`。模块名单按生成时根 pom 的 `<modules>` 写成顿号分隔，pom 里没有的模块不写。不写绝对路径、口令、错误码活号、MCP 合并、`native-*`、对照前端。

```yaml
schema: spec-driven

# 项目上下文：注入全部产物以及 apply / archive。勿把原文复制进产物。
# 归档目录沿用 OpenSpec 默认：openspec/changes/archive/YYYY-MM-DD-<change-name>。
# 不声明自定义 archive 键，也不引入 archive.ps1。
context: |
  Language: 中文
  All artifacts must be written in 中文.
  提案、设计、任务、规格正文使用中文。
  OpenSpec 结构标题与规范关键词保持英文，因为 spec-driven 按这些标题建立产物契约：
  proposal 保留 ## Why、## What Changes、## Capabilities、### New Capabilities、
  ### Modified Capabilities、## Impact。
  design 保留 Context、Goals / Non-Goals、Decisions、Risks / Trade-offs、
  Migration Plan、Open Questions。
  specs 保留 Purpose、ADDED Requirements、MODIFIED Requirements、REMOVED Requirements、
  RENAMED Requirements、Requirement、Scenario，以及 SHALL、MUST、WHEN、THEN。
  tasks 保留 `- [ ] X.Y` 复选框。上述标题下的正文仍用中文。

  工作区根目录维护 OpenSpec（openspec/）。
  不在 <BACKEND_DIR>/ 或 <FRONTEND_DIR>/ 内再放一份 openspec。
  这两个目录是独立 Git 仓。祖先仓是包含本工作区的外层 Git 根。
  不要写本机绝对路径。子仓代码只提交、推送到各自 origin；不要把子仓整树并进祖先仓。
  OpenSpec、docs/、scripts/ 等规划与证据只在工作区维护；用户明确要求时再提交祖先仓。
  祖先仓提交规范：形式为 type(<PROJECT_NAME>): 中文摘要。
  type 取 docs / chore / feat 等常规约定；冒号后的摘要必须使用中文，禁止英文句子作主说明。
  未点名不要 push 祖先仓。
  子仓（<BACKEND_DIR>、<FRONTEND_DIR>）提交说明同样必须使用中文摘要：
  形式为 type(scope): 中文摘要。type/scope 服从该子仓既有钩子；冒号后禁止只用英文主说明。
  子仓 Git 操作使用 git -C <子仓目录>。日常推送只走该子仓 origin，除非用户明确要求。

  默认改码范围由当次变更点名：
  - 后端：<BACKEND_DIR>/。根 pom 当前启用 <根 pom 的 module 列表>。
    新模块在根 pom、fan-server、fan-dependencies 三处登记。
  - 前端：<FRONTEND_DIR>/。单应用，源码在 src/；pnpm-workspace.yaml 的 catalog 为版本来源。
  - 规划与证据：工作区 openspec/、docs/、scripts/。这些不进子仓。
  - 细则在全局 skill：f-fan-base-backend、f-fan-base-vue3、f-fan-base-workflow。
    取值靠同工作区 .fan-skills/f-fan-base/profile.yaml；缺 profile 即停，不猜版本与选型。

  技术栈以仓库实码为准。版本写在 pom 与 pnpm catalog，context 不抄版本号。
  - JDK、Spring Boot、Maven 多模块。groupId <MAVEN_GROUP_ID>，基础包 cn.fanstars。
  - 前端未点名时，不把接口变更扩成整站改版。模块范围见上文。
  - MyBatis-Plus 与 mybatis-plus-join；动态数据源 + Druid。默认主库 MySQL。
    未点名不切换主库。逻辑删除：已删 1，未删 0。主键 id-type 为 NONE。
  - Redis 缓存，Redisson。保护组件为 @Idempotent 与 @Lock4j，不自造第二套锁。
  - 安全：Spring Security。管理端权限注解
    @PreAuthorize("@ss.hasPermission('<模块>:<资源>:<动作>')")。
  - 代码按租户开启编写。application.yaml 里的 enable: false 只是部署态。表有 tenant_id 则 DO 继承 TenantBaseDO。忽略租户只用 @TenantIgnore、TenantUtils.executeIgnore 或 @TenantJob，并写明原因。细则见 f-fan-base-backend skill。
  - 数据权限使用既有 @DataPermission，不在业务 SQL 里手写另一套部门过滤。
  - 接口返回 CommonResult<T>（code、msg、data）。成功码 0。
    全局错误码 [0, 999] 放 GlobalErrorCodeConstants。
    业务错误码以 ServiceErrorCodeRange 已登记区间为准，不在 context 列当前号段。
    新错误码写入该模块 ErrorCodeConstants，用 ServiceExceptionUtil.exception 抛出。
    业务失败不要抛裸 RuntimeException，也不要让 Controller 手拼错误 JSON。
  - Web 前缀：**.controller.admin.** 对应 /admin-api；**.controller.app.** 对应 /app-api。
    Controller 的 @RequestMapping 不重复写此前缀。
  - 消息：保留 fan-framework-mq。RocketMQ、Kafka、RabbitMQ 为可选实现。
    WebSocket sender 默认 local。未点名不强制启用某个 broker。

  包与命名沿用芋道分层，不改成按领域横切的另一套包：
  module/<域>/controller/admin|app/<域>、vo、service、dal/dataobject、dal/mysql、dal/redis、
  convert、enums、api。
  数据对象 *DO，请求 *ReqVO / *PageReqVO，响应 *RespVO，转换 *Convert。
  Controller 不把 DO 直接返回给前端。入参使用 @Valid。
  跨模块调用走 *CommonApi，不注入对方 Mapper。
  查询优先 LambdaQueryWrapper 与单表；新 XML 只在 MP 表达不了时添加，并在注释写明原因。
  存量代码使用 @Resource 字段注入。新代码跟随所在类的既有注入方式，不为风格统一去改构造器。

  Redis DAO 在 dal/redis，OAuth2 在 dal/redis/oauth2。细则见 f-fan-base-backend skill。

  注释、import、方法长度与分层细则见 f-fan-base-backend 与 f-fan-base-vue3 skill。
  未触及的存量注释和 import 不批量重写。

  子仓开发 / 测试分支（适用于 <BACKEND_DIR>、<FRONTEND_DIR>；不约束祖先仓或
  仅改 openspec/docs/scripts 的规划提交）：
  - 开发分支：feature/<YYYYMM>/<DD>-<NNN>_<slug>
  - 测试分支：同一名字加 -test
  - 开发分支与 master 不写测试源码。master-test 不回并 master 或 feature/X。
  - feature/X-test 不回并开发分支或 master。拓扑详见 f-fan-base-workflow skill。

  勿把本 context 原文复制进产物。产物不得写入仓库内的口令、云密钥或连接串。

rules:
  proposal:
    - "正文使用中文。只保留 ## Why、## What Changes、## Capabilities、### New Capabilities、### Modified Capabilities、## Impact 这些英文标题；不要改成「能力 / 新增能力 / 修改的能力」。"
    - "必须另写 ## 非目标，用中文列出本次明确不做的事。不要只在 Impact 里夹一句。"
    - "Why 用一两段说明问题与为何现在做。What Changes 写具体变更；破坏性变更以 **BREAKING** 标记。"
    - "Capabilities 先对照 openspec/specs 已有能力。新能力用 kebab-case，名称描述持久行为，不描述本轮施工。修改能力必须使用 openspec/specs 下的既有路径。没有行为变化时不要发明需求，在变更的 .openspec.yaml 用 skip_specs: true 明确跳过。"
    - "每个变更写明可写目录：后端模块、是否涉及 <FRONTEND_DIR>、是否涉及 docs 或 scripts。未列出的目录视为非目标。"
    - "涉及表结构、权限码、租户忽略、消息主题或仓库内 application*.yaml 时，在 What Changes 点名，并在非目标中排除未授权的环境与推送。"
  specs:
    - "写可观察行为。使用 ### Requirement: 与 #### Scenario:（四个井号）。场景正文用 - **WHEN** 与 - **THEN** 列表；需要前置条件时加 - **AND** 或一条给定事实，不要改成无列表的 GIVEN/WHEN/THEN 散文。"
    - "每条需求至少一个场景。需求正文（标题到首个场景之间）不超过 500 字；多种行为拆成多条需求。MODIFIED 必须整段复制既有需求再改，不能只贴差异。"
    - "新能力的 delta 以 ## Purpose 开头，用一两句中文说明该能力解决什么，不少于 50 个字符。修改既有能力时不要再写 Purpose。"
    - "规格不写类名、注解名、库选型或逐步实现。权限、错误、租户、分页、幂等用外部可观察结果描述（谁在未授权时得到何种错误，重复提交得到何种结果）。"
    - "不引入场景 ID。变更行为时用 MODIFIED 并保持需求标题稳定。"
    - "错误场景要覆盖参数不合法、无权限、目标不存在、冲突或重复提交中与该能力相关的那些，并指向既有错误码段，不在规格里新编一套码表。"
  design:
    - "正文使用中文，章节标题保持 Context、Goals / Non-Goals、Decisions、Risks / Trade-offs、Migration Plan、Open Questions。Goals / Non-Goals 写设计边界，不重复提案的非目标。"
    - "事务只写在确实有 @Transactional 的 Service 方法上。调用消息、HTTP 或跨线程后再写库的流程，要说明事务边界，不能把整段称为一个事务。"
    - "写接口或状态变更时说明幂等：沿用 @Idempotent 或 @Lock4j，写清锁键与过期时间。禁止用无过期的锁。"
    - "使用消息时写明生产者确认、消费重试、消费幂等和失败后的去向。可选 broker 未开窗时，设计不得假设 RocketMQ、Kafka 或 RabbitMQ 已启用。"
    - "调用外部 HTTP 时写超时、有限重试和幂等键。跨模块写明走 api 包、租户上下文是否传递、权限在入口还是在服务内校验。"
    - "列表必须分页（PageParam / PageResult）。禁止无上限查询。大批量导出走异步或既有 Excel 工具，并说明权限与租户。"
    - "新接口写明 HTTP 方法、/admin-api 或 /app-api 下的路径、请求与响应字段、权限码、是否幂等、业务错误码落在哪个模块段。字段写明必填、长度、格式、取值范围和空值是否允许。"
    - "表结构变更写明空值、长度、索引、历史数据回填和回滚。升级脚本放 sql/mysql/upgrade/，并说明其他数据库脚本是否同步。禁止以 DROP TABLE 作为迁移开头。"
    - "新增或修改的 Java 注释按 f-fan-base-backend skill 执行。设计里给一段与本变更相关的示例即可，不复制规范全文。"
  tasks:
    - "使用 ## 数字标题分组。跟踪项必须是 `- [ ] X.Y 中文描述`。每组 1 到 4 条，能在一次会话内完成并单独验证。"
    - "每条任务的描述里写验证方式：命令、测试名或可观察结果。测试和文档跟在产生它们的任务组里，不集中到最后一组。"
    - "每条任务注明对应的需求标题，不新编场景 ID。"
    - "任务按依赖排序：错误码与数据对象先于 Service，Service 先于 Controller，接口稳定后再改前端。"
    - "含 Java 或前端实现的任务组，验证项包含注释检查：文档注释为中文多行格式，方法内为 //。无代码变更的任务写明 N/A。"
    - "含实现的任务组写明文档同步或 N/A：行为契约只经 openspec；人读说明只在变更点名的 docs/ 路径更新。"
    - "含子仓改码的变更，任务或 Impact 中写明开发分支名 feature/<YYYYMM>/<DD>-<NNN>_<slug>；若有单元测试任务，单独写在对应 -test 分支并标明只在该测试分支提交。"
    - "单元测试不得写进开发分支或主分支任务验收。开发分支任务用编译、检索、容器或手工验证；有单元测试时另开测试分支任务组。"

operations:
  apply:
    guidance:
      - "代码写入变更点名的独立子仓；OpenSpec 产物只写工作区 openspec/。子仓不要并进祖先仓。"
      - "用户明确要求提交祖先仓时，说明必须为 type(<PROJECT_NAME>): 中文摘要；冒号后用中文，未点名不要 push 祖先仓。"
      - "子仓提交同样 type(scope): 中文摘要；scope 跟该仓钩子，摘要不用英文主句。"
      - "新增或修改的 Java 注释按 f-fan-base-backend skill。未改到的存量文件不要为统一注释而重写。"
      - "简单名不冲突的 Java 类型必须 import 后使用简单名。只有和当前文件已有类型冲突时，冲突的那一个才写全包名。"
      - "跟随所在模块的既有分层、@Resource 注入、CommonResult、ErrorCodeConstants 与 @PreAuthorize。不要并行引入 JPA，不要新造统一返回体。"
      - "子仓改码在开发分支 feature/<YYYYMM>/<DD>-<NNN>_<slug> 上进行。拓扑见 f-fan-base-workflow skill。开发分支与 master 不新增本需求的单元测试源码。未点名不要 push。"
      - "单元测试只在对应 -test 分支。不要把测试提交 merge 回开发分支或 master。拓扑见 f-fan-base-workflow skill。"
      - "前端改动再跑对应 app 的类型检查或 lint。"
      - "不修改仓库内 application*.yaml、根 pom 模块列表、sql/ 基线，除非该任务明确要求。个人机器差异不写进仓库。产物和提交中不加入口令与密钥。"
      - "勾选前核对：需求标题已覆盖、验证命令已跑或写明无法运行的原因、注释格式已满足、文档同步或 N/A 已写明；若本任务含单元测试，确认当前分支是对应 -test。"
  archive:
    guidance:
      - "归档目录保持 openspec/changes/archive/YYYY-MM-DD-<change-name>。不要另写归档脚本或改目录公式。"
      - "用中文写完成摘要：交付了什么、验证了什么、明确未做的非目标。不要粘贴 context 原文。"
      - "确认主规格已吸收 delta。修改过的需求标题保持不变。新能力的 Purpose 已进入主规格，而不是留下 TBD。"
      - "用户要求把归档结果提交祖先仓时，说明使用 docs(<PROJECT_NAME>): 中文摘要；只纳入本工作区 openspec/ 与点名的 docs/，不要带上子仓内容。"
```

## 接口

三步都打后端，不带加密头。

1. `GET /admin-api/system/auth/get-permission-info` 无令牌。通过：HTTP 200，`code` 为 401。
2. `POST /admin-api/system/auth/login`，JSON 只有 `username` `admin` 与 `password` `admin123`。通过：HTTP 200，`code` 为 0，`data.accessToken` 非空。
3. 带令牌再 GET 同一路径。通过：HTTP 200，`code` 为 0，`data.user.username` 为 `admin`。

## profile 示例

`version: 1`。不写 `paths.fmtDir`，不写 `localRules`，不放置 `references/redlines.md`，不创建 `reference/none` 目录。

```yaml
paths:
  backendRoot: <BACKEND_DIR>
  frontendRoot: <FRONTEND_DIR>
  referenceRoot: reference/none
  sqlReadme: <BACKEND_DIR>/sql/mysql/README.md
java:
  basePackage: cn.fanstars
  groupId: <MAVEN_GROUP_ID>
vue3:
  catalogFile: <FRONTEND_DIR>/pnpm-workspace.yaml
git:
  commit:
    ancestor: 'type(<PROJECT_NAME>): 中文摘要'
    child: 'type(scope): 中文摘要'
  branches:
    devLine: master
    testLine: master-test
    featurePattern: 'feature/<YYYYMM>/<DD>-<NNN>_<slug>'
    testBranchPattern: 'feature/<YYYYMM>/<DD>-<NNN>_<slug>-test'
    excluded: []
  merges:
    allow:
      - { from: master, to: master-test }
      - { from: master, to: 'feature/X' }
      - { from: 'feature/X', to: 'feature/X-test' }
      - { from: master-test, to: 'feature/X-test' }
      - { from: 'feature/X-test', to: master-test }
    deny:
      - { from: 'feature/X-test', to: 'feature/X' }
      - { from: 'feature/X-test', to: master }
      - { from: master-test, to: master }
      - { from: master-test, to: 'feature/X' }
  forbiddenOps: []
```
