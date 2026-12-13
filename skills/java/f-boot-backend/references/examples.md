# 正例与反例

示例，以 profile 为准。本文的包名、目录名、分支名都是示例，实际取值从 `.fan-skills/f-boot/profile.yaml` 读取。规则的强制句子在 `../SKILL.md`，本文只放正例、反例和检查方法。

## `STD-JAVA-01`

正例：找不到用户时先 `return`，主流程留在一层缩进里。列表没有数据时返回 `List.of()`。

反例：`List users` 不带类型参数；`return null` 表示空列表；`"a" == name`。

检查：评审时数方法体里的代码行、分支和嵌套。

## `STD-LAYER-01`

正例：`PermissionApiImpl` 实现 `PermissionApi`，业务判断留在 Service。

反例：在 Controller 里组装查询条件并直接调用 Mapper 做判断。新模块的 pom 依赖 `<basePackage>.module.system` 对应的业务模块。

检查：Controller 方法里不出现 `LambdaQueryWrapper`。

## `STD-WEB-01`

正例：分页参数使用 `PageParam`，结果使用 `PageResult`。

反例：一个接口同时传 `userId`、`name`、`status` 三个独立参数，却没有 ReqVO。

检查：公开的 Controller 方法参数个数。

## `STD-REST-01`

正例：`SubmailSmsApi`、`SubmailSmsApiService`、`SubmailSmsRestConfiguration`。查询或表单参数用 `RestParamUtils.parseMap`、`mergeParams`、`toFormMap`。

反例：在业务 Service 里 `new RestTemplate()` 自己拼 URL，或另写一套参数 Map 工具。

检查：新的出站客户端能找到对应的 `*RestConfiguration`。

## `STD-DATA-01`

正例：`cn.iocoder.yudao.module.system.dal.redis.oauth2.OAuth2AccessTokenRedisDAO`。

反例：`dal.mysql.oauth2.OAuth2AccessTokenRedisDAO`。

检查：新增的 `*RedisDAO` 路径包含 `dal/redis/`。

## `STD-SQL-01`

正例：新建带 `deleted` 的表只建普通索引。

反例：给带逻辑删除的业务列加 `UNIQUE KEY`。

检查：评审 SQL 时同时打开 SQL README，不在本文找号段。

## `STD-EXC-01` / `STD-ERR-01`

正例：占用一段时，只在 `ServiceErrorCodeRange` 追加下一区间注释。该模块 `ErrorCodeConstants` 的第二段等于这段，第三段在模块内递增。

反例：`throw new RuntimeException("用户不存在")`。把新模块写进 system 的 `1-002`。用 `nextModuleBase` 3001 充当错误码。

检查：新增错误码的第二段等于 `ServiceErrorCodeRange` 中该模块区间的第二段。第三段只在该模块内递增。红线、细则和 `openspec/config.yaml` 不出现当前下一号。

## `STD-JAVA-02`

正例：`interface ErrorCodeConstants`。

反例：`class ErrorCodeConstants` 里堆 public static final。

检查：新增常量类型的声明关键字。

## `STD-TENANT-01`

正例：新表带 `tenant_id`，DO 的声明是 `extends TenantBaseDO`。

反例：看到部署配置关闭后，把新 DO 改成 `BaseDO`。

检查：对照表结构和 DO 的父类。历史例外见 `exceptions.md`，不作为新代码的理由。

## `STD-TENANT-02`

正例：发布方法取一次租户写进消息体，消费端在租户内执行。

```java
Long tenantId = TenantContextHolder.getTenantId();
applicationContext.publishEvent(new NotifySendMessage().setLogId(logId).setTenantId(tenantId));

// 消费端
TenantUtils.execute(message.getTenantId(), () -> notifySendService.doSend(message.getLogId()));
```

正例：新表列定义写 `tenant_id` bigint NOT NULL DEFAULT 1，平台共享行显式写 `0`。没有 `tenant_id` 的新表在 DO 上写 `@TenantIgnore`，注释写明平台域。

反例：关闭态把 `0` 当作「未设置」写入租户列，事后靠 `0` 判断未归属。

反例：在未装饰的线程池或裸线程里直接读 `TenantContextHolder.getTenantId()`，读到 `null` 就按无租户执行。

检查：异步入口搜 `@Async`、`@EventListener`、`CompletableFuture`；确认线程池是否由 `TtlRunnable` 装饰，未装饰的必须显式传租户。

## `STD-TX-01`

正例：一个 Service 方法里连续写两张表，方法上有 `@Transactional`。

反例：在 Controller 上加 `@Transactional`，或者使用没有过期时间的锁。

检查：新增注解能指出锁键和过期时间。

## `STD-MQ-01`

正例：`SmsProducer` 继续发布 Spring Event。

反例：为了「规范」把现有 Event 改成 RocketMQ，或从根 pom 删掉 starter。

检查：本次 diff 不新增 RocketMQ、Kafka、RabbitMQ 依赖。

## `STD-JOB-01`

正例：`class TokenCleanJob implements JobHandler`。

反例：直接实现 Quartz 的 `org.quartz.Job`，绕开 `JobHandler`。

检查：新增 Job 的 implements 或 extends 子句。

## `STD-CACHE-01`

正例：OAuth2 访问令牌的读写走 `OAuth2AccessTokenRedisDAO`。

反例：Service 直接 `stringRedisTemplate.opsForValue()` 并手写一个新前缀。

检查：新增缓存访问出现在 `dal/redis/`。

## `STD-LOG-01`

正例：`@Slf4j` 后 `log.info`。

反例：`System.out.println(user)`。

检查：本次新增的 Java 文件没有 `System.out`。

## `STD-SEC-01`

正例：接口上声明现有权限码。

反例：为了调试把权限注解删掉并提交。

检查：新增管理端接口有权限注解。

## `STD-PERF-01`

正例：后台列表接收 `PageParam`。

反例：`selectList()` 拉出整张业务表再在内存里分页。

检查：新的列表接口有分页参数。

## `STD-JAVA-03`

正例：方法上方仍是分成职责、空行、`@param`、`@return` 的多行注释。`applyCallOptions` 里，选择 `TenantBaseDO` 还是 `BaseDO` 的分支旁写一行，说明父类只看列名 `tenant_id`。旁边的赋值不逐行注释。

反例：一行 `/** 获取用户 */`。方法体内每隔一行一条 `//`。父类选择这种分支旁边没有任何说明。

检查：新增公开方法的文档注释含换行。本次改动里，上面四类代码旁有注释。Getter、Setter 和直观循环没有注释。

## `STD-JAVA-04`

正例：生成的 DO 使用模板那一组。新建的 RespVO 有 `@Data`。

反例：新建的 RespVO 手写 Getter 和 Setter。每个 VO 都抄上 `@Builder`。

检查：本次新增的 DO 和 VO 含 `@Data`。未改动文件的注解保持原样。

## `STD-TEST-01`

正例：`mvn -pl <模块> -am -DskipTests compile`。

反例：在 `feature/X` 上新增 `*Test.java`。

检查：`git diff` 在 `src/test` 下只允许生成器工具文件。

## `STD-GEN-01`

正例：`SystemWebConfiguration` 调用 `buildGroupedOpenApi("system")`。新模块在 `yudao-dependencies` 的 `dependencyManagement` 写 `groupId` `cn.iocoder.boot`、模块 `artifactId`、`version` `${revision}`。`yudao-server` 依赖该模块时不写 `version`。模块 pom 写父级、`jar` 和要用的 starter，不整份复制 infra。用到锁时再加已管理的 `lock4j-redisson-spring-boot-starter`，不写 version。

反例：手写一套和生成器平行的 Controller，或把新依赖只写进业务模块 pom。

检查：版本只出现在 `yudao-dependencies` 的 `dependencyManagement`。`yudao-server` 依赖不写 `version`。新模块同时存在 WebConfiguration。

## `STD-FW-01`

正例：新增 `PermissionCommonApi` 这种跨模块契约。新的表单或查询参数方法加在 `RestParamUtils`。登记新模块时，只在 `ServiceErrorCodeRange` 追加该模块的第二段注释。

反例：顺手改 starter，或改 `ServiceErrorCodeRange` 的逻辑和既有区间。

检查：`git diff` 里的 `yudao-framework/**` 要么是用户点名的文件，要么是新的 `*CommonApi`，要么只动 `RestParamUtils`，要么只在 `ServiceErrorCodeRange` 追加下一模块的第二段登记注释。

## `STD-LAYER-02`

正例：别的模块注入 `PermissionCommonApi`，不注入 system 的 Mapper。

反例：infra 的 Service 注入 `AdminUserMapper`。

检查：跨模块 import 落在 `framework.common.biz`。
