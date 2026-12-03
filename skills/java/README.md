# Java

Spring Boot、Fan 后端与 Java 重构

> 本目录由同步脚本从 `.agents/skills` 全量生成，请勿手改。简介与详细说明由 AI 基于各 skill 的 `SKILL.md` 生成。

## 总览

| Skill 名称 | 路径 | 简介 | skills.sh | GitHub |
| --- | --- | --- | --- | --- |
| `f-base-codegen-mcp` | `skills/java/f-base-codegen-mcp/` | 经远程 Streamable HTTP MCP 把库表生成并落盘到 Fan boot/vben 基础 CRUD，定稿字段、字典与菜单后写模块号段，并按前端形态补字典常量、对齐列表与落盘前格式化。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-base-codegen-mcp/SKILL.md) |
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

先按 prompts.md 写注释、字典、查询、查询方式、显示类型、允许空、列表、插入、编辑、列宽、菜单、排序十二份结论，把菜单、字典与列宽类别写入 .tmp 结论文件后只调用一次 codegen_update；串行使用 codegen_list/detail/import/update/sync/preview/create_table/bundle 等 14 个工具；本地 apply_bundle 按基线、当前文件、新结果三方合并，写字典与枚举、菜单名与按钮名，并按 frontendDictFlavor 把字典常量写进 vben 的 packages/constants/src/dict-enum.ts 模块分组或 vue3 的 src/utils/dict.ts 的 DICT_TYPE 枚举，再做 {@link}、DictFormat 与列对齐后处理（vue3 列表按列宽类别写 header-align="center" 与 align，编号/状态/时间居中、文本左对齐，无 prop 列不动）；字典 creates[].values[].value 允许空串，label 与 constant 仍必填，含空串的字典走 String 枚举；跨模块只读白名单 dictBindWhitelist（每项必须 referenceOnly: true）只放行 bind，不要求 enums 对照表，只写本模块 DictTypeConstants、不写对方 {@link}；落盘前对解压副本跑 frontendFormatCommand（默认 pnpm exec prettier --write），需要 vbenRoot/node_modules，缺失或失败只告警跳过，--dry-run 也执行，基线保存格式化后文本；目标 views/.../index.vue 或 api/.../index.ts 已属另一个 className 时整次落盘停止（退出码 3），确认覆盖才加 --force；新模块用 register_module.py 把号段登记进 SQL README 与 ServiceErrorCodeRange。落盘前格式化命令若未自带 --config/-c，且 vbenRoot 下 frontendPrettierConfig（默认 prettier.config.js）存在，则追加其绝对路径；缺失仅告警、命令失败时 warning 带命令与退出码；写 vben dict-enum 分组条目不再加尾逗号。

#### 适用场景

需要把数据库表生成 Fan 后端与 Vben 前端基础 CRUD，或在导入后定稿列注释、字典（含空串取值与跨模块只读绑定）、查询、列表、表单、列宽与菜单时使用；也用于为新业务模块登记号段与错误码区间，或二次生成后核对字典注解、列宽、菜单名有没有被生成器默认值冲掉；同 businessName 下已有另一 className 的前端 index 时避免误盖；管理端为 vue3（frontType=20）时同样适用，按配置写 DICT_TYPE 枚举并按列宽类别对齐列表，落盘前统一格式化。

#### 主要覆盖内容

十二份结论与 prompts.md 列宽定稿、字典 bind/create/none 决策与 .tmp 结论文件、单表与树表/主子表判定、三字段切段核对、register_module 的号段与错误码登记（默认 dry-run、输出 diff）、字段判断停止与常见失败、14 个远程工具、apply_bundle 三方合并与基线状态、前端 index 归属 className 冲突检测、字典与枚举 SQL 及 enums 映射、菜单图标与按钮名、错误码合并与构建报告、两种前端字典形态（vben dict-enum.ts 分组与 vue3 DICT_TYPE 枚举，含末位成员补逗号、保留行内注释、重复键跳过、缺枚举报错）、空串字典值与 String 枚举、dictBindWhitelist 只读绑定与 enums 豁免、vue3 列宽类别对齐、落盘前 frontendFormatCommand 格式化及其跳过条件。frontendFormatCommand/frontendPrettierConfig 的追加、缺失与失败分支单测，vue3 字典枚举键尾逗号回归。

#### 注意事项

每列都要给出字典结论：绑定已有字典、新建字典或不绑；不按列名语义猜绑定关系。仅用 Streamable HTTP `/mcp`，禁用旧工具名与本地/SSE。配置 sqlRulesPath 时模块必须已登记，未登记先用 register_module 登记，脚本不绑定分支名；用户没有点名时三字段不得偏离 SQL README；没说树表或主子表时 templateType=1；缺一份、漏一列或出现「其余不要」即停止；不展示的列传 null；.tmp 结论与基线不提交；不删表不写密钥。frontendDictFlavor 缺省按 frontType 推导（20→vue3，其余 vben），frontendDictFile 覆盖字典文件路径且两种形态都生效；vue3 形态下 DICT_TYPE 键追加到枚举末尾。同 businessName 前端 index 归属冲突时改业务名或显式 --force。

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
