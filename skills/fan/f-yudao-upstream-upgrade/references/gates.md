# 五道门

顺序固定：静态 → 编译 → 构建 → 冒烟 → UI。任一门失败即停，不提交、不推送。

命令在工作区根执行；`scripts/...` 指技能目录 `~/.agents/skills/f-yudao-upstream-upgrade/scripts/`（安装后另有 `~/.cursor/skills/f-yudao-upstream-upgrade/` 一份副本，与本文件同属技能源码）。旧位置 `scripts/upgrade/` 已删除，历史见 git 与旧计划。

| 门 | 命令 | 通过 | 失败 |
|---|---|---|---|
| 1 静态 | `scripts/check-trim.sh --workspace "$PWD"` | 13 项 PASS + `CHECK-TRIM PASSED` | `CHECK-TRIM FAILED`，退出 1 |
| 2 编译 | `mvn -T1C -B -DskipTests -pl yudao-server -am compile` | `BUILD SUCCESS` | `BUILD FAILURE`，编译错误 |
| 3 构建 | `corepack pnpm install --frozen-lockfile` + `ts:check` + `build:prod` | 三条命令退出 0，产出 `dist-prod/`（`.env.prod` 的 `VITE_OUT_DIR=dist-prod`） | 任一非 0 |
| 4 冒烟 | `scripts/smoke-api.sh` | 9 项 PASS + `SMOKE PASSED` | `SMOKE FAILED`，退出 1 |
| 5 UI | `python3 scripts/ui-smoke.py` | 每页 PASS + `UI RESULT: PASS`，截图落盘 | `UI RESULT: FAIL`，退出 1 |

fan SQL 门（`scripts/sql-gate.sh`）独立于五道门：先做报告结构前置（确认块完整、确认编号覆盖决策与 baseline 的 `B-xx`、baseline 4 列且编号唯一、人读表编号等于决策 TSV、`do_check` 允许 `PASS/MANUAL`），再校验临时库 schema/种子/QRTZ/drop/编码，并只跑邮件接口（`mail-account/simple-list`、`mail-template/page`、`mail-log/page`）。`no_diff: true` 不做 baseline 逐条反向匹配，这是历史回填例外；baseline 编号仍须被确认块覆盖。未设置 `SMOKE_PASSWORD` 且未传 `--skip-mail` 时判 `BLOCKED`；`--skip-mail` 只用于明确不跑邮件接口的本地/夹具场景。五道门的口径不变——冒烟仍是 9 项、UI 仍是 4 个路由，SQL 门不替代它们。

`sql-diff.py` 的 row expected 是 `field=<URL 编码值>&field2=<URL 编码值>`（`-` 保持）；`sql-gate.sh` 按 `&` 拆分后对 key/value 做 percent 解码，SQL 字面量仍走参数/转义，`A&B`、`A; B`、`100%` 都能原样比较。`system_menu` / `system_dept` 的 row 决策还校验 `parent_chain`：先按除 `parent_chain` 外的自然键取候选行，再从 `parent_id` 逐级查 `id,parent_id,name,path` 拼 `name/path` 链；同名不同父必须命中正确父链，循环或超过 20 层直接失败。

可选 `--check-do`：传了就跑 `scripts/check-do.py`，解析 `yudao-boot-mini` 的 system/infra `*DO.java` 的 `@TableName` 与字段（跳过 `@TableField(exist=false)`、static、`serialVersionUID`、`BaseDO`/`TenantBaseDO` 字段），查临时库 `information_schema.COLUMNS`；有缺失列 exit 1，并强制报告 meta `do_check: PASS`。不传时沿用 `do_check: MANUAL`（`## 例外` 需保留操作员查询输出）。

```bash
TARGET_COMMIT="${TARGET_COMMIT:?set TARGET_COMMIT}"
MYSQL_PWD=... SMOKE_PASSWORD=... bash "$HOME/.agents/skills/f-yudao-upstream-upgrade/scripts/sql-gate.sh" \
  --workspace "$PWD" \
  --report .fan-skills/f-yudao-upstream-upgrade/sql/vYYYY.MM.md \
  --baseline .fan-skills/f-yudao-upstream-upgrade/sql/baseline.md \
  --target-commit "$TARGET_COMMIT" --check-do
```

`TARGET_COMMIT` 取 manifest `.repos.backend.target` 指向的实际 sha；报告 meta 的 `target_commit` 由 `sql-diff.py --target-commit` 写入，未传时为 `unknown`。

## 1 静态

```bash
bash "$HOME/.agents/skills/f-yudao-upstream-upgrade/scripts/check-trim.sh" --workspace "$PWD"
```

期望：13 行 `PASS`，最后 `CHECK-TRIM PASSED`。覆盖两仓：无未合并、无冲突标记（boot 的 java/xml）、无 `script/`、根 pom 只剩 `yudao-module-system`/`yudao-module-infra`、`revisionPattern` 命中、无 generator/velocity、web-rest 登记在、无 codegen/demo/db、vue views/api 白名单、无业务组件、无 `@/(views|api)/ai1` 引用。

失败判定：任一 `FAIL` 即裁剪漏删、合并残留或版本号没改。修完重跑，不开例外。

只跑真仓（`K-10`）：夹具没有完整 pom 与 13 项静态形态，不在夹具跑本门。

## 2 编译

```bash
cd yudao-boot-mini
java -version    # 首行含 25；不满足先修工具链，记 BLOCKED
mvn -T1C -B -DskipTests -pl yudao-server -am compile
```

期望：`BUILD SUCCESS`。

失败判定：先看报错路径。framework 冲突导致的，只补冲突行，不整目录 `git checkout`；裁剪路径仍被引用，回到 manifest 决策，不在编译门里加临时文件或例外。

## 3 构建

```bash
cd yudao-ui-admin-vue3
node -v
corepack pnpm install --frozen-lockfile
corepack pnpm ts:check
corepack pnpm build:prod
```

期望：三条命令退出 0，`dist-prod/` 生成（`.env.prod` 的 `VITE_OUT_DIR=dist-prod`）。

Node 与 PATH：

- 版本以 `yudao-ui-admin-vue3/package.json` 的 `engines.node` 为准，pnpm 以 `packageManager` 为准，用 `corepack` 自动对齐。`preflight.sh` 的 engines 范围是硬编码（见 `.fan-skills/f-yudao-upstream-upgrade/README.md` 的维护清单），不读 `package.json`；预检 PASS 仍建议用下面命令自查一次。
- 构建前把满足 engines 的 Node bin 放到 PATH，例如 `export PATH="$(dirname "$(nvm which 24)"):$PATH"`，再 `node -v` 确认；满足 `engines` 的 `^22.22.1` 或 `>=24.11.0` 即可（23.x 不满足）。预检、构建、UI 三步用同一个 PATH。

```bash
# 严格对照 engines.node（^22.22.1 || >=24.11.0）；exit 0 才算满足
node -e 'const [a,b,c]=process.versions.node.split(".").map(Number);const ge=(x,y,z)=>a>x||(a===x&&(b>y||(b===y&&c>=z)));process.exit((a===22?ge(22,22,1):ge(24,11,0))?0:1)' && echo node-ok
```

- 升不上去或版本仍不满足：记 `BLOCKED`（`K-13`），不改 `engines`，不跳过构建。

失败判定：`--frozen-lockfile` 失败先判断是 lock 与 `package.json` 不一致，还是网络/registry 问题；不要 `rm` lock 重装；`ts:check` 失败按报错文件修类型，别用 `// @ts-ignore` 压。

## 4 冒烟

前置：docker `mysql8`、`redis` 在跑；`fan_base` 已导入 `yudao-boot-mini/sql/mysql/fan-module-*.sql`；后端已启动；验证码关闭。

```bash
bash scripts/runtime/macos/yudao-server-start.sh
bash scripts/runtime/macos/yudao-server-status.sh     # running，端口 48080
export SMOKE_PASSWORD='<从环境或密码管理器取，不写进仓库>'
BASE_URL=http://127.0.0.1:48080 TENANT_ID=1 USERNAME=admin \
  bash "$HOME/.agents/skills/f-yudao-upstream-upgrade/scripts/smoke-api.sh"
```

期望：9 项 PASS，最后 `SMOKE PASSED`：登录、字典分页、字典详情、任务分页、任务详情、任务 `paramShape`、机器人 Webhook 分页、文件配置分页、初始化守卫错误码。

口令只从 `SMOKE_PASSWORD` 读（`K-14`），脚本没有默认口令；缺变量直接报错，不要临时改脚本。

验证码：`scripts/runtime/macos/config/yudao-server.env` 与 `yudao-ui-admin-vue3.env` 默认可能是开的。冒烟/UI 前设 `YUDAO_CAPTCHA_ENABLE=false`、`VITE_APP_CAPTCHA_ENABLE=false`，重启对应服务，验证后还原；该目录 gitignored，不提交。`preflight.sh` 对开启状态打 WARN。

失败判定：先分“合并回归”还是“环境缺失”（后端没起、库没导、端口占用、验证码没关）。合并回归 → 修；环境缺失 → 修环境后重跑，修不了记 `BLOCKED`。

## 5 UI

前置：前端 dev server 已启动，默认 `http://127.0.0.1:3666`（运行脚本用 `VITE_PORT=3666` 覆盖 `.env` 的 80）；后端同前。

```bash
bash scripts/runtime/macos/yudao-ui-admin-vue3-start.sh
export SMOKE_PASSWORD='<同上>'
python3 "$HOME/.agents/skills/f-yudao-upstream-upgrade/scripts/ui-smoke.py" \
  --base-url http://127.0.0.1:3666 \
  --username admin \
  --routes /system/dict,/infra/job,/system/messages/robot-group/webhook,/infra/file/file \
  --screenshot-dir /tmp/yudao-upgrade-ui
```

期望：每页 `PASS`，最后 `UI RESULT: PASS`，截图在 `--screenshot-dir`。登录后侧边栏渲染；列表/表单页能进；有“新增”的页能开弹窗并关闭；控制台 0 error。

失败判定：页面打不开、弹窗不渲染、控制台 error 均算失败。截图与 URL 作为台账证据；修完重跑，不靠“看起来正常”放行。

## 阶段 5 双改清单

阶段 5 在提交前、`prepare-merge.sh` 之后，逐仓执行。`HEAD` 是本仓升级前 tip，`MERGE_HEAD` 是上游 target：

```bash
b=yudao-boot-mini                       # 再跑一次 yudao-ui-admin-vue3
: "${b:?b empty}"; [[ -d "$b/.git" ]] || { echo "not a repo: $b" >&2; exit 1; }
git -C "$b" rev-parse --verify -q MERGE_HEAD >/dev/null || { echo "no merge in progress: $b" >&2; exit 1; }
mb="$(git -C "$b" merge-base HEAD MERGE_HEAD)"
comm -12 \
  <(git -C "$b" diff --name-only --diff-filter=M "$mb"..HEAD | sort) \
  <(git -C "$b" diff --name-only --diff-filter=M "$mb"..MERGE_HEAD | sort)
```

输出即双方都改过的文件。逐个 `git -C "$b" diff --cached HEAD -- <文件>`，确认本仓适配与自有功能还在。它不是五道门之一，但漏做会让门全绿却丢本地行为；判定细则见 `pitfalls.md#阶段-5-双改清单可执行`。

## 阶段 8 提交形状

按 fan SQL 的四种形态记台账（`<backup>` 是本轮 `prepare-merge.sh` 建的备份 ref）：

- **SQL 已 amend 进 merge、无独立 fan SQL 提交**：不传 `--backend-sql-commit`、不传 `--backend-sql-diff`、只传 `--sql-report <path>`；台账 `fan SQL 提交=无`、`fan SQL diff=无`、`SQL 报告=<path>`，`## fan SQL 跟随` 的决策写“已补历史 N 项（事实）”。
- **完全无 SQL 差异**：三个可选 flag 都不传，台账三行都写 `无`。
- **独立 fan SQL 提交就是 `HEAD` 且其后无 merge**：`--backend-sql-commit=HEAD`、`--backend-sql-diff=merge..HEAD`、`--sql-report=<path>`；此时 `--backend-commit` 取 merge 提交 `HEAD~1`，`--backend-diff` 为 baseline..HEAD~1。
- **独立 fan SQL 提交后又有 merge/普通提交**：`--backend-sql-commit=<实际 SQL sha>`、`--backend-commit=<实际 merge sha>`、`--backend-sql-diff=父 merge..SQL 提交`（v2026.11 为 `f07d305235..91da6e52cf`）、`--backend-diff=<baseline>..44e96d67f3`；first-parent 记录实际值（v2026.11=7，docs 提交后），不套 `HEAD~1`/`=2`。

提交数（`rev-list --count --first-parent <backup>..HEAD`）的通用规则：阶段 7 =1；阶段 8 的 =2 只对「SQL 提交就是 `HEAD`」成立，否则记录实际 first-parent（独立提交后又有 merge，v2026.11=7，docs 提交后）；历史轮次若 first-parent >2，记录实际值并在台账说明原因，不套 2。

```bash
b=yudao-boot-mini; backup="backup/<stamp>-pre-upgrade"   # 改用本轮 prepare-merge.sh 建的 backup
git -C "$b" rev-list --count --first-parent "$backup"..HEAD
git -C "$b" log --format='%h %p %s' -2
```

独立 fan SQL 提交就是 `HEAD` 时，`HEAD~1` 是 merge 提交（2 parents），`HEAD` 是普通提交（1 parent）；已同步，按实际提交形状取 merge/SQL 提交。

## 失败与 `BLOCKED`

| 判定 | 含义 | 例子 | 处置 |
|---|---|---|---|
| 失败 | 门跑起来了，结果错 | 静态 FAIL、编译错误、冒烟断言不符、UI 控制台报错 | 改代码或配置，重跑该门；提交后只允许 `--amend` |
| `BLOCKED` | 门跑不起来，缺前置 | JDK/Node/Maven/pnpm 缺失或版本不够、MySQL/Redis 未起、库未导入、`SMOKE_PASSWORD` 未提供、端口被占、目标提交不存在、推送未授权、framework 取舍待定 | 记录具体检查项与证据，停；不得写 PASS，不得跳过冒充通过 |

台账里“门禁”写 `PASS`/`FAIL`/`BLOCKED`，原因写进 `## 例外`。`BLOCKED` 在环境补齐后可重跑；失败必须改东西才能重跑。

## 推送 lease 检查（阶段 9，不是五道门之一）

推送是人工门：没有明确授权不推。授权后逐仓执行：

```bash
git -C yudao-boot-mini fetch origin
git -C yudao-boot-mini rev-parse origin/master          # 必须等于阶段 0 记录的 origin/master tip（与两个 baseline 一起记）
git -C yudao-boot-mini push --force-with-lease origin master
git -C yudao-boot-mini rev-list --left-right --count HEAD...origin/master   # 期望 0	0
```

`frontend` 同理。`origin/master` 与阶段 0 记录不一致时停止（`BLOCKED`），先查远端新提交和本地 `backup/*`，重新确认后再推；不要改用 `--force` 或 `-f`。

## 夹具边界

- 夹具只验流程（`K-10`）：`tests/make-fixture.sh` 造两仓 + bare remote + manifest；`tests/fixture-checks.sh` 验备份、裁剪、单提交、未推送、台账、无标记；`tests/fixture-gates.sh` 验 `prepare-merge.sh` 的退出码与错误信息，并串跑 `tests/record-release-checks.sh`、`tests/sql-diff-checks.sh`、`tests/sql-gate-checks.sh`、`tests/sql-followup-checks.sh`。
- `fixture-gates.sh` 的 sql-gate 组依赖 docker/mysql8/`MYSQL_PWD`；缺前置时该测试失败，本轮按 `BLOCKED` 记录，不要跳过；sql-diff/record-release 两组不依赖。
- 夹具期望是 `FIXTURE CHECKS PASSED`、`FIXTURE GATES PASSED`；它没有完整 pom、Java 依赖和 Node 应用，五道门全部只在真工作区跑。
- `fixture-checks.sh` 的 34/34 只在本轮技能流程（`prepare-merge` + 解冲突 + 单提交 + `record-release`，见计划 Task 6.1）真正跑完 fixture 后成立；只跑 `make-fixture.sh` 后直接断言会出现 15 条 FAIL，属预期。
- 改动 `SKILL.md`/`pitfalls.md` 后按 Task 6.1 在 fresh 夹具上跑一遍技能，再断言；`fixture-gates.sh` 可独立回归 `prepare-merge.sh`：

```bash
cd "$HOME/.agents/skills/f-yudao-upstream-upgrade"
bash tests/make-fixture.sh /tmp/yudao-upgrade-fixture
# 先在夹具上按 Task 6.1 跑 prepare-merge + 解冲突 + 单提交 + record-release
bash tests/fixture-checks.sh /tmp/yudao-upgrade-fixture   # 期望 FIXTURE CHECKS PASSED（34/34）
bash tests/fixture-gates.sh                              # 期望 FIXTURE GATES PASSED
```

- 不要把夹具 manifest 的示例路径写进真 manifest。

## 记录

台账由 `record-release.sh` 生成，结构契约见 `references/release-template.md`。8 个必填 + 3 个可选：

| flag | 取值 |
|---|---|
| `--version` | `vYYYY.MM` |
| `--backend-commit` | `git -C yudao-boot-mini rev-parse HEAD`；有独立 fan SQL 提交时，若 SQL 提交就是 `HEAD` 取 `HEAD~1`；若其后又有 merge（v2026.11），取实际升级 merge `44e96d67f3` |
| `--frontend-commit` | `git -C yudao-ui-admin-vue3 rev-parse HEAD` |
| `--backend-diff` | `git -C yudao-boot-mini diff --shortstat <baseline>..HEAD`；有独立 fan SQL 提交时若 SQL 提交就是 `HEAD` 为 `<baseline>..HEAD~1`；若其后又有 merge（v2026.11）为 `<baseline>..44e96d67f3`，不要把 `HEAD~1`/chore 算入 |
| `--frontend-diff` | `git -C yudao-ui-admin-vue3 diff --shortstat <baseline>..HEAD` |
| `--backend-conflicts` | `<裁剪前>/<裁剪后>`；裁剪前=`preview-merge.sh` 的 `conflicts_before_trim=N`，裁剪后=`prepare-merge.sh` 的 `unmerged=N` |
| `--frontend-conflicts` | 同上，取 frontend 的两次输出 |
| `--gates-file` | 下面的 5 行 TSV（门、结果、证据） |
| `--backend-sql-commit`（可选） | 独立 fan SQL 提交就是 `HEAD` 时取 `HEAD`；其后又有 merge 时取实际 SQL sha（v2026.11 为 `91da6e52cf`）。SQL 已 amend 进 merge 或完全无差异时不传，台账记 `无` |
| `--backend-sql-diff`（可选） | 独立 fan SQL 提交就是 `HEAD` 时 `git -C yudao-boot-mini diff --shortstat HEAD~1..HEAD`（merge..fan SQL）；其后又有 merge 时取 `父 merge..SQL 提交`（v2026.11 为 `f07d305235..91da6e52cf`）。其余形态不传，记 `无` |
| `--sql-report`（可选） | fan SQL 跟随报告路径（如 `.fan-skills/f-yudao-upstream-upgrade/sql/vYYYY.MM.md`）；无报告不传，记 `无`。传路径时脚本只记录、不校验存在性，路径不存在由人工核对 |

三个可选 flag 缺省值为 `无`，不影响旧 8 参数调用；四种形态的取值见上面「阶段 8 提交形状」。完全无 SQL 差异时三行事实都写 `无`。

```bash
BBASE="$(jq -r '.repos.backend.baseline' .fan-skills/f-yudao-upstream-upgrade/manifest.json)"
FBASE="$(jq -r '.repos.frontend.baseline' .fan-skills/f-yudao-upstream-upgrade/manifest.json)"
BC="$(git -C yudao-boot-mini rev-parse HEAD)"
FC="$(git -C yudao-ui-admin-vue3 rev-parse HEAD)"
BD="$(git -C yudao-boot-mini diff --shortstat "$BBASE"..HEAD)"
FD="$(git -C yudao-ui-admin-vue3 diff --shortstat "$FBASE"..HEAD)"
BCF='<backend 裁剪前/后，如 n/n>'
FCF='<frontend 裁剪前/后，如 n/n>'
# 四种形态：有独立 fan SQL 提交时 BC=HEAD~1、BSC=HEAD、BD=baseline..HEAD~1、BSD=HEAD~1..HEAD；
# SQL 已 amend 进 merge 时只传 SR；完全无差异时三者都记“无”
# 独立提交后又有 merge/普通提交时，BSC/SR 取实际 SQL sha，BC 取实际 merge sha，BD/BSD 取实际范围
BSC='无'
BSD='无'
SR='无'

GATES="$(mktemp)"
printf '%s\t%s\t%s\n' \
  静态 PASS 'CHECK-TRIM PASSED（13/13）' \
  编译 PASS 'mvn -T1C -B -DskipTests -pl yudao-server -am compile：BUILD SUCCESS' \
  构建 PASS 'pnpm install --frozen-lockfile + ts:check + build:prod：exit 0' \
  冒烟 PASS 'smoke-api：9/9 + SMOKE PASSED' \
  UI PASS 'ui-smoke：登录 + 4 路由，UI RESULT: PASS' > "$GATES"

bash "$HOME/.agents/skills/f-yudao-upstream-upgrade/scripts/record-release.sh" --workspace "$PWD" \
  --version vYYYY.MM --gates-file "$GATES" \
  --backend-commit "$BC" --frontend-commit "$FC" \
  --backend-diff "$BD" --frontend-diff "$FD" \
  --backend-conflicts "$BCF" --frontend-conflicts "$FCF" \
  --backend-sql-commit "$BSC" --backend-sql-diff "$BSD" --sql-report "$SR"
rm -f "$GATES"
```

缺任一必填 flag 脚本退出 1；三个可选 flag 未传时台账写 `无`；台账已存在时脚本也会退出 1，重生成办法见 `references/release-template.md`。
