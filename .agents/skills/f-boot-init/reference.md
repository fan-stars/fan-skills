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

残留检索 `fan-base`、`fan_base`、`cn.fanstars.base`、`fan-base-vue3`。排除 `.git`、`target`、`node_modules`、`dist`、日志和缓存。远程 URL、远程名 `fan-base`、pom 里的模板主页、Java 包名、模块 `artifactId` 留着。

## 工作区 .gitignore

阶段 2 的拉取、目录改名、origin 改名、解除上游全部成功后，在工作区根 `.gitignore` 写：

```gitignore
# 独立 Git 仓库由各自的版本历史管理，不作为祖先仓库的嵌入仓库提交
/<BACKEND_DIR>/
/<FRONTEND_DIR>/
```

- `<workspace>` = 阶段 1 确认的目标目录；`<BACKEND_DIR>` = 项目名，`<FRONTEND_DIR>` = 项目名 + `-vue3`。
- 项目名先按「小写短横线」规范化，再匹配 `^[a-z0-9][a-z0-9-]*$`；不匹配就停，不改名。
- 前导 `/` 锚定工作区根；写成 `<BACKEND_DIR>/` 会误伤 `reference/<同名>/`。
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

验证（工作区在 Git 仓内；下面把 `<workspace>`、`<BACKEND_DIR>`、`<FRONTEND_DIR>` 记为 `ws`、`BACKEND_DIR`、`FRONTEND_DIR`。`sed $'...'` 是 bash 语法，用 bash 跑，不要用 dash）：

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

- 两目录存在且含 `.git`；内容两条命中；来源含 `"${prefix}.gitignore:"`；无 `160000` 且没有其他已跟踪路径；`!! ${prefix}<dir>/`；add 退 1 且提示 ignored → PASS。
- `add -A --dry-run` 退 0 且列出 `add '<dir>/...'` → FAIL（没忽略）；退 128 是目录缺失或 pathspec 不匹配，先由存在层判 FAIL。
- 来源是父规则（不含前缀）→ SKIP（父规则遮蔽）；内容仍要过。
- 目录缺失/没有 `.git` → FAIL。
- 有 `160000` → 停机，提示 `git rm --cached`；其他已跟踪路径也停机，由用户判断，不自动处理。
- `status` 为空不是通过条件；完全空目录（无 `.git`）不产生 `!!`，按存在层 FAIL；真实子仓含 `.git`，应出现 `!!`。
- 已有无前导斜杠的同名规则：保留原行，另加锚定行，报告冗余。
- 非 Git 仓：照写，验证记 SKIP；仓内 128（如子仓目录是符号链接）记 FAIL。
- 非 ASCII 工作区路径必须 `-c core.quotePath=false`，否则来源被写成 `\NNN` 引号。

与另外两个写入者：`f-project-runtime-manager` 之后追加四条运行时规则；`f-git-origin-doc` 在用户明确要求时按 `/<path>/` 写全部子仓，路径形式相同；去重不在本步骤负责。

## 红线后三节

红线之后按下面三节整段写入。只把 `DATABASE_NAME` 换成当次库名。不要缩成一句，不要省略上游地址、禁止的远程写操作，或编码期冻结的文件名单。

### 模板来源

远程名都是 `fan-base`。地址是 `git@gitee.com:fan-stars/fan-base.git` 与 `git@gitee.com:fan-stars/fan-base-vue3.git`。只读：禁止 push、创建远程分支或标签、创建合并请求、让当前分支跟踪它们。后端上游 `https://gitee.com/zhijiantianya/ruoyi-vue-pro`。前端上游 `https://gitee.com/yudaocode/yudao-ui-admin-vue3`。目标远程和任何远程写操作要用户明确授权。公共模板缺陷停下来，说明模板、文件和建议，等用户改模板仓后再继续。

### 数据库安全边界

库名是 `DATABASE_NAME`。未经授权不创建、不重命名、不删除真实库。

### 运行与编码期配置

脚本在 `scripts/runtime/<os>/`。开发或修代码时不改 `application*.yml|yaml`、`bootstrap*`、`.env*`、`package.json`、`vite.config.*`、`pom.xml`、`build.gradle*`、`settings.gradle*`。运行覆盖只写 `scripts/runtime/<os>/config/`。这条规则不撤销初始化已经做过的那一次身份迁移。可执行模块保持 `fan-server`，产物保持 `fan-server.jar`。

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
  name: <PROJECT_NAME>
  dialect: yudao
repositories:
  backend:
    path: <BACKEND_DIR>
  frontend:
    path: <FRONTEND_DIR>
java:
  basePackage: cn.fanstars
  groupId: <MAVEN_GROUP_ID>
database:
  engine: mysql
  sqlReadme: sql/mysql/README.md
frontend:
  framework: vue3
  catalogFile: pnpm-workspace.yaml
git:
  commit:
    ancestorScope: <PROJECT_NAME>
  branches:
    development: master
    testing: master-test
    feature: 'feature/<YYYYMM>/<DD>-<NNN>_<slug>'
    featureTest: 'feature/<YYYYMM>/<DD>-<NNN>_<slug>-test'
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
