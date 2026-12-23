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
| `f-boot-core` | `skills/fan/f-boot-core/` | 读取 Boot 项目事实的入口。check-project 会确认 sqlReadme 与 catalogFile 在工作区或对应子仓内是真实文件，并拒绝逃出工作区的符号链接。 | 暂无 | [本仓库](../../.agents/skills/f-boot-core/SKILL.md) |
| `f-boot-format` | `skills/fan/f-boot-format/` | 判断哪些文本能检查、怎样写回，只操作授权文件和本次改动区间。 | 暂无 | [本仓库](../../.agents/skills/f-boot-format/SKILL.md) |
| `f-boot-frontend-init` | `skills/fan/f-boot-frontend-init/` | 当前 Boot 工作区要新增或接入用户端，或要按用户原文生成该前端红线时使用。 | 暂无 | [本仓库](../../.agents/skills/f-boot-frontend-init/SKILL.md) |
| `f-boot-git` | `skills/fan/f-boot-git/` | 判断本项目允许哪个分支做什么，解释角色、分支公式、测试线和合并政策。 | 暂无 | [本仓库](../../.agents/skills/f-boot-git/SKILL.md) |
| `f-boot-init` | `skills/fan/f-boot-init/` | 从 fan-base 与 fan-base-vue3 初始化新 Fan 项目；确认目标远程名、写出原始模板、按运行前复查清单核验脚本，阶段 7 启动由进程库解析 JDK、Maven 与声明版本的 pnpm，登录成功不跑分类器，结束时按 RED-CO-04 报告脏工作树与测试线并询问提交。 | 暂无 | [本仓库](../../.agents/skills/f-boot-init/SKILL.md) |
| `f-boot-java` | `skills/fan/f-boot-java/` | Java 后端怎么改。持有模块、Web、数据、租户、错误码、安全规则和 Boot CRUD 入口。 | 暂无 | [本仓库](../../.agents/skills/f-boot-java/SKILL.md) |
| `f-boot-rules` | `skills/fan/f-boot-rules/` | 组装 Boot 规则与 OpenSpec 事实片段；boundaries.md 保留 ${os} 占位槽，write_openspec 只读结构校验，共享纯函数供骨架写前校验复用。 | 暂无 | [本仓库](../../.agents/skills/f-boot-rules/SKILL.md) |
| `f-boot-spec` | `skills/fan/f-boot-spec/` | 把项目要求用于提案、设计和任务。中文是设计与计划正文的语言。 | 暂无 | [本仓库](../../.agents/skills/f-boot-spec/SKILL.md) |
| `f-boot-vue3` | `skills/fan/f-boot-vue3/` | fan-base 派生项目的 Vue3 前端细则，含租户标识读写约定，目录与版本以 project.yaml 为准。 | 暂无 | [本仓库](../../.agents/skills/f-boot-vue3/SKILL.md) |
| `f-enterprise-source-reverse-engineering` | `skills/fan/f-enterprise-source-reverse-engineering/` | 面向双 PHP 遗留系统的项目强隔离、增量证据索引、可恢复运行与失败关闭质量门禁技能。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-enterprise-source-reverse-engineering/SKILL.md) |
| `f-git-origin-doc` | `skills/fan/f-git-origin-doc/` | 读旧机器块与本机盘点合并后覆盖写回工作区 .fan-skills/f-git-origin-doc/README.md。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-git-origin-doc/SKILL.md) |
| `f-git-origin-pull` | `skills/fan/f-git-origin-pull/` | 按 .fan-skills/f-git-origin-doc 机器块 clone 或 fetch 独立仓，不合并不切换分支。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-git-origin-pull/SKILL.md) |
| `f-java-springboot` | `skills/fan/f-java-springboot/` | Fan 后端 Spring Boot 硬性约定：MyBatis-Plus、Lombok 日志与仓库外本地配置。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-java-springboot/SKILL.md) |
| `f-project-runtime-manager` | `skills/fan/f-project-runtime-manager/` | 按探测结果为 Java/Spring Boot 与 Node 应用生成可移植启停脚本；启动时由进程库解析 JDK、Maven 与声明版本的 pnpm，运行时导出端口与空 FAN_DB_PASSWORD，默认拒绝端口冲突，ALLOW_KILL_PORT 仅在当前应用 env 字面为 1 时清理外来 PID，生成前复查先静态项再空跑 status。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-project-runtime-manager/SKILL.md) |
| `f-site-rewrite-implement` | `skills/fan/f-site-rewrite-implement/` | 按既有脚手架推进站点重写实现与对照。。用于目录浏览与选型。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-site-rewrite-implement/SKILL.md) |
| `f-site-rewrite-init` | `skills/fan/f-site-rewrite-init/` | 站点重写项目的脚手架与索引初始化。。用于目录浏览与选型。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-site-rewrite-init/SKILL.md) |
| `f-springboot-native` | `skills/fan/f-springboot-native/` | Spring Boot 应用 GraalVM Native Image 落地指南。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-springboot-native/SKILL.md) |
| `f-workspace-git` | `skills/fan/f-workspace-git/` | 判断操作落在哪个 Git 仓和检出，策略、授权与现场快照一致后才写 Git；新增 write_templates.py 只写出缺失的原始模板。 | 暂无 | [本仓库](../../.agents/skills/f-workspace-git/SKILL.md) |
| `f-workspace-rules` | `skills/fan/f-workspace-rules/` | 解析技能 requires 闭包并说明工作区规范组合；为 Boot 模板确定性渲染骨架，保留 ${os} 槽位与启动说明，并校验路径与合并已有自定义内容。 | 暂无 | [本仓库](../../.agents/skills/f-workspace-rules/SKILL.md) |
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

每列都要给出字典结论：绑定、新建或不绑，不按列名猜。仅用 Streamable HTTP /mcp。未登记的模块先跑 register_module。用户没点名时三字段不偏离 SQL README 切段；不说树表或主子表就用 templateType=1。缺一份结论、漏列或出现「其余不要」立即停止。不展示的列 colWidth 传 null。.tmp 结论与基线不提交；不删表、不写密钥。frontendDictFlavor 必填 vue3；vbenRoot 仍是 vue3 工程根的字段名；vben 模板保留但不维护。codegen/sql/sql.vm 的参考 SQL 本页菜单仍拼「管理」（5 处），技能只读 menu.plan.json，以菜单计划为准；该缺口已记入 GAPS，本轮不改模板。CLI 必须配置 sqlRulesPath，未配置时拒绝落盘；函数级 sort=10 与全局最大编号回退只用于直接调用与单测。十二步各交一个新的子智能体。查询方式和显示类型附上查询结论，显示类型再附上字典结论，列宽附上列表结论。同一次回复含两个或更多步骤标题就停止，不调用 codegen_update。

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

### `f-boot-core`

**路径**：`skills/fan/f-boot-core/`

#### 核心能力

依赖只写在各入口 frontmatter 的 requires。运行前解析传递闭包。缺少依赖、未知技能、循环或版本不兼容时，不可拆分的写动作停止。项目事实只读 project.yaml。database.sqlReadme 与 frontend.catalogFile 先相对工作区根、再相对对应子仓根解析。Git 写入交给 f-workspace-git，顺序是策略、授权、现场复核。

#### 适用场景

Boot 技能要读项目事实、解析依赖闭包、核对指针文件是否存在，或在没有结构化策略时拒绝 Git 写入时使用。

#### 主要覆盖内容

覆盖 requires 闭包、写动作停止条件、指针文件查找，以及 decision=deny 与 reason_code=missing_policy_decision。只读诊断可以继续。工作区根没有同名文件不算缺失。

#### 注意事项

本入口不加载 Java 或 Vue 规则正文。项目事实只读 project.yaml，未解决问题只读 known-issues.md。没有结构化策略决策时不改 Git。写代码、写计划或写回文件之前读 references/behavior.md。字段细节以 references 与 scripts 为准。指针文件两处都找不到时报 POINTER_MISSING。单元测试自带 fixtures/project.yaml，不读写外部演示工作区。

### `f-boot-format`

**路径**：`skills/fan/f-boot-format/`

#### 核心能力

项目事实由 f-boot-core 读取。写回前由 f-workspace-git 核对实际仓根与本次范围。格式化只处理本次改动文本；新开发的 import 要格式化，上游文件不重排、不删除原有 import。

#### 适用场景

需要检查或写回本次改动的格式与 import 排序，且已经得到仓根与路径授权时使用。

#### 主要覆盖内容

覆盖 RED-GIT-01、格式化引擎和改动区间过滤。规则和引擎都在本入口，不留在旧的 workflow 目录。

#### 注意事项

IDE 只用于查看，不写回仓库。不在这里切分支。没有 project.yaml 或缺少 repositories.backend.path 就停止，不猜目录。

### `f-boot-frontend-init`

**路径**：`skills/fan/f-boot-frontend-init/`

#### 核心能力

经 f-boot-core 读取规范化后的 frontends：第一项是合成管理端，其后是用户端。缺 id、framework 或 path 时停下询问，不猜。按 references/generate.md 取得只含项目红线与共用候选的结果，每条出处只能是用户原话或项目字段名。父智能体把项目红线写入与 project.yaml 同目录的 frontends/<id>.md；共用候选列出后，用户留下的才写入框架技能；通过 check-project.py 的用户端条目才写入 project.yaml 的 frontends。

#### 适用场景

工作区已有 project.yaml，需要登记用户端，或要把这次说出的前端约束分成只属于该项目的红线与可复用的框架候选时使用。

#### 主要覆盖内容

覆盖规范化 frontends 的读取、缺字段追问、项目红线与共用候选的划分、frontends/<id>.md 的写入条件，以及校验通过后写入 project.yaml。子智能体不写文件、不建库、不改分支、不提交。

#### 注意事项

没有 project.yaml 或解析失败就停。没有项目红线时不建空文件。未确认前不改框架技能里已有的共用红线。框架技能尚不存在时只建立不含红线的骨架。校验失败则不写 project.yaml。

### `f-boot-git`

**路径**：`skills/fan/f-boot-git/`

#### 核心能力

项目事实由 f-boot-core 读取 project.yaml。写操作必须经过结构化决策和 f-workspace-git。完成时运行任务点名的命令，文档用 Git 还原，子仓注释单独提交，不产生运行时数据变更。

#### 适用场景

派生仓要选择分支、判断合并方向、区分开发线与测试线，或写祖先仓提交说明，且工作区已有 project.yaml 时使用。

#### 主要覆盖内容

覆盖 RED-GIT-02、RED-TEST-01、分支占位符和提交前缀。测试只写匹配测试分支模式的分支。

#### 注意事项

没有 project.yaml 即停，合并提交保留 git 默认信息。未点名不 push。不在这里切分支。

### `f-boot-init`

**路径**：`skills/fan/f-boot-init/`

#### 核心能力

写动作开始前解析 requires 闭包，ok 不为真则停止。阶段 1 收取项目名后、clone 前弹出选择框询问端口清理与是否允许建库，并收取 MySQL/Redis Docker 目录。clone 并改名后端与 Vue3 前端模板，按需为后端、前端写独立目标 origin 并完成身份迁移；目标仓库名用 target_repo_name.py 解析，后端与 PROJECT_NAME、前端与 FRONTEND_DIR 不一致时在 git remote add origin 前弹框确认，选仍使用则只添加 origin，不设置 tracking、不 fetch、不 merge、不 push。阶段 4 前按 Maven 将使用的 JDK 核对 java.version，搜索范围含 $HOME/devenvi；只要声明 packageManager，即使 engines.node 为空也核验 pnpm，不一致时询问 corepack，同意后禁止 corepack enable，用 --pnpm 重跑预检。engines.node 非空时先做隔离预检，通过后用同一已验证 pnpm 安装与 build:prod，报告记录 pnpm 版本与来源（packageManager、PATH 或 corepack 核验后的已验证路径）。阶段 5 调用 f-project-runtime-manager 生成运行时后，按该技能 reference.md 的 ## 7. 生成前复查 核对脚本：静态项全部通过后再空跑每个 *-status，失败停在阶段 5，不写后续真实 env。随后调用 resolve_mysql.py：没给 Docker 目录时查找宿主机 MySQL 与 Docker MySQL，Docker 发布端口不算宿主机服务，同时存在时禁止静默挑选；用户选定宿主机后带 --source host 与 --host-port 重跑，选定无目录 Docker 容器后带 --source docker 与 --container 重跑；compose 未解析的 ${MYSQL_ROOT_PASSWORD}、${MYSQL_ROOT_PASSWORD:-...} 或 $MYSQL_ROOT_PASSWORD 视为没有口令并询问；已确认口令通过 MYSQL_PWD 或 --password-file 重跑，不把口令放到命令行；docker inspect 只用于读取口令，不打印或记录 inspect 环境变量，包括 MYSQL_ROOT_PASSWORD。写入全部 FAN_DB_*，最终口令为空时写空的 FAN_DB_PASSWORD。缺库仅在开场或现场授权后创建并导入 fan-module-system.sql、fan-module-infra.sql、fan-quartz.sql。阶段 6 生成确定性骨架：缺 AGENTS.md 或 openspec/config.yaml 时调用 f-workspace-git/scripts/write_templates.py 写出原始模板，只写缺失文件不覆盖；再走 f-workspace-rules 的 --scaffold --database-name、f-boot-rules 的 sync、write_openspec.py 共享校验、check-project.py 复验与 --scope all 身份扫描。阶段 7 读运行时有效端口，占用时按 ALLOW_KILL_PORT 字面规则清理或询问清理、换端口、停止；用户确认换端口后覆盖写入后端 SERVER_PORT、前端 VITE_PORT，后端换端口同时覆盖 VITE_PROXY_TARGET。start-all 启动时由运行时进程库解析 JDK、Maven 和声明版本的 pnpm：Java 先解析满足 JAVA_REQUIRED 的 JDK，身份数组实际调用 mvn 时再解析 Maven；Node 且包管理器为 pnpm 时按 packageManager 解析声明版本。阶段 7 的 start-all 不得再靠调用方前置已验证 pnpm 目录来通过；node_modules 缺失时的自动 install 与随后启动走同一套解析。初始化不得把本机 pnpm 绝对路径写进提交物。跳过启动验证仍完成阶段 6 与阶段 8。浏览器按默认工具、agent-browser、其他可用工具的备用顺序尝试；登录成功（HTTP 200、code 为 0 且 accessToken 非空）写登录成功且不跑分类器，失败才用 classify_login.py 分类。阶段 8 分别检查前后端仓，不干净时询问现在提交、待后续提交、先看文件清单再决定；现在提交则分仓使用 chore(init): 迁移项目身份，不 push，不把脏工作树写入 known-issues.md；并读取 project.yaml 的 git.branches.testing 报告测试线状态与 RED-CO-04 脏工作树后续处理。

#### 适用场景

用户要按 fan-base 与 fan-base-vue3 模板拉起新的 Fan 全栈项目，或要初始化空的 Boot 工作区，且没有点名 f-base-project-initializer、f-base-project-initializer-cn 或 fan-base-vben 时使用。也用于确认目标远程仓库名不一致、生成并核对运行时脚本清单、启动前查找 MySQL、确认建库与端口、核验 pnpm 声明版本、阶段 7 由运行时进程库解析 JDK、Maven 与声明版本的 pnpm 后再 start-all、跳过验证后仍完成骨架，或询问身份迁移是否提交的场景。

#### 主要覆盖内容

覆盖闭包解析停止、开场两问、Docker 目录收取与 MySQL 查找、选定后 --source/--container 钉住实例、未解析 compose 口令询问、MYSQL_PWD 与 password-file 重跑、模板拉取与 origin 改名、双目标远程与仓库名解析比对及不一致确认、模板写出命令 write_templates.py、工作区根 .gitignore、身份迁移与 check_identity 扫描、JDK 门禁含 $HOME/devenvi、packageManager 核验与 corepack 询问、Node engines 预检、后端 package 与前端 build:prod、运行时脚本与 FAN_DB_*、运行前复查静态项与 *-status 空跑（静态项核对 env.example，不要求真实 env 事先存在）、确认换端口时覆盖 SERVER_PORT、VITE_PORT 与 VITE_PROXY_TARGET、已有库四选项与新库名校验、确定性骨架、start-all 由运行时进程库解析 JDK、Maven 与声明版本的 pnpm、三步接口、浏览器备用顺序、登录成功不跑分类器、身份迁移提交三选项、RED-CO-04 与测试线报告及完成报告。

#### 注意事项

目标非空即停。未授权不建库、不改名、不删库。Docker 输入只接受目录；没给目录时先查找，找不到再询问。Docker 与宿主机同时存在不得静默挑选。选定后必须用 --source host 或 --source docker --container 钉住实例，不能只重跑 --host-port。未解析的 compose 变量不得当成真实口令。已确认口令走 MYSQL_PWD 或 --password-file，不放命令行，不打印 inspect 环境变量。目标远程仓库名用 target_repo_name.py 解析，不一致必须在加 origin 前弹框确认，未答复视为未授权；选仍使用也只加 origin，不 push。新库名必须匹配字母数字下划线，默认 _init 名已存在或非法则重问，导入失败不自动 DROP。空口令必须写成空的 FAN_DB_PASSWORD，不得落到 yaml 缺省。不改仓库 .env 与 application yaml 迁就端口。阶段 5 运行前复查先完成静态项再空跑 *-status，静态项失败停在阶段 5，不继续写真实 env。阶段 5 填空端口时已有非空值不覆盖；用户确认换端口后必须覆盖 SERVER_PORT 或 VITE_PORT，后端换端口同时覆盖代理目标。端口清理默认关闭，不手工杀 PID。阶段 4 的 install 与 build:prod 仍用已验证 pnpm；阶段 7 启动改由进程库解析 JDK、Maven 与声明版本的 pnpm，不得再要求调用方把已验证 pnpm 目录前置到 PATH，也不得把本机 pnpm 绝对路径写进提交物。跳过验证不是失败，阶段 6 与阶段 8 仍要做完。登录成功按 HTTP 200、code 为 0 且 accessToken 非空判定，写登录成功且不跑 classify_login.py；HTTP 200 且 code 为 0 但缺 accessToken 报告缺少 accessToken，也不跑分类器。浏览器按默认工具、agent-browser、其他工具顺序尝试，全部不可用标未执行。身份迁移未提交不写入 known-issues.md；该文件只记录当前未解决且尚无规范覆盖的实施缺口。现在提交只分仓提交，不 push。阶段 8 报告测试线状态：缺键、测试线尚未建立或存在，不创建测试线。Windows PowerShell 模板仅静态核对，未实机运行。

### `f-boot-java`

**路径**：`skills/fan/f-boot-java/`

#### 核心能力

没有 project.yaml 就停止，未解决问题读 known-issues.md。约束新模块只依赖 starter 与 common，出站 HTTP 使用 Spring HTTP Interface，有 tenant_id 的 DO 继承 TenantBaseDO，错误码第二段取 ServiceErrorCodeRange 的下一号。基础 CRUD 只走既有生成入口。

#### 适用场景

派生仓改 Java 模块、接口、表或错误码，且工作区已有 project.yaml 时使用。

#### 主要覆盖内容

覆盖模块、依赖、framework、REST、租户、数据库、异常、返回值、错误码与安全红线。细则在 references，不在本文件展开第二份号段表。

#### 注意事项

缺键即停。不关闭既有安全防护。未经同意不改 framework 子图。不把版本号写进技能正文。

### `f-boot-rules`

**路径**：`skills/fan/f-boot-rules/`

#### 核心能力

持有通用红线、通用章节和 OpenSpec 的 boot 事实片段，正文在 references，第 10 节只在 boundaries.md；boundaries.md 的 scripts/runtime/${os}/ 保留 ${os}，渲染或同步时不替换成当前系统。按 dialect、categories 和 mode 选择 init、sync 或 openspec；init 不写 AGENTS.md，只给出供缺失插入的片段；sync 在骨架合并后只追加缺失的 boot 红线；openspec 在配置已存在时只读校验结构、缺键与残留。共享纯函数 openspec_config.py 同时被 f-workspace-rules 的 --scaffold 在写盘前调用，校验根与 schema/context/rules/operations 及 guidance 的类型和非空约束，并保留基础包、目录名与当前启用模块列表检查。

#### 适用场景

初始化或同步 Boot 项目规则、选择 workspace/backend/admin-vue3 片段，或在已有 openspec 配置上只读校验结构、缺键与残留，以及为骨架渲染结果做写前结构校验时使用；也用于生成保留 ${os} 的边界章节。

#### 主要覆盖内容

覆盖 dialect、categories、mode，以及 references 里的章节、方言、红线和 boundaries.md。boundaries.md 中的 scripts/runtime/${os}/ 与运行覆盖路径保留 ${os} 槽，不渲染为当前系统。RED-CO-01 至 RED-CO-05 不由本技能写入；categories 为空即停。write_openspec 可报告 schema、context、rules、operations、BASE_PACKAGE，以及因正文未出现带标签的目录名或启用模块名而报告的 BACKEND_DIR、FRONTEND_DIR、MODULE_LIST。结构校验覆盖 YAML 解析失败或根非 mapping、空值与错类型、空列表、operations 每项必须非空 mapping、guidance 必须为非空字符串列表。

#### 注意事项

目标 AGENTS.md 没有 RED-CO-01 就停，不调用脚本。不认识的 dialect 或分类停。boundaries.md 保留 ${os}，不替换为当前系统或 <os> 等其它形态。openspec 配置不存在时退出码 2，不创建文件；已存在时只读：结构错误输出 结构错误：路径 并退出 1，仅缺键输出 缺键：名字 并退出 0，全部通过且标准输出唯一一行为 没有缺键 时退出 0。结构错误优先于缺键报告；本校验不代表覆盖 OpenSpec 全部语义检查，开发验收再用真实 openspec doctor 核对规则告警。已有编号正文不同则保留本地。

### `f-boot-spec`

**路径**：`skills/fan/f-boot-spec/`

#### 核心能力

项目事实由 f-boot-core 读取。本入口提供 Boot 专属追溯、决策来源，以及开发与测试分支的计划约束。调用现有 OpenSpec 与 Superpowers 流程，不另建生命周期。

#### 适用场景

写提案、设计、任务或实施计划，且需要中文正文、稳定场景编号和可追溯的决策来源时使用。

#### 主要覆盖内容

覆盖 RED-SPEC-01、skip_specs，以及 OpenSpec 与 Superpowers 同时使用时的分工。不把元数据伪装成 Requirement。

#### 注意事项

没有可观察行为变化时不发明 OpenSpec 需求。不修改工作区骨架。两套技能互不感知，当次用哪一套由用户决定。

### `f-boot-vue3`

**路径**：`skills/fan/f-boot-vue3/`

#### 核心能力

约束前端改动范围、Element Plus 组件与 SearchForm 列表约定、API 目录与分页字段，以及 catalog 版本来源；租户按 STD-FE-09 只用 @/utils/auth 的 getTenantId/setTenantId/getVisitTenantId/setVisitTenantId，上传等绕过 axios 拦截器的请求自己设 tenant-id 头；测试只写测试分支。

#### 适用场景

派生仓前端页面或 API 开发，且工作区已有 project.yaml 时使用。

#### 主要覆盖内容

project.yaml 先决、RED-FE 与测试红线、STD-FE-09 租户正反例与检查条目、RED-TENANT-05/06/07 的前端口径、catalog 版本栈、src/api 与 axios 约定、pageNo/pageSize 分页、示例与检查条目。

#### 注意事项

没有 project.yaml 立即停止，VITE_APP_TENANT_ENABLE 控制登录页租户选择与顶栏切换，为假时不渲染入口；禁止直接读写 localStorage 的 tenantId。未点名不改 reference 目录。版本号不写死在技能正文，一律读 catalog 文件。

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

需要生成或刷新工作区仓库来源文档、盘点独立仓与软连接边界、独立子仓或远程变更后跨机器刷新 .fan-skills/f-git-origin-doc 清单时使用；按文档拉取子仓请改用 f-git-origin-pull。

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

先探测工作区候选运行根与唯一主入口，再在 scripts/runtime/<os>/ 生成 start/stop/restart/status（多入口另有 *-all）；外置 config/*.env.example，含空 PORT_WAIT_SECONDS、ALLOW_KILL_PORT，Java 另含空 SERVER_PORT，Node 另含空 VITE_PORT 与 VITE_PROXY_TARGET。启动时导出非空 SERVER_PORT、VITE_PORT、VITE_PROXY_TARGET；FAN_DB_PASSWORD 值为空时仍导出空字符串，覆盖 yaml 缺省口令。加载 env 之后，runtime_start 由进程库解析工具链：Java 应用先解析满足 JAVA_REQUIRED 的 JDK；身份数组实际调用 mvn 或 mvn.cmd 时再解析 Maven，Gradle 启动不因缺少 Maven 失败；Node 应用且包管理器为 pnpm 时按 packageManager 解析声明版本。解析结果只作用于本次启动进程，不写进提交物或 example。找不到合格工具时启动失败，并说明缺的是 JDK、Maven 还是声明版本的 pnpm。启动时不执行 corepack enable、corepack prepare --activate，也不下载 pnpm。按 PID、命令行与工作目录核对后停本应用进程。macOS/Linux 使用 bash 3.2 进程库，Windows 使用 PowerShell 5.1；端口探测统一区分明确监听 PID、已占用与不可读。macOS 用 lsof 退出状态与输出；Linux 只从 /proc/net/tcp 与 /proc/net/tcp6 的监听 inode 映射 /proc/<pid>/fd 的 socket:[inode]，不解析 ss 自由文本里的进程名或 pid=，映射不完整即失败关闭并保留已映射的已知 PID。默认或开关关闭时也先统一探测，探测不可读、占用无 PID 或开关关闭只报告并失败；ALLOW_KILL_PORT 只从当前应用真实 env 的未注释单行精确值 1 开启，开启后逐个记录并复核命令行与监听关系，仅终止占用该应用端口的外来 PID。确认本应用监听时优先识别已映射的自身 PID，未命中且端口占用或不可读则立即失败。生成后先按 reference.md ## 7. 生成前复查 核对：静态项（目标系统目录、主入口四脚本与汇总脚本、example 键与 change-me、JAVA_HOME= 仅在 JAVA_REQUIRED 非空时出现、进程库与模板逐字节一致、bash -n、Windows PowerShell 5.1 Parser.ParseFile）全部完成后，再逐个空跑 *-status 确认不启动进程。 SKILL.md Step 7 只引用 reference.md 的 ## 7. 生成前复查 共享清单并保留实际校验命令，不复述静态项条目。

#### 适用场景

用户要求项目启动脚本、本地前后端进程管理，或提到 spring.application.name、scripts/runtime、macos、linux、windows 时使用，覆盖单模块、多模块与前后端多个主入口；也用于运行时覆盖后端端口与前端代理目标、空数据库口令必须传到启动进程、启动时由进程库解析 JDK、Maven 与声明版本的 pnpm、端口被外来进程占用并需按应用 env 开关清理可验证归属的外来 PID，或按生成前复查清单先静态核对再空跑 status 的场景。

#### 主要覆盖内容

覆盖候选根判定、Java 与 Node 主入口及脚本基名、run 与 jar 命令、PID 停止算法、gitignore 规则、再次生成差异确认、env example 键收集（含 SERVER_PORT、VITE_PORT、VITE_PROXY_TARGET）、空 FAN_DB_PASSWORD 仍导出，以及 macOS、Linux、Windows 三平台 ALLOW_KILL_PORT 字面读取、端口探测三态、共享探测失败关闭、Linux /proc socket inode 到 /proc/<pid>/fd 的归属映射与已知 PID 保留、confirm_port 自身确认与快速失败、命令行审计、发信号前复核、宽限期后仅对同一 PID 强制停止与停止后复测；还包括 reference.md 的 ## 7. 生成前复查（静态项先于首次 *-status、JAVA_HOME= 仅在 JAVA_REQUIRED 非空时出现、bash -n 与 Parser.ParseFile；核对对象为 config/<app>.env.example，不要求真实 env 事先存在，*-status 经 ensure_env_file 创建真实 env 属正常行为），以及 ## 6.9 启动时解析 JDK、Maven、pnpm（含 $HOME/devenvi、仅在实际调用 mvn 时解析 Maven、按 packageManager 精确匹配声明版本、形式非法则失败、不退回 PATH pnpm、不下载 pnpm）。细节见 reference.md、examples.md 与 templates 下三份进程库。

#### 注意事项

不改项目既有配置与源文件；主入口不明确时只列候选并等待。禁止 killall、pkill、taskkill /IM java 和按进程名模糊匹配。ALLOW_KILL_PORT 默认关闭，不得从 shell 环境继承；缺失、空值、0、change-me、多行或其它值都不开启，后端与前端 env 各自只管自己的端口。空 SERVER_PORT 仍跳过，yaml 或缺省端口保持有效；非空 SERVER_PORT 才覆盖。空 FAN_DB_PASSWORD 必须导出空字符串，Windows PowerShell 5.1 用 Win32 SetEnvironmentVariable 写入空值。无论开关开启还是关闭，端口探测不可读、占用却取不到完整 PID、Linux inode 无法映射到可读 /proc/<pid>/fd 或 fd 不可读都按失败关闭，不当作空闲也不清理；映射不完整时保留已知 PID，confirm_port 先识别本应用 PID，命中即成功，未命中且占用或不可读立即失败不等待超时；开启后 PID 消失或变化、出现新的监听 PID 也要停止，不扩大到父进程或其它端口。启动时由进程库解析 JDK、Maven 与声明版本的 pnpm：已设置且主版本足够的 JAVA_HOME 优先；Maven 只在身份数组实际调用 mvn 时解析；packageManager 存在但形式非法必须失败，不得退回 PATH 上的 pnpm；PATH 上的 Corepack 垫片不算已找到声明版本。启动时不执行 corepack enable、corepack prepare --activate，也不下载 pnpm。解析结果只作用于本次启动进程。已有脚本不一致先展示 diff，真实 env 永不覆盖。三份进程库必须原样复制。生成前复查先完成全部静态项再空跑 *-status；本机没有 PowerShell 时静态核对并在交付说明写明未实机验证；JAVA_HOME= 仅在 JAVA_REQUIRED 非空时写入空值。Windows 运行时仅静态检查，未实机执行；Fan 本地自建 skill。 Step 7 只指向共享清单并保留交付/声明，静态项与运行项只在 reference.md 维护。静态项核对 config/<app>.env.example，不要求真实 config/<app>.env 事先存在；*-status 经 ensure_env_file 从 example 创建真实 env 属正常行为，随后由初始化填写，不因该副作用判失败。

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

### `f-workspace-git`

**路径**：`skills/fan/f-workspace-git/`

#### 核心能力

没有结构化策略时只返回现场查询并拒绝写入。决策存在时先匹配授权，再复核项目根、仓根、HEAD、分支、引用和路径范围。祖仓写入若包含子仓路径、切换祖仓分支或创建祖仓 worktree，拒绝且不改 Git。缺文件时用 scripts/write_templates.py --workspace <工作区根> [--templates-dir <目录>] 整份写出 f-workspace-rules 的原始模板，写到判定出的工作区根，不写到祖先仓根；只写缺失的 AGENTS.md 或 openspec/config.yaml，已有文件不覆盖，写出后逐字节比对，不一致删除本次新写文件并非零退出，模板目录缺失退出 2。 目标路径已有目录、FIFO 等非普通文件或符号链接时非零失败且不写入，不静默跳过；父目录或工作区路径含符号链接时同样拒绝写穿，失败回滚删除本次新建文件并移除本次新建的空目录（如 openspec/）。

#### 适用场景

需要判断当前目录属于祖仓还是子仓、选择主检出或子仓 .worktrees，或在授权后执行 Git 写入、补齐检出节模板、用 write_templates.py 只写缺失的 AGENTS.md 与 openspec/config.yaml 时使用。

#### 主要覆盖内容

覆盖 RED-CO-01 至 RED-CO-05、五步检出判断、开发线与测试线来源，以及现场复核脚本；还覆盖原始模板写出命令 write_templates.py 的只写缺失文件、不覆盖已有文件、逐字节比对失败回滚与模板目录缺失退出码。测试线不存在时不创建。空 .git 且 toplevel 指向祖先仓时，工作区仍是该目录。 覆盖非普通目标（目录、FIFO）与符号链接目标非零拒绝、父目录符号链接拒绝写穿、空 .git 目录不误判为嵌套仓、部分已存在时只写缺失文件、失败回滚删除本次新建文件及新建空目录。

#### 注意事项

不写规则文件，不调用 f-boot-rules，不读 dialects.yaml。文档没写分支名时只读 project.yaml 的 development、feature、featureTest。未点名不 push。子仓要同时开发另一条分支时，只用该子仓根下的 .worktrees。write_templates.py 不手工复制或改写已有模板，模板目录缺失退出 2，写出不一致时删除本次新写文件并非零退出。 非普通文件与符号链接目标不得当成已有文件跳过，必须非零退出并说明目标不是普通文件；父目录或工作区路径含符号链接也拒绝写入。空 .git 目录按 rev-parse --show-toplevel 比对判定，不算子仓；回滚不得删除原有文件或目录。

### `f-workspace-rules`

**路径**：`skills/fan/f-workspace-rules/`

#### 核心能力

运行前读取各入口 frontmatter 的 requires。依赖名可以是 catalog 列出的技能名，或技能根下存在且 frontmatter name 匹配的 SKILL.md；catalog 未列出且没有匹配 SKILL.md 时记为 unknown。scripts/resolve_requires.py 计算传递闭包，输出 resolved_skills 与 excluded_skills；缺依赖、未知技能、循环或版本不兼容时不可拆分的写动作停止。scripts/sync.py --scaffold 以 project.yaml 与 Boot 模板为唯一事实来源，确定性生成 11 节 AGENTS.md 与类型健康的 openspec/config.yaml，写盘前调用共享校验；Boot 骨架命令表的启动行固定为 scripts/runtime/${os}/start-all.sh，并写明 Windows 当前系统使用 scripts/runtime/${os}/start-all.ps1，渲染时只替换数据库名等槽位，不把 ${os} 替换成当前系统。路径校验对 ${os} 槽位只在 Boot 生效，且要求存在对应 runtime 启动脚本；非 Boot prepare/apply 不要求 runtime 目录存在。已有自定义内容的 AGENTS.md 或 config 继续走 --prepare、合并子智能体、只读审计与 --apply，REPORT 仅作人类说明。 路径校验在 POSIX 规范化前显式拒绝 Windows 盘符绝对路径、UNC 与盘符形态（C:\、C:/、\\server\share、//server/share），避免 Windows 主机把工作区外文件当成合法路径。

#### 适用场景

计算某入口会加载哪些技能、排除哪些领域；按 f-boot-init 阶段 6 为全新 Boot 工作区一次性确定性地生成保留 ${os} 的规范骨架；或在已有自定义 AGENTS.md 与 OpenSpec 配置上执行 prepare、合并、审计与 apply 时使用。

#### 主要覆盖内容

覆盖依赖闭包（含 catalog 未列出但技能根下有匹配 SKILL.md 的已安装技能）、通用与 Boot 骨架模板、结构化项目事实、11 节 AGENTS 映射、启动行保留 ${os} 与 Windows start-all.ps1 说明、路径校验的 POSIX 规范化及 ${os} 仅 Boot 且需存在启动脚本、非 Boot 无 runtime 目录仍可 prepare/apply、config 上下文与引导、AGENTS 与 YAML 写前校验、原子写入与失败不覆盖、--scaffold 返回码 0/1/2/3、--prepare 与 --apply 合并、只读审计边界、REPORT 不参与落盘判断与旧权威句清理。不解释 Java、Vue 或项目字段；检出判断交给 f-workspace-git。 覆盖 Windows 盘符绝对路径与 UNC 路径拒绝、${os} 槽位仅允许 scripts/runtime/${os}/start-all.{sh,ps1} 且 <os> 或非法 ${os} 路径被拒绝。

#### 注意事项

只有 project.yaml 可解析且为有效 Boot profile、--database-name 非空、AGENTS.md 与 openspec/config.yaml 非符号链接且逐字节等于原始模板时，--scaffold 才返回 0；profile、渲染、结构校验或运行清单校验、工作区缺失或写入失败返回 1，目标缺失或已改返回 3，参数用法错误返回 2，非零一律不覆盖。Boot 骨架的 ${os} 是允许保留的槽位，不得渲染成 macos/linux/windows；${库名} 必须替换为实际库名。Boot 骨架没有 runtime start-all 就停止；路径校验的 ${os} 规则只在 boot 为真时生效，非 Boot prepare/apply 不要求 runtime 目录存在。catalog 列出但 SKILL.md 缺失或 name 不匹配仍记 missing；无对应 SKILL.md 才是 unknown。共享 OpenSpec 校验器只在 Boot 配置校验/骨架路径延迟加载；仅复制 f-workspace-rules 时 --help 与非 Boot 的 --prepare/--apply 不依赖 f-boot-rules。骨架模式不调用合并或审计子智能体，也不产生 REPORT 段。合并路径里 REPORT 仅是人类说明，不因措辞重试；审计对象是最终 AGENTS 与 config。检出判断在 f-workspace-git。 Windows 盘符或 UNC 绝对路径一律越界失败，即使工作区内存在同名文件；<os> 与非法 ${os} 路径不得通过校验。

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
