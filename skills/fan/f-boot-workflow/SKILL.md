---
name: f-boot-workflow
description: fan-base 派生项目的分支、提交、格式化与 codegen 核对细则。仅当工作区存在 `.fan-skills/f-boot/profile.yaml` 时使用；从 profile 取分支、提交前缀、目录与 SQL 指针，不猜默认值。触发：format、Eclipse JDT、impsort、工作区无 scripts/fmt、format-changed、check-changed。
---

# fan-base 工作流细则

## 先决条件

没有 `.fan-skills/f-boot/profile.yaml` 就停止并说明本仓没有 fan-base profile。有 profile 时先读它；声明了 `localRules` 再读那个文件。缺键即停，说出键名。

必填键见 `references/profile.md`，缺键即停。

## 必须

- `RED-GIT-01` 格式化只处理本次改动文本；新开发 import 要格式化，上游文件不重排、不删除原有 import。
- `RED-GIT-02` 祖先仓非合并提交用 `git.commit.ancestor` 模板；合并提交保留 git 默认信息；未点名不 push。
- `RED-TEST-01` 开发分支与 `git.branches.devLine` 不写测试，测试只写 `git.branches.testBranchPattern` 匹配的分支。
- `RED-CODEGEN-01` 基础 CRUD 只用 `f-base-codegen-mcp` 生成，生成后按本文 8 项核对。
- `RED-DB-02` DDL、号段、自增以 `paths.sqlReadme` 为准。
- `RED-READ-01` 写 Spec、计划或改代码前先读红线与对应细则。

## 占位符

| 占位符 | 来源 |
|---|---|
| `<devLine>` | `git.branches.devLine` |
| `<testLine>` | `git.branches.testLine` |
| `<featurePattern>` | `git.branches.featurePattern` |
| `<testBranchPattern>` | `git.branches.testBranchPattern` |
| `<excluded>` | `git.branches.excluded`，可为空 |
| `<commitAncestor>` | `git.commit.ancestor` |
| `<commitChild>` | `git.commit.child` |
| `<backendRoot>` | `paths.backendRoot` |
| `<sqlReadme>` | `paths.sqlReadme` |
| `<bomPom>` | 后端仓版本管理 pom，`dependencyManagement` 的宿主，位置见 `references/workflow-details.md` |

## 分支拓扑

    <devLine> ──────────────┬──────────────> <testLine>
                            │
                            └──> <featurePattern>
                                     │
                                     ├──> <testBranchPattern> <── <testLine>
                                     │         │
                                     │         └──merge──> <testLine>
                                     │
                                     └──merge──> <devLine>

合并方向以 profile 为准：`git.merges.allow` 列出的才允许，`git.merges.deny` 与 `git.forbiddenOps` 列出的操作一律禁止。<excluded> 里的分支不在本政策内。

`<featurePattern>` 不写测试源码，不新增 `src/test` 下的 `*Test.java`。测试只写在 `<testBranchPattern>`。`<devLine>` 不接收任何 test 分支的内容。每个子仓各自一条 `<testLine>`。祖先仓的规划提交不受这张表约束。

分支名按 `<featurePattern>`，slug 内部只用 `-`。测试分支按 `<testBranchPattern>`。合入时机由当次决定，仓库不提供自动合并。具体方向的示例表见 `references/workflow-details.md`。

## 提交

祖先仓用 `<commitAncestor>`，形如 `type(scope): 中文摘要`。子仓用 `<commitChild>`，scope 跟该仓已有钩子。合并提交不套这两个模板：不加 `-m`/`--message`，用 `git merge <ref>` 或 `git commit --no-edit` 保留 `MERGE_MSG`；远端跟踪分支如 `Merge remote-tracking branch 'origin/master'`，本地分支如 `Merge branch 'master'`；合并到非默认分支时 git 会追加 `into <当前分支>`，以 git 实际生成为准。未点名不 push。口令不进提交。

## 工作树

工作区存在 `.fan-skills/f-boot/profile.yaml` 时，本文件是 worktree 位置的权威。不要用仓库根的 `.worktrees/`。

同一任务的检出只放在：

```text
<工作区>/.tmp/.worktree/<slug>/
  ancestor/
  <backendRoot>/
  <frontendRoot>/
```

`<backendRoot>`、`<frontendRoot>` 使用 profile 里 `paths.backendRoot`、`paths.frontendRoot` 的原值。本次不改的子仓不建目录。需要写测试时，再加目录 `<backendRoot>-test` 或 `<frontendRoot>-test`。slug 目录已存在就停，不覆盖。

祖仓主检出停在 `master`，子仓主检出停在各自的 `<devLine>`。任务改动只发生在该 slug 里。

祖仓和要改的子仓使用同一条分支名，形如 `<featurePattern>`。祖仓从 `master` 拉出，只提交文档、plan、spec，不建 `-test`，不为祖先仓新建 `<testLine>`。子仓从自己的 `<devLine>` 拉出。分支已在别的 worktree 检出就停，并打印那个路径。

建立：

```bash
test -e "$workspace/.tmp/.worktree/$slug" && { echo "slug exists"; exit 2; }
ancestor=$(git -C "$workspace" rev-parse --show-toplevel)
rel=$(python3 -c 'import os,sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))' "$workspace" "$ancestor")
git -C "$ancestor" worktree add -b "$branch" "$workspace/.tmp/.worktree/$slug/ancestor" master
# 工作区就是祖仓根时 rel 为 .，sparse-checkout 会裁掉 docs/ 等目录，不能执行
[[ "$rel" != "." ]] && git -C "$workspace/.tmp/.worktree/$slug/ancestor" sparse-checkout set --cone "$rel"
git -C "$workspace/$backendRoot" worktree add -b "$branch" "$workspace/.tmp/.worktree/$slug/$backendRoot" "$devLine"
```

`$branch` 是 `<featurePattern>` 替换后的全名。前端要改时，把最后一条里的后端路径换成 `<frontendRoot>`。测试检出把 `-b` 的分支名换成 `<testBranchPattern>` 的全名，目录名加上 `-test`。`sparse-checkout` 需要 git 2.26 及以上；`set` 会覆盖此前的 `add` 条目。

祖仓提交在 `ancestor/` 里进行，每完成一版一次：一份 superpowers design 自检通过；一份 plan 写完；一份 OpenSpec 变更的 proposal、design、tasks 收齐；该变更归档完成。说明用 `<commitAncestor>`。子仓用 `<commitChild>`。未点名不 push。

审查通过后才合并。祖仓在主检出执行 `git merge "$branch"`，不加 `-m`。子仓只走 profile 的 `git.merges.allow`。`feature/X` 可并进 `<devLine>`，评审通过即可；`feature/X` 不直接并进 `<testLine>`。`-test` 只并进 `<testLine>`。

合并完成后：

```bash
git -C "$ancestor" worktree remove "$workspace/.tmp/.worktree/$slug/ancestor"
git -C "$workspace/$backendRoot" worktree remove "$workspace/.tmp/.worktree/$slug/$backendRoot"
git -C "$ancestor" branch -d "$branch"
git -C "$workspace/$backendRoot" branch -d "$branch"
rmdir "$workspace/.tmp/.worktree/$slug" 2>/dev/null || true
```

检出不干净时，`worktree remove` 会失败。不要加 `--force`。祖仓 `branch -d` 在主检出已经并入 `master` 之后执行。子仓 feature 可以进入 `<devLine>`；`branch -d` 失败时先检查分支是否仍被 worktree 占用或未合入 HEAD，不用 `--force`。

`-test` 分支不能按上面两条命令删：分支被该检出占用，且 `branch -d` 的合并检查看的是执行命令那个仓的 HEAD。要删就先在主检出切到 `<testLine>` 并完成合并，再移除 `-test` 检出，最后删分支：

```bash
git -C "$workspace/$backendRoot" checkout "$testLine"
git -C "$workspace/$backendRoot" merge "$branch-test"
git -C "$workspace/$backendRoot" worktree remove "$workspace/.tmp/.worktree/$slug/$backendRoot-test"
git -C "$workspace/$backendRoot" branch -d "$branch-test"
```

主检出停在 `<testLine>` 上时，上面 `branch -d` 才会成功；`worktree remove` 必须在 `branch -d` 之前，否则分支仍被占用。删完切回 `<devLine>`。

祖仓的检出是稀疏的，被排除目录里的未跟踪文件（含嵌套的子仓 worktree）在 `git status` 里看不见，`worktree remove` 可能成功并留下子仓的注册。清理后两个仓各跑一次 `git worktree list` 确认。

当前目录已经在 `.tmp/.worktree/<slug>/` 的任意位置（含 slug 根）时，格式化与检查都只处理该 slug 下的检出；从 slug 根或 `ancestor/` 执行也会覆盖子仓的改动。profile 仍从主工作区读。

## OpenSpec 与 superpowers

两套技能互不感知。当次用哪一套由用户决定。同时使用时遵守下列各条：

1. 可观察行为只写 OpenSpec。没有行为变化时 `skip_specs: true`。
2. superpowers 计划头部写对应变更、需求依据、设计依据、边界例外。需求依据没有时写「无」。
3. 计划引用设计决策编号，不把规范正文再抄一遍。
4. `tasks.md` 是任务完成状态。计划里的复选框只是步骤痕迹。
5. 变更建立之后，`design.md` 是决策来源。`docs/superpowers/specs/` 只保留预研，并注明已经并入哪一份 design。
6. 归档是完成信号。计划不要求必须使用某一套技能。
7. 计划头可以有 Goal、Architecture、Tech Stack、Spec、Global Constraints、Review Focus。第 2 条的对应变更、需求依据、设计依据、边界例外仍然要有。
8. 计划里的文件边界跟随现有分层：controller、service、dal。不按「按职责拆、不要按技术层拆」另起包。
9. 开发分支和 `<devLine>` 的验证写编译、检索、容器或手工结果。失败测试只写在 `<testBranchPattern>` 匹配的分支。计划里的提交步服从 `RED-GIT-02`。祖先仓按里程碑提交：设计自检通过、计划写完、OpenSpec 提案/设计/任务收齐、归档完成。未点名不提交、不 push。
10. 隔离检出只用上文的 `<工作区>/.tmp/.worktree/<slug>/`。不用仓库根 `.worktrees/`，也不另建一套平台 worktree。做完后的去向按该工作区 AGENTS 的分支拓扑。测试线不回主线。收尾技能给出的「合并回基线」不能越过拓扑。
11. 可观察行为仍只写 OpenSpec。`docs/superpowers/specs/` 在变更建立前是预研；变更的 `design.md` 建立之后是决策来源。用户要 OpenSpec 时，写实现计划之前先有变更。

声明句与文档链接（D12）：工作区内用相对本文件的 markdown 链接；全局 skill 默认只写名称，若必须链安装副本只用 `~/…`；禁止裸路径充作已读、禁止 `/` 开头本机绝对路径。正反例见 `references/doc-links.md`。

Native 规格若要 TDD，测试写在 `<testBranchPattern>` 匹配的分支，不写在开发分支。

## 格式化与 import

本 skill 的脚本是唯一权威；IDE 只用于查看，不写回仓库。

上游文件是子仓上游主线分支上已经存在的同路径文件（分支名见 `references/workflow-details.md`）。本仓新写的文件，包括之后再次修改，都按新开发处理。

格式化用 **本 skill** 的 `scripts/format-changed.sh`：Eclipse JDT 3.41.0 做格式，impsort 1.13.0 整理 import。工作区根按 D13：从 cwd 向上找最近的含 `.fan-skills/f-boot/profile.yaml` 的目录（`scripts/resolve-workspace.sh`）。skill 根按 D6：`scripts/resolve-skill-root.sh`（当前脚本目录优先，再 `FAN_BASE_WORKFLOW_ROOT`，再 DEFAULT_ROOTS）。JDT jar 由 `scripts/lib/ensure-eclipse.sh`、impsort 依赖由 `scripts/lib/ensure-impsort.sh` 缓存/校验，profile 在 `references/eclipse-formatter-profile.xml`（契约见 `references/fmt.md`）。Java git 根取 profile 的 `paths.backendRoot`，禁止字面写死某个后端目录名。

- 本次新增的文件全量格式化，import 排序并删除无用 import。
- 已经入库的新开发文件只格式化改动行所在的语句，import 全段排序、不删。
- 上游文件只格式化改动行所在的语句，import 保持原序。本地没有上游主线时，已入库文件按上游处理。

只读检查用本 skill 的 `scripts/check-changed.sh`：只检查改动范围里的换行、UTF-8、tab、行尾空格和连续空行；新开发的 Java 检查 import 分组和排序；上游文件只报告新增的通配 import，以及删除或重排了原有 import。`check-changed.sh` 会启动 Java 驱动（JDT + impsort）做 import 校验；只读，不改仓库。

**禁止**把仓内 `scripts/fmt/**` 或 `docs/standards/eclipse-formatter-profile.xml` 当权威——即使目录仍在、用户催着 format，也只调本 skill 脚本与 `references/eclipse-formatter-profile.xml`（路径形状见 `references/fmt.md` 的 `~/…/f-boot-workflow/references/`）。`paths.fmtDir` 是退役键，残留则 `scripts/check-profile.py` 失败。

空行在改动文本内最多连续一行。样式与差异细节见 `references/fmt.md`、`references/workflow-details.md`。

## codegen 核对

见仓根 `AGENTS.md` 协作关系。

基础类生成使用技能 `f-base-codegen-mcp`。生成后人工核对：

1. 有 `tenant_id` 的 DO 继承 `TenantBaseDO`；列默认值以 `sqlReadme` 为准。没有 `tenant_id` 的新表 DO 必须 `@TenantIgnore` 并写明平台域。
2. `moduleName` 是显式写入的，不是从表名前缀猜的。
3. 错误码第二段等于 `ServiceErrorCodeRange` 为该模块登记的号。空常量文件不得停在既有已占编号上，示例见 `references/workflow-details.md`。
4. 菜单号落在 `<sqlReadme>` 的模块号段内。
5. 新模块有 `*WebConfiguration` 的 GroupedOpenApi。
6. 新模块出现在 `<bomPom>` 的 `dependencyManagement`（版本管理 pom 的位置见 `references/workflow-details.md`）。
7. 建表前表名按 `<sqlReadme>`：一段（如 `member`）、二段（如 `member_level`）或三段及以上（如 `system_sms_channel`、`system_robot_group_webhook`）均可。建表前不写 `moduleName`、`businessName`、`className`。建表后先按默认切段核对详情：一段时模块与业务同名、`className` 为该段 Pascal；二段时模块为第一段、业务与 `className` 为第二段；三段及以上时 `moduleName` 是第一段，`businessName` 是接下来的一段或两段（`sms`、`robot.group` 或 `robot/group`），剩下的段是实体，`className` 是业务各段与实体各段各自 Pascal 后的拼接。特例（如 `order_info` / `order_item` 要同落业务 `order` 且类名为 `OrderInfo` / `OrderItem`）由人用 `codegen_update`（或管理端）覆盖三名字段，工具不猜；覆盖不算违规。覆盖后再拉详情，以人指定值为准核对，不再要求等于自动切段。
8. 下载 bundle 前主键 `id.updateOperation` 保持开启。不需要更新接口时，下载后再删该接口，不把这个开关改回关闭。

codegen 的已知缺口不在本仓修，记录在对应工作区的 `.fan-skills/f-boot/gaps.md`。

## 完成与回滚

完成前跑过该任务写明的命令。文档用 Git 还原。子仓注释改动单独提交，便于单独还原。不产生运行时数据变更。

## 参考

| 文件 | 内容 |
|---|---|
| `references/profile.md` | profile 契约与必填键 |
| `references/fmt.md` | Eclipse 版本、SHA、缓存、profile |
| `references/doc-links.md` | D12 声明句相对链接正反例 |
| `references/workflow-details.md` | 合并方向示例、上游分支、formatter profile、错误码示例 |
| `references/redlines.md` | 红线指纹 |
