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
| `f-boot-init` | `skills/workflow/f-boot-init/` | 从 fan-base 与 fan-base-vue3 初始化新项目。构建前核对 JDK，按用户给出的 Docker 目录写运行时 env，等待 360 秒，并报告子仓是否干净。 | 暂无 | [本仓库](../../.agents/skills/f-boot-init/SKILL.md) |
| `f-boot-rules` | `skills/workflow/f-boot-rules/` | 组装 Boot 规则与 OpenSpec 片段。write_openspec 在已有 config 上报告缺键，并核对带后端/前端标签的目录名与可换行的当前启用模块列表。 | 暂无 | [本仓库](../../.agents/skills/f-boot-rules/SKILL.md) |
| `f-enterprise-source-reverse-engineering` | `skills/workflow/f-enterprise-source-reverse-engineering/` | 面向双 PHP 遗留系统的项目强隔离、增量证据索引、可恢复运行与失败关闭质量门禁技能。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-enterprise-source-reverse-engineering/SKILL.md) |
| `f-project-runtime-manager` | `skills/workflow/f-project-runtime-manager/` | 按探测结果为 Java/Spring Boot 与 React/Next/Vue/Nuxt 等 Node 应用生成可移植启停脚本。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-project-runtime-manager/SKILL.md) |
| `f-workspace-git` | `skills/workflow/f-workspace-git/` | 判断操作落在哪个 Git 仓和检出，策略、授权与现场快照一致后才写 Git。 | 暂无 | [本仓库](../../.agents/skills/f-workspace-git/SKILL.md) |
| `f-workspace-rules` | `skills/workflow/f-workspace-rules/` | 解析技能 requires 闭包，说明规范文件如何组合，并用模板与 sync.py 补齐骨架。 | 暂无 | [本仓库](../../.agents/skills/f-workspace-rules/SKILL.md) |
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

克隆并改名后端与 Vue3 前端模板，完成身份迁移。阶段 4 前按 Maven 将使用的 JDK 核对 java.version，不够则切换 JAVA_HOME。构建后调用运行时脚本技能，把空的 JAVA_HOME 与 PORT_WAIT_SECONDS 写入运行时 env。用户给出 Docker 目录时解析 compose 与口令写入后端运行时 env。缺骨架由 f-workspace-git 整份写出；已有文件按 prepare、子智能体合并、apply 合并，再由 f-boot-rules 追加缺失的 boot 红线。然后做启停与接口界面验证，端口等待 360 秒。

#### 适用场景

用户要按 fan-base / fan-base-vue3 拉起新 Fan 项目，且未点名旧版 f-base-project-initializer 或 vben 流程时使用。

#### 主要覆盖内容

空目录确认与 Docker 目录收取、模板拉取与 origin 改名、工作区根 .gitignore、身份迁移、JDK 门禁、后端 package 与前端 build:prod、运行时脚本与 env 回写、检出骨架与固定顺序合并、start-all 与三步接口及可选界面验证、完成报告含 JDK 与 Docker 键名。

#### 注意事项

目标非空即停。Docker 输入只接受目录；没给目录则不询问、不改 Docker 相关 env；只给端口或口令则停。MySQL 口令读不到则停止。Redis 没有 --requirepass 时写空 FAN_REDIS_PASSWORD 并继续。容器未运行且未授权启动则停在阶段 5 之后。JDK 以 Maven 将使用的 java 为准。验证等待 360 秒。端口占用默认不杀，用户明确授权才杀并记录 PID。不改旧初始化技能，不调 create-agentsmd，不克隆 vben，不改 f-project-runtime-manager。未授权不建库、不推送。端口只写运行时 env。

### `f-boot-rules`

**路径**：`skills/workflow/f-boot-rules/`

#### 核心能力

持有通用红线、通用章节和 OpenSpec 的 boot 事实片段。正文在 references，第 10 节只在 boundaries.md。按 dialect、categories 和 mode 选择 init、sync 或 openspec。init 不写 AGENTS.md，只给出供缺失插入的片段。sync 在骨架合并之后只追加缺失的 boot 红线。openspec 在配置已存在时只报告缺键，并检查后端目录、前端目录是否以路径提及出现，以及模块名是否出现在当前启用清单。

#### 适用场景

初始化或同步 Boot 项目规则，选择 workspace、backend、admin-vue3 片段，或在已有 openspec 配置上只报告缺键时使用。

#### 主要覆盖内容

覆盖 dialect、categories、mode，以及 references 里的章节、方言、红线和 boundaries.md。RED-CO-01 至 RED-CO-05 不由本技能写入。categories 为空即停。write_openspec 可报告 schema、context、rules、operations、BASE_PACKAGE，以及因正文未出现目录名或模块名而报告的 BACKEND_DIR、FRONTEND_DIR、MODULE_LIST。

#### 注意事项

目标 AGENTS.md 没有 RED-CO-01 就停，不调用脚本。不认识的 dialect 或分类停。openspec 配置不存在时退出码 2，不创建文件；已存在时只报告缺键，不改文件。目录名须以 fan-idc/ 或 后端：fan-idc 这类路径提及出现，不得只命中 groupId 或工作区标题。模块名须出现在当前启用清单或模块标注中，不得只靠其他模板句子。已有编号正文不同则保留本地。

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

先探测工作区候选运行根与唯一主入口，再在 scripts/runtime/<os>/ 生成 start/stop/restart/status（多入口另有 *-all）；外置 config/*.env.example；按 PID、命令行与工作目录核对后停进程。进程库含 macos、linux 的 bash 与 windows 的 PowerShell 5.1，默认只生成当前系统。

#### 适用场景

用户要求项目启动脚本、本地前后端进程管理，或提到 spring.application.name、scripts/runtime、macos、linux、windows 时使用，覆盖单模块与多模块仓库。

#### 主要覆盖内容

候选根判定、Java 与 Node 主入口及脚本基名、run 与 jar 命令、PID 停止算法、gitignore 规则、再次生成时的差异确认。细节见 reference.md、examples.md，以及 templates 下 macos、linux、windows 三份进程库。

#### 注意事项

不改项目既有配置与源文件；主入口不明确时只列候选并等待。禁止 killall、pkill、taskkill /IM java 和按进程名模糊匹配。已有脚本不一致时先展示 diff，真实 .env 永不覆盖。三份进程库必须原样复制。Fan 本地自建 skill。

### `f-workspace-git`

**路径**：`skills/workflow/f-workspace-git/`

#### 核心能力

没有结构化策略时只返回现场查询并拒绝写入。决策存在时先匹配授权，再复核项目根、仓根、HEAD、分支、引用和路径范围。祖仓写入若包含子仓路径、切换祖仓分支或创建祖仓 worktree，拒绝且不改 Git。缺文件时整份写出 f-workspace-rules 的模板，写到判定出的工作区根，不写到祖先仓根。

#### 适用场景

需要判断当前目录属于祖仓还是子仓、选择主检出或子仓 .worktrees，或在授权后执行 Git 写入、补齐检出节模板时使用。

#### 主要覆盖内容

覆盖 RED-CO-01 至 RED-CO-05、五步检出判断、开发线与测试线来源，以及现场复核脚本。测试线不存在时不创建。空 .git 且 toplevel 指向祖先仓时，工作区仍是该目录。

#### 注意事项

不写规则文件，不调用 f-boot-rules，不读 dialects.yaml。文档没写分支名时只读 project.yaml 的 development、feature、featureTest。未点名不 push。子仓要同时开发另一条分支时，只用该子仓根下的 .worktrees。

### `f-workspace-rules`

**路径**：`skills/workflow/f-workspace-rules/`

#### 核心能力

运行前读取各入口 frontmatter 的 requires，依赖名必须是 catalog 技能名。scripts/resolve_requires.py 计算传递闭包，输出 resolved_skills 与 excluded_skills。缺少依赖、未知技能、循环或版本不兼容时，不可拆分的写动作停止。通用骨架在 references 的 AGENTS.md 与 openspec.yaml。sync.py 的 --prepare 只读拼出模板、已有文件和项目事实；项目一句话跳过单独的无和单独的无。，回退到 README、project.yaml 的 project.name 或工作区目录名。合并执行把 prepare 全文和 merge-prompt.md 交给新的子智能体，返回值匹配 MODEL_RE。--apply 从标准输入读三段文本，概述第一句为无或无。时拒绝落盘。

#### 适用场景

要计算某入口会加载哪些技能、排除哪些领域，或用 --prepare 取出合并材料、用 --apply 落盘校验后的 AGENTS 与 OpenSpec 时使用。

#### 主要覆盖内容

覆盖依赖闭包、通用骨架模板、项目一句话生成和规范文件组合。不解释 Java、Vue 或项目字段，也不实现规则文件事务。检出判断交给 f-workspace-git。审计要求项目一句话位置是事实中的句子，不能是无，也不能是无。

#### 注意事项

只读诊断在依赖有问题时可以继续。不回退旧规则正文。模板文件不写具体项目事实。单独一行的无和单独一行的无。都不是可用句子。--apply 在项目概览第一句非空正文为无或无。时返回校验失败。--prepare 在工作区已有 project.yaml 时读取方言和目录，用来替换 Boot 配置片段。检出判断在 f-workspace-git。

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
