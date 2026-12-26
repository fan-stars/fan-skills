# 正例与反例

示例，以 `project.yaml` 为准。本文的包名、目录名、分支名都是示例，实际取值从 `.fan-skills/f-boot/project.yaml` 读取。规则的强制句子在 `../SKILL.md`，本文只放正例、反例和检查方法。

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

## `STD-REST-02`

正例：赛邮接口的 `appid`、`signature` 既可能出现在查询串，也可能出现在 JSON；验证码在 `vars.code`，收件手机号在 `to`。四个凭证位全覆盖，且查询名单不硬塞只在 body 里出现的字段：

```java
@HttpExchange
@RestLogMask(query = {"signature", "appid"}, json = {"signature", "appid", "code", "to"})
public interface SubmailSmsApi {

    @PostExchange(url = "/sms/xsend.json", contentType = MediaType.APPLICATION_JSON_VALUE)
    SubmailSmsRespVO xsend(@RequestBody SubmailSmsSendReqVO request);
}
```

反例：只打码 `appid`、`signature`。`vars.code` 是一次性登录验证码，`to` 是手机号，出站日志默认打开，等于把真实验证码写进 INFO。

反例：把短信模板签名 `sms_signature` 也加进 `json`。它是业务文本，打码后日志看不出是哪条业务，排查只剩一串 `****`。

检查：打开 `*Api`，把它声明的字段逐个回答「打印出来会不会泄露」。漏掉的字段就是漏洞。

## `STD-REST-03`

正例：纯 JSON 接口一行拿到代理，工厂自动挂 FastJson 与本接口掩码：

```java
this.api = httpServiceFactory.createHttpService(DingTalkRobotGroupApi.class, BASE_URL);
```

正例：需要文本响应与原始 JSON 做比对时用四参形式。第四参是 `HttpServiceProxyFactory.Builder`，只能定制参数解析、转换服务这类代理层能力；自定义参数解析写在这里：

```java
this.api = httpServiceFactory.createHttpService(SubmailSmsApi.class, BASE_URL,
        RestJsonProfile.TEXT_BODY_AND_RAW,
        proxy -> proxy.customArgumentResolver(new SubmailQueryArgumentResolver()));
```

反例：把 `RestClient.Builder` 的方法写进第四参。第四参不是 `RestClient` 定制器，`defaultStatusHandler` 之类的状态处理属于 `RestClient.Builder`，塞进 `proxyCustomizer` 编译不过：

```java
this.api = httpServiceFactory.createHttpService(SubmailSmsApi.class, BASE_URL,
        RestJsonProfile.TEXT_BODY_AND_RAW, builder -> builder.defaultStatusHandler(...));
```

反例：照旧写法自己装转换器。掩码被换回 `none()`，compare 日志随即打印明文凭证：

```java
this.api = httpServiceFactory.createHttpService(SubmailSmsApi.class, BASE_URL,
        builder -> builder.configureMessageConverters(converters ->
                converters.configureMessageConvertersList(FastJsonRestMessageConverters::apply)));
```

反例：把代理注册进容器交给 Spring 管理。声明式客户端只由 `*ApiServiceImpl` 内部持有。

检查：`*ApiServiceImpl` 里搜 `FastJsonRestMessageConverters`，命中就是没按本规则写；再搜 `@RestLogMask`，没有就是漏了 `STD-REST-02`。

## `STD-REST-04`

正例：业务只看到 ReqVO，表单转换收在 `*Support`。

```java
public interface FooApiService {
    FooOrderRespVO createOrder(FooOrderCreateReqVO reqVO);
}

// FooApiServiceImpl：FooApi 只在这里调用
return fooApi.createOrder(FooFormSupport.toForm(reqVO));

// FooFormSupport：唯一转换点
static MultiValueMap<String, String> toForm(FooOrderCreateReqVO reqVO) {
    return RestParamUtils.toFormMap(RestParamUtils.parseMap(reqVO));
}
```

反例：`FooApiService.createOrder(MultiValueMap<String, String> form)`。调用方看不出要哪些参数，拼错键也能编译。

反例：`toForm(Object reqVO)`。把响应 VO 传进来同样能编译。

检查：在业务模块的 `rest` 包搜 `MultiValueMap`，命中只应在 `*Support`、内部 `*Api` 与 `*ApiServiceImpl`。

## `STD-REST-05`

正例：上游返回 `{"data": {"data": [...]}}`，层级写进类注释，每层都有类型。

```java
/**
 * 流量点位响应
 * <p>
 * 报文是 {@code data.data}：外层 data 是对象，内层 data 才是点位数组。
 */
@Data
public class FooFlowDataRespVO {

    /**
     * 点位列表，对应内层 data；没有流量时为空数组
     */
    @JsonProperty("data")
    private List<FooFlowPointRespVO> points;
}

FooRespVO<FooFlowDataRespVO> flowData(...);
```

正例：4xx 报文只在异常分支解析成 `FooErrorRespVO`，成功体不带 `error`、`msg`。

反例：`private JsonNode data`，Service 里写 `resp.getData().path("credit").asText()`。上游改名后不报错，只得到空串。

反例：`private List<Object> host`，只为了取 `size()`。至少声明带 `id` 的具名 VO。

反例：一个上游的 `status` 是业务码，另一个的 `status` 是运行状态，却抽成同一个 `BaseRespVO`。

检查：在业务模块的 `rest` 包搜 `JsonNode`、`JSONObject`、`JSONArray`、`List<Object>`、`rawData`。框架包不在检查范围，`RestRawJsonDTO` 与 `RestLogMaskSpec` 按 `STD-REST-02`、`STD-REST-03` 使用。

## `STD-REST-06`

正例：登录接口用两参工厂，`FooLoginReqVO` 写 `@JSONField`。业务接口要加鉴权拦截器，用 `Consumer<RestClient.Builder>` 重载，VO 写 `@JsonProperty`：

```java
httpServiceFactory.createHttpService(FooApi.class, hostname,
        builder -> builder.requestInterceptor(authInterceptor));
```

反例：只凭「三参」判断走 Jackson。`(Class, String, boolean)` 也是三参，挂的是 Fastjson。

反例：Jackson 客户端的响应 VO 写 `@JSONField(name = "per_page")`，`perPage` 读出来是 `null`。

检查：打开 `HttpServiceFactoryImpl`，看所用重载有没有调用 `FastJsonRestMessageConverters.apply`；有就是 Fastjson，没有就是默认转换器。`parseMap` 看 `RestParamUtils` 里 `JSON` 的 import。

## 升级前的老仓（`STD-REST-02` 的例外）

识别分两档，两个条件都满足才算新版：

```bash
BASE=<repositories.backend.path>
rg -n 'prefix = "yudao.rest"' "$BASE/yudao-framework"
rg -n 'RestLogMaskSpec' "$BASE/yudao-framework/yudao-spring-boot-starter-web-rest/src/main/java/cn/iocoder/yudao/framework/rest/core/impl/HttpServiceFactoryImpl.java"
```

只看 `core/log` 包存在不够：中间版本已经有了 `RestLogMask` 与 `RestLogMaskSpec`，但工厂还没消费它、前缀仍是 `fan.rest`、`compareEnabled` 仍是 `true`，此时加了注解也不打码，等于假安全。第二条命令必须命中工厂，才能证明掩码真的接上了。

2026-12-13 之后 demo 与 MCP 两条产品线都已合并到新版，正常情况下两档都通过；只有更早分叉出去的工作区会落在老仓。落在老仓时不要照抄本节的 `@RestLogMask` 与四参工厂，先按 `RED-FW-01` 取得升级授权，不要就地改 `yudao-framework`。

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

## `STD-CACHE-02`

正例：用一个 Redis 脚本完成计数与过期设置。只有不存在过期时间时才设置，已有窗口不续期。

```lua
local count = redis.call('INCR', KEYS[1])
if redis.call('TTL', KEYS[1]) == -1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return count
```

反例：每次 `increment` 后都 `expire(key, TIMEOUT)`，却在注释里写「300 秒内失败满 3 次」。

检查：首次计数和设过期要原子执行，后续计数保留既有 TTL。如果旧版本可能产生无 TTL 的键，检查读取达到阈值的计数时是否也能启动有限窗口。

## `STD-LOG-01`

正例：`@Slf4j` 后 `log.info`。

反例：`System.out.println(user)`。

检查：本次新增的 Java 文件没有 `System.out`。

## `STD-LOG-02`

正例：强制登录路径用新令牌脱敏；复用缓存的路径先从 Redis DAO 取出缓存令牌，再和口令一起替换。

```java
@ToString.Exclude
private String password;
```

反例：只在登录成功后给 `token` 赋值。走缓存的路径上它是 `null`，上游把旧令牌回显到错误文案里就原样入库。

检查：列出写失败文案的每条路径，逐条写出该路径持有的凭证，再看脱敏入参是否全部覆盖。DO 里搜 `password`、`secret`、`token`，看有没有 `@ToString.Exclude`。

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

## `STD-JAVA-05`

正例：

```java
/**
 * 暂停原因：traffic 超流量、due 到期、other 其他；可空，空时上游按 other 处理
 */
private String type;

/**
 * 使用率，单位百分比；上游键是 float
 */
@JsonProperty("float")
private BigDecimal percent;
```

反例：`type`、`sort`、`hostid` 没有任何说明。反例：给 `id` 写「编号」充数，却漏掉 `unit` 的取值。

检查：逐个看本次新增字段，只凭名字说不出取值或单位的必须有注释。

## `STD-JAVA-06`

正例：把滑动窗口改成固定窗口，同一次提交改方法注释；证据是窗口内第二次计数后剩余过期时间没有变长。

反例：代码已改成首次设过期，注释还写「每次失败续期」。反例：只跑了编译就写「窗口行为已验证」。

检查：本次改动的方法，逐条对照注释里的行为描述。每个「已验证」都能指出命令和能区分新旧行为的结果。

## `STD-JAVA-04`

正例：生成的 DO 使用模板那一组。新建的 RespVO 有 `@Data`。

反例：新建的 RespVO 手写 Getter 和 Setter。每个 VO 都抄上 `@Builder`。

检查：本次新增的 DO 和 VO 含 `@Data`。未改动文件的注解保持原样。

## `STD-TEST-01`

正例：`mvn -pl <模块> -am -DskipTests compile`。

反例：在 `feature/X` 上新增 `*Test.java`。

检查：`git diff` 在 `src/test` 下只允许生成器工具文件。

## `STD-TEST-02`

正例：确认初始状态是开机后，先登记恢复义务再发送关机，等状态稳定后再继续。

```java
undo.add("on");
try {
    fooApiService.powerOff(id);
} finally {
    restoreWhenSettled(undo, properties.getSettleTimeout());
}
```

恢复时先有界等待读取到稳定状态，再按初始状态决定是否发恢复命令。若无法确认稳定状态，保留未完成的恢复义务并报告。

反例：`powerOff` 返回之后才 `undo.add("on")`。请求超时但上游已执行，`finally` 里没有义务可恢复。

反例：`off` 之后立刻发 `on`，或用 `while (true)` 等状态，或把 60 秒写死在代码里。

检查：每个改变状态的调用，前面有登记，后面有带上限的等待；上限来自配置。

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
