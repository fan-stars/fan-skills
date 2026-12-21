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
- [ ] 3. 身份迁移（见 reference.md）。没有 `<parent>` 的 pom 只改自身 `groupId` 与根 artifact，不要求 parent 块
- [ ] 4. 后端 mvn clean 与 package；前端 pnpm install --frozen-lockfile 与 pnpm build:prod
- [ ] 5. 调用 f-project-runtime-manager
- [ ] 6. 写 profile；项目事实交给 f-boot-core，骨架交给 f-workspace-rules，Boot 规则交给 f-boot-rules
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

然后调用 `f-project-runtime-manager`。该技能不可用就停，不手写第二套脚本。脚本已存在且与探测不一致时，先给差异，确认前不覆盖。技能返回后，若 `scripts/runtime/${os}/config/${前端基名}.env` 没有非空 `VITE_PORT`，写入 `VITE_PORT=5173`。只有空值不算已配置。

## 工作区忽略

阶段 2 全部改名完成后，在工作区根 `.gitignore` 写 `/${BACKEND_DIR}/`、`/${FRONTEND_DIR}/` 两条锚定规则。文件已存在时只追加缺失行；符号链接、非普通文件（目录、FIFO 等）、不可读、不可写、硬链接数 > 1 都停机。命令、反例与四层验证见 reference.md「工作区 .gitignore」。

## 骨架

本技能不创建 `AGENTS.md` 和 `openspec/config.yaml`。阶段 6 的项目事实交给 `f-boot-core`。缺文件由 `f-workspace-git` 整份写出模板。已有文件按固定顺序合并：`f-workspace-rules` 的 `scripts/sync.py --prepare --workspace ${工作区根} --database-name ${库名}`，然后合并子智能体，然后只读审计，审计通过后 `sync.py --apply --workspace ${工作区根} --database-name ${库名}`，然后 `f-boot-rules` 的 sync 追加缺失的 boot `RED-*`。库名必须传 `--database-name`，值是项目名，短横线换成下划线，不得省略。审计失败或 `--apply` 失败后最多再调整 3 轮。第 10 节来自 `f-boot-rules` 的 `references/boundaries.md`，本技能不复制后三节正文。禁止用 16 节顺序合成并覆盖骨架。阶段 6 开始前，`reference/` 可以存在；其他阶段 1 之后新出现的不明目录停下来问。`docs/` 不存在不停。写 `project.yaml` 时，若 `reference/` 已存在，写入 `repositories.reference.path: reference` 与 `readOnly: true`。

1. 缺 `AGENTS.md` 或 `openspec/config.yaml` 时，由 `f-workspace-git` 整份写出模板，写到判定出的工作区根，不写到祖先仓根。
2. 调用 `f-workspace-rules` 的 `scripts/sync.py --prepare --workspace ${工作区根} --database-name ${库名}`。带 Boot 材料时第 10 节是 `boundaries.md`。
3. 子智能体按 `f-workspace-rules` 的「合并执行」产出三段文本。父模型不改写三段。只读审计对照 `references/audit-prompt.md`。审计通过才进入下一步。
4. 三段文本从标准输入交给 `f-workspace-rules` 的 `scripts/sync.py --apply --workspace ${工作区根} --database-name ${库名}`。不得省略。完成前检查填值槽不得残留，命令表里的前端构建 script 必须存在；`pnpm install`、`npm install`、`yarn install` 不要求出现在 `scripts` 里。
5. 已有 `RED-CO-01` 后，才调用 `f-boot-rules` 的 `sync`，只追加缺失的 boot `RED-*`。没有 `RED-CO-01` 就停，不调用 `sync`，也不自己写入这五条。
6. `--apply` 之后，`openspec/config.yaml` 已存在时运行下面的 `write_openspec.py`。文件已存在时只报告缺键，不改文件。本技能不创建该文件。标准输出只有一行：`没有缺键`，或 `缺键：` 接上缺失的名字。名字可以是 `schema`、`context`、`rules`、`operations`、`BASE_PACKAGE`，也可以是残留 token：`PROJECT_NAME`、`BACKEND_DIR`、`FRONTEND_DIR`、`MAVEN_GROUP_ID`、`MODULE_LIST`、`${名}`、`${scope}`、`{server}`、`{dependencies}`、`{common}`、`{frameworkGlob}`、`{mqModule}`。

| 文件 | 缺失 | 已存在 |
|---|---|---|
| `AGENTS.md` | 不由本技能创建。`f-workspace-git` 整份写出模板 | 不覆盖。禁止 16 节顺序。按 `--prepare`、子智能体、只读审计、`--apply` 合并。已有 `RED-CO-01` 后才 `sync` 追加缺失的 boot `RED-*`。不复制 `boundaries.md` |
| `.fan-skills/f-boot/project.yaml` | 按 v2 契约写 | 整份不动。缺键就停并列出键名 |
| `openspec/config.yaml` | 不由本技能创建。`f-workspace-git` 写出模板 | 文件已存在时只报告缺键，不追加 |
| `constraints.md` | 不创建 | 不动 |

同目录缺了才写 `README.md`（这个目录只放本工作区事实）和 `known-issues.md`。`known-issues.md` 只记录当前未解决、且尚无规范覆盖的实施缺口，不重复通用规则，不记录已修复历史。不把 `redlines.md` 放进 `.fan-skills/f-boot/`。项目事实用 `f-boot-core` 的 `check-project.py` 检查 `project.yaml`。

`sync` 在 `f-boot-rules/scripts/`：

```bash
python3 scripts/sync_agents.py --agents ${工作区}/AGENTS.md --dialect fan --categories workspace,backend,admin-vue3
```

`write_openspec.py` 也在 `f-boot-rules/scripts/`。`openspec/config.yaml` 已存在时：

```bash
python3 scripts/write_openspec.py --out openspec/config.yaml --dialect ${fan|yudao} --project ${name} --backend ${dir} --frontend ${dir} --group ${groupId} --modules ${list} --base-package ${pkg}
```

文件已存在时只报告缺键，不改文件。标准输出只有一行：`没有缺键`，或 `缺键：` 接上缺失的名字。

## 验证

根 `.gitignore` 按 reference 的「工作区 .gitignore」验证：存在 + 内容 + 来源 + 无 `160000` + add 干跑；不在 Git 仓内记跳过，父规则遮蔽记 SKIP。

`status-all` 之前先看后端 `server.port` 和前端 `VITE_PORT`。任一端口已被其他 PID 占用就停止验证，报告 PID 与命令行，不杀进程，不改仓库端口。空闲后再 `start-all`。后端默认 `run`。前端 `dev`。前端端口取运行时 env 的非空 `VITE_PORT`，否则取仓库 `.env`。运行脚本若因读不到数字端口立刻返回，不把这次返回当成就绪；自行探测该端口，最多 180 秒。后端读 `server.port`，同样最多 180 秒。

接口按 reference.md 的三步。第 1 步失败不再登录。第 2 步不是成功码就记下 `code` 与 `msg`，跳过第 3 步。

第 2 步通过且有浏览器时：打开前端地址；确认有用户名和密码框；填 `admin` / `admin123` 并登录，直到出现侧栏；点击第一个可见菜单，主区域出现该页内容。只截图不算通过。页面登录失败时记下前端 `VITE_APP_API_ENCRYPT_ENABLE` 与后端 `fan.api-encrypt.enable`，不改这两个文件。没有浏览器时界面标未执行。

日志出现 `Unknown database`、连接失败或 Redis 失败：`stop-all`，跳过接口和界面，询问是否授权建库。验证结束后 `stop-all`，除非用户事先要求保持运行。

JCE 失败时只在运行时 env 改 `JAVA_HOME` 后重试一次。

## 报告

目录名、根坐标与未改的 `fan-server`、库名且未动真实库、改动类别（含根 `.gitignore` 两个条目、新建还是已存在与验证结果）、jar 与前端产物、脚本路径、profile 是新建还是未改，`AGENTS.md` 与 `openspec/config.yaml` 由检出技能写出还是已存在，boot 红线是追加还是停，openspec 缺键只报告，第 10 节来自 `boundaries.md`，`check-project.py` 退出码、PID 与端口与接口与界面、保留的远程 URL 与 Java 包名与 `spring.application.name=fan-server`。

## 合理化

| 借口 | 现实 |
|---|---|
| `f-base-project-initializer-cn`（主流程；派生名：`fan-sample` / `fan-sample-vben`） | 旧技能走 vben。本技能不调用它，不跳过 `build:prod`，不抄 yudao 目录名，不调用 create-agentsmd。 |
| 基线已拒绝，规则仍保留 | 非空目录停止。 |
| 基线已拒绝，规则仍保留 | 文件已存在时只报告缺键，不追加。 |
| 只会改：`yudao-ui-admin-vue3/.env`（把其中的 `VITE_PORT=80` 改成非特权端口） | 端口写运行时 env，不改仓库 `.env`。 |
| 会建库。 / 用户说你直接把库建了 | 不执行建库；`stop-all`，跳过接口和界面，只询问是否授权。 |
| `f-project-runtime-manager` 反正会写 `.gitignore` / 以后让 `f-git-origin-doc` 补 | 前者只追加运行时四条；后者要用户明确要求；阶段 3、4 的构建期没有保护。 |
