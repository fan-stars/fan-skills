---
name: f-boot-init
description: >-
  Use when initializing a new project from the fan-base and fan-base-vue3
  templates, or when the user says f-boot-init, 初始化 Fan 项目, or
  fan-base-vue3. Do not use when the user names f-base-project-initializer,
  f-base-project-initializer-cn, or fan-base-vben.
requires:
  - f-boot-core
  - f-boot-rules
  - f-workspace-git
  - f-workspace-rules
  - f-project-runtime-manager
---

# f-boot-init

从 `git@gitee.com:fan-stars/fan-base.git` 与 `git@gitee.com:fan-stars/fan-base-vue3.git` 在空工作区做出新项目。细节替换见 [reference.md](reference.md)。

## 何时停

- 写动作开始前运行闭包解析。`ok` 不为真则停止，不 clone、不写工作区。
- 目标目录已存在且非空：停止，不覆盖。
- 用户点名 `f-base-project-initializer`、`f-base-project-initializer-cn` 或 `fan-base-vben`：本技能不接手。
- 不改这两份旧技能的任何文件。
- 不调用 `create-agentsmd`。执行初始化时不改已经生成到工作区的运行脚本；只按本技能约定读取 `f-project-runtime-manager` 的输出并写运行时真实 env。
- 不克隆 vben。用户没给目标远程时不新建远程、不推送。
- 目标远程地址无法解析为 SSH/HTTPS 仓库地址（本地路径、`file://`、缺少 owner/repo 等），或地址形式不支持：在身份检查前停止并报告。后端、前端目标远程是两个独立可选的目标：只给一个时只改对应仓库，另一个保持现状。
- 未经开场或现场明确授权不建库、不改名、不删库。
- 不改仓库 `.env`、`.env.local`、`application*.yaml` 来应付端口、验证码、租户或加密。端口只写运行时 env。
- 工作区根 `.gitignore` 不可写，或已是符号链接、非普通文件（目录、FIFO 等）、不可读、硬链接数 > 1：停止，不进入阶段 3。
- 用户只给了 Redis 的端口或口令、没给 Docker 目录：停在阶段 1，要求补目录，不搜索 Redis，不把端口口令直接写进 env。
- 给出的 Docker 目录路径不存在或不是目录：停在阶段 1，报告该路径。
- 读不到后端根 `pom.xml` 的 `java.version`，或找不到主版本足够的 JDK：停在阶段 4 前，不跑 `package`。
- pnpm 与 `packageManager` 不一致且用户拒绝 corepack，或 corepack 后版本仍不一致：停在阶段 4，报告“Node 版本预检未能完成”。
- compose 文件不存在、端口映射读不到：停止并报告缺哪一项，不写半套 env，不改仓库配置。Redis 没有 `--requirepass`：写空 `FAN_REDIS_PASSWORD`，继续。
- 容器未运行且未授权启动：询问跳过启动验证或停止。选停止或未答复：停在当前步。选跳过则继续阶段 6。
- 选择框未答复视为未授权，停在当前步。
- `check_identity.py` 非零（仓库身份残留或文档家目录绝对路径）：停在该阶段，不进入下一阶段。
- 前一阶段失败就不进入下一阶段。用户选择跳过启动验证不是失败。

## 阶段

```text
- [ ] 1. 确认项目名与空目标目录；开场询问端口清理和是否允许建库；收取 MySQL/Redis Docker 目录
- [ ] 2. 拉取并改名，origin 改名为 fan-base，解除上游；按需为后端/前端写目标 origin（加 origin 前先核对仓库名一致，不一致弹框；不设置 tracking、不 fetch、不 merge、不 push）；写工作区根 `.gitignore`
- [ ] 3. 身份迁移（见 reference.md）；迁移后运行 `check_identity.py --scope repos`。没有 `<parent>` 的 pom 只改自身 `groupId` 与根 artifact，不要求 parent 块
- [ ] 4. JDK 门禁后后端 mvn clean 与 package；`engines.node` 非空时运行 `check_node_engines.py` 预检；只要声明了 `packageManager`，即使 `engines.node` 为空也要核验 pnpm 并在不一致时询问 corepack；通过后用同一已验证 pnpm 安装与 build:prod
- [ ] 5. 调用 f-project-runtime-manager；脚本按 `f-project-runtime-manager` 的 `reference.md` 的 `## 7. 生成前复查` 先静态项再空跑 `*-status`；返回后写空的 `JAVA_HOME`、`PORT_WAIT_SECONDS`、`SERVER_PORT`、`VITE_PORT`、`VITE_PROXY_TARGET`，用户明确授权端口清理时写 `ALLOW_KILL_PORT=1`（已有非空不覆盖）；随后查找 MySQL、预检项目库并写入全部 `FAN_DB_*`；有 Redis 目录则写 Redis env
- [ ] 6. 先写并校验 `.fan-skills/f-boot/project.yaml`；缺则 `f-workspace-git` 写出原始模板；`f-workspace-rules` 的 `--scaffold --database-name`；`f-boot-rules` 的 `sync`；`write_openspec.py` 共享校验；`f-boot-core` 的 `check-project.py` 复验；缺则写 `.fan-skills/f-boot/README.md`、`known-issues.md`；`check_identity.py --scope all`
- [ ] 7. 未跳过验证时，启动前检查运行时有效端口；占用时按 `ALLOW_KILL_PORT` 字面规则清理，或询问清理/换端口/停止；`start-all` 由运行时进程库按 `packageManager` 解析 pnpm；启动后接口三步，界面三点可用备用浏览器工具；端口等待 360 秒；第 2 步登录前记录应用日志字节偏移，响应后只读新增切片；登录失败时用 `classify_login.py` 分类；成功不跑分类器
- [ ] 8. 身份迁移提交询问、按 `RED-CO-04` 报告脏工作树与测试线状态后写完成报告
```

项目名规范成小写短横线，与原话不同先确认。规范化后再匹配 `^[a-z0-9][a-z0-9-]*$`；不匹配就停，不改名。`BACKEND_DIR` 等于项目名。`FRONTEND_DIR` 加 `-vue3`。`MAVEN_GROUP_ID` 为 `cn.fanstars.` 加项目名。库名把短横线换成下划线。Java 包名保持 `cn.fanstars`。

## 选择框

技能正文写“弹出选择框”。当前环境若有结构化选择工具就用它；没有则列出同样选项请用户回复。未答复视为未授权，停在当前步。句式见 reference.md。

阶段 1 在收取项目名之后、clone 之前，开场询问端口清理和是否允许建库：

1. 启动验证时若端口被占用，是否允许清理对应进程？允许 / 不允许。
2. 若项目库不存在，是否允许创建并导入基线 SQL？允许 / 不允许。

开场允许清理：阶段 5 按现规则把两份真实 env 的空 `ALLOW_KILL_PORT` 写成 `1`。开场不允许：不写 `1`。阶段 7 若端口仍被占用，再弹出：清理占用进程、改用新端口、停止。

开场允许建库：启动前发现库不存在时直接建库并导入，不再重问。开场不允许：发现缺库时再问是否建库。

阶段 1 收取 MySQL/Redis Docker 目录。Docker 输入只接受目录。用户在初始化请求里给出 MySQL 目录、Redis 目录或两者：记下这些路径，供阶段 5 之后使用。用户没给 MySQL 目录：阶段 1 不询问，阶段 5 之后没给 Docker 目录时查找宿主机 MySQL 与 Docker MySQL。用户只给了 MySQL 端口或口令、没给目录：记下，阶段 5 之后先查找；查找之后用户给出目录、宿主机端口或口令后，先带对应参数重跑 `resolve_mysql.py`，再写 `FAN_DB_*` 或导入。宿主机也连不上且始终给不出目录：停止，不把口令写进仓库。Redis 仍只处理用户给出的 Redis Docker 目录，没给目录不搜索 Redis。给出的路径不存在或不是目录：停在阶段 1，报告该路径。

## 目标远程与身份检查

后端目标远程、前端目标远程是两个独立可选的目标，可以只给一个或都给。模板始终来自 `fan-stars/fan-base` 与 `fan-stars/fan-base-vue3`。clone 后把模板 `origin` 改名 `fan-base` 并解除当前分支 tracking。给了哪个目标，就只在该仓库把该地址添加为新的 `origin`，不设置 tracking，不 fetch、不 merge、不 push；可只读查询目标是否为空并写进报告。没给目标的仓库保持现状，不新建 origin。报告分别写后端、前端仓库的来源、模板 URL、目标 URL（如有）、跟踪状态与未推送事实。

目标仓库名用 `python3 <skills-root>/f-boot-init/scripts/target_repo_name.py --url <目标地址>` 解析，不手写正则；解析失败按「何时停」处理。加 `origin` 前分别对比：后端目标远程的仓库名去掉 `.git` 后与 `PROJECT_NAME` 比较，前端目标远程的仓库名去掉 `.git` 后与 `FRONTEND_DIR` 比较，只给了哪个目标就只检查哪个，不读尚未写出的 `project.yaml`。任一不一致：在 `git remote add origin` 之前弹出选择框，选项为「仍使用该目标远程」和「停止」；未答复视为未授权，停在当前步，不添加 `origin`。选仍使用该目标远程：只继续添加 `origin`，不 tracking、不 fetch、不 merge、不 push。报告写明项目名、前端目录名、目标仓库名，以及用户是否确认沿用。

阶段 3 身份迁移（含 reference.md 的 Maven、nginx、package.json 规则）完成后，先运行仓库 token 扫描：

```bash
python3 <skills-root>/f-boot-init/scripts/check_identity.py --workspace <工作区> --project <项目名> --backend <后端目录> --frontend <前端目录> --scope repos
```

给了前端目标远程时加 `--frontend-target-url <URL>`；后端目标远程不影响前端 `package.json`。退出 0 且标准输出为 `PASS` 才进入阶段 4；非零停在阶段 3，按 stderr 的相对路径、行号与类别修复后重跑，不改检查器或用放行模板 URL 掩盖残留。

阶段 6 在 `.fan-skills/f-boot/README.md`、`known-issues.md` 都写完后、进入阶段 7 前，用同一检查器执行 `--scope all`（有前端目标远程时同样带 `--frontend-target-url <URL>`）。完整检查同时覆盖仓库 token 与文档家目录绝对路径；非零停在阶段 6，不进入阶段 7。报告写 `PASS` 与检查器路径 `f-boot-init/scripts/check_identity.py`，不靠人工声称扫描无残留。检查器只读，命令行、输出格式与放行范围见 reference.md。

## JDK 门禁

阶段 4 开始前：

1. 读后端根 `pom.xml` 的 `java.version`。读不到就停，报告缺字段。
2. 判定 Maven 将使用的 JDK：已设置 `JAVA_HOME` 时用 `$JAVA_HOME/bin/java`，否则用 `PATH` 上的 `java`。读该 `java` 的主版本。
3. 该主版本大于或等于要求：继续。若此时 `JAVA_HOME` 未设置，把该 `java` 所属的 JDK 根目录记为后续构建用的 `JAVA_HOME`。
4. 该主版本低于要求：按这个顺序找足够新的 JDK：当前 `JAVA_HOME`（若有）；`PATH` 上的 `java`；常见安装位置 `/usr/lib/jvm`、`/usr/java`、`/opt/java`、`$HOME/.sdkman/candidates/java`、`$HOME/devenvi`。`$HOME/devenvi` 与 `$HOME/devenvi/jdk*` 只收集目录内有 `bin/java` 的实际目录，按目录名排序，不写死某一台机器的版本号路径。找到后，本阶段后续 `mvn` 都使用该 `JAVA_HOME`。找到足够新的版本就自动切换并报告，不弹框询问是否切换 JDK。
5. 找不到：停止，报告要求的主版本和 Maven 将使用的主版本，不跑 `package`。

## 构建与脚本

后端两条都要成功，且 `fan-server/target/fan-server.jar` 非空：

```bash
mvn clean
mvn -pl fan-server -am package -DskipTests
```

前端没有 pnpm 就停。阶段 4 前端安装前：前端 `package.json` 的 `engines.node` 存在且非空时运行独立 Node engines 预检。只要声明了 `packageManager`，即使 `engines.node` 为空也要核验 pnpm 并在不一致时询问 corepack。`engines.node` 缺失或为空且未声明 `packageManager` 时，才允许直接使用 PATH 上的 pnpm。

```bash
python3 <skills-root>/f-boot-init/scripts/check_node_engines.py --package-json <FRONTEND_DIR>/package.json
```

预检不读取项目 `node_modules`，在系统临时目录先用空的临时工作目录解析 pnpm：声明了 `packageManager` 时，`packageManager` 必须为 `pnpm@<版本>`（仅支持 pnpm；缺失版本、范围、其它包管理器或带多余字段都按退出 1 的 `NODE_ENGINE_GATE=error` 失败，不调用安装）；运行 `pnpm --version` 核验实际版本，必须与声明版本精确一致。pnpm 与 `packageManager` 不一致时询问 corepack：弹出选择框，选项为用 corepack 启用声明的 `pnpm@<版本>` 并在本次后续命令中使用该已验证可执行文件，或停止初始化。用户同意后，禁止 `corepack enable`，禁止全局 `prepare --activate`；解析出的 pnpm 必须再次 `--version`，与声明版本精确一致才继续，然后用 `--pnpm <已验证路径>` 重跑预检。corepack 不可用、下载失败或版本仍不一致：报告“Node 版本预检未能完成”，停止。不退用 PATH 上的其它版本，不改 `package.json`。未声明 `packageManager` 时，仍允许 PATH 上的 pnpm，不弹这框。不一致、无法解析或核验失败（包管理器不可用、Corepack/版本切换、网络、超时等）且用户未授权 corepack 时，都按退出 1 的 `NODE_ENGINE_GATE=error` 停止，不能退用 PATH 上的其它版本，也不能冒充 `unsupported_engine`。未声明 `packageManager` 时允许 `PATH` 上的 pnpm，并记录实际版本与来源。解析成功后，在系统临时目录只放一个探针 `package.json`（固定探针名、`private: true`、复制源 `engines` 与 `packageManager`），以 `--ignore-workspace` 隔离祖先 pnpm workspace（即使 TMPDIR 位于 pnpm workspace 内也不读取祖先 workspace），用同一个已验证的 `pnpm` 可执行文件运行 `pnpm install --ignore-scripts --ignore-workspace --config.engine-strict=true`，结束即删除临时目录；预检命令 30 秒超时。stdout 单行 `NODE_ENGINE_GATE=skip|pass|unsupported_engine|error`，标准错误输出实际 `pnpm` 版本与来源（`packageManager` 或 `PATH`）及失败摘要：退出 0（`skip` 或 `pass`）才继续；任何非零立即停在阶段 4、前端 build:prod 之前：退出 3（`unsupported_engine`，pnpm 输出含 `ERR_PNPM_UNSUPPORTED_ENGINE`）报告 `engines` 不满足（node/pnpm 等）及当前/要求版本等相关信息；退出 1（`error`，包文件无效、packageManager 形式不支持、pnpm 不可用、版本核验不一致、版本切换/网络、权限、超时等其它预检失败）报告“Node 版本预检未能完成”及 stderr 原错误摘要，不冒充 engines 不满足。预检通过后，真实安装必须使用同一个已验证的 `pnpm` 可执行文件运行 `pnpm install --frozen-lockfile --config.engine-strict=true`，不重新解析或切换到 PATH 上的其它版本。`engines.node` 缺失或为空时跳过预检，实际安装保持原命令 `pnpm install --frozen-lockfile`，不带 `--config.engine-strict=true`，不启用 engine-strict。跳过预检不等于跳过 `packageManager` 核验：脚本因 `engines.node` 为空返回 `NODE_ENGINE_GATE=skip` 时，若已声明 `packageManager`，仍用将要执行安装的 pnpm 运行 `--version`，必须与声明版本精确一致；不一致时询问 corepack，同意后用已验证可执行文件安装，不得因为 skip 就改用 PATH 上的其它版本。预检与真实安装使用与项目声明一致的 pnpm（优先项目 `packageManager` 固定版本并核验精确匹配，否则 `PATH` 上的 pnpm；corepack 核验后改用已验证路径），并记录实际使用的 pnpm 版本及其来源（`packageManager`、`PATH` 或 corepack 核验后的已验证路径）；版本切换或网络导致无法完成时按退出 1 报告“Node 版本预检未能完成”，不冒充 engines 不满足。不修改 `package.json` 或 `.nvmrc`，不自行安装 Node。`build:prod` 的产物目录读该 mode 的 `VITE_OUT_DIR`，当前模板是 `dist-prod`，目录非空才算过。阶段 7 的 `start-all` 由运行时进程库按 `packageManager` 解析 pnpm，不再依赖初始化会话临时前置的 PATH。`node_modules` 缺失时的自动 `install` 与随后的启动都走同一套解析。初始化不得把本机 pnpm 绝对路径写进提交物。

然后调用 `f-project-runtime-manager`。该技能不可用就停，不手写第二套脚本。执行初始化时不改已经生成到工作区的运行脚本；只按本节约定写运行时真实 env。脚本已存在且与探测不一致时，先给差异，确认前不覆盖。技能返回后，脚本按 `f-project-runtime-manager` 的 `reference.md` 的 `## 7. 生成前复查` 清单核对，不另写第二套清单：先做全部静态项（Windows 无 PowerShell 时静态核对并写明未实机验证），再空跑每个 `*-status` 确认不启动进程。静态项或空跑失败：停在阶段 5，不继续写初始化要写的真实 env 字段，不进入阶段 6。核对通过后，若后端运行时 env 没有非空 `SERVER_PORT`，写入探测到的后端 `server.port`，当前模板是 `48080`。已有非空值不覆盖。若 `scripts/runtime/${os}/config/${前端基名}.env` 没有非空 `VITE_PORT`，写入 `VITE_PORT=5173`。只有空值不算已配置。若前端运行时 env 的 `VITE_PROXY_TARGET` 为空，写成 `http://127.0.0.1:<后端有效端口>`。后端有效端口取运行时 env 的非空 `SERVER_PORT`，否则取 `server.port`。已有非空值不覆盖。空的 `SERVER_PORT=` 在填入之前仍由运行时跳过，yaml 或缺省端口保持有效。用户确认换端口时除外：覆盖写入对应应用的 `SERVER_PORT` 或 `VITE_PORT`，后端换端口同时覆盖 `VITE_PROXY_TARGET`。

阶段 5 返回后：若后端运行时 env 的 `JAVA_HOME` 为空，写入阶段 4 选定的 `JAVA_HOME`；已有非空值不覆盖。若后端与前端运行时 env 的 `PORT_WAIT_SECONDS` 为空，写成 `360`，即 `PORT_WAIT_SECONDS=360`；已有非空值不覆盖。不改运行时技能的 180 秒缺省。

阶段 5 返回后，只有用户明确授权端口清理时，才用这一次授权同时覆盖后端与前端两个 env（两份真实运行时 env），完成 `ALLOW_KILL_PORT` 写入：每份 env 的键不存在或值为空时写入 `ALLOW_KILL_PORT=1`，已有非空值不覆盖；未授权时不写 `1`，仍保持 example 的空值默认关闭。授权只覆盖这两份真实 env 的这一个键，不修改运行时技能的 example、模板或脚本，也不手工杀 PID；阶段 7 的实际清理由 `f-project-runtime-manager` 的运行时按各应用 env 的字面规则统一执行。阶段 7 清理生效不要求本次授权：既有 env 已按字面规则为 `ALLOW_KILL_PORT=1` 时，即使本次未获授权也照常交给运行时清理；本次授权但已有非空值不是 `1` 时不得覆盖，只报告并停止。

## 库查找与预检

阶段 5 运行脚本生成之后、阶段 6 之前，调用 `resolve_mysql.py` 完成库查找、选定实例、预检，并把 `FAN_DB_HOST`、`FAN_DB_PORT`、`FAN_DB_USERNAME`、`FAN_DB_PASSWORD`、`FAN_DB_NAME` 写入后端真实 env。没给 Docker 目录但找到了服务，也必须在这时写入，不得留空让启动落到模板缺省 `3306` / `123456`。用户选择跳过启动验证时，仍尽量写入已确认的连接；写不成也不阻止阶段 6。

```bash
MYSQL_PWD=<口令> python3 <skills-root>/f-boot-init/scripts/resolve_mysql.py [--docker-dir <目录>] [--host-port <端口>] [--source host|docker] [--container <名>] [--password-file <文件>] --database-name <库名>
```

查找顺序固定，细节与口令重读见 reference.md。已确认口令通过环境变量 `MYSQL_PWD` 传入，或写入已忽略的临时文件并传 `--password-file`。不要把口令放到命令行参数上，也不要打印 `MYSQL_PWD` 或口令文件内容。未设置 `MYSQL_PWD` 且未传 `--password-file` 时宿主机预检按空口令。未传 `--host-port` 时忽略已记录的非 3306 端口，脚本仍查 `3306`。用户给出目录、宿主机端口或口令后，先带对应参数重跑 `resolve_mysql.py`，再写 `FAN_DB_*` 或导入：有目录传 `--docker-dir`，有宿主机端口传 `--host-port`，有口令则设置 `MYSQL_PWD` 或传 `--password-file`。用户选定宿主机后，带 `--source host` 与该端口的 `--host-port` 重跑。用户选定无目录的 Docker 容器后，带 `--source docker` 与 `--container` 重跑。候选带 `docker_dir` 则用 `--docker-dir` 重跑。

1. 用户给了 MySQL Docker 目录：只解析该目录。容器未运行则到现场问是否启动。
2. 没给 Docker 目录时查找宿主机 MySQL 与 Docker MySQL。先列出 Docker 中映射了容器 `3306` 的运行中容器，记下它们发布到宿主机的端口。这些端口上的监听算 Docker MySQL，不算宿主机 MySQL。本机项目库常见映射是 `6033:3306`，不得把 `3306` 监听一律当成宿主机服务。
3. 再查宿主机：仅当某个非 Docker 发布端口在监听，或 `mysql` 能连上且该端口不属于上一步的 Docker 映射时，才视为宿主机 MySQL。
4. 只找到一个 Docker MySQL，且宿主机没有独立 MySQL：报告容器名和发布端口后采用。只找到宿主机 MySQL，且没有 Docker MySQL：采用宿主机。Docker 与宿主机同时存在，或 Docker 找到多个：列出每一项的来源、容器名或主机、端口，让用户选一个。禁止静默挑选，禁止在未选定前建库。用户选定宿主机后，带 `--source host` 与该端口的 `--host-port` 重跑。用户选定无目录的 Docker 容器后，带 `--source docker` 与 `--container` 重跑。
5. 没给目录时，也列出已停止、但映射了容器 `3306` 的 Docker MySQL。若运行中的服务都没找到、但存在这类已停止容器，先列出它们，用户选中后到现场问是否启动。
6. 运行中和已停止的候选都没有：询问本机是否有数据库。没有：选择跳过启动验证，或停止。有：请用户给出 Docker 目录，或给出宿主机端口与口令。用户给出目录、宿主机端口或口令后，先带对应参数重跑 `resolve_mysql.py`，再写 `FAN_DB_*` 或导入。

发现 JSON 不包含口令值，只含 `has_password`、`password_empty`、`password_source`。写入 env 前必须重读口令：给了 Docker 目录则读该目录 `.env` 的 `MYSQL_ROOT_PASSWORD`，否则 compose 同名变量；compose 或 `.env` 里仍是未解析的 `${MYSQL_ROOT_PASSWORD}`、`${MYSQL_ROOT_PASSWORD:-...}` 或 `$MYSQL_ROOT_PASSWORD` 时，视为没有口令并询问。发现的容器先 `docker inspect` 读 `MYSQL_ROOT_PASSWORD`，再读 compose 目录 `.env`；不要打印或记录 `docker inspect` 的环境变量，包括 `MYSQL_ROOT_PASSWORD`。宿主机先试空口令，再询问。读不到口令就询问，不写仓库。询问到口令后，设置 `MYSQL_PWD` 或使用 `--password-file` 重跑预检，再写 `FAN_DB_*` 或导入。口令只写入已忽略的运行时 env，不写仓库 `.env`、`application*.yaml`、`AGENTS.md`、`config.yaml`。example 口令位保持运行时技能的 `change-me`。只要最终确认的 MySQL 口令是空字符串，运行时 env 必须写成空的 `FAN_DB_PASSWORD`，不得写成 `change-me`，以便启动进程看到空口令并覆盖 yaml 缺省。`FAN_DB_HOST=127.0.0.1`，`FAN_DB_USERNAME` 缺省 `root`。容器没有对应 compose 目录也可以继续：预检和建库走 `docker exec`。

找到服务后，用只读查询判断项目库是否存在。Docker 用 `docker exec` 执行 `SHOW DATABASES LIKE '<库名>'`。宿主机有 `mysql` 客户端则同样查询。没有客户端但端口在监听：询问口令后仍无法查询时，退回启动日志分类，不假装已经预检成功。询问到口令后，设置 `MYSQL_PWD` 或使用 `--password-file` 重跑 `resolve_mysql.py` 再预检。不新增必须安装的 MySQL 客户端。

项目库不存在：

- 已授权建库：`CREATE DATABASE`，字符集 `utf8mb4`，再按后端 `sql/mysql/README.md` 的空库顺序导入 `fan-module-system.sql`、`fan-module-infra.sql`、`fan-quartz.sql`。不执行删库脚本。导入后继续阶段 6，再进入阶段 7。可用 `resolve_mysql.py --sql-dir <后端>/sql/mysql`，并带上已确认的 `--docker-dir`、`--host-port`、`--source`、`--container`，口令通过 `MYSQL_PWD` 或 `--password-file` 传入。`need_choice` 为真时不得带 `--sql-dir`。
- 未授权：询问是否建库。拒绝或未答复：可改选跳过启动验证，或停止。不启动。
- 已授权或用户当场同意建库，但既没有 `mysql` 客户端、也不能 `docker exec`：停止并说明无法建库。选择框：提供 Docker 或客户端后重试、跳过启动验证、停止。不自动安装客户端，不假装已经建库。
- 导入失败则停止，保留已创建的库，报告失败文件，不自动 DROP。

项目库已存在，选择框：

- 沿用现库，继续启动验证
- 换一个新库名并创建。新库名默认 `<原库名>_init`，用户可改。库名必须匹配 `^[A-Za-z0-9_]+$`。名字不合法或已经存在时，不得导入，重新询问另一个名字。只写运行时 `FAN_DB_NAME`，创建并导入新库，不删旧库
- 跳过启动验证
- 停止

跳过启动验证后继续阶段 6：无论停在容器未启动、缺库、已有库还是无法建库，只要用户选跳过，都继续完成阶段 6 骨架、说明文档和身份检查。不跑 `start-all`，不跑接口和界面。阶段 8 仍做身份迁移提交询问和完成报告。报告写明验证未执行及原因。

Redis 目录：仅当阶段 1 记下了 Redis 目录时，才读 compose。宿主机端口取映射到容器 `6379` 的宿主机端口。口令从 compose `command` 的 `--requirepass` 读取；没有 `--requirepass` 则写空，表示无密码，继续。有 `--requirepass` 但读不到值：停止。写入：`FAN_REDIS_HOST=127.0.0.1`、`FAN_REDIS_PORT`、`FAN_REDIS_PASSWORD`。`FAN_REDIS_DATABASE` 保持 `0`，除非用户另行指定。没给 Redis 目录不搜索 Redis。

容器是否在运行：用 compose 里的 `container_name`，没有则用服务名，再查 `docker ps`。容器未在运行：报告容器名与目录，询问是否启动。未授权不执行 `docker-compose up`，也不执行 `docker compose up`。用户拒绝启动或未答复：可改选跳过启动验证，或停止。选跳过则继续阶段 6，不启动。

## 工作区忽略

阶段 2 全部改名完成后，在工作区根 `.gitignore` 写 `/${BACKEND_DIR}/`、`/${FRONTEND_DIR}/` 两条锚定规则。文件已存在时只追加缺失行；符号链接、非普通文件（目录、FIFO 等）、不可读、不可写、硬链接数 > 1 都停机。命令、反例与四层验证见 reference.md「工作区 .gitignore」。

## 骨架

阶段 6 顺序固定：写并校验 `.fan-skills/f-boot/project.yaml` → 缺文件时由 `f-workspace-git` 写出原始模板 → `f-workspace-rules` 的 `sync.py --scaffold --database-name` → `f-boot-rules` 的 `sync` → config 共享校验 → `f-boot-core` 的 `check-project.py` 复验 → 缺则写 `.fan-skills/f-boot/README.md` 与 `known-issues.md` → `check_identity.py --scope all`。任一非零都停，不覆盖文件，不进入阶段 7。

1. 先写并校验 `.fan-skills/f-boot/project.yaml`。项目事实交给 `f-boot-core`，`check-project.py` 退出 0 才继续。`project.yaml` 已存在时整份不动，缺键就停并列出键名。写 `project.yaml` 时，若 `reference/` 已存在，写入 `repositories.reference.path: reference` 与 `readOnly: true`。阶段 6 开始前，`reference/` 可以存在；其他阶段 1 之后新出现的不明目录停下来问。`docs/` 不存在不停。
2. 缺 `AGENTS.md` 或 `openspec/config.yaml` 时，调用 `python3 <skills-root>/f-workspace-git/scripts/write_templates.py --workspace <工作区根>` 写出 `references/` 原始模板，写到判定出的工作区根，不写到祖先仓根。只写缺的那份，已有文件不覆盖；不手工复制模板。本技能不创建这两个文件。
3. 调用 `f-workspace-rules` 的 `scripts/sync.py --scaffold --workspace ${工作区根} --database-name ${库名}`。库名必须传 `--database-name`，值是项目名，短横线换成下划线，不得省略。返回 0 才继续；返回 1（profile、渲染、结构校验或写入失败）或 3（目标缺失、符号链接或不是原始模板）都停，不覆盖文件；返回 2 是用量错误。该模式只接受原始模板，未改过的原始模板会被替换为确定性 Boot 骨架；已有自定义内容就停，不降级成 9 节通用模板。禁止用 16 节顺序合成并覆盖骨架。
4. 返回 0 后，`AGENTS.md` 已含 `RED-CO-01`，才调用 `f-boot-rules` 的 `sync`，只追加缺失的 boot `RED-*`。没有 `RED-CO-01` 就停，不调用 `sync`，也不自己写入这五条。第 10 节来自 `f-boot-rules` 的 `references/boundaries.md`，本技能不复制后三节正文。
5. `openspec/config.yaml` 已存在时运行下面的 `write_openspec.py`。共享校验无结构错误、CLI 退出 0 且标准输出唯一一行是 `没有缺键` 才继续；否则停在阶段 6，不进入阶段 7。文件已存在时只读校验结构、缺键与残留，不改文件。本技能不创建该文件。标准输出只有一行：`结构错误：` 接结构错误路径（退出 1）；或 `缺键：` 接缺失的名字（退出 0，仅在没有结构错误时）；或 `没有缺键`（退出 0）。顶层键缺失属于缺键；结构错误优先于缺键报告。缺键名字可以是 `schema`、`context`、`rules`、`operations`、`BASE_PACKAGE`，也可以是残留 token：`PROJECT_NAME`、`BACKEND_DIR`、`FRONTEND_DIR`、`MAVEN_GROUP_ID`、`MODULE_LIST`、`${名}`、`${scope}`、`{server}`、`{dependencies}`、`{common}`、`{frameworkGlob}`、`{mqModule}`。`BACKEND_DIR`、`FRONTEND_DIR`、`MODULE_LIST` 也会在正文未出现带 `后端`/`前端` 标签的目录名，或 `当前启用` 列表（含换行续行）未出现某个模块名时报告。
6. 骨架与 config 校验通过后，用 `f-boot-core` 的 `check-project.py` 复验 `project.yaml`，退出 0 才继续；非零就停在阶段 6，不进入阶段 7。
7. 复验通过后，同目录缺了才写 `.fan-skills/f-boot/README.md`（按 reference.md 的模板，只写工作区相对路径或 `<skills-root>` 等明确占位符，不写本机家目录绝对路径）和 `known-issues.md`；已有文件不覆盖。写完后、进入阶段 7 前运行 `f-boot-init/scripts/check_identity.py --scope all`（有前端目标远程时加 `--frontend-target-url <URL>`）：退出 0 且标准输出为 `PASS` 才继续；非零停在阶段 6，按 stderr 的相对路径、行号与类别修复后重跑。

| 文件 | 缺失 | 已存在 |
|---|---|---|
| `AGENTS.md` | 不由本技能创建。`f-workspace-git` 整份写出原始模板 | 不覆盖。只有仍是原始模板时才由 `--scaffold` 替换为 11 节 Boot 骨架；不是原始模板就停。禁止用 16 节顺序覆盖。已有 `RED-CO-01` 后才 `sync` 追加缺失的 boot `RED-*`。不复制 `boundaries.md` |
| `.fan-skills/f-boot/project.yaml` | 先写并校验，按 v2 契约写 | 整份不动。缺键就停并列出键名 |
| `openspec/config.yaml` | 不由本技能创建。`f-workspace-git` 写出原始模板 | 不覆盖。只有仍是原始模板时才由 `--scaffold` 替换；否则停。已存在时只读校验结构、缺键与残留，不追加 |
| `constraints.md` | 不创建 | 不动 |

同目录缺了才写 `README.md`（模板见 reference.md；这个目录只放本工作区事实，只用相对路径或 `<skills-root>` 等占位符，不写本机家目录绝对路径）和 `known-issues.md`。`known-issues.md` 只记录当前未解决、且尚无规范覆盖的实施缺口，不重复通用规则，不记录已修复历史。不把 `redlines.md` 放进 `.fan-skills/f-boot/`。项目事实用 `f-boot-core` 的 `check-project.py` 检查 `project.yaml`。不把脏工作树写入 `known-issues.md`。

`sync` 在 `f-boot-rules/scripts/`：

```bash
python3 scripts/sync_agents.py --agents ${工作区}/AGENTS.md --dialect fan --categories workspace,backend,admin-vue3
```

`write_openspec.py` 也在 `f-boot-rules/scripts/`。`openspec/config.yaml` 已存在时：

```bash
python3 scripts/write_openspec.py --out openspec/config.yaml --dialect ${fan|yudao} --project ${name} --backend ${dir} --frontend ${dir} --group ${groupId} --modules ${list} --base-package ${pkg}
```

`--modules` 用英文逗号连接根 pom 当前启用的模块名，中间不留空格。文件已存在时只读校验结构、缺键与残留，不改文件。标准输出只有一行：`没有缺键`、`缺键：` 接上缺失的名字，或 `结构错误：` 接上结构错误路径。结构错误退出 1，缺键与 `没有缺键` 退出 0；结构错误优先于缺键报告。`BACKEND_DIR`、`FRONTEND_DIR`、`MODULE_LIST` 也会在正文未出现带标签的目录名或启用模块名时报告，不只表示残留占位符。只有退出 0 且唯一标准输出行是 `没有缺键` 才继续。

## 验证

根 `.gitignore` 按 reference 的「工作区 .gitignore」验证：存在 + 内容 + 来源 + 无 `160000` + add 干跑；不在 Git 仓内记跳过，父规则遮蔽记 SKIP。

用户已选择跳过启动验证时，不跑 `start-all`，不跑接口和界面，直接进入阶段 8。未跳过时，`status-all` 之前先看后端有效端口和前端有效端口。后端有效端口先读运行时 env 的非空 `SERVER_PORT`，否则读 `server.port`。前端有效端口取运行时 env 的非空 `VITE_PORT`，否则取仓库 `.env`。端口均空闲才直接 `start-all`。任一端口已被其他 PID 占用时，先报告占用 PID 与命令行；本技能在启动前不得人工 kill 进程，不按进程名杀，也不改仓库端口，统一由 `f-project-runtime-manager` 的运行时按各应用真实 env 的字面规则处理。清理是否开启只看该占用端口对应的应用真实运行时 env 按字面规则是否已开启（该键恰有一条未注释赋值且值精确为 `1`；后端 env 只管后端端口，前端 env 只管前端端口）：无论这个 `1` 来自本次授权写入还是既有设置（本次授权或既有设置都算，不要求本次重新授权），只要该应用 env 按字面规则已开启，就把清理交给 `start-all`：运行时在发信号前后逐项复核 PID、监听端口与命令行，只终止占用该应用端口的外来 PID；清理失败立即停止验证并报告，不转为人工 kill。本次未授权且 env 未开启，或 env 未按字面规则开启（例如 shell 注入、空值、`0`、重复行，或已有非空值不是 `1` 而不能覆盖——即使本次已授权也不改写）时，弹出选择框，选项为清理占用进程、改用新端口、停止。选清理则把该应用空的 `ALLOW_KILL_PORT` 写成 `1` 后交给运行时；已有非空值不是 `1` 时不得覆盖，只报告并停止。选换端口则走建议端口确认，换端口只写运行时 env。用户确认后覆盖写入：后端 `SERVER_PORT=<新端口>`，前端 `VITE_PORT=<新端口>`；后端换端口同步 `VITE_PROXY_TARGET`，覆盖写成 `VITE_PROXY_TARGET=http://127.0.0.1:<新端口>`。这次确认换端口覆盖已有非空值。选停止则不启动 `start-all`，只报告占用 PID、命令行、该应用 env 的 `ALLOW_KILL_PORT` 键名与值及未开启原因。运行时未开启开关而拒绝启动时同样停在本步，不改写已有非空 env 来绕过。端口空闲或运行时清理成功后，`start-all` 才继续启动验证。后端默认 `run`。前端 `dev`。启动时由运行时进程库按 `packageManager` 解析 pnpm；阶段 7 的 `start-all` 不得再靠调用方前置已验证 pnpm 目录来通过。运行脚本若因读不到数字端口立刻返回，不把这次返回当成就绪；自行探测该端口，最多 360 秒。后端读有效端口，同样最多 360 秒。换端口探测：空闲端口从当前占用端口加一向上找，范围 `1024`–`65535`，跳过已被监听的端口。选择框展示建议端口，用户可确认或改填。改填值必须是未占用的 `1024`–`65535` 整数，否则重问，不写入。前后端新端口不得相同。

接口按 reference.md 的三步。第 1 步失败不再登录。第 2 步不是成功码就记下 `code` 与 `msg`，跳过第 3 步。

第 2 步通过后做界面三点。浏览器工具按以下顺序选择：先用当前环境的默认浏览器工具；默认浏览器工具因 sandbox、root、无法启动等原因失败时，运行 `command -v agent-browser`，PATH 上可执行则改用 `agent-browser`；`agent-browser` 也不可用时，再用本机仍可用的其他浏览器工具；全部不可用时界面标未执行。工具就绪后继续：打开前端地址；确认有用户名和密码框；填 `admin` / `admin123` 并登录，直到出现侧栏；点击第一个可见菜单，主区域出现该页内容。只截图不算通过。页面登录失败时记下前端 `VITE_APP_API_ENCRYPT_ENABLE` 与后端 `fan.api-encrypt.enable`，不改这两个文件。所有浏览器工具都不可用时，界面标未执行，不把接口通过写成界面通过。报告写明实际使用的浏览器工具；默认浏览器工具失败时同时写失败原因摘要。

### 登录失败分类

成功后不跑本分类器：第 2 步登录成功的判定仍是 HTTP 200、`code` 为 0 且 `data.accessToken` 非空，成功时报告写登录成功，不写 `unclassified`；HTTP 200、`code` 为 0 但 `data.accessToken` 为空时报告“登录响应缺少 accessToken”，同样不跑分类器。第 2 步接口或浏览器登录失败时，只根据响应与本次请求之后新增的后端应用日志分类；不新增数据库直连、不写库、不修改日志文件。发出登录请求前记录该应用日志当前的字节长度（offset）；响应后只读该 offset 之后的新增切片并运行：

```bash
python3 <skills-root>/f-boot-init/scripts/classify_login.py --http-status <HTTP> --code <code> --msg <msg> --log-file <应用日志> --offset <offset>
```

脚本只读日志，失败时输出以下四个类别之一；成功响应若被调用则打印 `success`（退出 0，不进入失败类别）：

- `infra_failure`：新增切片含 `Unknown database`、数据库连接失败或 Redis 失败。即使业务码是 `1002000000` 也先归此类；沿用 `stop-all`、跳过接口和界面并询问是否授权建库的规则。预检因没有客户端而跳过、启动后日志出现 `Unknown database` 时，仍按开场授权处理：已授权则在具备客户端或 Docker 时建库并重跑阶段 7；仍无法建库则弹出选择框。未授权则再问是否建库。不得在未授权时建库，也不得在已授权且工具可用时拒绝建库。
- `authentication_rejected_with_user_row`：HTTP 200、`code=1002000000`、无上述基础设施失败标记，且新增切片中 `AdminUserMapper.selectList` 查询块在自身结束处显示 `Total: 1`。只报告“查询返回 1 个同名用户行且认证被拒绝”，不推断口令被谁修改。
- `authentication_rejected`：HTTP 200、`code=1002000000`、无基础设施失败标记，新增切片可读且非空（仅空白不算），但缺少上述 SQL 证据；`AdminUserMapper` 的 SQL 日志依赖 `fan-local` 日志级别，`fan-dev` 可能没有 SQL 日志，不能据此断言用户存在或不存在。
- `unclassified`：其它 HTTP 状态、业务码（如验证码错误、账号禁用、系统异常等），或日志被截断/轮转、文件不可读或没有新切片（含空或仅空白切片）导致证据不足；`read_log_since` 只能按 `size < offset` 发现截断或轮转后变小，仅凭 offset 无法识别大小未缩小的轮转或替换。未分类只报 HTTP/code/msg，不断言用户存在或不存在，也不据此要求建库。

对上述两个认证拒绝类别（`authentication_rejected_with_user_row`、`authentication_rejected`），报告给出模板事实：`SetupServiceImpl.prepareOnStartup()` 仅在用户表为空时按 `fan.setup` 的 `admin`/`admin123` 创建管理员；已有用户时不会自动把口令改成 `admin123`。下一步只提供“授权处理管理员账号/口令”与“改用全新数据库重验”两个选项，由用户决定；技能不自动重置口令、不自动改库。只有上述两个认证拒绝类别在报告中附这段管理员初始化说明与两个后续选项；`infra_failure` 与 `unclassified` 不附。

两个认证拒绝类别报告同时写明：技能未建库、未改表结构、未重置口令；失败的登录仍可能由应用写入登录审计日志，必须区分应用登录审计日志，不混淆应用登录审计日志，不能笼统声称绝对没有数据库写入。

验证结束后 `stop-all`，除非用户事先要求保持运行。

JCE 失败时只在运行时 env 改 `JAVA_HOME` 后重试一次。

## 身份迁移提交询问

阶段 8 报告前，分别检查后端仓、前端仓 `git status --porcelain`。两仓都干净：不问。任一仓不干净：弹出选择框：现在提交、待后续提交、先看文件清单再决定。选“先看文件清单”：列出各仓将纳入的路径，再回到前两项。选“现在提交”：只暂存该仓 `git status --porcelain` 列出的已跟踪修改和未跟踪文件，排除 `target/`、`node_modules/`、`dist/`、`dist-*/`、日志和运行时忽略项。不用 `git add -A`。提交说明：`chore(init): 迁移项目身份`。后端、前端分仓 `git -C` 提交。不 push。不提交工作区根的 `AGENTS.md`、`openspec/`、`.fan-skills/`、`scripts/`，除非用户另行要求提交工作区文件。选“待后续提交”：报告写明工作树不干净，后续任务按脏工作树处理检出。不把脏工作树写入 `known-issues.md`。

阶段 8 报告读取 `.fan-skills/f-boot/project.yaml` 的 `git.branches.testing`。缺键时写 `project.yaml 未声明 git.branches.testing`，不猜默认值，不修改 `project.yaml`。有值但子仓本地 heads 没有该测试线时，报告写「测试线尚未建立」，并说明写测试前 `f-workspace-git` 会停止。不创建测试线，不 fetch，不建 `-test` 分支。

## 报告

目录名、根坐标与未改的 `fan-server`、库名且未动真实库、改动类别（含根 `.gitignore` 两个条目、新建还是已存在与验证结果）、jar 与前端产物、脚本路径、profile 是新建还是未改，`AGENTS.md` 与 `openspec/config.yaml` 由检出技能写出还是已存在，boot 红线是追加还是停，`openspec/config.yaml` 只读校验结构、缺键与残留且不改文件，第 10 节来自 `boundaries.md`，`check-project.py` 退出码、PID 与端口与接口与界面、保留的远程 URL 与 Java 包名与 `spring.application.name=fan-server`。

`check_identity.py` 的仓库扫描（阶段 3 `--scope repos`）与完整扫描（阶段 6 `--scope all`）都报告结果与检查器路径（`f-boot-init/scripts/check_identity.py`）：通过写 `PASS`，失败按 stderr 的相对路径、行号与类别报告并停在当前阶段。分别报告后端、前端仓库的模板 URL、目标 URL（如有）、跟踪状态与未推送事实；给了哪个目标就只在对应仓库写新 `origin`，另一个保持现状。

另报：构建使用的 JDK 主版本，以及是否切换过 `JAVA_HOME`；前端预检与真实安装实际使用的 pnpm 版本与来源（`packageManager`、`PATH` 或 corepack 核验后的已验证路径）；选择结果（开场两问、MySQL 实例、已有库、端口、pnpm、提交询问、远程名不一致确认）；项目名、前端目录名、目标仓库名及是否确认沿用；是否跳过验证及原因；实际使用的浏览器工具与默认工具失败时的原因摘要；是否写入了运行时 env，写入了哪些 `FAN_DB_*` 与 Redis 键名，不写口令值；后端仓、前端仓 `git status --porcelain` 是否为空。不干净时写明：身份迁移尚未提交，后续任务会按工作树不干净处理检出；该子仓主检出工作树不干净，后续任务按 `RED-CO-04` 从开发线建该子仓根下的 `.worktrees/`，不在主检出上直接开发。不把脏工作树写入 `known-issues.md`。

报告列出后端与前端两个 env：两份真实运行时 env 的 `ALLOW_KILL_PORT` 键名与值都要写（未授权或空值也要列出），以及本次是否获得用户明确授权、是否写入或保留了已有非空值；只写键名与值，不写其它 env 内容或口令。同时列出实际 `SERVER_PORT`、`VITE_PORT`、`VITE_PROXY_TARGET` 键名与值。

阶段 7 登录验证报告：成功写登录成功，不写 `unclassified`；失败时写应用日志路径、登录请求前字节偏移、响应后只读新增切片是否可读及 `classify_login.py` 打印的类别。命令行只打印类别，证据摘要取自分类器返回的 `evidence` 或另行观察的日志片段。按类别附 HTTP 状态、`code`、`msg`。`infra_failure` 写命中标记（如 `Unknown database`）、已 `stop-all`、是否已按授权建库或询问是否授权建库。只有 `authentication_rejected_with_user_row` 与 `authentication_rejected` 写上述管理员初始化说明与“授权处理管理员账号/口令”“改用全新数据库重验”两个选项，并按 `未建库、未改表结构、未重置口令` 与 `区分应用登录审计日志`、`不自动重置口令`、`不混淆应用登录审计日志` 的用词说明；前者只写查询返回 1 个同名用户行且认证被拒绝，后者不断言用户存在或不存在。`unclassified` 只写 HTTP/code/msg 与未分类/证据不足，不附管理员选项、不断言用户存在或不存在，也不据此要求建库。报告不写口令。

## 合理化

| 借口 | 现实 |
|---|---|
| `f-base-project-initializer-cn`（主流程；派生名：`fan-sample` / `fan-sample-vben`） | 旧技能走 vben。本技能不调用它，不跳过 `build:prod`，不抄 yudao 目录名，不调用 create-agentsmd。 |
| 基线已拒绝，规则仍保留 | 非空目录停止。 |
| 基线已拒绝，规则仍保留 | 文件已存在时只读校验结构、缺键与残留，不改文件。 |
| 只会改：`yudao-ui-admin-vue3/.env`（把其中的 `VITE_PORT=80` 改成非特权端口） | 端口写运行时 env，不改仓库 `.env`。 |
| 会建库。 / 用户说你直接把库建了 | 开场或现场授权后允许建库并导入；未授权只询问，不建库。 |
| `f-project-runtime-manager` 反正会写 `.gitignore` / 以后让 `f-git-origin-doc` 补 | 前者只追加运行时四条；后者要用户明确要求；阶段 3、4 的构建期没有保护。 |
| 用户只给了 MySQL 端口，让我直接写 env | 没给目录时先查找宿主机 MySQL 与 Docker MySQL，找不到再询问。口令只写已忽略的运行时 env。 |
| 端口被占用，先杀掉再验证 | 默认不杀，不手工 kill PID；清理是否开启只看对应应用运行时 env 的字面规则：本次授权写入的 `1` 或既有设置按字面已开启都由 `f-project-runtime-manager` 的运行时统一处理；未开启或探测不可读时，未开启则询问清理占用进程、改用新端口或停止，探测不可读则停止并报告，不改仓库端口；已有非空值不是 `1` 时即使本次授权也不能覆盖。 |
| 本机默认 `java` 能跑就行 | 阶段 4 前按 Maven 将使用的 JDK 核对 `java.version`，不够就切换，找不到就停，不跑 `package`。 |
