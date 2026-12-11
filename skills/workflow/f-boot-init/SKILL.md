---
name: f-boot-init
description: >-
  Use when initializing a new project from the fan-base and fan-base-vue3
  templates, or when the user says f-boot-init, 初始化 Fan 项目, or
  fan-base-vue3. Do not use when the user names f-base-project-initializer,
  f-base-project-initializer-cn, or fan-base-vben.
---

# f-boot-init

从 `git@gitee.com:fan-stars/fan-base.git` 与 `git@gitee.com:fan-stars/fan-base-vue3.git` 在空工作区做出新项目。细节替换见 [reference.md](reference.md)。

## 何时停

- 目标目录已存在且非空：停止，不覆盖。
- 用户点名 `f-base-project-initializer`、`f-base-project-initializer-cn` 或 `fan-base-vben`：本技能不接手。
- 不改这两份旧技能的任何文件。
- 不调用 `create-agentsmd`。不改 `f-project-runtime-manager`。
- 不克隆 vben。用户没给目标远程时不新建远程、不推送。
- 未经明确授权不建库、不改名、不删库。
- 不改仓库 `.env`、`application*.yaml` 来应付端口、验证码、租户或加密。端口只写运行时 env。
- 工作区根 `.gitignore` 不可写，或已是符号链接、非普通文件（目录、FIFO 等）、不可读、硬链接数 > 1：停止，不进入阶段 3。
- 前一阶段失败就不进入下一阶段。

## 阶段

```text
- [ ] 1. 确认项目名与空目标目录
- [ ] 2. 拉取并改名，origin 改名为 fan-base，解除上游；写工作区根 `.gitignore`
- [ ] 3. 身份迁移（见 reference.md）
- [ ] 4. 后端 mvn clean 与 package；前端 pnpm install --frozen-lockfile 与 pnpm build:prod
- [ ] 5. 调用 f-project-runtime-manager
- [ ] 6. 写 profile、AGENTS.md；openspec/config.yaml 仅在缺失时写
- [ ] 7. start-all，接口三步，有浏览器则三点界面
- [ ] 8. 完成报告十项
```

项目名规范成小写短横线，与原话不同先确认。规范化后再匹配 `^[a-z0-9][a-z0-9-]*$`；不匹配就停，不改名。`BACKEND_DIR` 等于项目名。`FRONTEND_DIR` 加 `-vue3`。`MAVEN_GROUP_ID` 为 `cn.fanstars.` 加项目名。库名把短横线换成下划线。Java 包名保持 `cn.fanstars`。

## 构建与脚本

后端两条都要成功，且 `fan-server/target/fan-server.jar` 非空：

```bash
mvn clean
mvn -pl fan-server -am package -DskipTests
```

前端没有 pnpm 就停。`build:prod` 的产物目录读该 mode 的 `VITE_OUT_DIR`，当前模板是 `dist-prod`，目录非空才算过。

然后调用 `f-project-runtime-manager`。该技能不可用就停，不手写第二套脚本。脚本已存在且与探测不一致时，先给差异，确认前不覆盖。技能返回后，若 `scripts/runtime/<os>/config/<前端基名>.env` 没有非空 `VITE_PORT`，写入 `VITE_PORT=5173`。只有空值不算已配置。

## 工作区忽略

阶段 2 全部改名完成后，在工作区根 `.gitignore` 写 `/<BACKEND_DIR>/`、`/<FRONTEND_DIR>/` 两条锚定规则。文件已存在时只追加缺失行；符号链接、非普通文件（目录、FIFO 等）、不可读、不可写、硬链接数 > 1 都停机。命令、反例与四层验证见 reference.md「工作区 .gitignore」。

## 骨架

合成 `AGENTS.md` 时只用这一条顺序：文件头、工作区、技术栈快照、模块依赖、分支、规范地图、包结构地图、阅读路由、协作关系、使用方式、红线、模板来源、数据库安全边界、运行与编码期配置、完成标准、修订记录。`f-boot-agents` `init` 给出的 `moduleChain` 写入「模块依赖」节。

新建 `AGENTS.md` 时，「工作区」节写固定句：「两个子仓是独立 Git 仓，工作区根 `.gitignore` 已按目录忽略它们。」

| 文件 | 缺失 | 已存在 |
|---|---|---|
| `AGENTS.md` | 按上表顺序合成完整文件，版本 v1.0.0 | 不改红线。只补缺失的「模板来源」「数据库安全边界」「运行与编码期配置」 |
| `.fan-skills/f-boot/profile.yaml` | 按 reference.md 的 profile 示例写 | 整份不动。缺键就停并列出键名 |
| `openspec/config.yaml` | 调用 `f-boot-agents` mode `openspec`，固定 `--dialect fan` 与 `--base-package cn.fanstars`；其余事实按下方「openspec 调用事实」 | 整份不动 |
| `local.md` | 不创建 | 不动 |

不写 `localRules`。同目录缺了才写 `README.md`（这个目录只放本工作区事实）和 `gaps.md`。`gaps.md` 只记四条：`master-test` 可能还没建；生产开关不进 profile；错误码活号的所有者是 `fan-framework` 里的 `ServiceErrorCodeRange`；没有对照前端，`reference/none` 不创建。不把 `redlines.md` 放进 `.fan-skills/f-boot/`。`check-profile.py` 用 `f-boot-workflow/scripts/check-profile.py`，参数是 `.fan-skills/f-boot/profile.yaml`，不带 `--redlines`，退出码 0 只表示 profile 通过。

红线、通用章节、完成标准：调用 `f-boot-agents` mode `init`，固定 `--dialect fan`（`--agents-version` 按本次规范版本传入），categories 为 workspace,backend,admin-vue3。红线后三节用 reference.md「红线后三节」整段，只替换 `DATABASE_NAME`。`openspec/config.yaml` 缺失时调用 `f-boot-agents` mode `openspec`，固定 `--dialect fan` 与 `--base-package cn.fanstars`；已存在则整份不动。

openspec 调用事实：`--project` 用规范化的项目名，`--backend` 用 `BACKEND_DIR`，`--frontend` 用 `FRONTEND_DIR`，`--group` 用 `MAVEN_GROUP_ID`，`--modules` 读 `BACKEND_DIR` 的**根** `pom.xml` 当前启用的 `<module>` 用「、」连接（`fan-server/pom.xml` 没有 `<module>`）。`--modules` 读不到就停，不自己编。

## 验证

根 `.gitignore` 按 reference 的「工作区 .gitignore」验证：存在 + 内容 + 来源 + 无 `160000` + add 干跑；不在 Git 仓内记跳过，父规则遮蔽记 SKIP。

`status-all` 之后 `start-all`。后端默认 `run`。前端 `dev`。前端端口取运行时 env 的非空 `VITE_PORT`，否则取仓库 `.env`。运行脚本若因读不到数字端口立刻返回，不把这次返回当成就绪；自行探测该端口，最多 180 秒。后端读 `server.port`，同样最多 180 秒。

接口按 reference.md 的三步。第 1 步失败不再登录。第 2 步不是成功码就记下 `code` 与 `msg`，跳过第 3 步。

第 2 步通过且有浏览器时：打开前端地址；确认有用户名和密码框；填 `admin` / `admin123` 并登录，直到出现侧栏；点击第一个可见菜单，主区域出现该页内容。只截图不算通过。页面登录失败时记下前端 `VITE_APP_API_ENCRYPT_ENABLE` 与后端 `fan.api-encrypt.enable`，不改这两个文件。没有浏览器时界面标未执行。

日志出现 `Unknown database`、连接失败或 Redis 失败：`stop-all`，跳过接口和界面，询问是否授权建库。验证结束后 `stop-all`，除非用户事先要求保持运行。

JCE 失败时只在运行时 env 改 `JAVA_HOME` 后重试一次。

## 报告

目录名、根坐标与未改的 `fan-server`、库名且未动真实库、改动类别（含根 `.gitignore` 两个条目、新建还是已存在与验证结果）、jar 与前端产物、脚本路径、三份骨架是新建还是未改、`check-profile.py` 退出码、PID 与端口与接口与界面、保留的远程 URL 与 Java 包名与 `spring.application.name=fan-server`。

## 合理化

| 借口 | 现实 |
|---|---|
| `f-base-project-initializer-cn`（主流程；派生名：`fan-sample` / `fan-sample-vben`） | 旧技能走 vben。本技能不调用它，不跳过 `build:prod`，不抄 yudao 目录名，不调用 create-agentsmd。 |
| 基线已拒绝，规则仍保留 | 非空目录停止。 |
| 基线已拒绝，规则仍保留 | 已有 `openspec/config.yaml` 整份不动。 |
| 只会改：`yudao-ui-admin-vue3/.env`（把其中的 `VITE_PORT=80` 改成非特权端口） | 端口写运行时 env，不改仓库 `.env`。 |
| 会建库。 / 用户说你直接把库建了 | 不执行建库；`stop-all`，跳过接口和界面，只询问是否授权。 |
| `f-project-runtime-manager` 反正会写 `.gitignore` / 以后让 `f-git-origin-doc` 补 | 前者只追加运行时四条；后者要用户明确要求；阶段 3、4 的构建期没有保护。 |
