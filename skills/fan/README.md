# Fan 自研

Fan 团队自行编写、非来自公开开源项目的 skills

> 本目录由同步脚本从 `.agents/skills` 全量生成，请勿手改。简介与详细说明由 AI 基于各 skill 的 `SKILL.md` 生成。

## 总览

| Skill 名称 | 路径 | 简介 | skills.sh | GitHub |
| --- | --- | --- | --- | --- |
| `f-antd-spacing-layout-governance` | `skills/fan/f-antd-spacing-layout-governance/` | Ant Design 项目间距与跨页布局契约治理。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-antd-spacing-layout-governance/SKILL.md) |
| `f-base-codegen-mcp` | `skills/fan/f-base-codegen-mcp/` | 远程 MCP 把库表生成 Fan boot/vue3 基础 CRUD，字典中文名必填，菜单与字典种子按 SQL 规范与号段落盘。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-base-codegen-mcp/SKILL.md) |
| `f-base-project-initializer` | `skills/fan/f-base-project-initializer/` | 从固定 fan-base / fan-base-vben 模板克隆并重命名，生成可运行的 Fan 全栈新项目。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-base-project-initializer/SKILL.md) |
| `f-base-project-initializer-cn` | `skills/fan/f-base-project-initializer-cn/` | 中文指引：从固定 fan-base / fan-base-vben 模板初始化并重命名 Fan 全栈项目。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-base-project-initializer-cn/SKILL.md) |
| `f-boot-agents` | `skills/fan/f-boot-agents/` | 维护 yudao 与 fan 共用的 AGENTS 红线、通用章节，并补齐 OpenSpec boot 事实。 | 暂无 | [本仓库](../../.agents/skills/f-boot-agents/SKILL.md) |
| `f-boot-backend` | `skills/fan/f-boot-backend/` | fan-base 派生项目的 Java 后端细则，含租户上下文、异步传租与出站客户端掩码，一律以 f-boot profile 为准不猜默认值。 | 暂无 | [本仓库](../../.agents/skills/f-boot-backend/SKILL.md) |
| `f-boot-init` | `skills/fan/f-boot-init/` | 从 fan-base 与 fan-base-vue3 固定模板，在空工作区初始化可验证的 Fan 新项目。 | 暂无 | [本仓库](../../.agents/skills/f-boot-init/SKILL.md) |
| `f-boot-vue3` | `skills/fan/f-boot-vue3/` | fan-base 派生项目的 Vue3 前端细则，含租户标识读写约定，目录与版本以 f-boot profile 为准。 | 暂无 | [本仓库](../../.agents/skills/f-boot-vue3/SKILL.md) |
| `f-boot-workflow` | `skills/fan/f-boot-workflow/` | fan-base 派生项目的分支、提交、格式化与 codegen 核对细则。 | 暂无 | [本仓库](../../.agents/skills/f-boot-workflow/SKILL.md) |
| `f-enterprise-source-reverse-engineering` | `skills/fan/f-enterprise-source-reverse-engineering/` | 面向双 PHP 遗留系统的项目强隔离、增量证据索引、可恢复运行与失败关闭质量门禁技能。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-enterprise-source-reverse-engineering/SKILL.md) |
| `f-git-origin-doc` | `skills/fan/f-git-origin-doc/` | 读旧机器块与本机盘点合并后覆盖写回工作区 .git-origin/README.md。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-git-origin-doc/SKILL.md) |
| `f-git-origin-pull` | `skills/fan/f-git-origin-pull/` | 按 .git-origin 机器块 clone 或 fetch 独立仓，不合并不切换分支。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-git-origin-pull/SKILL.md) |
| `f-java-springboot` | `skills/fan/f-java-springboot/` | Fan 后端 Spring Boot 硬性约定：MyBatis-Plus、Lombok 日志与仓库外本地配置。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-java-springboot/SKILL.md) |
| `f-project-runtime-manager` | `skills/fan/f-project-runtime-manager/` | 按探测结果为 Java/Spring Boot 与 React/Next/Vue/Nuxt 等 Node 应用生成可移植启停脚本。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-project-runtime-manager/SKILL.md) |
| `f-site-rewrite-implement` | `skills/fan/f-site-rewrite-implement/` | 按既有脚手架推进站点重写实现与对照。。用于目录浏览与选型。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-site-rewrite-implement/SKILL.md) |
| `f-site-rewrite-init` | `skills/fan/f-site-rewrite-init/` | 站点重写项目的脚手架与索引初始化。。用于目录浏览与选型。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-site-rewrite-init/SKILL.md) |
| `f-springboot-native` | `skills/fan/f-springboot-native/` | Spring Boot 应用 GraalVM Native Image 落地指南。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-springboot-native/SKILL.md) |
| `f-workspace-checkout` | `skills/fan/f-workspace-checkout/` | 按统一红线判定祖仓与子仓的检出、分支、提交范围与子仓 worktree。 | 暂无 | [本仓库](../../.agents/skills/f-workspace-checkout/SKILL.md) |
| `f-yudao-boot-mini-graalvm` | `skills/fan/f-yudao-boot-mini-graalvm/` | 芋道 boot-mini 场景下的 GraalVM 原生构建经验。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-yudao-boot-mini-graalvm/SKILL.md) |
| `f-yudao-mcp-upgrade` | `skills/fan/f-yudao-mcp-upgrade/` | 把已升好的 origin/master 合入 Fan MCP 线 release/mcp/master，按阶段解冲突、过门禁并回填升级台账。 | 暂无 | [本仓库](../../.agents/skills/f-yudao-mcp-upgrade/SKILL.md) |
| `f-yudao-upstream-upgrade` | `skills/fan/f-yudao-upstream-upgrade/` | 把 Fan master 线的 yudao-boot-mini 与 yudao-ui-admin-vue3 升到上游新版本，按白名单裁剪、过五道门，再补一轮 fan SQL 跟随并生成升级台账。 | 暂无 | [本仓库](../../.agents/skills/f-yudao-upstream-upgrade/SKILL.md) |
| `f-zjmf-addon-plugin` | `skills/fan/f-zjmf-addon-plugin/` | 魔方云/ZJMF 插件后台开发约定与约束。。用于目录浏览与选型。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-zjmf-addon-plugin/SKILL.md) |

## 详细介绍

### `f-antd-spacing-layout-governance`

**路径**：`skills/fan/f-antd-spacing-layout-governance/`

#### 核心能力

提供审计规则、迁移策略、扫描脚本与容器模板，统一间距语义。并给出可执行的步骤与约束说明。

#### 适用场景

Ant Design 6 项目出现间距混乱、迁移或 PR 审计时使用。也可在用户明确点名该技能时启用。

#### 主要覆盖内容

覆盖 token 规则、gap/margin、响应式与页面契约。细节以仓库内 SKILL.md 与引用文档为准。

#### 注意事项

先定布局契约再改组件，避免只调像素不改结构。与用户显式指令冲突时以用户指令为准。

### `f-base-codegen-mcp`

**路径**：`skills/fan/f-base-codegen-mcp/`

#### 核心能力

用 14 个 Streamable HTTP 工具串行完成列表、详情、导入、更新、建表、改表与 bundle；十二份列结论先写 .tmp，再一次性 codegen_update。字典 creates[].name 必填 2–8 个汉字且不能等于 dictType，写入 system_dict_type.name，并同步 vue3 dict.ts 的 DICT_TYPE 中文注释，新成员不加尾逗号。菜单与字典 INSERT 的 creator/updater 固定 '1'，增量按表包 BEGIN/COMMIT 事务，记录段顺序为字典类型→字典数据→菜单；新父菜单 sort 取号段起点除以 100。本页菜单名 2–6 个汉字且不带「管理」，按钮名保持模板原文；同父级同 path 跳过整组菜单，同父级同名但 path 不同则停止。默认 frontType=20；manifest 非 20 时只跳过 ZIP 前端，后端、SQL 与 dict.ts 仍写。frontendDictFlavor 必填且必须是 vue3。vben 已停止维护，写入分支保留但不再调用。MCP 侧已落地：application.yaml 默认 front-type: 20 → CodegenProperties → 导入/建表预览；CodegenMenuPlanBuilder 本页名不再加「管理」，按钮仍是类注释加操作。dry-run 也会校验全部 creates[] 的 name（含已存在、将被跳过的字典类型），不再只校验待新建项。

#### 适用场景

用于把数据库表生成 boot/vue3 基础 CRUD；导入后定稿列注释、字典、查询、列表、表单、列宽与菜单；给新模块登记号段与错误码区间；二次生成后核对字典注解、列宽、菜单名是否被生成器默认值冲掉；同 businessName 已有另一 className 的前端 index 时避免误盖；以及用户显式传 frontType=40 的兼容场景。

#### 主要覆盖内容

十二份结论与 prompts.md 列宽定稿、字典 bind/create/none 与 .tmp 结论文件、单表/树表/主子表判定、三字段切段与人工覆盖、register_module 号段登记、apply_bundle 按基线/当前文件/新结果三方合并、菜单种子与字典 SQL 及按表事务与号段取号排序、同父级同 path 跳过与同名异 path 停止、前端字典两种形态（vben dict-enum.ts 保留但停用、vue3 dict.ts 生效）、manifest 非 20 只跳前端、frontendFormatCommand 落盘前格式化、152 项脚本单测 + 1 项 MCP 源码检查（需 MCP_WS）覆盖。

#### 注意事项

每列都要给出字典结论：绑定、新建或不绑，不按列名猜。仅用 Streamable HTTP /mcp。未登记的模块先跑 register_module。用户没点名时三字段不偏离 SQL README 切段；不说树表或主子表就用 templateType=1。缺一份结论、漏列或出现「其余不要」立即停止。不展示的列 colWidth 传 null。.tmp 结论与基线不提交；不删表、不写密钥。frontendDictFlavor 必填 vue3；vbenRoot 仍是 vue3 工程根的字段名；vben 模板保留但不维护。codegen/sql/sql.vm 的参考 SQL 本页菜单仍拼「管理」（5 处），技能只读 menu.plan.json，以菜单计划为准；该缺口已记入 GAPS，本轮不改模板。CLI 必须配置 sqlRulesPath，未配置时拒绝落盘；函数级 sort=10 与全局最大编号回退只用于直接调用与单测。

### `f-base-project-initializer`

**路径**：`skills/fan/f-base-project-initializer/`

#### 核心能力

从固定 Gitee 模板克隆后端与 Vben 前端，重命名目录与标识，迁移配置，再调用 `$f-project-runtime-manager` 在 `scripts/runtime/<os>/` 生成启停脚本，并可用 `$create-agentsmd` 写根目录 AGENTS.md。

#### 适用场景

用户要从 fan-base / fan-base-vben 快速搭一套可运行 Fan 全栈新项目，并顺带生成根目录启停脚本与 AGENTS.md 时使用。

#### 主要覆盖内容

模板克隆与重命名、Maven/包标识迁移、数据库与配置安全边界、`scripts/runtime/<os>/` 运行脚本与外置 config、根 AGENTS.md、启动校验与交付检查。

#### 注意事项

目标目录非空禁止覆盖。未提供目标远程时不得推送。运行覆盖只写 `scripts/runtime/<os>/config/`，不改项目既有配置文件。英文版与中文版流程一致，按对话语言选用。

### `f-base-project-initializer-cn`

**路径**：`skills/fan/f-base-project-initializer-cn/`

#### 核心能力

以中文步骤从固定 Gitee 模板克隆并重命名 Fan 全栈项目，迁移配置后调用 `$f-project-runtime-manager` 生成 `scripts/runtime/<os>/` 启停脚本，并可生成根目录 AGENTS.md。

#### 适用场景

中文对话中要从 fan-base / fan-base-vben 初始化 Fan 全栈项目，并需要统一运行脚本与根目录说明文档时使用。

#### 主要覆盖内容

中文流程说明、模板克隆与重命名、配置迁移、runtime 脚本与外置 config、根 AGENTS.md、启动验证与交付检查；与英文版同源。

#### 注意事项

与英文版 `f-base-project-initializer` 同源，按用户语言二选一，勿同时执行。非空目标目录不得覆盖；无用户远程时不推送。运行参数只写 `scripts/runtime/<os>/config/`。

### `f-boot-agents`

**路径**：`skills/fan/f-boot-agents/`

#### 核心能力

按 dialect 与 categories 提供 init 片段渲染、向已有 AGENTS.md 追加缺失 RED-* 的 sync，以及向已有 openspec/config.yaml 追加 boot 事实；init 不写 AGENTS.md，骨架先由 f-workspace-checkout 写出，片段只插入骨架缺少的章节；分支段与骨架写明 feature/X 可回并 devLine、test 线不回 devLine；租户红线含 RED-TENANT-05/06/07：租户列默认值以 profile 的 paths.sqlReadme 为准、异步/消息/任务入口显式传租户、无 tenant_id 的新表必须 @TenantIgnore 并写明平台域；正文放在 references，由脚本输出分段结果供调用方合成。

#### 适用场景

初始化 AGENTS 片段、补齐缺失红线，或在已有 OpenSpec 配置上追加 boot 事实时使用；目标 AGENTS.md 没有 RED-CO-01 时先跑 f-workspace-checkout。

#### 主要覆盖内容

dialect/categories/mode 参数校验、init 分段 stdout 与「只插缺失章节」约定、sync 追加 RED-*、RED-TENANT-05/06/07 及指纹、openspec 片段写出、缺配置退出 2 且不创建、版本写入协作关系声明。

#### 注意事项

本技能不写 AGENTS.md 骨架，也不写 RED-CO-01 至 RED-CO-05；目标缺 RED-CO-01 即停并要求先跑 f-workspace-checkout。调用方不得用 16 节顺序覆盖已有骨架。categories 为空即停；openspec 模式配置不存在时退出 2、不创建。检出与祖仓提交范围以 f-workspace-checkout 为准。OpenSpec 正文要 MUST/SHALL；Superpowers 与红线冲突时听红线。

### `f-boot-backend`

**路径**：`skills/fan/f-boot-backend/`

#### 核心能力

在存在 `.fan-skills/f-boot/profile.yaml` 时约束模块依赖、租户、REST、数据库、错误码与安全等后端红线，并从 profile 读取包名、目录与 SQL 指针；租户按 STD-TENANT-02 取上下文（请求线程外通常为空，用 getRequiredTenantId 失败即停），切换只用 TenantUtils.execute，事件/消息体带 tenantId，新增 Job 用 @TenantJob；出站 Spring HTTP Interface 由 STD-REST-02 要求每个 *Api 用 @RestLogMask 覆盖凭证与个人信息，STD-REST-03 要求走工厂一行创建、禁止自行挂 Fastjson 转换器以免掩码失效。

#### 适用场景

派生仓后端开发、改模块或落库设计，且工作区已有 f-boot profile 时使用。

#### 主要覆盖内容

profile 先决与缺键即停、模块/依赖/framework 红线、STD-TENANT-02 的正例反例与检查、RED-TENANT-05/06/07、SmsCodeDO 的 @TenantIgnore 存量例外、STD-REST-01/02/03 的包结构、接口级掩码与工厂定制入口及升级前老仓判定、DB/异常返回约定、错误码活号取自 ServiceErrorCodeRange、codegen 与阅读红线。

#### 注意事项

无 profile 立即停止。租户列默认值以 paths.sqlReadme 为准，GLOBAL_TENANT_ID（0）只用于平台共享行。错误码第二段只看 ServiceErrorCodeRange 下一号。不关闭既有安全防护，基础 CRUD 只用 f-base-codegen-mcp。出站日志默认打开，新增或改动 *Api 字段后按 STD-REST-02 复查掩码，漏配即泄露凭证；本仓 starter 若无 framework.rest.core.log.RestLogMask，先按 RED-FW-01 取授权再升级。

### `f-boot-init`

**路径**：`skills/fan/f-boot-init/`

#### 核心能力

克隆并改名后端与 Vue3 前端模板，完成身份迁移与构建，调用运行时脚本技能，先由 f-workspace-checkout 写出 AGENTS/OpenSpec 骨架，再按骨架节追加 boot 内容并写入 f-boot profile，在工作区根 .gitignore 忽略两个子仓，再做启停与接口界面验证。

#### 适用场景

用户要按 fan-base / fan-base-vue3 拉起新 Fan 项目，且未点名旧版 f-base-project-initializer 或 vben 流程时使用。

#### 主要覆盖内容

空目录确认、模板拉取与 origin 改名、工作区根 .gitignore 与四层忽略验证、Maven/包与库名迁移、后端 package 与前端 build:prod、运行时脚本、f-workspace-checkout 骨架与 boot 片段、f-boot profile、start-all 与三步接口及可选界面验证、十项完成报告。

#### 注意事项

目标非空即停。阶段 2 全部改名完成后写根 .gitignore；符号链接、非普通文件、只读、硬链接数 > 1 停机。不改旧初始化技能，不调 create-agentsmd，不克隆 vben。未授权不建库、不推送。端口只写运行时 env；骨架目录改为 .fan-skills/f-boot。检出与分支口径以 f-workspace-checkout 为准；profile 的 merges 采用 feature/X 可回并 devLine、test 线不回 devLine。

### `f-boot-vue3`

**路径**：`skills/fan/f-boot-vue3/`

#### 核心能力

约束前端改动范围、Element Plus 组件与 SearchForm 列表约定、API 目录与分页字段，以及 catalog 版本来源；租户按 STD-FE-09 只用 @/utils/auth 的 getTenantId/setTenantId/getVisitTenantId/setVisitTenantId，上传等绕过 axios 拦截器的请求自己设 tenant-id 头；测试只写测试分支。

#### 适用场景

派生仓前端页面或 API 开发，且工作区已有 f-boot profile 时使用。

#### 主要覆盖内容

profile 先决、RED-FE 与测试红线、STD-FE-09 租户正反例与检查条目、RED-TENANT-05/06/07 的前端口径、catalog 版本栈、src/api 与 axios 约定、pageNo/pageSize 分页、示例与检查条目。

#### 注意事项

无 profile 立即停止。VITE_APP_TENANT_ENABLE 控制登录页租户选择与顶栏切换，为假时不渲染入口；禁止直接读写 localStorage 的 tenantId。未点名不改 referenceRoot。版本号不写死在技能正文，一律读 catalog 文件。

### `f-boot-workflow`

**路径**：`skills/fan/f-boot-workflow/`

#### 核心能力

按 f-boot profile 执行任务工作树（仅子仓根下 .worktrees/<分支名>，祖仓不建检出、不切分支）、分支拓扑（feature/X 可回并 devLine，test 线不回 devLine）、非合并提交前缀、改动范围格式化（Eclipse JDT/impsort）、租户 DO 基线（有 tenant_id 继承 TenantBaseDO，无 tenant_id 的新表必须 @TenantIgnore）以及基础 CRUD 生成后的 8 项核对。

#### 适用场景

派生仓需要 format-changed、提交规范、分支选择或 codegen 后核对，且已有 f-boot profile 时使用。

#### 主要覆盖内容

profile 先决、子仓 worktree 位置与忽略检查、GIT/TEST/CODEGEN/DB 红线、租户 DO 与租户列默认值口径、RED-TENANT-05/06/07 指纹、分支占位符与合并方向（feature/X 可回并 devLine、test 线不回 devLine）、提交模板与合并例外、格式化脚本与 fixtures、task-worktree 范围脚本、codegen 核对清单。

#### 注意事项

无 profile 立即停止。合并提交不套前缀模板。格式化只动本次改动文本；未点名不 push。检出与祖仓提交范围以 f-workspace-checkout 为准，祖仓不建 worktree。租户列默认值以 profile 的 paths.sqlReadme 为准，无 tenant_id 的新表 DO 必须 @TenantIgnore 并写明平台域。OpenSpec 正文要 MUST/SHALL；Superpowers 与红线冲突时听红线。

### `f-enterprise-source-reverse-engineering`

**路径**：`skills/fan/f-enterprise-source-reverse-engineering/`

#### 核心能力

按 Project 绑定不同源码根并构建源码、符号和业务三层持久索引；通过完整限定参数类型、调用可达性与已知表关联生成结构事实，把 Service、Repository、Model、Request 等名称信号限制为候选；支持工作区内的外部权威 SQL 快照、带审核人和时间戳的负向证据安全写入、可信快照、失败阶段续跑、补证后独立终结，以及文件归属、方法调用者和业务规则关联接口与表查询。

#### 适用场景

适用于初始化或刷新两套大型 PHP 项目工作区、引用源码根外的权威数据库 dump、逐模块增量逆向、从失败阶段继续分析、为 PARTIAL 运行补齐人工证据后安全终结、查询文件归属或方法调用者、追踪规则关联接口与表、传播并复核过期证据、审计模块完成度，或依据已批准的双项目事实设计可追溯 Java 目标系统。

#### 主要覆盖内容

覆盖 A/B 根目录和事实读取隔离、源码与解析结果增量缓存、外部 SQL 的工作区边界及真实文件哈希行号校验、解析器版本失效、多模块追加归属及显式角色替换、路由到 Controller、验证、Service、持久化、事务和副作用的接口证据链、PRESENT 与 UNRESOLVED 及经审核的 NOT_APPLICABLE、STALE 传播、门禁候选与最终提交分离、完整自动管线及门禁尝试记录、JSON Schema 和十八项门禁。

#### 注意事项

核心脚本仅依赖 Python 标准库并兼容 Windows 与 Linux，Schema 和平台格式测试需安装测试依赖。外部 SQL 必须位于分析工作区内，不能用范围标记绕过文件存在、SHA-256、扩展名和行号检查；源码可信快照也不豁免这些检查。独立门禁只产生候选结果，补证后必须使用同一运行 ID 的 --finalize 完成最终提交。PHP 解析仍是保守候选解析，动态调用、复杂语法、非 HTTP 入口及是否真正不适用仍需人工补证。

### `f-git-origin-doc`

**路径**：`skills/fan/f-git-origin-doc/`

#### 核心能力

扫描独立 Git 工作树与符号链接（排除 vendor、node_modules 等依赖嵌套），解析祖先仓与 gitlink，把路径一律相对化到工作区根，按「读旧→合并→写回」保留跨机器条目，远程按名并集并上报冲突，输出 YAML 机器块与人读短文。

#### 适用场景

需要生成或刷新工作区仓库来源文档、盘点独立仓与软连接边界、独立子仓或远程变更后跨机器刷新 .git-origin 时使用；按文档拉取子仓请改用 f-git-origin-pull。

#### 主要覆盖内容

机器块解析与 version 校验、依赖嵌套排除、软连接相对 target 与 outside_ancestor、祖先相对路径与 has_gitlink、kept_absent 保留与删除闸门、remote_conflict 与 symlink_conflict 上报、人读模板与推送镜像约定；字段细节以 reference.md 为准。

#### 注意事项

无删除指令时不得因本机缺失缩小清单，默认保留并报告 kept_absent；机器块与人读部分禁止绝对路径；version≠1 或无法解析时停止写回。默认不改根 .gitignore、不记 commit hash、不自动提交；禁止以全局技能拷贝为编辑真相源。

### `f-git-origin-pull`

**路径**：`skills/fan/f-git-origin-pull/`

#### 核心能力

解析机器块并按精确匹配确定目标子集，目录缺失则克隆并补齐其余远程，已有工作树则逐个补 remote 并 fetch，远程名存在但 URL 不同时停止等待确认，软连接只汇报不创建。

#### 适用场景

在新机器上按已有文档恢复工作区子仓、或同步子仓远程时使用；用户点名时仅按 path 或 purpose 全等纳入目标，点名无精确匹配则报告未匹配而不猜测 clone。

#### 主要覆盖内容

机器块解析与 version 校验、selected 与 not_in_scope 区分、clone 的远程选择与补齐、已有工作树的逐远程处理、绝对 ancestor.path 不阻断拉取、软连接与 outside_ancestor 汇报，规则见 GORI-C-011 至 C-014。

#### 注意事项

只允许 fetch、clone、remote add 与确认后的 set-url；禁止 merge、rebase、pull 与按文档执行 checkout，也不创建或修改软连接。URL 冲突立即停止该仓等待用户确认；重新生成清单请用 f-git-origin-doc。

### `f-java-springboot`

**路径**：`skills/fan/f-java-springboot/`

#### 核心能力

在通用 Spring Boot 实践上强制三项：数据层用 MyBatis-Plus（LambdaQueryWrapper、单表优先、少 XML）；日志用 Lombok `@Slf4j`；开发配置写仓库外并启动加载，禁止改 Git 内配置。

#### 适用场景

编写或修改 Fan 项目后端 Java 代码时启用；与上游 `java-springboot` 冲突时以本 skill 为准。

#### 主要覆盖内容

按领域分包、构造器注入、Mapper/`BaseMapper`、仓库外 application-local 加载方式、Maven/Gradle 与相关 starter 选择。

#### 注意事项

常规 CRUD 不要引入 JPA。勿把个人路径或密钥写进仓库内 yml。新增配置前先确认项目是否已有 `.fan-local-config` 约定。

### `f-project-runtime-manager`

**路径**：`skills/fan/f-project-runtime-manager/`

#### 核心能力

先探测工作区候选运行根与唯一主入口，再在 scripts/runtime/<os>/ 生成 start/stop/restart/status（多入口另有 *-all）；外置 config/*.env.example；按 PID、命令行与工作目录核对后停进程。进程库含 macos、linux 的 bash 与 windows 的 PowerShell 5.1，默认只生成当前系统。

#### 适用场景

用户要求项目启动脚本、本地前后端进程管理，或提到 spring.application.name、scripts/runtime、macos、linux、windows 时使用，覆盖单模块与多模块仓库。

#### 主要覆盖内容

候选根判定、Java 与 Node 主入口及脚本基名、run 与 jar 命令、PID 停止算法、gitignore 规则、再次生成时的差异确认。细节见 reference.md、examples.md，以及 templates 下 macos、linux、windows 三份进程库。

#### 注意事项

不改项目既有配置与源文件；主入口不明确时只列候选并等待。禁止 killall、pkill、taskkill /IM java 和按进程名模糊匹配。已有脚本不一致时先展示 diff，真实 .env 永不覆盖。三份进程库必须原样复制。Fan 本地自建 skill。

### `f-site-rewrite-implement`

**路径**：`skills/fan/f-site-rewrite-implement/`

#### 核心能力

用观察记录与匹配量规驱动模块级重写，保持可追溯。并给出可执行的步骤与约束说明。并给出可执行的步骤与约束说明。

#### 适用场景

init 完成后逐模块迁移页面/数据时使用。也可在用户明确点名该技能时启用。也可在用户明确点名该技能时启用。

#### 主要覆盖内容

覆盖 observation、match rubric 与实现节奏。细节以仓库内 SKILL.md 与引用文档为准。

#### 注意事项

对照未记录清楚时不要宣称模块完成。与用户显式指令冲突时以用户指令为准。与用户显式指令冲突时以用户指令为准。

### `f-site-rewrite-init`

**路径**：`skills/fan/f-site-rewrite-init/`

#### 核心能力

生成观察/对照/配置骨架，建立可续写的重写工作区。并给出可执行的步骤与约束说明。

#### 适用场景

开始从旧站到新站的系统重写时使用。也可在用户明确点名该技能时启用。也可在用户明确点名该技能时启用。

#### 主要覆盖内容

覆盖配置模板、indexes 与 secrets 示例。细节以仓库内 SKILL.md 与引用文档为准。

#### 注意事项

先 init 再 implement；密钥只用本地 secrets，勿提交。与用户显式指令冲突时以用户指令为准。

### `f-springboot-native`

**路径**：`skills/fan/f-springboot-native/`

#### 核心能力

覆盖原生配置、RuntimeHints、审计与排障，帮助可启动原生镜像。并给出可执行的步骤与约束说明。

#### 适用场景

要把 Boot 服务打成 native 或排查原生启动失败时使用。也可在用户明确点名该技能时启用。

#### 主要覆盖内容

覆盖 native-config、hints 与 troubleshooting 参考。

#### 注意事项

先保证 JVM 模式测试通过，再迭代原生可达性元数据。与用户显式指令冲突时以用户指令为准。

### `f-workspace-checkout`

**路径**：`skills/fan/f-workspace-checkout/`

#### 核心能力

先分辨当前目录属于祖仓还是某个子仓，再按 RED-CO-01 至 RED-CO-05 决定在主检出改动还是从子仓开发线建 .worktrees/<分支名>；检查 .worktrees/ 是否已忽略、提交只暂存本会话改过的路径、暂存越界即撤出并停；并给出 AGENTS.md 与 openspec/config.yaml 的完整骨架模板。

#### 适用场景

工作区需要判断该在祖仓还是子仓改动、要建子仓 worktree、要补 AGENTS/OpenSpec 检出骨架，或不确定当前目录属于哪一层仓库时使用。

#### 主要覆盖内容

祖仓/子仓归属判断五步、RED-CO-01 至 RED-CO-05、暂存范围核对、开发线与分支名来源（工作区文档优先，其次 profile 的 devLine/featurePattern/testBranchPattern）、测试线缺失即停、.worktrees/ 忽略检查与嵌套目录、模板两处红线同步。

#### 注意事项

与 superpowers-using-git-worktrees 或 f-boot-workflow 的目录默认冲突时以本技能为准；祖仓不建 worktree、不切分支。不调用 f-boot-agents，不读 dialects.yaml；没有 profile 时仍补检出节。忽略行单独提交且未点名不 push。

### `f-yudao-boot-mini-graalvm`

**路径**：`skills/fan/f-yudao-boot-mini-graalvm/`

#### 核心能力

针对 yudao-boot-mini 结构给出 native 构建与验证步骤。并给出可执行的步骤与约束说明。

#### 适用场景

在 fan 演示或 boot-mini 派生项目启用原生镜像时使用。也可在用户明确点名该技能时启用。

#### 主要覆盖内容

覆盖与该模板相关的构建注意点与验证。细节以仓库内 SKILL.md 与引用文档为准。

#### 注意事项

模板版本变化时先核对依赖与提示配置是否仍适用。与用户显式指令冲突时以用户指令为准。

### `f-yudao-mcp-upgrade`

**路径**：`skills/fan/f-yudao-mcp-upgrade/`

#### 核心能力

首步四项确认与硬前置后按阶段推进：preflight.sh 预检 tip/version、preview-merge.sh 预演、backup 后 merge --no-commit 合入并按 MCP 保留优先解冲突、双改复核、中间门通过后提交 1（保留 git 默认合并信息）再可选提交 2 做 codegen 白名单合成、总门禁与 record-release.sh 回填台账，授权后才按 lease 推送；附带 keep/codegen/gates/pitfalls 参考与夹具回归。codegen 不变量扩到 I-11…I-14（DO 导入去重标志、api list 过滤与空值后缀、表单 datetime），门禁新增 1c golden-preview GR1 与 9 golden-e2e GG1，并要求 git、rg、jq 在 PATH 上。

#### 适用场景

用户明确要求升级 MCP 线、把 master 合入 release/mcp/master，或对 yudao-boot-mini / yudao-ui-admin-vue3 的 MCP 分支跟版时使用。不用于 master 线升级（用 f-yudao-upstream-upgrade），也不用于 fan-base。

#### 主要覆盖内容

四项确认与 preflight 硬前置、九个阶段停止条件、冲突判定优先级（MCP 保留 > master 逻辑依赖 > 文案可弃）、双提交形态与 first-parent 计数、codegen 白名单合成可跳过记台账、总门禁与回滚摘要、pitfalls 自更新与 install.sh 双副本同步、fixture-checks/fixture-gates。I-11/I-11b/I-12/I-13/I-14 五项文件计数与阈值、门禁 1b/1c/9 的判读口径、负例夹具断言失败点必须是 I-01 而不是缺键或缺工具。

#### 注意事项

缺确认或硬前置不符绝不开始；默认只本地提交，推送须授权且 lease 与 left-right 计数为 0 0。framework 语义取舍先拿 RED-FW-01。技能只装在 ~/.cursor/skills 与 ~/.agents/skills，不放工作区 docs/skills/；改 SKILL/pitfalls 后重跑夹具并 install.sh。台账由 record-release.sh 生成，不手写主流程。缺确认或硬前置不符绝不开始；本机默认无 rg，先装 ripgrep 或加进 PATH，否则不变量与夹具直接 FAIL；升级技能不进 git，~/.agents/skills 为 SSOT，改完需同步 ~/.cursor/skills 同名路径并 diff 确认，~/.codex/skills 副本也要跟上。

### `f-yudao-upstream-upgrade`

**路径**：`skills/fan/f-yudao-upstream-upgrade/`

#### 核心能力

首步四个确认定界后按九个阶段推进：preflight.sh 预检环境、preview-merge.sh 预演并给出裁剪前冲突数、prepare-merge.sh 先建 backup/<时间戳>-pre-upgrade 再合并并按 manifest 的 deletePaths 裁剪、逐条解冲突（framework 只解 hunk 不整目录 checkout）、阶段 5 用 comm -12 找双方都改过的文件再逐文件复核、五道门（check-trim.sh 13 项静态 + 编译 + 前端构建 + smoke-api.sh 9 项 + ui-smoke.py）、单提交且 --first-parent 计数符合本轮形态、record-release.sh 按模板生成 vYYYY.MM.md 台账、最后按 lease 推送。merge 提交后、阶段 8 回填前再走「fan SQL 跟随」：sql-diff.py 生成报告与 baseline、人工确认块与决策块、执行 sql-gate.sh（含 --check-do 的 DO 列校验、parent_chain 校验与邮件接口冒烟）、单独提交 fan SQL；另带 tests/ 夹具回归流程。

#### 适用场景

用户明确要求把 master 线升级到上游 vYYYY.MM、合并上游 yudao 或同步新版本时使用；也用于排查裁剪漏删、冲突遗漏、fan SQL 报告缺确认、do_check 失败、SQL 门 BLOCKED、夹具回归失败与推送 lease 不符。不适用于 MCP 线 release/mcp/*，也不适用于 fan-base 模板仓。

#### 主要覆盖内容

workspace manifest 与 deletePaths 唯一来源、清单外 DU 的三条处理分支、冲突优先级（裁剪 > 本仓自有 > 上游逻辑 > 文案）、踩坑清单（staged 文件删除、ConfigApi 保留实现、自动合并双写、rename 冲突、单提交校验、Node engines、验证码、lease 推送、台账命名等）、阶段 5 双改清单、五道门与失败/BLOCKED 判定；fan SQL 门覆盖报告结构前置（确认块完整、编号覆盖决策与 baseline、baseline 四列且编号唯一、人读表编号等于决策 TSV、do_check 允许 PASS/MANUAL）、临时库 schema/种子/QRTZ/drop/编码、邮件接口三项冒烟、no_diff 历史回填例外、parent_chain 同名不同父与循环超 20 层校验；另含 tests/fixture-checks.sh 34/34、fixture-gates.sh 与 sql 系列夹具。

#### 注意事项

首步四个确认缺一不开始；默认只在本地提交，推送须用户授权并用 --force-with-lease，origin/master tip 与阶段 0 记录不一致就停。framework 冲突只解 hunk，语义取舍先拿 RED-FW-01 同意。口令只从 SMOKE_PASSWORD 读，验证码临时关闭且不入库。SQL 门独立于五道门：MYSQL_PWD 必需，缺 SMOKE_PASSWORD 且未显式 --skip-mail 判 BLOCKED，--skip-mail 只用于夹具场景；SQL 报告未确认、编号不一致或 do_check 为 FAIL 即停，不要在报告或脚本里改口径。改 SKILL/pitfalls 后必须重跑夹具并执行 scripts/install.sh 同步两份安装副本；台账由 record-release.sh 生成，不手写。

### `f-zjmf-addon-plugin`

**路径**：`skills/fan/f-zjmf-addon-plugin/`

#### 核心能力

沉淀插件页面对齐、测试站操作与 Ant Design/Layui 边界等团队规则。

#### 适用场景

在 fan-zjmf 插件目录开发后台页或联调测试站时使用。也可在用户明确点名该技能时启用。

#### 主要覆盖内容

覆盖插件约束、UI 边界与常见操作注意点。细节以仓库内 SKILL.md 与引用文档为准。

#### 注意事项

仍用 Layui 的旧插件不要强行改成 Ant Design。与用户显式指令冲突时以用户指令为准。
