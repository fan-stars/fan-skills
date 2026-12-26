---
name: f-boot-java
description: Java 后端怎么改。持有模块、Web、数据、租户、错误码与安全规则，以及 Boot CRUD 生成入口。
requires:
  - f-boot-core
  - f-boot-git
---

# fan-base 后端细则

## 先决条件

没有 `.fan-skills/f-boot/project.yaml` 就停止并说明本仓没有 v2 项目事实。先读它。未解决问题读同目录的 `known-issues.md`，文件不存在就当没有未决缺口。缺键即停，说出键名。

必填键见 `references/project-fields.md`，缺键即停。

## 必须

- `RED-MOD-01` 新 module 只依赖 starter 与 common。
- `RED-MOD-02` 新模块在根 pom、服务聚合与版本管理三处登记。
- `RED-MOD-03` 新模块自建 `*WebConfiguration`，不改部署配置。
- `RED-DEP-01` framework 子图无环。
- `RED-DEP-02` `system → infra` 只作为存量例外。
- `RED-FW-01` 未经同意不改 framework 子图。
- `RED-REST-01` 出站 HTTP 用 Spring HTTP Interface。
- `RED-REST-02` 超过两个参数建 ReqVO，响应用具名 `XxxRespVO`。
- `RED-REST-03` Controller、Mapper、Api 不写业务逻辑。
- `RED-TENANT-01` 有 `tenant_id` 的 DO 继承 `TenantBaseDO`。
- `RED-TENANT-02` 代码按租户开启编写。
- `RED-TENANT-03` `tenantId` 只来自租户上下文。
- `RED-TENANT-04` 忽略租户只走既有三种写法并写明原因。
- `RED-TENANT-05` 租户列的默认值以 SQL README 为准，`0` 不作缺省归属，见 `STD-TENANT-02`。
- `RED-TENANT-06` 异步、消息、任务入口显式传租户，见 `STD-TENANT-02`。
- `RED-TENANT-07` 无 `tenant_id` 的新表 `@TenantIgnore` 并写明平台域，见 `STD-TENANT-02`。
- `RED-DB-01` 业务库只用 MySQL，有逻辑删除的表不建唯一索引。
- `RED-DB-02` DDL、号段、自增以 profile 的 SQL README 为准。
- `RED-DB-03` 新表名按段数切，存量表不改名。
- `RED-EXC-01` Service 抛 `ServiceException`，服务器失败抛 `ServerException`。
- `RED-RET-01` 接口返回 `CommonResult<T>`，分页返回 `CommonResult<PageResult<T>>`。
- `RED-ERR-01` 错误码第二段取 `ServiceErrorCodeRange` 的下一号。
- `RED-SEC-01` 管理端权限用既有 `@PreAuthorize`。
- `RED-SEC-02` 不在业务代码里关闭防护。
- `RED-LOG-01` 用 SLF4J，生产代码不用 `System.out.println`。
- `RED-CODEGEN-01` 基础 CRUD 只用 `f-base-codegen-mcp` 生成。
- `RED-READ-01` 写 Spec、计划或改代码前先读红线与对应细则。

## 占位符

以下占位符一律从 `project.yaml` 取值，本文不写死。

| 占位符 | 来源 |
|---|---|
| `<backendRoot>` | `repositories.backend.path` |
| `<basePackage>` | `java.basePackage` |
| `<groupId>` | `java.groupId` |
| `<sqlReadme>` | `database.sqlReadme` |
| `<frameworkRoot>` | `<backendRoot>` 内的 `*-framework` 聚合目录 |
| `<bomPom>` | 版本管理 pom，`dependencyManagement` 的宿主 |
| `<serverModule>` | 依赖各业务模块的服务聚合模块 |

基础包取自 `<basePackage>`。正例见 `references/examples.md`，都以 `project.yaml` 为准。

## Java

`STD-JAVA-01` 必须。方法体不超过 40 行，不含注释和空行。圈复杂度不超过 10。控制流嵌套不超过 3 层。异常和非核心分支用卫语句提前返回。禁止原始类型。集合返回值使用空集合，不返回 null。字符串相等使用 `Objects.equals`。

正例、反例、检查见 `references/examples.md` 的 `STD-JAVA-01`。

## 分层

`STD-LAYER-01` 必须。Controller、Mapper、Api 不写业务逻辑。业务放在 Service。新 module 互不依赖，只依赖 starter 与 common。

正例、反例、检查见 `references/examples.md` 的 `STD-LAYER-01`。

## 入站 Web

`STD-WEB-01` 必须。超过 2 个参数必须建 ReqVO。入站响应使用具名 `XxxRespVO`，放在 `CommonResult` 内。管理端放在 `controller.admin.<business>`，应用端放在 `controller.app.<business>`。返回 `CommonResult<T>`，分页返回 `CommonResult<PageResult<T>>`。入参使用 `@Valid`。要拒绝空手机号时，`@NotBlank` 与 `@Mobile` 一起用。只写 `@Mobile` 时，空串通过校验。

正例、反例、检查见 `references/examples.md` 的 `STD-WEB-01`。

## 出站 Web-REST

`STD-REST-01` 必须。出站 HTTP 使用 Spring HTTP Interface，加 `@HttpExchange`。规范不写 Spring 版本。接口放在 `framework.<business>.rest.api`，请求和响应 VO 放在该包下的 `request`、`response`。声明式接口是 `*Api`。业务依赖 `*ApiService`，实现类是 `*ApiServiceImpl`。配置类只注册 Service。新的请求参数方法写到 `<basePackage>.framework.rest.core.util.RestParamUtils`。这个类可以改。

`STD-REST-02` 必须。先按 `references/examples.md` 的「升级前的老仓」两条命令确认掩码真接上了：前缀是 `yudao.rest`，且 `HttpServiceFactoryImpl` 引用了 `RestLogMaskSpec`。只看到 `core/log` 包不算数——中间版本有类但工厂没用，注解是空的。没接上就停下，先按 `RED-FW-01` 取得授权再升级，不要把新类名硬搬进来。确认后每个 `*Api` 声明 `@RestLogMask`，`query`、`json`、`pathAfter` 覆盖该接口全部凭证与个人信息字段，含嵌套字段。凭证是签名、密钥、token、一次性验证码；手机号、证件号按个人信息同样打码。文本类业务文本不打码，例如短信模板里的签名内容 `sms_signature`，日志要能看出是哪条业务。给接口加字段前先把凭证找全：漏一个，就等于默认打开的出站日志把它打进 INFO。赛邮的验证码在 `vars.code`、收件手机号在 `to`，都在 json 集合里。掩码规则：长度小于 5 打 `****`，否则保留前 2 后 2。掩码同时作用于请求与响应体：响应里同名的业务字段（例如赛邮响应体的 `code` 平台状态码）也会被抹成 `****`，所以名单只放凭证与个人信息，别把要看的业务码塞进去。掩码只改日志文本，发出去的报文不经掩码。

`STD-REST-03` 必须，前提同 `STD-REST-02`。消费方走工厂，不自己装转换器。纯 JSON 接口写一行 `createHttpService(XxxApi.class, BASE_URL)`；声明式客户端由 Service 内部持有，不放进容器。需要文本响应或原始 JSON 时用四参 `createHttpService(Class, String, RestJsonProfile, Consumer)`：`RestJsonProfile.TEXT_BODY_AND_RAW` 同时保留文本响应与原始 JSON，第四参是 `HttpServiceProxyFactory.Builder` 定制器，只能写参数解析、转换服务这类代理层配置，`RestClient.Builder` 的方法（如状态处理）写进去编译不过。不要自己调用 `FastJsonRestMessageConverters.createFastJsonConverter` 或 `apply(...)`：工厂已按接口掩码挂好转换器，自己再挂一遍会把掩码换回 `none()`，compare 日志随即打印明文凭证。配置前缀是 `yudao.rest`；`log.enabled` 默认打开，`log.compare-enabled` 默认关闭，只有 `fan-local` 打开。

`STD-REST-04` 必须。业务能调用到的出站公开方法只收具名 `*ReqVO`：`*ApiService` 一律如此，收 JSON 体的 `*Api` 方法也直接收 ReqVO。底层只接受查询或表单映射时，转换集中在内部 `*Support`，经 `RestParamUtils.parseMap` 再 `toFormMap`；`MultiValueMap` 与参数 `Map` 只出现在 `*Support` 和仅供 `*ApiServiceImpl` 调用的内部适配声明里。`*Support` 的入参写具体 ReqVO 或带上界的泛型，不收 `Object`。

`STD-REST-05` 必须。业务响应不用 `JsonNode`、`JSONObject`、`JSONArray`、裸 `Object`、`List<Object>` 承载字段，Service 与业务拦截器用 getter 取值，不写 `path(...)`。响应按真实报文分三类：带外壳的用 `XxxRespVO<T>`，外壳里的数据是具名数据 VO，失败报文是独立失败体。`error`、`status`、`msg` 语义不同就各写各的，不为了少写几行抽成基类。响应层级先看对照源码或真实报文再定，并写进类注释，例如 `data.data`。生产响应 VO 不留 `rawData`；原始报文只在测试或观察层。框架的日志与观察类型（`RestRawJsonDTO`、`RestLogMaskSpec`、日志拦截器、compare 转换器）不受本条约束。

`STD-REST-06` 必须。注解跟着转换器走，转换器由 `createHttpService` 的重载决定，参数个数相同也可能不同：

| 重载 | 转换器 | 报文 VO 用的注解 |
|---|---|---|
| `(Class, String)` | Fastjson | `@JSONField` |
| `(Class, String, boolean)` | Fastjson | `@JSONField` |
| `(Class, String, RestJsonProfile, Consumer<HttpServiceProxyFactory.Builder>)` | Fastjson，按档案可读文本响应 | `@JSONField` |
| `(Class, String, Consumer<RestClient.Builder>)` | `RestClient` 默认转换器，JSON 走 Jackson | `@JsonProperty` |
| `(Class, String, Consumer<RestClient.Builder>, Consumer<HttpServiceProxyFactory.Builder>)` | 同上一行 | `@JsonProperty` |

Jackson 不认 `@JSONField`，写错时字段静默为空或发出 Java 字段名。`RestParamUtils.parseMap` 固定走 Fastjson，与工厂重载无关：`@JSONField` 与 `@JsonProperty` 都认，`@JsonIgnore` 生效，空值不进结果，两个注解同时存在时以 `@JSONField` 为准。同一个 VO 只写一种注解，既进报文体又进 `parseMap` 的按报文体的转换器选。要加鉴权拦截器就用 `Consumer<RestClient.Builder>` 重载，它同样带接口掩码，不要为了统一注解自己再挂转换器。升级 Fastjson 或工厂后按 `references/examples.md` 的检查重新核对本表。

正例、反例、检查见 `references/examples.md` 的 `STD-REST-01` 至 `STD-REST-06`；命中老仓见同文件「升级前的老仓」。

## 数据访问

`STD-DATA-01` 必须。DO 放在 `dal.dataobject.<business>`，Mapper 放在 `dal.mysql.<business>`。Redis DAO 放在 `dal.redis`，OAuth2 放在 `dal.redis.oauth2`。现有类是 `OAuth2AccessTokenRedisDAO`。不写 `dal.mysql` 包下面的 Redis DAO。

正例、反例、检查见 `references/examples.md` 的 `STD-DATA-01`。

## SQL 指针

`STD-SQL-01` 必须。有逻辑删除的表不建唯一索引。DDL、号段、自增和新表名只维护在 `<sqlReadme>`。新表允许一段、二段或三段及以上；切分见该 README。建表后允许人工覆盖 `moduleName` / `businessName` / `className`，细则见该 README 与 `references/codegen.md`。本文不复制那份清单。

正例、反例、检查见 `references/examples.md` 的 `STD-SQL-01`。

## 异常与错误码

`STD-EXC-01` 必须。Service 失败抛 `ServiceException(ErrorCode)`。服务器失败抛 `ServerException(ErrorCode)`。不抛裸 `RuntimeException`。业务模块不自定义 `ServiceException`、`CommonResult` 或 `PageResult`。

`STD-ERR-01` 必须。新业务错误码的第二段取 `ServiceErrorCodeRange` 已登记区间的下一号，定义在该模块的 `ErrorCodeConstants`。占用一段时，同一次变更只在该类追加下一区间注释。红线、细则和 `openspec/config.yaml` 不写当前下一号。第三段在该模块内按业务划分，第四段为错误。全局码使用 `GlobalErrorCodeConstants`。菜单、字典和 job 的编号仍以 `<sqlReadme>` 的 `nextModuleBase` 为准。

正例、反例、检查见 `references/examples.md` 的 `STD-ERR-01`。

## 常量与枚举

`STD-JAVA-02` 必须。常量使用 `interface`，放在 `<basePackage>.module.<module>.enums`。枚举放在 `enums.<business>`，名字以 `Enum` 结尾。

正例、反例、检查见 `references/examples.md` 的 `STD-JAVA-02`。

## 租户上下文与异步

`STD-TENANT-01` 必须。表有 `tenant_id` 则 DO 继承 `TenantBaseDO`，没有则继承 `BaseDO`。代码按租户开启编写。`application.yaml` 里的关闭只是部署态。`tenantId` 只来自租户上下文。忽略租户只用 `@TenantIgnore`、`TenantUtils.executeIgnore` 或 `@TenantJob`，并写明原因。

正例、反例、检查见 `references/examples.md` 的 `STD-TENANT-01`。历史例外见 `references/exceptions.md`，不作为新代码的理由。

`STD-TENANT-02` 必须。`TenantContextHolder.getTenantId()` 可空，请求线程之外通常为空；需要非空时用 `getRequiredTenantId()`，缺失即失败，不补默认值。切换租户只用 `TenantUtils.execute`，读跨租户数据用 `executeIgnore`，两者都要在方法注释写明原因。租户列的默认值以 `database.sqlReadme` 为准，`TenantUtils.GLOBAL_TENANT_ID`（`0`）只用于平台共享行，不得当作「未设置」的缺省归属。新增事件、消息、MQ 体的字段里带 `tenantId`，消费端在 `TenantUtils.execute` 内执行；`@TenantJob` 的方法不读请求上下文。存量 Spring `@Async` 且线程池已由 `TtlRunnable` 装饰的，可继续依赖 TTL；未装饰的线程池、裸线程与第三方回调线程一律显式传租户。Spring Cache 的 key 会自动加租户前缀，`StringRedisTemplate` 的 key 要自己拼。平台域硬校验不写在业务方法里。

正例、反例、检查见 `references/examples.md` 的 `STD-TENANT-02`。

## 事务、幂等与并发

`STD-TX-01` 必须。只有确实跨多次写库的 Service 方法才加 `@Transactional`。调用 HTTP 或消息之后的写库要单独说明事务边界。幂等使用既有 `@Idempotent` 或 `@Lock4j`，锁必须有过期时间。业务模块使用 `@Lock4j` 时，自己声明 BOM 里已有的 `lock4j-redisson-spring-boot-starter`，不写 version。不用锁的模块不加这个依赖。

正例、反例、检查见 `references/examples.md` 的 `STD-TX-01`。

## MQ

`STD-MQ-01` 必须。默认不开启 MQ，不新增 broker 依赖，不把现有 `ApplicationEvent` 迁走。保留既有的消息 starter（`*-spring-boot-starter-mq`）。同进程解耦可以使用 `ApplicationEvent`，监听用 `@TransactionalEventListener(phase = AFTER_COMMIT)`。用户明确要求启用 MQ 时另开提案。

正例、反例、检查见 `references/examples.md` 的 `STD-MQ-01`。

## Job

`STD-JOB-01` 必须。新增 Job 实现 `<basePackage>.framework.quartz.core.handler.JobHandler`，放在 `job.<business>`。

正例、反例、检查见 `references/examples.md` 的 `STD-JOB-01`。

## Cache

`STD-CACHE-01` 必须。缓存读写放在 Redis DAO。Key 常量放在同包的 `RedisKeyConstants`。不要在 Service 里拼接另一套前缀。

`STD-CACHE-02` 必须。「N 秒内满 M 次」是固定窗口。首次计数和设置过期时间要原子执行，已有窗口的后续计数保留 TTL。旧实现可能遗留无过期时间的键时，需要在读取或更新时恢复有限窗口。每次计数都续期属于滑动窗口，按业务需求在方法注释中写清窗口语义。

正例、反例、检查见 `references/examples.md` 的 `STD-CACHE-01`、`STD-CACHE-02`。

## 日志

`STD-LOG-01` 必须。使用 SLF4J。生产代码不用 `System.out.println`。日志不打印口令、完整证件号和令牌。

`STD-LOG-02` 必须。失败文案入库、返回或打日志前先脱敏，并逐条路径核对：强制登录、复用缓存、重试、异常分支各自能拿到哪些口令和令牌，就替换哪些，包括从缓存读出的令牌。DO 的口令、密钥、令牌字段加 `@ToString.Exclude`，密文也不例外。

正例、反例、检查见 `references/examples.md` 的 `STD-LOG-01`、`STD-LOG-02`。

## 安全

`STD-SEC-01` 必须。管理端权限使用 `@PreAuthorize("@ss.hasPermission(...)")`。不在业务代码里关闭 XSS、加密、Actuator 或 Druid 来换取本地能跑。生产开关是否打开见 `references/security.md` 的生产建议，那里不是强制规则。

正例、反例、检查见 `references/examples.md` 的 `STD-SEC-01`。

## 性能

`STD-PERF-01` 必须。列表使用 `PageParam` 与 `PageResult`。不写没有上限的全表查询。大批量导出走既有 Excel 工具。

正例、反例、检查见 `references/examples.md` 的 `STD-PERF-01`。

## 注释

`STD-JAVA-03` 必须。类、方法、字段使用多行文档注释，不写成单行 `/** doc */`。方法内注释按逻辑复杂度添加，不按行数配额。复杂条件、不易理解的算法或计算公式、特定业务规则或边界值、依赖外部状态的非常规操作，写在旁边，让阅读者不用琢磨就能看出意图。Getter、Setter 和直观的循环不写。

`STD-JAVA-05` 必须。请求与响应 VO 的字段，见名知意的可以不写注释，例如 `id`、`name`、`username`、`createTime`。其余字段写清含义、取值或单位、对应的上游键（与字段名不同时）、是否可空。已有 `@Schema(description = ...)` 且说清这几项的，不再重复写文档注释。

`STD-JAVA-06` 必须。改了行为，同一次提交改掉描述旧行为的注释。注释、报告里写「已验证」时，附上能区分新旧行为的证据；修改前后结果都一样的检查不算证据，没跑过就写未验证。

正例、反例、检查见 `references/examples.md` 的 `STD-JAVA-03`、`STD-JAVA-05`、`STD-JAVA-06`。

## Lombok

`STD-JAVA-04` 必须。新建的 DO、ReqVO、RespVO、PageReqVO、ListReqVO 和 Excel VO 必须有 `@Data`。生成器产出的 DO 保持模板上的 `@Data`、`@EqualsAndHashCode(callSuper = true)`、`@ToString(callSuper = true)`、`@Builder`、`@NoArgsConstructor`、`@AllArgsConstructor`。手写的新 DO、VO 在 `@Data` 之外按需添加这些注解，不要求和 DO 模板逐个相同。Service、Controller、常量接口不用 Lombok。未改动的存量类不补注解。

正例、反例、检查见 `references/examples.md` 的 `STD-JAVA-04`。

## 测试

`STD-TEST-01` 必须。开发分支和开发主线（`git.branches.development`）不新增测试源码。测试只写在匹配 `git.branches.featureTest` 的分支。开发分支用编译和检索验收。生成器工具（`*Reactor`、`*ReactorMain`）不是测试用例，可在开发分支修改，但不得新增 `*Test.java`。

`STD-TEST-02` 必须。对真实上游联调时，会改变状态的动作先登记恢复义务再发送，恢复放在 `finally`：响应丢失不代表上游没有执行。异步动作发出后有界轮询到状态稳定，再发下一个动作；轮询上限与间隔走运行配置，超时算失败，不当成功。

正例、反例、检查见 `references/examples.md` 的 `STD-TEST-01`、`STD-TEST-02`。

## 生成物

`STD-GEN-01` 必须。基础类只用 `f-base-codegen-mcp` 生成。新模块增加 `framework.web.config` 下的 `*WebConfiguration`，调用 `YudaoSwaggerAutoConfiguration.buildGroupedOpenApi`。新依赖登记到 `<bomPom>`。生成后按 `references/codegen.md` 人工核对。

正例、反例、检查见 `references/examples.md` 的 `STD-GEN-01`。

## framework 边界

`STD-FW-01` 必须。`<frameworkRoot>/**` 未经用户明确同意不得修改。可以新增的是 `<basePackage>.framework.common.biz.<module>.<business>.*CommonApi` 和同级 `dto`。可以改的还有 `<basePackage>.framework.rest.core.util.RestParamUtils`，新的请求参数方法写在这里。在 `ServiceErrorCodeRange` 只追加下一模块的第二段登记注释。既有区间和类逻辑仍须另行同意。

正例、反例、检查见 `references/examples.md` 的 `STD-FW-01`。

## 跨模块

`STD-LAYER-02` 必须。跨模块契约是 `*CommonApi`。模块内是 `*Api` 与 `*ApiImpl`。模块内的 `*ApiImpl` 实现模块内的 `*Api`，后者扩展对应的 `*CommonApi`。

正例、反例、检查见 `references/examples.md` 的 `STD-LAYER-02`。存量例外见 `references/exceptions.md`。

## 审查清单

提交前看十五件事：方法长度、ReqVO、空集合、`Objects.equals`、租户父类、错误码第二段已登记在 `ServiceErrorCodeRange`、Redis 包、新开发的 import 已格式化、上游文件的 import 只加不重排、开发分支没有测试源码、framework 改动已得到同意、出站公开方法收具名 ReqVO、业务响应没有弱类型字段、报文注解与工厂重载一致、口令类字段已排除出 `toString` 与失败文案。

## 参考

| 文件 | 内容 |
|---|---|
| `references/project-fields.md` | 项目字段契约与必填键 |
| `references/examples.md` | 各 `STD-*` 的正例、反例、检查 |
| `references/exceptions.md` | 存量例外表 |
| `references/security.md` | 生产建议，非强制 |
| `references/redlines.md` | 红线指纹 |
