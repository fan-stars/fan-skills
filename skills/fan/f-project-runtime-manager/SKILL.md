---
name: f-project-runtime-manager
description: >-
  Generates start/stop/restart/status scripts for Java, Spring Boot, React,
  Next, Vue, Nuxt, and other Node apps. Use when the user asks for
  项目启动脚本 or mentions spring.application.name, macos, linux, windows,
  or scripts/runtime.
---

# Project Runtime Manager

按当前工作区的探测结果生成启停脚本。构建布局、模块名、包管理器、端口和 jar 路径都来自探测。单模块与多模块使用不同命令。示例里的名字是虚构的。

## 硬性约束

1. 先探测并展示清单。主入口集合明确后再写文件。集合不明确时停下来等用户指定。
2. 只在 `<workspace>/scripts/runtime/<os>/` 新增运行脚本。`<os>` 只能是 `macos`、`linux`、`windows`。
3. 默认只生成当前系统的目录。用户点名目标系统时只生成那一个目录，即使当前机器不是该系统。
4. 不修改项目自带的 `application*.yml`、`application*.yaml`、`bootstrap*`、`.env*`、`package.json`、`vite.config.*`、`nuxt.config.*`、`pom.xml`、`build.gradle*`、`settings.gradle*`。
5. 不修改 `scripts/runtime/` 以外的已有脚本。工作区根 `.gitignore` 只允许追加本技能规定的运行时忽略规则。
6. 脚本基名是项目名。不要用 `backend` 或 `frontend` 做前缀。
7. 真实 `config/<app>.env`、`run/`、`logs/` 不提交。`*.env.example` 和脚本可以提交。
8. 停本应用进程只杀死记录下来、且命令行与工作目录都核对属于该应用的 PID。端口被外来 PID 占用时默认列出并失败，不杀它们；`ALLOW_KILL_PORT` 默认关闭，只有当前应用真实 `config/<app>.env` 里未注释的 `ALLOW_KILL_PORT` 恰有一行且值精确为 `1` 时，macOS、Linux 与 Windows 运行时才按该应用端口监听 PID 逐个复核并终止，不碰本应用与父进程。禁止 `killall`、`pkill`、`taskkill /IM java`，以及按进程名模糊匹配。
9. `macos` 与 `linux` 使用 `#!/usr/bin/env bash`，语法停在 bash 3.2：不用关联数组，不用 `${var,,}`，不依赖 `mapfile`。同一条 `local` 里不要引用刚声明的变量，`set -u` 会把它当成未绑定。`windows` 使用 Windows PowerShell 5.1 的 `.ps1`，不要使用 PowerShell 7 才有的 `&&`、三元运算符和空值合并运算符。
10. 已有脚本与本次探测不一致时，先展示差异，确认前不覆盖。已存在的 `config/<app>.env` 不覆盖。
11. 示例只使用虚构的目录名和项目名。生成脚本时写入本次探测结果，不要把示例名字写进目标项目。

## 工作流程

```text
Task Progress:
- [ ] 1. 确定工作区根与目标系统
- [ ] 2. 列出候选运行根
- [ ] 3. 确定主入口与脚本基名
- [ ] 4. 展示清单；不明确则等待
- [ ] 5. 生成 scripts/runtime/<os>/
- [ ] 6. 追加尚缺的 gitignore 规则
- [ ] 7. 语法检查与 status 空跑
- [ ] 8. 向用户交付清单与最短命令
```

### Step 1：工作区根与系统

工作区根是用户当前打开的工作区。单仓库时它就是仓库根。多仓库时脚本写在工作区根，不写进子仓库。

入口脚本从自身位置向上三级得到工作区根：`<workspace>/scripts/runtime/<os>/<name>.sh`。windows 入口是同名 `.ps1`。应用目录写成相对工作区根的路径。`lib/common.sh` 或 `lib/common.ps1` 比入口脚本深一层，向上四级才是工作区根。

| 探测值 | 目录 |
| --- | --- |
| `Darwin` | `macos` |
| `Linux` | `linux` |
| `Windows_NT`、`MINGW*`、`MSYS*`、`CYGWIN*` | `windows` |

在 Mac 上为 Linux 服务器准备脚本时，必须由用户显式指定 `linux`。不要一次写出三套目录。

### Step 2：候选运行根

只检查工作区根，以及它的直接子目录。目录要直接含有 `pom.xml`、`build.gradle`、`build.gradle.kts` 或 `package.json`。跳过名为 `.tmp`、`generated`、`worktrees`、`.worktree`、`node_modules`、`dist`、`target` 的子目录。不向更深层递归寻找另一个项目根。直接子目录若被父构建文件的 Maven `<modules>` 或 Gradle `include` 列出，它不是另一个候选根。

有 `pom.xml` 时用 Maven。没有 `pom.xml` 且有 Gradle 构建文件时用 Gradle。

### Step 3：主入口与脚本基名

Java：统计带 `spring-boot-maven-plugin`、Gradle 插件 `org.springframework.boot` 或 `@SpringBootApplication` 的构建单元。恰好一个才生成。零个则不生成 Java 脚本。多于一个则列出路径并等待，不擅自挑选。

布局只在候选根上判断。可执行单元的构建文件就在候选根时，按单模块处理，命令在候选根执行。构建文件在该候选根的子目录时，按多模块处理，命令在候选根执行。不要把列在父模块清单里的子目录再当成单模块候选根。

Java 基名按顺序取第一个有值的结果：

1. 该模块 `src/main/resources/application.yaml`、`application.yml` 或 `application.properties` 里的 `spring.application.name`。
2. 该模块的 `artifactId`。
3. 该模块目录名。

基础文件已经有名字时，`application-<profile>.*` 不覆盖它。不要把 docker-compose 或命令行里的 `--spring.application.name` 当作脚本名。

Node：读候选根的根级 `package.json`。有 `scripts.dev` 就解析它，否则解析 `scripts.start`。解析出的包是唯一 Node 主入口。`dev:*`、`build`、`preview` 不额外增加应用。根上没有 `dev` 和 `start`，且只有一个子包有 `dev` 或 `start` 时，用那个子包。多个子包各自有 `dev` 时列出并等待。

从脚本文本识别包的写法见 [reference.md](reference.md)。包管理器按锁文件：`pnpm-lock.yaml`、`yarn.lock`、`package-lock.json`，然后 `packageManager` 字段，最后才是 npm。

Node 基名取该包 `package.json` 的 `name`，去掉 scope，折成小写 `[a-z0-9-]`。没有 `name` 时用所在文件夹名。两个应用折成同一个基名时，后面加上父目录名。

被 Step 3 选中的 Node 包只要有 `dev` 或 `start`，就生成同一套四动词脚本。依赖名只写进探测说明：`react`、`next`、`vue`、`nuxt`、`@angular/core`、`svelte`、`astro`、`express`、`fastify`、`koa`、`@nestjs/core`。对不上时写 Node。React、Next、Vue、Nuxt 因此共用这一套流程。

磁盘上存在、但没有被选中脚本引用的包，写进探测说明，不生成脚本。

### Step 4：清单

集合明确时，展示清单后继续生成。集合不明确时，展示候选后停止，不写文件。

### Step 5：生成

文件布局、`run` / `jar` 参数、PID 与停止算法见 [reference.md](reference.md)。单模块示意名是虚构的 `ledger`，前端示意名是 `shop-console`。根脚本没有引用的包，例如 `shop-mobile`，只写进探测说明，不生成脚本。多模块命令只写 `<module>`，不写死某一套父子目录。命令示意见 [examples.md](examples.md)。示例里的目录名、包名、端口和 jar 路径都是虚构的，必须换成本次探测结果。

生成 `macos` 时，把 [templates/macos/common.sh](templates/macos/common.sh) 原样复制为 `scripts/runtime/macos/lib/common.sh`。生成 `linux` 时，把 [templates/linux/common.sh](templates/linux/common.sh) 原样复制为 `scripts/runtime/linux/lib/common.sh`。生成 `windows` 时，把 [templates/windows/common.ps1](templates/windows/common.ps1) 原样复制为 `scripts/runtime/windows/lib/common.ps1`。不要改写这三份进程库，也不要跨系统复制。Windows 命令优先 `.exe` / `.cmd`，只有 `.ps1` 垫片时用 `powershell.exe -File`；失败摘要按 UTF-8 读日志并按 UTF-8 写控制台。Java 的 `System.out` 通过 `sun.stdout.encoding` 和 `stdout.encoding` 写成 UTF-8。细节见 [reference.md](reference.md)。每个主入口另写 `lib/app-<app>.sh`；windows 写 `lib/app-<app>.ps1`。身份文件只放本次探测到的身份、端口变量和命令数组。入口脚本只负责定位工作区、载入进程库和身份文件，并调用 `runtime_start`、`runtime_stop`、`runtime_restart` 或 `runtime_status`。windows 入口是同名 `.ps1`，参数位置与 bash 相同。

每个主入口四份脚本：`<app>-start`、`<app>-stop`、`<app>-restart`、`<app>-status`。两个及以上主入口时再生成 `start-all`、`stop-all`、`status-all`。`start-all` 先启动 Java，再启动 Node。前一个失败则不再启动后面的。Windows 汇总脚本每次 `&` 之后，`$LASTEXITCODE` 非 0 就 `exit` 这个码；这个值为空不是失败。

Java 默认模式 `run` 不要先做 `package`。单模块在候选根执行 `mvn spring-boot:run`，或 `./gradlew bootRun`。多模块的 `run` 分两步，都在 reactor 根执行：先 `mvn -pl <module> -am -DskipTests install`，再只对可执行模块执行 `mvn -pl <module> org.springframework.boot:spring-boot-maven-plugin:<version>:run`，这一步不要加 `-am`。插件坐标和 `<version>` 的读法见 [reference.md](reference.md)。Gradle 多模块仍用 `./gradlew :<gradlePath>:bootRun`。第一个参数为 `jar` 时才打包再 `java -jar`。Node 脚本收到 `jar` 时退出码为 2，并打印用法。`node_modules` 不存在时先 install 一次，不在 dev 之前做生产构建。

配置写入 `scripts/runtime/<os>/config/<app>.env.example`。只从可执行模块 `src/main/resources` 的基础配置，加上 `spring.profiles.active` 的第一个字面 profile，收集 `${NAME}` 与 `${NAME:缺省}`。不读注释、其他 profile 和 `target/classes`。profile 本身是占位符时只读基础文件。名字匹配 `[A-Z][A-Z0-9_]*`，同名只写一次。含 `PASSWORD`、`SECRET`、`TOKEN`、`ACCESS_KEY`、`PRIVATE_KEY` 或 `_KEY` 的值写 `change-me`，注释不抄缺省口令；其余留空并注释配置缺省。始终写空的 `PORT_WAIT_SECONDS=` 和空的 `ALLOW_KILL_PORT=`。后者默认关闭，生成器不写 `1`；旧真实 env 缺少该键也等价关闭。`JAVA_REQUIRED` 非空时写空的 `JAVA_HOME=`。Java 应用另写空的 `SERVER_PORT=`，注释写明这是运行时覆盖，不改仓库 yaml。Node 应用另写空的 `VITE_PORT=` 与空的 `VITE_PROXY_TARGET=`。启动时加载真实 env：非空 `SERVER_PORT`、`VITE_PORT`、`VITE_PROXY_TARGET` 会被导出；`FAN_DB_PASSWORD` 值为空时仍导出空字符串，覆盖 yaml 缺省口令。其余空值和 `change-me` 仍跳过。真实 env 不存在时从 example 复制，之后不覆盖。细节见 [reference.md](reference.md)。项目原来没有 `--spring.config.additional-location` 约定时，不另造 yaml。已有该约定时，沿用原来的文件名和参数，把文件放到这个 `config/` 目录。

`ALLOW_KILL_PORT` 默认关闭，只从当前应用真实 `config/<app>.env` 字面读取（macOS、Linux、Windows 同一规则）：忽略注释，只有该键恰有一条未注释赋值且去首尾空白后精确等于 `1` 才开启；缺失、空值、`0`、`change-me`、多行或其它值一律关闭，调用 shell 里的同名变量不算。关闭时保持原行为，端口被其他 PID 占用就列出并失败，不杀它们；开启时只清理占该应用端口的外来 PID，逐个复核命令行、监听与 PID 并保留审计输出。细节见 [reference.md](reference.md) 6.8。

### Step 6：gitignore

在工作区根 `.gitignore` 追加尚不存在的规则，已有规则保持原样：

```gitignore
scripts/runtime/*/config/*.env
!scripts/runtime/*/config/*.env.example
scripts/runtime/*/run/
scripts/runtime/*/logs/
```

### Step 7：校验与交付

先按 [reference.md](reference.md) 的 `## 7. 生成前复查` 清单核对：完成全部静态项（目标系统目录、主入口四脚本与汇总脚本、example 键与 `change-me`、`JAVA_HOME=` 仅在 `JAVA_REQUIRED` 非空时出现、`lib/common.{sh,ps1}` 与模板逐字节一致、bash `bash -n`、Windows PowerShell 5.1 的 `Parser.ParseFile`），再逐个空跑 `*-status`。静态项未完成不空跑；`*-status` 只报告状态，确认不启动进程。本机没有 PowerShell 时静态核对并在交付说明写明未实机验证。
- `macos` 与 `linux`：对每个生成的 `.sh` 执行 `bash -n`。
- `linux` 的 `lib/common.sh` 必须与 `templates/linux/common.sh` 一致，没有改写。
- `windows`：用 Windows PowerShell 5.1 的 `Parser.ParseFile` 检查每个 `.ps1`。`lib/common.ps1` 必须与 `templates/windows/common.ps1` 一致，没有改写。
- 执行每个 `*-status` 脚本，确认它不启动进程。
- 向用户交付：目标系统、探测清单（含明确不生成的包）、新增文件、最短启动/停止/状态命令、配置路径。
- 明确声明：未修改项目既有配置与源文件。

## 再次生成

先读已有的 `scripts/runtime/<os>/`。文件不存在则创建。内容与本次探测一致则保持不动。内容不同则把 `diff -u` 展示给用户，确认前不覆盖。`config/<app>.env` 始终不覆盖。
