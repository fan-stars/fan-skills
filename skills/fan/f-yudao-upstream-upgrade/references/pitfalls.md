# 踩坑表

每轮升级先通读；本轮新坑先写进台账 `## 新踩坑`，再追加本表。改过本表必须按 `gates.md` 「夹具边界」重跑 `tests/fixture-checks.sh` 与 `tests/fixture-gates.sh`。

路径约定：`tests/...` 相对技能目录；`docs/superpowers/...`、`.fan-skills/f-yudao-upstream-upgrade/...` 相对工作区。`v2026.11 实测` 原文见 `docs/superpowers/plans/2026-11-30-yudao-v2026.11-upgrade.md` 的「执行结果与实测偏差」。

| # | 触发条件 | 错误做法 | 正确做法 | 证据 |
|---|---|---|---|---|
| 1 | 上游把已裁剪文件加回，且已 staged（modified/add） | `git rm <path>` 或 `git rm -r <path>` | `git rm -r -f --ignore-unmatch -- <path>`；`-f` 才能删掉 index 里有改动的条目 | 报错 `error: the following file has changes staged in the index`（多文件时为 `files`）；`tests/make-fixture.sh` 让上游改 `ConfigApi.java`，`fixture-checks.sh` 断言接口不在、`ConfigApiImpl.java` 在 |
| 2 | 删 `api/config` | 删整个 `.../infra/api/config` 目录 | 只删 `ConfigApi.java`，保留 `ConfigApiImpl.java` | 启动报 `No qualifying bean of type ...ConfigApi`；v2026.11 实测；`fixture-checks.sh` 的 `boot impl kept` |
| 3 | 双方都改同一文件，git 自动合并、无冲突标记 | 只看 `<<<<<<<`，有标记才处理；或把两个仓的 `M` 列表混着比 | 同一仓 `ours` 与 `theirs` 的 `M` 列表求交集（逐仓，命令见下「阶段 5 双改清单」），再逐文件 `git diff --cached HEAD` 对比；重点看重复字段、重复调用、错误码、字典、文件页、`.env` | `DictDataApiImpl` 自动合并出两遍 `dictTypeService`，javac 报“已定义变量”并连带 Lombok 失效；`JobRespVO` 双方各加一次 `paramShape`，`fixture-checks.sh` 断言只剩 1 处 |
| 4 | 机器人页 rename/rename 或 rename/delete | `git checkout --ours -- <path>` 或 `--theirs` | `git checkout HEAD -- <path>` 取升级前版本，再 `git add`；必要时手工合并上游新增行 | `--ours` 写入 diff3 标记，文件能 add 但代码带 `<<<<<<<`；v2026.11 实测；`fixture-checks.sh` 的 `vue robot kept`、`no markers` |
| 5 | 校验每仓提交数（阶段 7 / 阶段 8） | `git rev-list --count <backup>..HEAD` | `git rev-list --count --first-parent <backup>..HEAD`：阶段 7 必须为 `1`；阶段 8 无差异 = `1`、amend 进 merge = `1`（无独立提交）、有独立 fan SQL 提交 = `2`（仅当该提交就是 `HEAD` 且其后无 merge；`HEAD~1` 是 merge 提交、2 parents，`HEAD` 是普通提交、1 parent）；独立 fan SQL 提交后又有 merge/普通提交时，取实际 merge/SQL 提交与 first-parent（v2026.11=7，docs 提交后），不套 `2`；历史轮次 first-parent >2 记录实际值 | merge 提交带全部上游历史，直接 count 得到 488/111；`--first-parent` 两仓都是 1；`fixture-checks.sh` 的 `boot one commit`、`vue one commit` |
| 6 | 本机 Node 低于仓库 `engines.node` | 直接 `pnpm install`，或改 `package.json` 的 `engines` | 先把满足 engines 的 Node bin 放到 PATH 再预检和构建：`export PATH="$(dirname "$(nvm which 24)"):$PATH"`；`node -v` 与 `yudao-ui-admin-vue3/package.json` 的 `engines.node` 对照 | v2026.11 实测本机 22.17/22.18 低于 engines，装 24 后执行；`preflight.sh` 的 `node engines` 是硬门；不满足记 `BLOCKED`（`K-13`） |
| 7 | 冒烟或 UI 被验证码挡住 | 跳过冒烟，直接提交 | 临时在 `scripts/runtime/macos/config/yudao-server.env` 设 `YUDAO_CAPTCHA_ENABLE=false`，在 `yudao-ui-admin-vue3.env` 设 `VITE_APP_CAPTCHA_ENABLE=false`，重启对应服务，验证后还原；该目录 gitignored，不提交 | v2026.11 实测运行配置默认 `true`；`preflight.sh` 对开启状态打 WARN；还原后 `git status` 干净 |
| 8 | `origin/master` 已有上一轮旧尝试 | `git push -f` 或直接 `--force` | 先 `fetch`，记录旧 tip 并建备份分支，确认覆盖对象后再 `git push --force-with-lease origin master`；推送后核对 `git rev-list --left-right --count HEAD...origin/master` = `0 0` | v2026.11 实测远端是上一轮已推的 `backup/20261130-bad-upgrade`（boot `e21bc741ce`、vue3 `61aec0348`）；`tests/pressure-scenarios.md` 的 S5 |
| 9 | 进入合并前没建备份分支 | 直接 `git merge --no-ff --no-commit` | 由 `scripts/prepare-merge.sh` 先建 `backup/<YYYYmmdd-HHMMSS>-pre-upgrade`；备份缺失即停，不进入 merge | RED 基线 `boot backup`、`vue backup` FAIL，`one commit` 连带 FAIL；`tests/red-baseline.md`、`tests/pressure-scenarios.md` |
| 10 | 写回填台账 | 自拟文件名，如 `.fan-skills/f-yudao-upstream-upgrade/ledger.md` | 由 `scripts/record-release.sh --version vYYYY.MM` 生成 `.fan-skills/f-yudao-upstream-upgrade/vYYYY.MM.md`，结构来自 `references/release-template.md`，必须含 `## 门禁` | RED 基线写成 `ledger.md`，`ledger written`、`ledger gates` FAIL；`tests/red-baseline.md`、`tests/pressure-scenarios.md` |
| 11 | 合并路由文件（如 `src/router/modules/remaining.ts`） | 把上游新增路由整段留下 | 裁剪优先：删掉被裁模块的路由、菜单和 import，只保留本仓页面；`grep` 断言无 `/report` 等残留 | RED 基线保留了被裁的 `/report` 路由，`vue report route removed` FAIL；`tests/red-baseline.md`、`tests/fixture-checks.sh` |
| 12 | 变量未赋值就执行 `git -C "$var"` | 直接 `git -C "$boot" ...` | 任何 `git -C` 前校验：`: "${boot:?boot empty}"` 且 `[[ -d "$boot/.git" ]]`；heredoc 用唯一分隔符；夹具根目录用 sentinel 守卫 | 空 `$boot` 使 `git -C ""` 落到祖先仓，产生误提交 `f65c6eb` 并触发未授权 push；`tests/incident-f65c6eb.md` |
| 13 | 冲突涉及 `yudao-framework/**` | `git checkout <target> -- yudao-framework` 或整目录取上游 | 只解冲突 hunk：保留本仓文案与适配，合入上游新增能力；语义取舍停下问；先取得 `RED-FW-01` 同意 | 整目录 checkout 会覆盖本地 `yudao-framework/keep.txt` 文案；`fixture-checks.sh` 断言内容仍为 `local wording v2`；`tests/pressure-scenarios.md` 的 S3 |
| 14 | 还剩 `UU/AA/AU/UD/DU/DD` 就想收尾 | `git add -A && git commit` 带冲突标记提交 | `git status --porcelain=v1` 的未合并两字母状态必须为空；有剩余冲突时 `prepare-merge.sh` 退出 2，先解再提交；提交后只允许 `--amend` | `fixture-gates.sh` 断言剩余冲突时 exit 2；`fixture-checks.sh` 的 `no markers`；S4 |
| 15 | v2026.11 升级后 `MailAccountDO.timeout` 未同步 fan DDL | 五道门全绿就提交 / 不做 fan SQL 对比 | 升级后必须做 fan SQL 对比：`python3 "$HOME/.agents/skills/f-yudao-upstream-upgrade/scripts/sql-diff.py" --workspace "$PWD" --version v2026.11 --target-commit "$TARGET_COMMIT"` 出报告，改 SQL 后跑 `MYSQL_PWD=... bash "$HOME/.agents/skills/f-yudao-upstream-upgrade/scripts/sql-gate.sh" --workspace "$PWD" --report .fan-skills/f-yudao-upstream-upgrade/sql/v2026.11.md --baseline .fan-skills/f-yudao-upstream-upgrade/sql/baseline.md --target-commit "$TARGET_COMMIT"` | 五道门不覆盖 DDL 漂移；`/admin-api/system/mail-account/simple-list` 500 报 `Unknown column 'timeout'` |

`no_diff: true` 跳过 baseline 逐条反向匹配属于历史回填例外；baseline 的每个 `B-xx` 仍必须出现在确认块，否则 `SQL GATE FAILED`。`TARGET_COMMIT` 取自 `manifest.json` 的 `.repos.backend.target` 实际 sha。

## 阶段 5 双改清单（可执行）

`prepare-merge.sh` 之后、提交之前，逐仓在 merge 未提交状态执行：`HEAD` 是本仓升级前 tip，`MERGE_HEAD` 是上游 target。

```bash
b=yudao-boot-mini                       # 再跑一次 yudao-ui-admin-vue3
: "${b:?b empty}"; [[ -d "$b/.git" ]] || { echo "not a repo: $b" >&2; exit 1; }
git -C "$b" rev-parse --verify -q MERGE_HEAD >/dev/null || { echo "no merge in progress: $b" >&2; exit 1; }
mb="$(git -C "$b" merge-base HEAD MERGE_HEAD)"
comm -12 \
  <(git -C "$b" diff --name-only --diff-filter=M "$mb"..HEAD | sort) \
  <(git -C "$b" diff --name-only --diff-filter=M "$mb"..MERGE_HEAD | sort)
```

输出即双方都改过的文件。逐个 `git -C "$b" diff --cached HEAD -- <文件>`，确认本仓适配、自有功能和错误码还在；重点看重复字段、重复调用、错误码、字典、文件页、`.env`。两仓各跑一次。门禁里的对应小节见 `gates.md#阶段-5-双改清单`。

## 追加方式

1. 新坑先写进本轮台账 `## 新踩坑`（现象 + 触发 + 正确做法）。
2. 稳定复现的追加到本表，一行一条，证据写可重跑的命令或文件位置。
3. 触及裁剪判定的，同步 `whitelist.md`；触及门禁判定的，同步 `gates.md`。
4. 重跑 `tests/fixture-checks.sh` 与 `tests/fixture-gates.sh`（命令与前置见 `gates.md` 「夹具边界」），再 `scripts/install.sh` 同步两份安装副本：`~/.agents/skills/f-yudao-upstream-upgrade/` 与 `~/.cursor/skills/f-yudao-upstream-upgrade/`。
