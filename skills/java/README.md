# Java

Spring Boot、Fan 后端与 Java 重构

> 本目录由同步脚本从 `.agents/skills` 全量生成，请勿手改。简介与详细说明由 AI 基于各 skill 的 `SKILL.md` 生成。

## 总览

| Skill 名称 | 路径 | 简介 | skills.sh | GitHub |
| --- | --- | --- | --- | --- |
| `f-base-codegen-mcp` | `skills/java/f-base-codegen-mcp/` | 远程 MCP 把库表生成 Fan boot/vue3 基础 CRUD，字典中文名必填，菜单与字典种子按 SQL 规范与号段落盘。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-base-codegen-mcp/SKILL.md) |
| `f-boot-backend` | `skills/java/f-boot-backend/` | fan-base 派生项目的 Java 后端细则，含租户上下文、异步传租与出站客户端掩码，一律以 f-boot profile 为准不猜默认值。 | 暂无 | [本仓库](../../.agents/skills/f-boot-backend/SKILL.md) |
| `f-java-springboot` | `skills/java/f-java-springboot/` | Fan 后端 Spring Boot 硬性约定：MyBatis-Plus、Lombok 日志与仓库外本地配置。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-java-springboot/SKILL.md) |
| `f-springboot-native` | `skills/java/f-springboot-native/` | Spring Boot 应用 GraalVM Native Image 落地指南。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-springboot-native/SKILL.md) |
| `f-yudao-boot-mini-graalvm` | `skills/java/f-yudao-boot-mini-graalvm/` | 芋道 boot-mini 场景下的 GraalVM 原生构建经验。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-yudao-boot-mini-graalvm/SKILL.md) |
| `graal` | `skills/java/graal/` | GraalVM / Native Image 基础概念与构建工具说明。 | 暂无 | [本仓库](../../.agents/skills/graal/SKILL.md) |
| `java-add-graalvm-native-image-support` | `skills/java/java-add-graalvm-native-image-support/` | 为 Java 项目补齐 GraalVM Native Image 支持的操作技能。 | 暂无 | [本仓库](../../.agents/skills/java-add-graalvm-native-image-support/SKILL.md) |
| `java-refactoring-extract-method` | `skills/java/java-refactoring-extract-method/` | 按范例在 Java 中安全实施 Extract Method，理清意图与类型边界。 | [skills.sh](https://skills.sh/github/awesome-copilot/java-refactoring-extract-method) | [GitHub](https://github.com/github/awesome-copilot/blob/main/skills/java-refactoring-extract-method/SKILL.md) |
| `java-springboot` | `skills/java/java-springboot/` | Spring Boot 应用通用最佳实践：结构、注入、配置、数据访问与测试。 | [skills.sh](https://skills.sh/github/awesome-copilot/java-springboot) | [GitHub](https://github.com/github/awesome-copilot/blob/main/skills/java-springboot/SKILL.md) |

## 详细介绍

### `f-base-codegen-mcp`

**路径**：`skills/java/f-base-codegen-mcp/`

#### 核心能力

用 14 个 Streamable HTTP 工具串行完成列表、详情、导入、更新、建表、改表与 bundle；十二份列结论先写 .tmp，再一次性 codegen_update。字典 creates[].name 必填 2–8 个汉字且不能等于 dictType，写入 system_dict_type.name，并同步 vue3 dict.ts 的 DICT_TYPE 中文注释，新成员不加尾逗号。菜单与字典 INSERT 的 creator/updater 固定 '1'，增量按表包 BEGIN/COMMIT 事务，记录段顺序为字典类型→字典数据→菜单；新父菜单 sort 取号段起点除以 100。本页菜单名 2–6 个汉字且不带「管理」，按钮名保持模板原文；同父级同 path 跳过整组菜单，同父级同名但 path 不同则停止。默认 frontType=20；manifest 非 20 时只跳过 ZIP 前端，后端、SQL 与 dict.ts 仍写。frontendDictFlavor 必填且必须是 vue3。vben 已停止维护，写入分支保留但不再调用。MCP 侧已落地：application.yaml 默认 front-type: 20 → CodegenProperties → 导入/建表预览；CodegenMenuPlanBuilder 本页名不再加「管理」，按钮仍是类注释加操作。dry-run 也会校验全部 creates[] 的 name（含已存在、将被跳过的字典类型），不再只校验待新建项。

#### 适用场景

用于把数据库表生成 boot/vue3 基础 CRUD；导入后定稿列注释、字典、查询、列表、表单、列宽与菜单；给新模块登记号段与错误码区间；二次生成后核对字典注解、列宽、菜单名是否被生成器默认值冲掉；同 businessName 已有另一 className 的前端 index 时避免误盖；以及用户显式传 frontType=40 的兼容场景。

#### 主要覆盖内容

十二份结论与 prompts.md 列宽定稿、字典 bind/create/none 与 .tmp 结论文件、单表/树表/主子表判定、三字段切段与人工覆盖、register_module 号段登记、apply_bundle 按基线/当前文件/新结果三方合并、菜单种子与字典 SQL 及按表事务与号段取号排序、同父级同 path 跳过与同名异 path 停止、前端字典两种形态（vben dict-enum.ts 保留但停用、vue3 dict.ts 生效）、manifest 非 20 只跳前端、frontendFormatCommand 落盘前格式化、152 项脚本单测 + 1 项 MCP 源码检查（需 MCP_WS）覆盖。

#### 注意事项

每列都要给出字典结论：绑定、新建或不绑，不按列名猜。仅用 Streamable HTTP /mcp。未登记的模块先跑 register_module。用户没点名时三字段不偏离 SQL README 切段；不说树表或主子表就用 templateType=1。缺一份结论、漏列或出现「其余不要」立即停止。不展示的列 colWidth 传 null。.tmp 结论与基线不提交；不删表、不写密钥。frontendDictFlavor 必填 vue3；vbenRoot 仍是 vue3 工程根的字段名；vben 模板保留但不维护。codegen/sql/sql.vm 的参考 SQL 本页菜单仍拼「管理」（5 处），技能只读 menu.plan.json，以菜单计划为准；该缺口已记入 GAPS，本轮不改模板。CLI 必须配置 sqlRulesPath，未配置时拒绝落盘；函数级 sort=10 与全局最大编号回退只用于直接调用与单测。

### `f-boot-backend`

**路径**：`skills/java/f-boot-backend/`

#### 核心能力

在存在 `.fan-skills/f-boot/profile.yaml` 时约束模块依赖、租户、REST、数据库、错误码与安全等后端红线，并从 profile 读取包名、目录与 SQL 指针；租户按 STD-TENANT-02 取上下文（请求线程外通常为空，用 getRequiredTenantId 失败即停），切换只用 TenantUtils.execute，事件/消息体带 tenantId，新增 Job 用 @TenantJob；出站 Spring HTTP Interface 由 STD-REST-02 要求每个 *Api 用 @RestLogMask 覆盖凭证与个人信息，STD-REST-03 要求走工厂一行创建、禁止自行挂 Fastjson 转换器以免掩码失效。

#### 适用场景

派生仓后端开发、改模块或落库设计，且工作区已有 f-boot profile 时使用。

#### 主要覆盖内容

profile 先决与缺键即停、模块/依赖/framework 红线、STD-TENANT-02 的正例反例与检查、RED-TENANT-05/06/07、SmsCodeDO 的 @TenantIgnore 存量例外、STD-REST-01/02/03 的包结构、接口级掩码与工厂定制入口及升级前老仓判定、DB/异常返回约定、错误码活号取自 ServiceErrorCodeRange、codegen 与阅读红线。

#### 注意事项

无 profile 立即停止。租户列默认值以 paths.sqlReadme 为准，GLOBAL_TENANT_ID（0）只用于平台共享行。错误码第二段只看 ServiceErrorCodeRange 下一号。不关闭既有安全防护，基础 CRUD 只用 f-base-codegen-mcp。出站日志默认打开，新增或改动 *Api 字段后按 STD-REST-02 复查掩码，漏配即泄露凭证；本仓 starter 若无 framework.rest.core.log.RestLogMask，先按 RED-FW-01 取授权再升级。

### `f-java-springboot`

**路径**：`skills/java/f-java-springboot/`

#### 核心能力

在通用 Spring Boot 实践上强制三项：数据层用 MyBatis-Plus（LambdaQueryWrapper、单表优先、少 XML）；日志用 Lombok `@Slf4j`；开发配置写仓库外并启动加载，禁止改 Git 内配置。

#### 适用场景

编写或修改 Fan 项目后端 Java 代码时启用；与上游 `java-springboot` 冲突时以本 skill 为准。

#### 主要覆盖内容

按领域分包、构造器注入、Mapper/`BaseMapper`、仓库外 application-local 加载方式、Maven/Gradle 与相关 starter 选择。

#### 注意事项

常规 CRUD 不要引入 JPA。勿把个人路径或密钥写进仓库内 yml。新增配置前先确认项目是否已有 `.fan-local-config` 约定。

### `f-springboot-native`

**路径**：`skills/java/f-springboot-native/`

#### 核心能力

覆盖原生配置、RuntimeHints、审计与排障，帮助可启动原生镜像。并给出可执行的步骤与约束说明。

#### 适用场景

要把 Boot 服务打成 native 或排查原生启动失败时使用。也可在用户明确点名该技能时启用。

#### 主要覆盖内容

覆盖 native-config、hints 与 troubleshooting 参考。

#### 注意事项

先保证 JVM 模式测试通过，再迭代原生可达性元数据。与用户显式指令冲突时以用户指令为准。

### `f-yudao-boot-mini-graalvm`

**路径**：`skills/java/f-yudao-boot-mini-graalvm/`

#### 核心能力

针对 yudao-boot-mini 结构给出 native 构建与验证步骤。并给出可执行的步骤与约束说明。

#### 适用场景

在 fan 演示或 boot-mini 派生项目启用原生镜像时使用。也可在用户明确点名该技能时启用。

#### 主要覆盖内容

覆盖与该模板相关的构建注意点与验证。细节以仓库内 SKILL.md 与引用文档为准。

#### 注意事项

模板版本变化时先核对依赖与提示配置是否仍适用。与用户显式指令冲突时以用户指令为准。

### `graal`

**路径**：`skills/java/graal/`

#### 核心能力

介绍 native-image、可达性元数据与常见构建问题定位。并给出可执行的步骤与约束说明。

#### 适用场景

需要理解或配置 GraalVM 原生编译链路时使用。也可在用户明确点名该技能时启用。

#### 主要覆盖内容

覆盖 build tools、reachability metadata 与排障文档。

#### 注意事项

与具体框架技能（如 f-springboot-native）配合效果更好。与用户显式指令冲突时以用户指令为准。

### `java-add-graalvm-native-image-support`

**路径**：`skills/java/java-add-graalvm-native-image-support/`

#### 核心能力

指导添加插件/配置并验证原生构建是否可重复成功。并给出可执行的步骤与约束说明。并给出可执行的步骤与约束说明。

#### 适用场景

现有 Java 工程首次引入 native image 时使用。也可在用户明确点名该技能时启用。

#### 主要覆盖内容

覆盖支持项添加顺序与基本验证。细节以仓库内 SKILL.md 与引用文档为准。细节以仓库内 SKILL.md 与引用文档为准。

#### 注意事项

引入后需在 CI 或本地跑通至少一次 native 构建。与用户显式指令冲突时以用户指令为准。

### `java-refactoring-extract-method`

**路径**：`skills/java/java-refactoring-extract-method/`

#### 核心能力

以专家重构视角演示如何把长方法拆成意图清晰的小方法，包括空值/非法 ID 校验抽取、命名改进与保持行为等价。

#### 适用场景

Java 方法过长、条件嵌套或重复逻辑需要提取方法，且希望对照前后示例做等价重构时使用。

#### 主要覆盖内容

多组 before/after 示例，强调可读命名、早期返回与类型封装（如用领域 ID 代替原始 int）。

#### 注意事项

示例是模式启发而非可粘贴业务代码。重构后应保持对外行为与测试通过，避免借机改需求。

### `java-springboot`

**路径**：`skills/java/java-springboot/`

#### 核心能力

指导用 starter 与按领域分包搭建项目，构造器注入、外部化配置与 Profiles、类型安全 `@ConfigurationProperties`、持久化与测试等惯用做法。

#### 适用场景

编写或评审通用 Spring Boot 应用、引入标准分层与配置管理、尚无 Fan 特殊约束时使用。

#### 主要覆盖内容

Maven/Gradle、组件注解、配置与密钥、常见 starter 选型及质量实践概要。

#### 注意事项

Fan 仓库优先遵循 `f-java-springboot`（MyBatis-Plus 与仓库外配置）。本 skill 偏通用 JPA/配置习惯，冲突时以项目定制 skill 为准。
