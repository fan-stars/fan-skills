# Java

Spring Boot、Fan 后端与 Java 重构

> 本目录由同步脚本从 `.agents/skills` 全量生成，请勿手改。简介与详细说明由 AI 基于各 skill 的 `SKILL.md` 生成。

## 总览

| Skill 名称 | 路径 | 简介 | skills.sh | GitHub |
| --- | --- | --- | --- | --- |
| `f-base-codegen-mcp` | `skills/java/f-base-codegen-mcp/` | 远程 MCP 把库表生成 Fan boot/vue3 基础 CRUD，字典中文名必填，菜单与字典种子按 SQL 规范与号段落盘。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-base-codegen-mcp/SKILL.md) |
| `f-boot-java` | `skills/java/f-boot-java/` | Java 后端怎么改。持有模块、Web、数据、租户、错误码、安全规则和 Boot CRUD 入口。 | 暂无 | [本仓库](../../.agents/skills/f-boot-java/SKILL.md) |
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

通过 Streamable HTTP MCP 完成表与列配置，再落盘 boot/vue3 CRUD。将服务端逻辑路径映射到项目配置，过滤 worktree 和产物目录。关闭导出时同步移除生成的导入、导出与批量删除功能；前缀映射或关闭导出遇到三方合并冲突时先停止。生成前后只读核对本地表、字典和菜单。

#### 适用场景

用于把数据库表生成 boot/vue3 基础 CRUD；导入后定稿列注释、字典、查询、列表、表单、列宽与菜单；给新模块登记号段与错误码区间；二次生成后核对字典注解、列宽、菜单名是否被生成器默认值冲掉；同 businessName 已有另一 className 的前端 index 时避免误盖；以及用户显式传 frontType=40 的兼容场景。

#### 主要覆盖内容

覆盖列结论、字典绑定与种子、表名分段、模块登记、模板路径映射、Controller 类注释和示例、Vue3 导入导出开关、基线与冲突检查。菜单核对包含按钮权限和父级，生成前后报告表、字典和菜单的缺失项。

#### 注意事项

每列都要给出字典结论：绑定、新建或不绑，不按列名猜。仅用 Streamable HTTP /mcp。未登记的模块先跑 register_module。用户没点名时三字段不偏离 SQL README 切段；不说树表或主子表就用 templateType=1。缺一份结论、漏列或出现「其余不要」立即停止。不展示的列 colWidth 传 null。.tmp 结论与基线不提交；不删表、不写密钥。frontendDictFlavor 必填 vue3；vbenRoot 仍是 vue3 工程根的字段名；vben 模板保留但不维护。codegen/sql/sql.vm 的参考 SQL 本页菜单仍拼「管理」（5 处），技能只读 menu.plan.json，以菜单计划为准；该缺口已记入 GAPS，本轮不改模板。CLI 必须配置 sqlRulesPath，未配置时拒绝落盘；函数级 sort=10 与全局最大编号回退只用于直接调用与单测。十二步各交一个新的子智能体。查询方式和显示类型附上查询结论，显示类型再附上字典结论，列宽附上列表结论。同一次回复含两个或更多步骤标题就停止，不调用 codegen_update。

### `f-boot-java`

**路径**：`skills/java/f-boot-java/`

#### 核心能力

读取项目事实后约束模块依赖、分层和基础 CRUD。出站使用 Spring HTTP Interface、具名请求和响应，按工厂配置选择注解并保护敏感字段。失败计数采用固定窗口时，首次自增与过期时间由 Redis 原子设置。

#### 适用场景

派生仓改 Java 模块、接口、表或错误码，且工作区已有 project.yaml 时使用。

#### 主要覆盖内容

覆盖模块、依赖、framework、REST、租户、数据库、异常、返回值、错误码和日志。真实联调说明先登记恢复义务，并用有界轮询等待状态稳定。

#### 注意事项

缺键即停。不关闭既有安全防护。未经同意不改 framework 子图。不把版本号写进技能正文。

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
