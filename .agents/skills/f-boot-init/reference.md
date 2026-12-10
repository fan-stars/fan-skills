# f-boot-init 参考

红线、通用章节、完成标准与 OpenSpec 骨架来自技能 `f-boot-agents`；事实目录是 `.fan-skills/f-boot/`。不要把红线或 OpenSpec 正文贴回本文件。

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

## profile 示例

`version: 1`。不写 `paths.fmtDir`，不写 `localRules`，不放置 `references/redlines.md`，不创建 `reference/none` 目录。

```yaml
paths:
  backendRoot: <BACKEND_DIR>
  frontendRoot: <FRONTEND_DIR>
  referenceRoot: reference/none
  sqlReadme: <BACKEND_DIR>/sql/mysql/README.md
java:
  basePackage: cn.fanstars
  groupId: <MAVEN_GROUP_ID>
vue3:
  catalogFile: <FRONTEND_DIR>/pnpm-workspace.yaml
git:
  commit:
    ancestor: 'type(<PROJECT_NAME>): 中文摘要'
    child: 'type(scope): 中文摘要'
  branches:
    devLine: master
    testLine: master-test
    featurePattern: 'feature/<YYYYMM>/<DD>-<NNN>_<slug>'
    testBranchPattern: 'feature/<YYYYMM>/<DD>-<NNN>_<slug>-test'
    excluded: []
  merges:
    allow:
      - { from: master, to: master-test }
      - { from: master, to: 'feature/X' }
      - { from: 'feature/X', to: 'feature/X-test' }
      - { from: master-test, to: 'feature/X-test' }
      - { from: 'feature/X-test', to: master-test }
    deny:
      - { from: 'feature/X-test', to: 'feature/X' }
      - { from: 'feature/X-test', to: master }
      - { from: master-test, to: master }
      - { from: master-test, to: 'feature/X' }
  forbiddenOps: []
```
