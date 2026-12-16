# 红线指纹

适用 `AGENTS.md` 版本区间：`>=1.2.0 <2.0.0`

本表只镜像编号、摘要与句子的 sha256，不抄红线正文。正文所有者是各仓 `AGENTS.md`。区间同时覆盖当前 demo 与 mcp 的 AGENTS 版本；越界即拒用。sha256 的输入是 `AGENTS.md` 里该编号的整行。

| id | summary | sha256 |
|---|---|---|
| RED-MOD-01 | 新 module 只依赖 starter 与 common，不依赖另一个业务 module。 | bd9c2ee35d744f658544ae01027decfa5d55b63a2f413ecf851fd70651e86b66 |
| RED-MOD-02 | 新模块在根 pom 增加 module 行，在 yudao-server 增加不带 version 的依赖，在 yudao-dependencies 的 dependencyManagement 登记 ${revision}。模块 pom 写父级、jar、要用的 starter，starter 不写 version，不依赖另一个业务模块。锁、Excel 等按需加 BOM 里已有的坐标，不写 version。不整份复制 infra。 | ee9a1c79ef42dddd18069ed5d296ab49e1fa01e02d6e04dd49f68e422c6bbc2d |
| RED-MOD-03 | 新模块在本模块增加 *WebConfiguration，调用 buildGroupedOpenApi。第三方坐标登记到 yudao-dependencies。模块构件的登记见 RED-MOD-02。新模块不改 application.yaml、application-dev.yaml、application-local.yaml。 | a183e238d67ab047760015386df136d2d2b3482424292f25edacd5138f8102a6 |
| RED-DEP-01 | framework 子图无环；yudao-common 不依赖内部模块；starter 不依赖聚合 pom。 | fba34bc3956744b75164b6f6ba0955f17ce2235a9bc5d5cb11a46ca9c8644aeb |
| RED-DEP-02 | system → infra 只作为存量例外，新代码不得模仿这条依赖。 | 150f1ee3e77a3ef420f421735d09e8eb7415dcb891b0d1b1c444eb3a87191888 |
| RED-FW-01 | 未经用户明确同意，不改 yudao-framework/**。默认例外是新增 *CommonApi 及其 DTO、web-rest 的 RestParamUtils，以及在 ServiceErrorCodeRange 只追加下一模块的第二段登记注释。 | 00b57006dc3eec8be5079a646c8e20e3ec48fa47a283375f960dae641e7cbc23 |
| RED-REST-01 | 出站 HTTP 使用 Spring HTTP Interface，包路径见 f-boot-java 的 Web-REST 节。 | 48c52a513c3b495f5a4d3e78df4ae10dae3d45d1532741a523e595e062a50fd8 |
| RED-REST-02 | 超过两个参数必须建 ReqVO。入站响应使用具名 XxxRespVO，放在 CommonResult 内。 | a8bbdb6a93b5e309bff591bcee3349465a5a7f9ce84e442f60402796e9512ac7 |
| RED-REST-03 | Controller、Mapper、Api 不写业务逻辑。 | 35dcd225eef44f8cb4ce89e6b6c4e1fbbe932651d9e1fbd8d462b5a0ef07c5c7 |
| RED-TENANT-01 | 表有 tenant_id 则 DO 继承 TenantBaseDO，没有则继承 BaseDO。 | df7b4c3a9a08ebd5640ba1b1e7ffeea478f3d7c3fb6b101bef017b662a96c577 |
| RED-TENANT-02 | 代码按租户开启编写。部署配置里的关闭只是部署态。 | 56a833c02ea41cbbdb8b8e3fea80c0005d0d5058da1e221fd1648cd466bda90b |
| RED-TENANT-03 | tenantId 只来自租户上下文，不从请求参数取。 | 6bb2ad1444b83f84c536478d0434915f5d15e80c4befc6d5f6858b5974003dae |
| RED-TENANT-04 | 忽略租户只用 @TenantIgnore、TenantUtils.executeIgnore、@TenantJob，并写明原因。 | d6a2392c259cbc037f5b7723df2354ded5d6a601f4650fd1614744a2f36c9793 |
| RED-TENANT-05 | 租户级表的 tenant_id 默认值以 project.yaml 的 database.sqlReadme 为准；0 只用于 TenantUtils.GLOBAL_TENANT_ID 的平台共享行，不得作为租户级表的缺省归属；@TenantIgnore 存量表的列默认值见 sqlReadme 例外。 | 45006612ac906090d5af52d9f9904e30ee13b786f5d118d95f2e9833a13d1125 |
| RED-TENANT-06 | 新增异步、消息、任务入口必须显式传租户：新增消息/事件体带 tenantId，消费前 TenantUtils.execute；新增 Job 用 @TenantJob，不得读请求上下文；存量 Spring @Async 且线程池已由 TtlRunnable 装饰的，可继续依赖 TTL；未装饰线程池、裸线程、第三方线程不得依赖上下文。 | 85073ba2bcef482094d516e78246809d6f5eea2c7c36e9c72edc2f009daf7a52 |
| RED-TENANT-07 | 没有 tenant_id 的新表必须 @TenantIgnore 并写明平台域；新表不得采用“有 tenant_id 但 @TenantIgnore”的形态（system_sms_code 仅存量例外）；禁止既无字段也无注解。 | 991fdd2b6fc1dd6b0f656c819cda001d35018c382f3a223f2fdcb3559734218a |
| RED-DB-01 | 业务库只用 MySQL。有逻辑删除的表不建唯一索引。 | a5a2fb28bd6b28c23bd4ce5b7a2960894e89b66b5034c351d90ae89eeb7d05bb |
| RED-DB-02 | DDL、号段、自增以 project.yaml 的 database.sqlReadme 为准，不在规范里复制第二份。 | 298d6e436c9bf71212fabcabc5622e977de6691b68f12ac691a319c0fa38410c |
| RED-DB-03 | 新表名按段数切：一段时模块与业务同名、类名为该段 Pascal；二段时模块为第一段、业务与类名为第二段；三段及以上仍是一段模块、一段或两段业务、再加至少一段实体。存量表不改名。建表后允许人工覆盖 moduleName / businessName / className，由人指定、工具不猜；覆盖不算违规。拆分与正例见 project.yaml 的 database.sqlReadme。 | a024a7580dfd0dc8890c4ac8196865c9b62b40ee4d62a1999f0eefaeb90942a8 |
| RED-EXC-01 | Service 失败抛 ServiceException(ErrorCode)；服务器失败抛 ServerException(ErrorCode)。不抛裸 RuntimeException。 | 8700ac9a721aa35da826ae0ac704b70424dcaeb25ddc68a19f10e2be5d08cd28 |
| RED-RET-01 | 接口返回 CommonResult<T>；分页返回 CommonResult<PageResult<T>>。 | a080d4f3afc4fe40bd2abe55d02ff017b99a7d6c95df4884695425c28782bb2c |
| RED-ERR-01 | 新业务错误码的第二段取 ServiceErrorCodeRange 已登记区间的下一号。占用一段时，同一次变更只在该类追加下一区间注释。红线、细则和 openspec/config.yaml 不写当前下一号。定义在该模块自己的 ErrorCodeConstants。第三段在该模块内按业务划分。菜单、字典和 job 仍用 project.yaml 的 database.sqlReadme 的 nextModuleBase。 | 37f38e1a52a8e68e25b83ac92dd087083fc227735db88a3798426f51bacfd5b6 |
| RED-SEC-01 | 管理端权限使用既有 @PreAuthorize("@ss.hasPermission(...)")。 | 4d6f3ab68c836404e1a9b3588b79bf842304231b1bd471b0e0bf267aab16a4e7 |
| RED-SEC-02 | 不在业务代码里关闭 XSS、加密、Actuator 或 Druid 防护来绕过问题。是否在生产开启见 f-boot-java 的 NOTE-SEC-PROD-01（非强制），不设红线。 | 6a37735278c55615484c9eb23dd4f0bef40aa1bc7a9f3340f0bdb73da0a22899 |
| RED-LOG-01 | 使用 SLF4J。生产代码不用 System.out.println。 | ecf35162f1fb9c38589dbc04b513d8ece059a7f606a26a5efd9aa3c403b3c258 |
| RED-GIT-01 | 格式化只处理本次改动文本。新开发的 import 要格式化。上游文件不重排、不删除原有 import。 | 31b27a7c3f7ddb68dda8056c8131e2e3436701a21f1167a6e95fdc37cb1e3c56 |
| RED-GIT-02 | 祖先仓非合并提交使用 project.yaml 的 git.commit.ancestorScope 作为 scope，形式为 type(scope): 中文摘要；合并提交除外，保留 git 默认信息。未点名不 push。 | af05447a4faa017948df9905cc7270b138c65928d7e214515dc1673f1cddb0a6 |
| RED-TEST-01 | 开发分支和 project.yaml 的 git.branches.development 不写测试源码。测试只写匹配 git.branches.featureTest 的分支。生成器工具（*Reactor、*ReactorMain）不是测试用例，可在开发分支修改，但不得新增 *Test.java。 | 5b750b2453611d54f651b7fb7d6e125f6cc4f6cc014b1429e111ec6313116911 |
| RED-CODEGEN-01 | 基础 CRUD 类只用 f-base-codegen-mcp 生成，生成后按 f-boot-java 的「生成后 8 项核对」节人工核对。 | f16c2826e8e1856b948b6c6e979ca595f3901c52f3dfaaeae926b6766f2ef4fe |
| RED-FE-01 | 前端只改 project.yaml 的 repositories.frontend.path。未点名不改 project.yaml 的 repositories.reference.path。 | c75a795eab61a9c8f3adae2429624410959c64e7700d9789884f7de4a4cf1883 |
| RED-FE-02 | 页面使用 vue3 现有 Element Plus 与仓内自定义组件。业务页由菜单 component 挂载。列表页查询区用 SearchForm，页面级操作放表格上方靠右。 | e22147b7927c6db171de92444d4d6e43fc6880eb78df2238636fea063075e794 |
| RED-READ-01 | 见「协作关系」。写 Spec、计划或改代码前先读完本文件红线和对应细则。声明句下列出读过的文件和规则编号，否则视为没有阅读。 | d06d84a1bb0c57f6cab0b99996efebf29f8eb25cb249cade0af28078bed12e92 |
| RED-SPEC-01 | 没有可观察行为变化时不发明 OpenSpec 需求，用 skip_specs: true。 | e12a95eceb9bfd21e5dbd0c31bf5d488d923b34493f54981eb73f575928f1e3b |
