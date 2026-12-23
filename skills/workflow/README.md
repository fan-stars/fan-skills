# 工作流

规划质询、领域建模、架构词汇与技能发现

> 本目录由同步脚本从 `.agents/skills` 全量生成，请勿手改。简介与详细说明由 AI 基于各 skill 的 `SKILL.md` 生成。

## 总览

| Skill 名称 | 路径 | 简介 | skills.sh | GitHub |
| --- | --- | --- | --- | --- |
| `codebase-design` | `skills/workflow/codebase-design/` | 用「深模块」词汇设计小接口、大行为、可测试的代码接缝与边界。 | [skills.sh](https://skills.sh/mattpocock/skills/codebase-design) | [GitHub](https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/SKILL.md) |
| `domain-modeling` | `skills/workflow/domain-modeling/` | 主动打磨项目领域模型：统一语言、边界场景与架构决策落盘。 | [skills.sh](https://skills.sh/mattpocock/skills/domain-modeling) | [GitHub](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md) |
| `f-base-project-initializer` | `skills/workflow/f-base-project-initializer/` | 从固定 fan-base / fan-base-vben 模板克隆并重命名，生成可运行的 Fan 全栈新项目。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-base-project-initializer/SKILL.md) |
| `f-base-project-initializer-cn` | `skills/workflow/f-base-project-initializer-cn/` | 中文指引：从固定 fan-base / fan-base-vben 模板初始化并重命名 Fan 全栈项目。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-base-project-initializer-cn/SKILL.md) |
| `f-boot-frontend-init` | `skills/workflow/f-boot-frontend-init/` | 当前 Boot 工作区要新增或接入用户端，或要按用户原文生成该前端红线时使用。 | 暂无 | [本仓库](../../.agents/skills/f-boot-frontend-init/SKILL.md) |
| `f-boot-git` | `skills/workflow/f-boot-git/` | 判断本项目允许哪个分支做什么，解释角色、分支公式、测试线和合并政策。 | 暂无 | [本仓库](../../.agents/skills/f-boot-git/SKILL.md) |
| `f-boot-init` | `skills/workflow/f-boot-init/` | 从 fan-base 与 fan-base-vue3 初始化新 Fan 项目；确认目标远程名、写出原始模板、按运行前复查清单核验脚本，阶段 7 启动由进程库解析 JDK、Maven 与声明版本的 pnpm，登录成功不跑分类器，结束时按 RED-CO-04 报告脏工作树与测试线并询问提交。 | 暂无 | [本仓库](../../.agents/skills/f-boot-init/SKILL.md) |
| `f-boot-rules` | `skills/workflow/f-boot-rules/` | 组装 Boot 规则与 OpenSpec 事实片段；boundaries.md 保留 ${os} 占位槽，write_openspec 只读结构校验，共享纯函数供骨架写前校验复用。 | 暂无 | [本仓库](../../.agents/skills/f-boot-rules/SKILL.md) |
| `f-enterprise-source-reverse-engineering` | `skills/workflow/f-enterprise-source-reverse-engineering/` | 面向双 PHP 遗留系统的项目强隔离、增量证据索引、可恢复运行与失败关闭质量门禁技能。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-enterprise-source-reverse-engineering/SKILL.md) |
| `f-project-runtime-manager` | `skills/workflow/f-project-runtime-manager/` | 按探测结果为 Java/Spring Boot 与 Node 应用生成可移植启停脚本；启动时由进程库解析 JDK、Maven 与声明版本的 pnpm，运行时导出端口与空 FAN_DB_PASSWORD，默认拒绝端口冲突，ALLOW_KILL_PORT 仅在当前应用 env 字面为 1 时清理外来 PID，生成前复查先静态项再空跑 status。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-project-runtime-manager/SKILL.md) |
| `f-workspace-git` | `skills/workflow/f-workspace-git/` | 判断操作落在哪个 Git 仓和检出，策略、授权与现场快照一致后才写 Git；新增 write_templates.py 只写出缺失的原始模板。 | 暂无 | [本仓库](../../.agents/skills/f-workspace-git/SKILL.md) |
| `f-workspace-rules` | `skills/workflow/f-workspace-rules/` | 解析技能 requires 闭包并说明工作区规范组合；为 Boot 模板确定性渲染骨架，保留 ${os} 槽位与启动说明，并校验路径与合并已有自定义内容。 | 暂无 | [本仓库](../../.agents/skills/f-workspace-rules/SKILL.md) |
| `find-skills` | `skills/workflow/find-skills/` | 从开放 skills 生态检索并安装可扩展 Agent 能力的技能包。 | [skills.sh](https://skills.sh/vercel-labs/skills/find-skills) | [GitHub](https://github.com/vercel-labs/skills/blob/main/skills/find-skills/SKILL.md) |
| `grill-me` | `skills/workflow/grill-me/` | 启动一轮严厉质询会话，压力测试计划或设计直至达成共识。 | [skills.sh](https://skills.sh/mattpocock/skills/grill-me) | [GitHub](https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md) |
| `grill-with-docs` | `skills/workflow/grill-with-docs/` | 严厉质询方案的同时，用领域建模把 ADR 与词汇表边问边写下来。 | [skills.sh](https://skills.sh/mattpocock/skills/grill-with-docs) | [GitHub](https://github.com/mattpocock/skills/blob/main/skills/engineering/grill-with-docs/SKILL.md) |
| `grilling` | `skills/workflow/grilling/` | 一次只问一个问题，沿决策树严厉追问计划，直到达成共享理解。 | [skills.sh](https://skills.sh/mattpocock/skills/grilling) | [GitHub](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md) |
| `improve-codebase-architecture` | `skills/workflow/improve-codebase-architecture/` | 扫描代码库找加深模块的机会，输出 HTML 报告并质询选定重构方向。 | [skills.sh](https://skills.sh/mattpocock/skills/improve-codebase-architecture) | [GitHub](https://github.com/mattpocock/skills/blob/main/skills/engineering/improve-codebase-architecture/SKILL.md) |
| `rea-analysis-optimization` | `skills/workflow/rea-analysis-optimization/` | 在保持正确性与 Evidence 的前提下，优化 REA 分析路径的上下文、延迟与资源占用。 | [skills.sh](https://skills.sh/morluto/rea/rea-analysis-optimization) | [GitHub](https://github.com/morluto/rea/blob/main/.agents/skills/rea-analysis-optimization/SKILL.md) |
| `rea-tool-design` | `skills/workflow/rea-tool-design/` | 审计与设计 REA 调查工具、CLI/MCP 契约、provider 能力与 Evidence 语义。 | [skills.sh](https://skills.sh/morluto/rea/rea-tool-design) | [GitHub](https://github.com/morluto/rea/blob/main/.agents/skills/rea-tool-design/SKILL.md) |
| `request-refactor-plan` | `skills/workflow/request-refactor-plan/` | 通过访谈产出小步可验证的重构计划，并可整理为 GitHub Issue。 | [skills.sh](https://skills.sh/mattpocock/skills/request-refactor-plan) | [GitHub](https://github.com/mattpocock/skills/blob/main/skills/deprecated/request-refactor-plan/SKILL.md) |
| `reverse-engineer-anything` | `skills/workflow/reverse-engineer-anything/` | 用 REA 对已发布产物做逆向与证据采集，或从线上实例构建 AgentEnv 环境包。 | [skills.sh](https://skills.sh/morluto/rea/reverse-engineer-anything) | [GitHub](https://github.com/morluto/rea/blob/main/.agents/skills/reverse-engineer-anything/SKILL.md) |

## 详细介绍

### `codebase-design`

**路径**：`skills/workflow/codebase-design/`

#### 核心能力

提供 Module/Interface/Implementation/Depth/Seam/Adapter 等统一术语，指导把大量行为藏在小接口后、选对接缝、提升可测性与 AI 可导航性。帮助识别浅模块与加深机会，而非只改命名。

#### 适用场景

设计或重构模块接口、决定边界落点、提升可测试性、让代码更易被 AI 理解，或其他 skill 需要统一「深模块」语言时启用。

#### 主要覆盖内容

术语表、深度与浅度判断、接缝选择、适配器与实现区分、面向调用方杠杆与维护局部性的设计原则。刻意避免用 component/service/API 等含糊替代词。

#### 注意事项

这是共享设计词汇，不是具体框架教程。讨论时必须沿用文中术语，避免自创近义词导致沟通漂移。

### `domain-modeling`

**路径**：`skills/workflow/domain-modeling/`

#### 核心能力

在设计过程中质询术语、发明边界场景，并把词汇表与 ADR 写到 CONTEXT.md / docs/adr；支持单上下文或多上下文（CONTEXT-MAP）仓库。

#### 适用场景

要钉死领域用语、记录架构决策，或其他 skill 需要同步维护领域模型时使用。仅阅读词汇表不算本 skill，改模型才算。

#### 主要覆盖内容

文件布局、会话中挑战模糊语言、及时落盘 glossary 与 ADR、多限界上下文映射。

#### 注意事项

文件应惰性创建：有内容再写。术语冲突要立刻对齐；决策写 ADR，日常用语写 CONTEXT.md。

### `f-base-project-initializer`

**路径**：`skills/workflow/f-base-project-initializer/`

#### 核心能力

从固定 Gitee 模板克隆后端与 Vben 前端，重命名目录与标识，迁移配置，再调用 `$f-project-runtime-manager` 在 `scripts/runtime/<os>/` 生成启停脚本，并可用 `$create-agentsmd` 写根目录 AGENTS.md。

#### 适用场景

用户要从 fan-base / fan-base-vben 快速搭一套可运行 Fan 全栈新项目，并顺带生成根目录启停脚本与 AGENTS.md 时使用。

#### 主要覆盖内容

模板克隆与重命名、Maven/包标识迁移、数据库与配置安全边界、`scripts/runtime/<os>/` 运行脚本与外置 config、根 AGENTS.md、启动校验与交付检查。

#### 注意事项

目标目录非空禁止覆盖。未提供目标远程时不得推送。运行覆盖只写 `scripts/runtime/<os>/config/`，不改项目既有配置文件。英文版与中文版流程一致，按对话语言选用。

### `f-base-project-initializer-cn`

**路径**：`skills/workflow/f-base-project-initializer-cn/`

#### 核心能力

以中文步骤从固定 Gitee 模板克隆并重命名 Fan 全栈项目，迁移配置后调用 `$f-project-runtime-manager` 生成 `scripts/runtime/<os>/` 启停脚本，并可生成根目录 AGENTS.md。

#### 适用场景

中文对话中要从 fan-base / fan-base-vben 初始化 Fan 全栈项目，并需要统一运行脚本与根目录说明文档时使用。

#### 主要覆盖内容

中文流程说明、模板克隆与重命名、配置迁移、runtime 脚本与外置 config、根 AGENTS.md、启动验证与交付检查；与英文版同源。

#### 注意事项

与英文版 `f-base-project-initializer` 同源，按用户语言二选一，勿同时执行。非空目标目录不得覆盖；无用户远程时不推送。运行参数只写 `scripts/runtime/<os>/config/`。

### `f-boot-frontend-init`

**路径**：`skills/workflow/f-boot-frontend-init/`

#### 核心能力

经 f-boot-core 读取规范化后的 frontends：第一项是合成管理端，其后是用户端。缺 id、framework 或 path 时停下询问，不猜。按 references/generate.md 取得只含项目红线与共用候选的结果，每条出处只能是用户原话或项目字段名。父智能体把项目红线写入与 project.yaml 同目录的 frontends/<id>.md；共用候选列出后，用户留下的才写入框架技能；通过 check-project.py 的用户端条目才写入 project.yaml 的 frontends。

#### 适用场景

工作区已有 project.yaml，需要登记用户端，或要把这次说出的前端约束分成只属于该项目的红线与可复用的框架候选时使用。

#### 主要覆盖内容

覆盖规范化 frontends 的读取、缺字段追问、项目红线与共用候选的划分、frontends/<id>.md 的写入条件，以及校验通过后写入 project.yaml。子智能体不写文件、不建库、不改分支、不提交。

#### 注意事项

没有 project.yaml 或解析失败就停。没有项目红线时不建空文件。未确认前不改框架技能里已有的共用红线。框架技能尚不存在时只建立不含红线的骨架。校验失败则不写 project.yaml。

### `f-boot-git`

**路径**：`skills/workflow/f-boot-git/`

#### 核心能力

项目事实由 f-boot-core 读取 project.yaml。写操作必须经过结构化决策和 f-workspace-git。完成时运行任务点名的命令，文档用 Git 还原，子仓注释单独提交，不产生运行时数据变更。

#### 适用场景

派生仓要选择分支、判断合并方向、区分开发线与测试线，或写祖先仓提交说明，且工作区已有 project.yaml 时使用。

#### 主要覆盖内容

覆盖 RED-GIT-02、RED-TEST-01、分支占位符和提交前缀。测试只写匹配测试分支模式的分支。

#### 注意事项

没有 project.yaml 即停，合并提交保留 git 默认信息。未点名不 push。不在这里切分支。

### `f-boot-init`

**路径**：`skills/workflow/f-boot-init/`

#### 核心能力

写动作开始前解析 requires 闭包，ok 不为真则停止。阶段 1 收取项目名后、clone 前弹出选择框询问端口清理与是否允许建库，并收取 MySQL/Redis Docker 目录。clone 并改名后端与 Vue3 前端模板，按需为后端、前端写独立目标 origin 并完成身份迁移；目标仓库名用 target_repo_name.py 解析，后端与 PROJECT_NAME、前端与 FRONTEND_DIR 不一致时在 git remote add origin 前弹框确认，选仍使用则只添加 origin，不设置 tracking、不 fetch、不 merge、不 push。阶段 4 前按 Maven 将使用的 JDK 核对 java.version，搜索范围含 $HOME/devenvi；只要声明 packageManager，即使 engines.node 为空也核验 pnpm，不一致时询问 corepack，同意后禁止 corepack enable，用 --pnpm 重跑预检。engines.node 非空时先做隔离预检，通过后用同一已验证 pnpm 安装与 build:prod，报告记录 pnpm 版本与来源（packageManager、PATH 或 corepack 核验后的已验证路径）。阶段 5 调用 f-project-runtime-manager 生成运行时后，按该技能 reference.md 的 ## 7. 生成前复查 核对脚本：静态项全部通过后再空跑每个 *-status，失败停在阶段 5，不写后续真实 env。随后调用 resolve_mysql.py：没给 Docker 目录时查找宿主机 MySQL 与 Docker MySQL，Docker 发布端口不算宿主机服务，同时存在时禁止静默挑选；用户选定宿主机后带 --source host 与 --host-port 重跑，选定无目录 Docker 容器后带 --source docker 与 --container 重跑；compose 未解析的 ${MYSQL_ROOT_PASSWORD}、${MYSQL_ROOT_PASSWORD:-...} 或 $MYSQL_ROOT_PASSWORD 视为没有口令并询问；已确认口令通过 MYSQL_PWD 或 --password-file 重跑，不把口令放到命令行；docker inspect 只用于读取口令，不打印或记录 inspect 环境变量，包括 MYSQL_ROOT_PASSWORD。写入全部 FAN_DB_*，最终口令为空时写空的 FAN_DB_PASSWORD。缺库仅在开场或现场授权后创建并导入 fan-module-system.sql、fan-module-infra.sql、fan-quartz.sql。阶段 6 生成确定性骨架：缺 AGENTS.md 或 openspec/config.yaml 时调用 f-workspace-git/scripts/write_templates.py 写出原始模板，只写缺失文件不覆盖；再走 f-workspace-rules 的 --scaffold --database-name、f-boot-rules 的 sync、write_openspec.py 共享校验、check-project.py 复验与 --scope all 身份扫描。阶段 7 读运行时有效端口，占用时按 ALLOW_KILL_PORT 字面规则清理或询问清理、换端口、停止；用户确认换端口后覆盖写入后端 SERVER_PORT、前端 VITE_PORT，后端换端口同时覆盖 VITE_PROXY_TARGET。start-all 启动时由运行时进程库解析 JDK、Maven 和声明版本的 pnpm：Java 先解析满足 JAVA_REQUIRED 的 JDK，身份数组实际调用 mvn 时再解析 Maven；Node 且包管理器为 pnpm 时按 packageManager 解析声明版本。阶段 7 的 start-all 不得再靠调用方前置已验证 pnpm 目录来通过；node_modules 缺失时的自动 install 与随后启动走同一套解析。初始化不得把本机 pnpm 绝对路径写进提交物。跳过启动验证仍完成阶段 6 与阶段 8。浏览器按默认工具、agent-browser、其他可用工具的备用顺序尝试；登录成功（HTTP 200、code 为 0 且 accessToken 非空）写登录成功且不跑分类器，失败才用 classify_login.py 分类。阶段 8 分别检查前后端仓，不干净时询问现在提交、待后续提交、先看文件清单再决定；现在提交则分仓使用 chore(init): 迁移项目身份，不 push，不把脏工作树写入 known-issues.md；并读取 project.yaml 的 git.branches.testing 报告测试线状态与 RED-CO-04 脏工作树后续处理。

#### 适用场景

用户要按 fan-base 与 fan-base-vue3 模板拉起新的 Fan 全栈项目，或要初始化空的 Boot 工作区，且没有点名 f-base-project-initializer、f-base-project-initializer-cn 或 fan-base-vben 时使用。也用于确认目标远程仓库名不一致、生成并核对运行时脚本清单、启动前查找 MySQL、确认建库与端口、核验 pnpm 声明版本、阶段 7 由运行时进程库解析 JDK、Maven 与声明版本的 pnpm 后再 start-all、跳过验证后仍完成骨架，或询问身份迁移是否提交的场景。

#### 主要覆盖内容

覆盖闭包解析停止、开场两问、Docker 目录收取与 MySQL 查找、选定后 --source/--container 钉住实例、未解析 compose 口令询问、MYSQL_PWD 与 password-file 重跑、模板拉取与 origin 改名、双目标远程与仓库名解析比对及不一致确认、模板写出命令 write_templates.py、工作区根 .gitignore、身份迁移与 check_identity 扫描、JDK 门禁含 $HOME/devenvi、packageManager 核验与 corepack 询问、Node engines 预检、后端 package 与前端 build:prod、运行时脚本与 FAN_DB_*、运行前复查静态项与 *-status 空跑（静态项核对 env.example，不要求真实 env 事先存在）、确认换端口时覆盖 SERVER_PORT、VITE_PORT 与 VITE_PROXY_TARGET、已有库四选项与新库名校验、确定性骨架、start-all 由运行时进程库解析 JDK、Maven 与声明版本的 pnpm、三步接口、浏览器备用顺序、登录成功不跑分类器、身份迁移提交三选项、RED-CO-04 与测试线报告及完成报告。

#### 注意事项

目标非空即停。未授权不建库、不改名、不删库。Docker 输入只接受目录；没给目录时先查找，找不到再询问。Docker 与宿主机同时存在不得静默挑选。选定后必须用 --source host 或 --source docker --container 钉住实例，不能只重跑 --host-port。未解析的 compose 变量不得当成真实口令。已确认口令走 MYSQL_PWD 或 --password-file，不放命令行，不打印 inspect 环境变量。目标远程仓库名用 target_repo_name.py 解析，不一致必须在加 origin 前弹框确认，未答复视为未授权；选仍使用也只加 origin，不 push。新库名必须匹配字母数字下划线，默认 _init 名已存在或非法则重问，导入失败不自动 DROP。空口令必须写成空的 FAN_DB_PASSWORD，不得落到 yaml 缺省。不改仓库 .env 与 application yaml 迁就端口。阶段 5 运行前复查先完成静态项再空跑 *-status，静态项失败停在阶段 5，不继续写真实 env。阶段 5 填空端口时已有非空值不覆盖；用户确认换端口后必须覆盖 SERVER_PORT 或 VITE_PORT，后端换端口同时覆盖代理目标。端口清理默认关闭，不手工杀 PID。阶段 4 的 install 与 build:prod 仍用已验证 pnpm；阶段 7 启动改由进程库解析 JDK、Maven 与声明版本的 pnpm，不得再要求调用方把已验证 pnpm 目录前置到 PATH，也不得把本机 pnpm 绝对路径写进提交物。跳过验证不是失败，阶段 6 与阶段 8 仍要做完。登录成功按 HTTP 200、code 为 0 且 accessToken 非空判定，写登录成功且不跑 classify_login.py；HTTP 200 且 code 为 0 但缺 accessToken 报告缺少 accessToken，也不跑分类器。浏览器按默认工具、agent-browser、其他工具顺序尝试，全部不可用标未执行。身份迁移未提交不写入 known-issues.md；该文件只记录当前未解决且尚无规范覆盖的实施缺口。现在提交只分仓提交，不 push。阶段 8 报告测试线状态：缺键、测试线尚未建立或存在，不创建测试线。Windows PowerShell 模板仅静态核对，未实机运行。

### `f-boot-rules`

**路径**：`skills/workflow/f-boot-rules/`

#### 核心能力

持有通用红线、通用章节和 OpenSpec 的 boot 事实片段，正文在 references，第 10 节只在 boundaries.md；boundaries.md 的 scripts/runtime/${os}/ 保留 ${os}，渲染或同步时不替换成当前系统。按 dialect、categories 和 mode 选择 init、sync 或 openspec；init 不写 AGENTS.md，只给出供缺失插入的片段；sync 在骨架合并后只追加缺失的 boot 红线；openspec 在配置已存在时只读校验结构、缺键与残留。共享纯函数 openspec_config.py 同时被 f-workspace-rules 的 --scaffold 在写盘前调用，校验根与 schema/context/rules/operations 及 guidance 的类型和非空约束，并保留基础包、目录名与当前启用模块列表检查。

#### 适用场景

初始化或同步 Boot 项目规则、选择 workspace/backend/admin-vue3 片段，或在已有 openspec 配置上只读校验结构、缺键与残留，以及为骨架渲染结果做写前结构校验时使用；也用于生成保留 ${os} 的边界章节。

#### 主要覆盖内容

覆盖 dialect、categories、mode，以及 references 里的章节、方言、红线和 boundaries.md。boundaries.md 中的 scripts/runtime/${os}/ 与运行覆盖路径保留 ${os} 槽，不渲染为当前系统。RED-CO-01 至 RED-CO-05 不由本技能写入；categories 为空即停。write_openspec 可报告 schema、context、rules、operations、BASE_PACKAGE，以及因正文未出现带标签的目录名或启用模块名而报告的 BACKEND_DIR、FRONTEND_DIR、MODULE_LIST。结构校验覆盖 YAML 解析失败或根非 mapping、空值与错类型、空列表、operations 每项必须非空 mapping、guidance 必须为非空字符串列表。

#### 注意事项

目标 AGENTS.md 没有 RED-CO-01 就停，不调用脚本。不认识的 dialect 或分类停。boundaries.md 保留 ${os}，不替换为当前系统或 <os> 等其它形态。openspec 配置不存在时退出码 2，不创建文件；已存在时只读：结构错误输出 结构错误：路径 并退出 1，仅缺键输出 缺键：名字 并退出 0，全部通过且标准输出唯一一行为 没有缺键 时退出 0。结构错误优先于缺键报告；本校验不代表覆盖 OpenSpec 全部语义检查，开发验收再用真实 openspec doctor 核对规则告警。已有编号正文不同则保留本地。

### `f-enterprise-source-reverse-engineering`

**路径**：`skills/workflow/f-enterprise-source-reverse-engineering/`

#### 核心能力

按 Project 绑定不同源码根并构建源码、符号和业务三层持久索引；通过完整限定参数类型、调用可达性与已知表关联生成结构事实，把 Service、Repository、Model、Request 等名称信号限制为候选；支持工作区内的外部权威 SQL 快照、带审核人和时间戳的负向证据安全写入、可信快照、失败阶段续跑、补证后独立终结，以及文件归属、方法调用者和业务规则关联接口与表查询。

#### 适用场景

适用于初始化或刷新两套大型 PHP 项目工作区、引用源码根外的权威数据库 dump、逐模块增量逆向、从失败阶段继续分析、为 PARTIAL 运行补齐人工证据后安全终结、查询文件归属或方法调用者、追踪规则关联接口与表、传播并复核过期证据、审计模块完成度，或依据已批准的双项目事实设计可追溯 Java 目标系统。

#### 主要覆盖内容

覆盖 A/B 根目录和事实读取隔离、源码与解析结果增量缓存、外部 SQL 的工作区边界及真实文件哈希行号校验、解析器版本失效、多模块追加归属及显式角色替换、路由到 Controller、验证、Service、持久化、事务和副作用的接口证据链、PRESENT 与 UNRESOLVED 及经审核的 NOT_APPLICABLE、STALE 传播、门禁候选与最终提交分离、完整自动管线及门禁尝试记录、JSON Schema 和十八项门禁。

#### 注意事项

核心脚本仅依赖 Python 标准库并兼容 Windows 与 Linux，Schema 和平台格式测试需安装测试依赖。外部 SQL 必须位于分析工作区内，不能用范围标记绕过文件存在、SHA-256、扩展名和行号检查；源码可信快照也不豁免这些检查。独立门禁只产生候选结果，补证后必须使用同一运行 ID 的 --finalize 完成最终提交。PHP 解析仍是保守候选解析，动态调用、复杂语法、非 HTTP 入口及是否真正不适用仍需人工补证。

### `f-project-runtime-manager`

**路径**：`skills/workflow/f-project-runtime-manager/`

#### 核心能力

先探测工作区候选运行根与唯一主入口，再在 scripts/runtime/<os>/ 生成 start/stop/restart/status（多入口另有 *-all）；外置 config/*.env.example，含空 PORT_WAIT_SECONDS、ALLOW_KILL_PORT，Java 另含空 SERVER_PORT，Node 另含空 VITE_PORT 与 VITE_PROXY_TARGET。启动时导出非空 SERVER_PORT、VITE_PORT、VITE_PROXY_TARGET；FAN_DB_PASSWORD 值为空时仍导出空字符串，覆盖 yaml 缺省口令。加载 env 之后，runtime_start 由进程库解析工具链：Java 应用先解析满足 JAVA_REQUIRED 的 JDK；身份数组实际调用 mvn 或 mvn.cmd 时再解析 Maven，Gradle 启动不因缺少 Maven 失败；Node 应用且包管理器为 pnpm 时按 packageManager 解析声明版本。解析结果只作用于本次启动进程，不写进提交物或 example。找不到合格工具时启动失败，并说明缺的是 JDK、Maven 还是声明版本的 pnpm。启动时不执行 corepack enable、corepack prepare --activate，也不下载 pnpm。按 PID、命令行与工作目录核对后停本应用进程。macOS/Linux 使用 bash 3.2 进程库，Windows 使用 PowerShell 5.1；端口探测统一区分明确监听 PID、已占用与不可读。macOS 用 lsof 退出状态与输出；Linux 只从 /proc/net/tcp 与 /proc/net/tcp6 的监听 inode 映射 /proc/<pid>/fd 的 socket:[inode]，不解析 ss 自由文本里的进程名或 pid=，映射不完整即失败关闭并保留已映射的已知 PID。默认或开关关闭时也先统一探测，探测不可读、占用无 PID 或开关关闭只报告并失败；ALLOW_KILL_PORT 只从当前应用真实 env 的未注释单行精确值 1 开启，开启后逐个记录并复核命令行与监听关系，仅终止占用该应用端口的外来 PID。确认本应用监听时优先识别已映射的自身 PID，未命中且端口占用或不可读则立即失败。生成后先按 reference.md ## 7. 生成前复查 核对：静态项（目标系统目录、主入口四脚本与汇总脚本、example 键与 change-me、JAVA_HOME= 仅在 JAVA_REQUIRED 非空时出现、进程库与模板逐字节一致、bash -n、Windows PowerShell 5.1 Parser.ParseFile）全部完成后，再逐个空跑 *-status 确认不启动进程。 SKILL.md Step 7 只引用 reference.md 的 ## 7. 生成前复查 共享清单并保留实际校验命令，不复述静态项条目。

#### 适用场景

用户要求项目启动脚本、本地前后端进程管理，或提到 spring.application.name、scripts/runtime、macos、linux、windows 时使用，覆盖单模块、多模块与前后端多个主入口；也用于运行时覆盖后端端口与前端代理目标、空数据库口令必须传到启动进程、启动时由进程库解析 JDK、Maven 与声明版本的 pnpm、端口被外来进程占用并需按应用 env 开关清理可验证归属的外来 PID，或按生成前复查清单先静态核对再空跑 status 的场景。

#### 主要覆盖内容

覆盖候选根判定、Java 与 Node 主入口及脚本基名、run 与 jar 命令、PID 停止算法、gitignore 规则、再次生成差异确认、env example 键收集（含 SERVER_PORT、VITE_PORT、VITE_PROXY_TARGET）、空 FAN_DB_PASSWORD 仍导出，以及 macOS、Linux、Windows 三平台 ALLOW_KILL_PORT 字面读取、端口探测三态、共享探测失败关闭、Linux /proc socket inode 到 /proc/<pid>/fd 的归属映射与已知 PID 保留、confirm_port 自身确认与快速失败、命令行审计、发信号前复核、宽限期后仅对同一 PID 强制停止与停止后复测；还包括 reference.md 的 ## 7. 生成前复查（静态项先于首次 *-status、JAVA_HOME= 仅在 JAVA_REQUIRED 非空时出现、bash -n 与 Parser.ParseFile；核对对象为 config/<app>.env.example，不要求真实 env 事先存在，*-status 经 ensure_env_file 创建真实 env 属正常行为），以及 ## 6.9 启动时解析 JDK、Maven、pnpm（含 $HOME/devenvi、仅在实际调用 mvn 时解析 Maven、按 packageManager 精确匹配声明版本、形式非法则失败、不退回 PATH pnpm、不下载 pnpm）。细节见 reference.md、examples.md 与 templates 下三份进程库。

#### 注意事项

不改项目既有配置与源文件；主入口不明确时只列候选并等待。禁止 killall、pkill、taskkill /IM java 和按进程名模糊匹配。ALLOW_KILL_PORT 默认关闭，不得从 shell 环境继承；缺失、空值、0、change-me、多行或其它值都不开启，后端与前端 env 各自只管自己的端口。空 SERVER_PORT 仍跳过，yaml 或缺省端口保持有效；非空 SERVER_PORT 才覆盖。空 FAN_DB_PASSWORD 必须导出空字符串，Windows PowerShell 5.1 用 Win32 SetEnvironmentVariable 写入空值。无论开关开启还是关闭，端口探测不可读、占用却取不到完整 PID、Linux inode 无法映射到可读 /proc/<pid>/fd 或 fd 不可读都按失败关闭，不当作空闲也不清理；映射不完整时保留已知 PID，confirm_port 先识别本应用 PID，命中即成功，未命中且占用或不可读立即失败不等待超时；开启后 PID 消失或变化、出现新的监听 PID 也要停止，不扩大到父进程或其它端口。启动时由进程库解析 JDK、Maven 与声明版本的 pnpm：已设置且主版本足够的 JAVA_HOME 优先；Maven 只在身份数组实际调用 mvn 时解析；packageManager 存在但形式非法必须失败，不得退回 PATH 上的 pnpm；PATH 上的 Corepack 垫片不算已找到声明版本。启动时不执行 corepack enable、corepack prepare --activate，也不下载 pnpm。解析结果只作用于本次启动进程。已有脚本不一致先展示 diff，真实 env 永不覆盖。三份进程库必须原样复制。生成前复查先完成全部静态项再空跑 *-status；本机没有 PowerShell 时静态核对并在交付说明写明未实机验证；JAVA_HOME= 仅在 JAVA_REQUIRED 非空时写入空值。Windows 运行时仅静态检查，未实机执行；Fan 本地自建 skill。 Step 7 只指向共享清单并保留交付/声明，静态项与运行项只在 reference.md 维护。静态项核对 config/<app>.env.example，不要求真实 config/<app>.env 事先存在；*-status 经 ensure_env_file 从 example 创建真实 env 属正常行为，随后由初始化填写，不因该副作用判失败。

### `f-workspace-git`

**路径**：`skills/workflow/f-workspace-git/`

#### 核心能力

没有结构化策略时只返回现场查询并拒绝写入。决策存在时先匹配授权，再复核项目根、仓根、HEAD、分支、引用和路径范围。祖仓写入若包含子仓路径、切换祖仓分支或创建祖仓 worktree，拒绝且不改 Git。缺文件时用 scripts/write_templates.py --workspace <工作区根> [--templates-dir <目录>] 整份写出 f-workspace-rules 的原始模板，写到判定出的工作区根，不写到祖先仓根；只写缺失的 AGENTS.md 或 openspec/config.yaml，已有文件不覆盖，写出后逐字节比对，不一致删除本次新写文件并非零退出，模板目录缺失退出 2。 目标路径已有目录、FIFO 等非普通文件或符号链接时非零失败且不写入，不静默跳过；父目录或工作区路径含符号链接时同样拒绝写穿，失败回滚删除本次新建文件并移除本次新建的空目录（如 openspec/）。

#### 适用场景

需要判断当前目录属于祖仓还是子仓、选择主检出或子仓 .worktrees，或在授权后执行 Git 写入、补齐检出节模板、用 write_templates.py 只写缺失的 AGENTS.md 与 openspec/config.yaml 时使用。

#### 主要覆盖内容

覆盖 RED-CO-01 至 RED-CO-05、五步检出判断、开发线与测试线来源，以及现场复核脚本；还覆盖原始模板写出命令 write_templates.py 的只写缺失文件、不覆盖已有文件、逐字节比对失败回滚与模板目录缺失退出码。测试线不存在时不创建。空 .git 且 toplevel 指向祖先仓时，工作区仍是该目录。 覆盖非普通目标（目录、FIFO）与符号链接目标非零拒绝、父目录符号链接拒绝写穿、空 .git 目录不误判为嵌套仓、部分已存在时只写缺失文件、失败回滚删除本次新建文件及新建空目录。

#### 注意事项

不写规则文件，不调用 f-boot-rules，不读 dialects.yaml。文档没写分支名时只读 project.yaml 的 development、feature、featureTest。未点名不 push。子仓要同时开发另一条分支时，只用该子仓根下的 .worktrees。write_templates.py 不手工复制或改写已有模板，模板目录缺失退出 2，写出不一致时删除本次新写文件并非零退出。 非普通文件与符号链接目标不得当成已有文件跳过，必须非零退出并说明目标不是普通文件；父目录或工作区路径含符号链接也拒绝写入。空 .git 目录按 rev-parse --show-toplevel 比对判定，不算子仓；回滚不得删除原有文件或目录。

### `f-workspace-rules`

**路径**：`skills/workflow/f-workspace-rules/`

#### 核心能力

运行前读取各入口 frontmatter 的 requires。依赖名可以是 catalog 列出的技能名，或技能根下存在且 frontmatter name 匹配的 SKILL.md；catalog 未列出且没有匹配 SKILL.md 时记为 unknown。scripts/resolve_requires.py 计算传递闭包，输出 resolved_skills 与 excluded_skills；缺依赖、未知技能、循环或版本不兼容时不可拆分的写动作停止。scripts/sync.py --scaffold 以 project.yaml 与 Boot 模板为唯一事实来源，确定性生成 11 节 AGENTS.md 与类型健康的 openspec/config.yaml，写盘前调用共享校验；Boot 骨架命令表的启动行固定为 scripts/runtime/${os}/start-all.sh，并写明 Windows 当前系统使用 scripts/runtime/${os}/start-all.ps1，渲染时只替换数据库名等槽位，不把 ${os} 替换成当前系统。路径校验对 ${os} 槽位只在 Boot 生效，且要求存在对应 runtime 启动脚本；非 Boot prepare/apply 不要求 runtime 目录存在。已有自定义内容的 AGENTS.md 或 config 继续走 --prepare、合并子智能体、只读审计与 --apply，REPORT 仅作人类说明。 路径校验在 POSIX 规范化前显式拒绝 Windows 盘符绝对路径、UNC 与盘符形态（C:\、C:/、\\server\share、//server/share），避免 Windows 主机把工作区外文件当成合法路径。

#### 适用场景

计算某入口会加载哪些技能、排除哪些领域；按 f-boot-init 阶段 6 为全新 Boot 工作区一次性确定性地生成保留 ${os} 的规范骨架；或在已有自定义 AGENTS.md 与 OpenSpec 配置上执行 prepare、合并、审计与 apply 时使用。

#### 主要覆盖内容

覆盖依赖闭包（含 catalog 未列出但技能根下有匹配 SKILL.md 的已安装技能）、通用与 Boot 骨架模板、结构化项目事实、11 节 AGENTS 映射、启动行保留 ${os} 与 Windows start-all.ps1 说明、路径校验的 POSIX 规范化及 ${os} 仅 Boot 且需存在启动脚本、非 Boot 无 runtime 目录仍可 prepare/apply、config 上下文与引导、AGENTS 与 YAML 写前校验、原子写入与失败不覆盖、--scaffold 返回码 0/1/2/3、--prepare 与 --apply 合并、只读审计边界、REPORT 不参与落盘判断与旧权威句清理。不解释 Java、Vue 或项目字段；检出判断交给 f-workspace-git。 覆盖 Windows 盘符绝对路径与 UNC 路径拒绝、${os} 槽位仅允许 scripts/runtime/${os}/start-all.{sh,ps1} 且 <os> 或非法 ${os} 路径被拒绝。

#### 注意事项

只有 project.yaml 可解析且为有效 Boot profile、--database-name 非空、AGENTS.md 与 openspec/config.yaml 非符号链接且逐字节等于原始模板时，--scaffold 才返回 0；profile、渲染、结构校验或运行清单校验、工作区缺失或写入失败返回 1，目标缺失或已改返回 3，参数用法错误返回 2，非零一律不覆盖。Boot 骨架的 ${os} 是允许保留的槽位，不得渲染成 macos/linux/windows；${库名} 必须替换为实际库名。Boot 骨架没有 runtime start-all 就停止；路径校验的 ${os} 规则只在 boot 为真时生效，非 Boot prepare/apply 不要求 runtime 目录存在。catalog 列出但 SKILL.md 缺失或 name 不匹配仍记 missing；无对应 SKILL.md 才是 unknown。共享 OpenSpec 校验器只在 Boot 配置校验/骨架路径延迟加载；仅复制 f-workspace-rules 时 --help 与非 Boot 的 --prepare/--apply 不依赖 f-boot-rules。骨架模式不调用合并或审计子智能体，也不产生 REPORT 段。合并路径里 REPORT 仅是人类说明，不因措辞重试；审计对象是最终 AGENTS 与 config。检出判断在 f-workspace-git。 Windows 盘符或 UNC 绝对路径一律越界失败，即使工作区内存在同名文件；<os> 与非法 ${os} 路径不得通过校验。

### `find-skills`

**路径**：`skills/workflow/find-skills/`

#### 核心能力

在用户想找「会不会有现成 skill」时，用 `npx skills find/add/update` 与 skills.sh 排行榜发现、安装与更新技能，把需求映射到领域与任务再搜索。

#### 适用场景

用户问「怎么做 X」「有没有 skill」「能否扩展能力」，或希望为设计/测试/部署等领域寻找现成包时使用。

#### 主要覆盖内容

Skills CLI 关键命令、先看排行榜再 CLI 搜索、安装来源与更新流程、帮助用户判断任务是否足够常见。

#### 注意事项

先理解领域与任务再搜，避免盲目安装。安装后仍需按目标项目约定放入正确 skills 目录并必要时更新 lock。

### `grill-me`

**路径**：`skills/workflow/grill-me/`

#### 核心能力

作为入口触发 `/grilling` 流程：逐个决策追问、给出推荐答案、走完决策树依赖，直到双方共享理解后再行动。

#### 适用场景

用户明确要求 grill/质询、或要对方案做压力测试且只需会话、不强制同步写文档时使用。

#### 主要覆盖内容

仅作为启动 grilling 会话的薄封装入口；具体追问规则、单问单答与共识门槛见 grilling skill 正文。

#### 注意事项

实质规则在 `grilling`。需要边问边写 ADR/词汇表时改用 `grill-with-docs`。

### `grill-with-docs`

**路径**：`skills/workflow/grill-with-docs/`

#### 核心能力

组合 `/grilling` 与 `/domain-modeling`：一边拆决策树，一边把固化术语与架构决策写入 CONTEXT.md 与 ADR。

#### 适用场景

既要压力测试计划或设计，又希望会话结束留下可复用领域词汇表与架构决策记录（ADR）时使用。

#### 主要覆盖内容

质询节奏与领域建模落盘纪律的联合工作流；术语写入 CONTEXT.md，决策写入 docs/adr，细节仍分别遵循两个基础 skill。

#### 注意事项

必须同时遵循 grilling 与 domain-modeling。事实可查环境，决策须等人确认；未达成共识前不要开写实现。

### `grilling`

**路径**：`skills/workflow/grilling/`

#### 核心能力

对计划、决策或想法做无情面试：逐分支澄清依赖、每题给推荐答案、等人回复再继续；可查的事实自己查，决策留给用户。

#### 适用场景

用户要 stress-test 想法，或使用 grill 类触发语；在动手实现前需要把模糊方案问清楚时启用。

#### 主要覆盖内容

单问单答节奏、决策树遍历、推荐答案、环境探查与决策提问的分工、确认共识前不得擅自执行。

#### 注意事项

禁止一次抛多个问题以免干扰决策。未确认双方已达成共享理解之前，不要开始改代码或落地实现。

### `improve-codebase-architecture`

**路径**：`skills/workflow/improve-codebase-architecture/`

#### 核心能力

探索热点与浅模块，用深模块词汇提出加深机会，生成可视化 HTML 报告，再对用户选定的一项做 grilling，目标是提升可测性与 AI 可导航性；依赖 codebase-design 术语与可选 CONTEXT.md/ADR。

#### 适用场景

迁移或大规模重构前需要划清模块边界、找出耦合与难测接缝，或想把原生页面逻辑重组为更深接口时使用；适合 H5 改 React 时先梳理架构摩擦。

#### 主要覆盖内容

基于提交热点的范围选择、Explore 摩擦点、删除测试、HTML 报告产出与打开、选定机会后的质询流程，以及与 domain glossary/ADR 的衔接。

#### 注意事项

标记 disable-model-invocation，需显式触发。报告写在系统临时目录，不入库。上游已与 codebase-design 配套；本库 path 为 engineering 下正式 skill。

### `rea-analysis-optimization`

**路径**：`skills/workflow/rea-analysis-optimization/`

#### 核心能力

先钉住分析问题与独立正确性预言，再定位最早多余工作，按复用、投影下推、增量解码等策略改所有者实现，并用等价完整调查验证；也可给出有据的「不改」决定。

#### 适用场景

分析链路过慢、上下文膨胀、CPU/内存过高、缓存或查询设计存疑，且目标是分析路径而非整套 CI/测试套件优化时使用。

#### 主要覆盖内容

涵盖基线记录、预言构建、成本表与候选修正、Kuna 等案例参考、测量与正确性并重的验证方式，以及日常清理不必强行走本优化流程的边界。

#### 注意事项

性能测试只服务于明确性能目标或回归疑虑。禁止为「看起来更干净」引入无收益的缓存或编排层。CI/测试套件优化应改用专门审计技能。

### `rea-tool-design`

**路径**：`skills/workflow/rea-tool-design/`

#### 核心能力

按工具设计指南界定边界、输入输出与可发现性，对照现有最近似工具与实机工作流，区分复现缺陷、已知限制与设计机会，并给出验证与恢复策略。

#### 适用场景

新增或改造 REA 工具、评审 MCP/CLI 契约、澄清 Evidence 字段含义、做工具审计或需要在实现前写清边界与验证方式时使用。

#### 主要覆盖内容

覆盖审计流程、设计提案要素（边界、形状、Evidence、替代方案、验证）、provider 工作流核验，以及失败恢复与文档权威版本差异提醒。

#### 注意事项

以当前契约与实机能力为准，文档可能滞后。不要为追求 API 对等而忽视任务证据；实现与验证仍须遵守测试与贡献约定。

### `request-refactor-plan`

**路径**：`skills/workflow/request-refactor-plan/`

#### 核心能力

引导用户描述问题与方案，探查仓库现状与测试覆盖，界定范围内外，把改造拆成尽量小的可工作提交清单，并按模板整理问题陈述、方案、决策与测试约定。

#### 适用场景

要把原生 HTML/JS 迁到 React+Ant Design+Next，或任何大型重构需要先立 RFC/Issue、避免一步改崩时使用。

#### 主要覆盖内容

访谈步骤、选项对比、范围敲定、测试策略、tiny commits 计划模板（Problem/Solution/Commits/Decision/Testing/Out of Scope）。

#### 注意事项

上游路径在 deprecated 目录，仍可用但需知可能不再积极演进。创建 GitHub Issue 需仓库权限；也可只输出计划文本。与 grilling/openspec 可组合使用。

### `reverse-engineer-anything`

**路径**：`skills/workflow/reverse-engineer-anything/`

#### 核心能力

指导在依赖二进制、反编译、运行时观测或版本对比时接入 REA，按目标路由到原生/托管/Electron/固件/浏览器等工具链，并维护完整 Evidence；也可从抓包或实机导出 AgentEnv。

#### 适用场景

分析已发布包行为、比较版本差异、反编译关键逻辑、构建可复现的调查环境，或普通源码仓库工具无法支撑结论时启用；完整源码架构梳理则不必用 REA。

#### 主要覆盖内容

涵盖连接与恢复、目标分流、摘要优先工作流、多类制品指南入口，以及不把 skill 安装等同于 MCP/引擎已就绪的边界说明。

#### 注意事项

安装本技能不会自动注册 MCP 或引擎；插件安装例外。超时、权限与注册失败要按恢复指南处理，勿盲目重复 setup。结论须区分观测、推断与未知。
