# f-boot-init 参考

红线、通用章节、完成标准与 OpenSpec 骨架来自技能 `f-boot-rules`；事实目录是 `.fan-skills/f-boot/`。不要把红线或 OpenSpec 正文贴回本文件。

## Maven

只改受版本控制的 `pom.xml`。`.flattened-pom.xml` 留给 `package`。

每个 `cn.fanstars.base` 改为 `MAVEN_GROUP_ID`。包括根工程、`fan-dependencies` 自己的 `groupId`、父坐标、`dependency` 与 `dependencyManagement`。父 `artifactId` 和根 `artifactId` 的 `fan-base` 改为 `PROJECT_NAME`。模块 `artifactId` 不动。其他 `groupId` 不动。

数据库缺省只改这三处的 `fan_base`：

- `application-fan-local.yaml` 的 `${FAN_DB_NAME:fan_base}`
- `application-fan-dev.yaml` 的 `${FAN_DB_NAME:fan_base}`
- `docker/docker-compose.yaml` 的 `${FAN_DB_NAME:-fan_base}`

`container_name: fan-base` 改为 `PROJECT_NAME`。`ARGS` 里的 `--spring.application.name=fan-base` 改为 `PROJECT_NAME`。`application.yaml` 的 `spring.application.name` 保持 `fan-server`。

SQL 注释、初始化脚本和当前文档里作为本项目库名出现的 `fan_base` 同样改为 `DATABASE_NAME`。口令、主机、端口不动。

前端 `package.json` 的 `name` 改为 `FRONTEND_DIR`。`scripts/deploy-fan/deploy-config-*.json` 的 `app_name` 同样改。`remote_dir` 只替换末段模板目录名。

身份迁移后按「身份残留检查」运行只读扫描。`fan-base`、`fan_base`、`cn.fanstars.base`、`fan-base-vue3` 只在明确允许项保留：后端 `pom.xml` 的模板 `<url>`、未提供前端目标时的 `package.json` 模板仓库元数据。其余残留都要迁移，不再把模板 URL、nginx 名或 package 元数据整体放行。Java 基础包名与不含模板 token 的模块 `artifactId` 保持不动。

## 目标远程

模板远程始终是 `git@gitee.com:fan-stars/fan-base.git` 与 `git@gitee.com:fan-stars/fan-base-vue3.git`。clone 后把模板 `origin` 改名 `fan-base`，解除当前分支 tracking。

后端目标远程、前端目标远程是两个独立可选项，可以只给一个或都提供：

- 给了哪个目标，就只在该仓库执行 `git remote add origin <目标地址>`，作为新的 `origin`；不设置 tracking，不 fetch、不 merge、不 push。
- 没给目标的仓库保持现状，不新建 `origin`。
- 可只读查询目标是否为空（如 `git ls-remote --heads <目标地址>`），并把结果写进报告。
- 报告分别写后端、前端仓库的模板 URL、目标 URL（如有）、跟踪状态与未推送事实。
- 地址需能解析为 SSH 或 HTTPS 仓库地址（Gitee/GitHub/GitLab 及未知主机都支持；未知主机按 package.json 规则只写 repository/homepage、删除模板 bugs）。本地路径、`file://`、缺少 owner/repo 或其他无法解析的地址形式：在身份检查前停止并报告，不静默保留模板链接。

## nginx.conf.example

前端仓 `scripts/deploy-fan/nginx.conf.example` 的精确迁移：

- `server_name fan-base.example.com` → `server_name <项目名>.example.com`（样本 `fan-idc.example.com`）。
- `root /www/wwwroot/fan-base-vue3` 与注释中的 `/www/wwwroot/fan-base-vue3` → `/www/wwwroot/<FRONTEND_DIR>`（样本 `/www/wwwroot/fan-idc-vue3`）。

`fan-base.example.com` 或 `fan-base-vue3` 旧名都会命中残留检查；迁移后文件不再含 `fan-base`。

## package.json

- `name` 始终改为 `FRONTEND_DIR`（前端目录名，例如 `fan-idc-vue3`）。
- 只有提供了**前端**目标远程时才重写仓库元数据。后端目标远程不影响前端 `package.json`；未提供前端目标时保留模板 URL，由检查器列入允许项，不能当成已迁移。
- 对 Gitee / GitHub / GitLab 常见 SSH/HTTPS 仓库地址（`git@<host>:<owner>/<repo>.git`、`https://<host>/<owner>/<repo>[.git]`）：
  - `repository.url` 写规范化的 `git+https://<host>/<owner>/<repo>.git`。
  - `homepage` 写 `https://<host>/<owner>/<repo>`。
  - `bugs.url`：Gitee/GitHub 写 `https://<host>/<owner>/<repo>/issues`；GitLab 写 `https://<host>/<owner>/<repo>/-/issues`。
  - 例：目标 `git@gitee.com:zengfanju/fan-idc-vue3.git` → `repository.url` 为 `git+https://gitee.com/zengfanju/fan-idc-vue3.git`，`homepage` 为 `https://gitee.com/zengfanju/fan-idc-vue3`，`bugs.url` 为 `https://gitee.com/zengfanju/fan-idc-vue3/issues`。
- 未知主机不猜 issue 地址：`repository.url` 保存规范化后的原始目标地址（SSH 目标写 `git+ssh://git@<host>/<owner>/<repo>.git`，HTTPS 目标写 `git+https://<host>/<owner>/<repo>.git`），`homepage` 派生为 `https://<host>/<owner>/<repo>`，删除会误导的模板 `bugs` 字段。
- 不支持解析为仓库地址的输入（本地路径、`file://`、缺少 owner/repo 等）：在身份检查前停止并报告，不静默保留模板链接。

## 身份残留检查

`scripts/check_identity.py` 只读，不写任何文件，默认 `--scope all`：

```bash
python3 <skills-root>/f-boot-init/scripts/check_identity.py --workspace <工作区> --project <项目名> --backend <后端目录> --frontend <前端目录> [--frontend-target-url <URL>] --scope {repos,docs,all}
```

- 阶段 3 身份迁移后跑 `--scope repos`；阶段 6 在 README、known-issues 写完后、阶段 7 前跑 `--scope all`。给了前端目标远程时带 `--frontend-target-url`。
- `scan_repo_tokens(workspace, backend, frontend, frontend_target_url=None)` 只遍历后端、前端仓库的文本文件，查 `fan-base`、`fan_base`、`cn.fanstars.base`、`fan-base-vue3`。排除 `.git`、`target`、`node_modules`、`dist`、`dist-*`、`.flattened-pom.xml`、`pom.xml.flattened`、`*.log`、`.cache` 与锁文件。
- 允许项只有：后端 `pom.xml`（非 flattened）里 `<url>` 的 `https://gitee.com/fan-stars/fan-base(?:/.*)?`（含嵌套路径，但 `fan-base-vue3` 不算），以及未提供前端目标时前端 `package.json` 的 `repository.url`、`bugs.url`、`homepage` 模板 URL。远程名在 `.git` 内，不作为源码扫描；`AGENTS.md`、`.fan-skills/**` 中的合法 `fan-base` 文本不属于仓库 token 扫描。
- `scan_doc_paths(workspace)` 只扫描工作区 `AGENTS.md`、`openspec/**`、`.fan-skills/**`（含生成的 `.fan-skills/f-boot/README.md`、`known-issues.md`），只查家目录绝对路径形如 `/Users/<name>/`、`/home/<name>/`、`C:\Users\<name>\`；不扫描工作区根 `README.md` 或 `scripts/runtime/**` 的 env/log/run，也不把合法 `fan-base` 文本判错。
- 每项输出 `relative/path:line:<category>`：仓库 token 为 `repo-token`，文档绝对路径为 `absolute-path`。命中项写到 stderr，退出 1；全部通过标准输出唯一一行 `PASS`，退出 0。

## README 模板

`.fan-skills/f-boot/README.md` 缺了才写，已有文件不覆盖。只用工作区相对路径与 `<skills-root>` 等明确占位符，不写本机家目录绝对路径：

~~~~markdown
# f-boot

本目录保存 `<PROJECT_NAME>` 工作区的事实，不作为 skill。

## 工作区事实

- 项目名：`<PROJECT_NAME>`；dialect：`<DIALECT>`。
- 后端仓：`<BACKEND_DIR>`；前端仓：`<FRONTEND_DIR>`。
- Maven groupId：`<MAVEN_GROUP_ID>`；Java 基础包名：`<BASE_PACKAGE>`；可执行模块与产物：`fan-server`。
- 数据库引擎：MySQL；库名：`<DATABASE_NAME>`；SQL 说明：`<BACKEND_DIR>/<SQL_README>`。
- 管理端：Vue 3；pnpm catalog：`<FRONTEND_DIR>/pnpm-workspace.yaml`。
- 本机运行脚本：`scripts/runtime/<os>/`；运行配置：`scripts/runtime/<os>/config/`。
- 项目字段契约：`f-boot-core` 的 `references/project-schema-v2.yaml`。

## 校验

```bash
python3 <skills-root>/f-boot-core/scripts/check-project.py \
  --file .fan-skills/f-boot/project.yaml --workspace .; echo "exit=$?"
```

`exit=0` 才算通过。
~~~~

## 工作区 .gitignore

阶段 2 的拉取、目录改名、origin 改名、解除上游全部成功后，在工作区根 `.gitignore` 写：

```gitignore
# 独立 Git 仓库由各自的版本历史管理，不作为祖先仓库的嵌入仓库提交
/${BACKEND_DIR}/
/${FRONTEND_DIR}/
```

- `${workspace}` = 阶段 1 确认的目标目录；`${BACKEND_DIR}` = 项目名，`${FRONTEND_DIR}` = 项目名 + `-vue3`。
- 项目名先按「小写短横线」规范化，再匹配 `^[a-z0-9][a-z0-9-]*$`；不匹配就停，不改名。
- 前导 `/` 锚定工作区根；写成 `${BACKEND_DIR}/` 会误伤 `reference/${同名}/`。
- 路径用最终目录名；`fan-base` / `fan-base-vue3` 只是 remote 名，写进去不命中。

写前判类型，先判元数据、不 open 文件（`stop` 表示停机并报告，不要继续写）：

```bash
[ -L .gitignore ] && stop
[ -e .gitignore ] && [ ! -f .gitignore ] && stop
[ -e .gitignore ] && [ ! -r .gitignore ] && stop
[ -e .gitignore ] && [ ! -w .gitignore ] && stop
[ -e .gitignore ] && [ -n "$(find .gitignore -maxdepth 0 -links +1)" ] && stop
```

写入算法：

1. 先做上面的纯类型判定；任一命中停机。FIFO 在 open 前被 `! -f` 挡住。
2. 读内容；不存在视为空；存在但读失败停机。
3. 规范化比较：去首行 BOM、去行尾 `\r` 与行尾空白。
4. 两条锚定行都在：no-op，不补头部。
5. 否则组合新内容：原字节（非空且末字节不是 `\n` 先补 `\n`）+ 缺头部时补头部 + 按后端、前端顺序补缺失行。
6. 同目录临时文件写入，复核两条都在、末字节 `\n`、头部计数相对写入前未增加（新文件为 1）；沿用原权限（新文件取 umask）后 `mv` 覆盖；失败删临时文件，原文件不动。
7. 新行 UTF-8 无 BOM、LF；已有字节不改写。

验证（工作区在 Git 仓内；下面把 `${workspace}`、`${BACKEND_DIR}`、`${FRONTEND_DIR}` 记为 `ws`、`BACKEND_DIR`、`FRONTEND_DIR`。`sed $'...'` 是 bash 语法，用 bash 跑，不要用 dash）：

```bash
prefix="$(git -C "$ws" rev-parse --show-prefix)"
test -d "$ws/$BACKEND_DIR" && test -e "$ws/$BACKEND_DIR/.git"
test -d "$ws/$FRONTEND_DIR" && test -e "$ws/$FRONTEND_DIR/.git"
clean="$(sed $'1s/^\xEF\xBB\xBF//' "$ws/.gitignore" | tr -d '\r' | sed 's/[[:space:]]*$//')"
printf '%s\n' "$clean" | grep -Fx -- "/$BACKEND_DIR/"
printf '%s\n' "$clean" | grep -Fx -- "/$FRONTEND_DIR/"
git -C "$ws" -c core.quotePath=false check-ignore -v --no-index -- "$BACKEND_DIR/"
git -C "$ws" -c core.quotePath=false check-ignore -v --no-index -- "$FRONTEND_DIR/"
git -C "$ws" ls-files -s -- "$BACKEND_DIR" "$FRONTEND_DIR"
git -C "$ws" status --porcelain --ignored -z -- "$BACKEND_DIR" "$FRONTEND_DIR" | tr '\0' '\n'
LC_ALL=C git -C "$ws" add -A --dry-run -- "$BACKEND_DIR" "$FRONTEND_DIR"
```

判定：

- 两目录存在且含 `.git`；内容两条命中；来源含 `"${prefix}.gitignore:"`；无 `160000` 且没有其他已跟踪路径；`!! ${prefix}${dir}/`；add 退 1 且提示 ignored → PASS。
- `add -A --dry-run` 退 0 且列出 `add '${dir}/...'` → FAIL（没忽略）；退 128 是目录缺失或 pathspec 不匹配，先由存在层判 FAIL。
- 来源是父规则（不含前缀）→ SKIP（父规则遮蔽）；内容仍要过。
- 目录缺失/没有 `.git` → FAIL。
- 有 `160000` → 停机，提示 `git rm --cached`；其他已跟踪路径也停机，由用户判断，不自动处理。
- `status` 为空不是通过条件；完全空目录（无 `.git`）不产生 `!!`，按存在层 FAIL；真实子仓含 `.git`，应出现 `!!`。
- 已有无前导斜杠的同名规则：保留原行，另加锚定行，报告冗余。
- 非 Git 仓：照写，验证记 SKIP；仓内 128（如子仓目录是符号链接）记 FAIL。
- 非 ASCII 工作区路径必须 `-c core.quotePath=false`，否则来源被写成 `\NNN` 引号。

与另外两个写入者：`f-project-runtime-manager` 之后追加四条运行时规则；`f-git-origin-doc` 在用户明确要求时按 `/${path}/` 写全部子仓，路径形式相同；去重不在本步骤负责。

模板来源、数据库安全边界与运行与编码期配置这三节的正文在 f-boot-rules 的 references/boundaries.md。

## 接口

三步都打后端，不带加密头。

1. `GET /admin-api/system/auth/get-permission-info` 无令牌。通过：HTTP 200，`code` 为 401。
2. `POST /admin-api/system/auth/login`，JSON 只有 `username` `admin` 与 `password` `admin123`。通过：HTTP 200，`code` 为 0，`data.accessToken` 非空。
3. 带令牌再 GET 同一路径。通过：HTTP 200，`code` 为 0，`data.user.username` 为 `admin`。

## project.yaml 示例

`schemaVersion` 必须为 `2`。不放置 `references/redlines.md`，不创建 `reference/none` 目录。

```yaml
schemaVersion: 2
project:
  name: ${PROJECT_NAME}
  dialect: fan
repositories:
  backend:
    path: ${BACKEND_DIR}
  frontend:
    path: ${FRONTEND_DIR}
java:
  basePackage: cn.fanstars
  groupId: ${MAVEN_GROUP_ID}
database:
  engine: mysql
  sqlReadme: sql/mysql/README.md
frontend:
  framework: vue3
  catalogFile: pnpm-workspace.yaml
git:
  commit:
    ancestorScope: ${PROJECT_NAME}
  branches:
    development: master
    testing: master-test
    feature: 'feature/${YYYYMM}/${DD}-${NNN}_${slug}'
    featureTest: 'feature/${YYYYMM}/${DD}-${NNN}_${slug}-test'
    excluded: []
  policy:
    allow:
      - repositoryRole: child
        source: master
        target: master-test
        operations: [merge]
      - repositoryRole: child
        source: master
        target: 'feature/X'
        operations: [merge]
      - repositoryRole: child
        source: 'feature/X'
        target: 'feature/X-test'
        operations: [merge]
      - repositoryRole: child
        source: master-test
        target: 'feature/X-test'
        operations: [merge]
      - repositoryRole: child
        source: 'feature/X-test'
        target: master-test
        operations: [merge]
      - repositoryRole: child
        source: 'feature/X'
        target: master
        operations: [merge]
    deny:
      - repositoryRole: child
        source: 'feature/X-test'
        target: 'feature/X'
        operations: [merge]
      - repositoryRole: child
        source: 'feature/X-test'
        target: master
        operations: [merge]
      - repositoryRole: child
        source: master-test
        target: master
        operations: [merge]
      - repositoryRole: child
        source: master-test
        target: 'feature/X'
        operations: [merge]
      - repositoryRole: child
        source: 'feature/X'
        target: master-test
        operations: [merge]
      - repositoryRole: child
        source: master
        target: 'feature/X-test'
        operations: [merge]
```

`reference` 段可选。存在时只写 `path` 与 `readOnly: true`。
