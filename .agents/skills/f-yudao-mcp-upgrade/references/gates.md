# 总门禁

顺序固定；任一门失败即停，不宣称完成、未经授权不推送。

命令在工作区根执行；`scripts/...` 相对已安装技能目录（`~/.cursor/skills/f-yudao-mcp-upgrade/scripts/` 或 `~/.agents/...`）。

前置条件：`git`、`rg`、`jq` 必须在 PATH 上。本机默认没有 `rg`；先装 ripgrep，或把 ripgrep 二进制加进 PATH 再跑 1b 与夹具。

| 序 | 门 | 命令 / 动作 | 通过 |
|---|---|---|---|
| 1 | keep | `scripts/check-keep.sh --workspace "$PWD"` | `CHECK-KEEP PASSED` |
| 1b | codegen-invariants | `scripts/check-codegen-invariants.sh --workspace "$PWD"` | `CODEGEN-INVARIANTS PASSED` |
| 1c | golden-preview | 工作区套件 `--tier fast --only GR1` | 报告里 GR1 PASS |
| 2 | compile | `mvn -T1C -B -DskipTests -pl yudao-server -am compile`（在 `yudao-boot-mini`） | `BUILD SUCCESS` |
| 3 | install | `corepack pnpm install --frozen-lockfile`（在 `yudao-ui-admin-vue3`） | exit 0；失败不改 lock |
| 4 | ts | `corepack pnpm ts:check` | exit 0 |
| 5 | build | `corepack pnpm build:prod` | exit 0；产出 `dist-prod/` |
| 6 | runtime | 工作区 runtime 脚本起服；端口一律环境变量可配 | 进程监听 |
| 7 | API | `scripts/smoke-api.sh` | `SMOKE PASSED` |
| 8 | UI | `python3 scripts/ui-smoke.py` | `UI RESULT: PASS` |
| 9 | golden-e2e | 工作区套件 `--tier e2e --only GG1` | 报告里 GG1 PASS |

1b 在带 Task 7–10 的修复分支上跑：`release/mcp/master` 合并前，I-11…I-14 合法报 0。

## API 契约（最小）

环境变量：`BASE_URL`、`ADMIN_USER`、`ADMIN_PASSWORD`、`TENANT_ID`（无默认口令入仓）。

1. 登录 `code=0` 得 token  
2. 带 token：codegen 表分页（或等价只读列表）  
3. `/mcp`（或 initialize）无密钥 → 约定业务错误，非 5xx  
4. 带 token：用户分页（或等价对照只读）

## UI 契约（最小）

环境变量：`UI_BASE_URL`。

1. 登录成功  
2. codegen 列表（查询区 / SearchForm 或 MCP 保留布局）  
3. 导入表或已有表编辑/详情入口之一  
4. 非 codegen 对照页（如系统用户）

## 中间门纸面（提交 1 前）

见设计 §5.1：BOM/groupId、yaml 键、module-mcp、generator/velocity；其中标注 keep 的项由 `check-keep` 覆盖。真仓提交 2 必跑 1b 与生成冒烟。夹具只跑 `fixture-checks` / `fixture-gates`，不跑真编译与真 runtime。

## 夹具边界

`tests/make-fixture.sh` 只造形状。夹具只跑 `fixture-checks` / `fixture-gates`。  
**夹具不跑** 真 compile、`build:prod`、真 runtime/UI。

## 禁止

技能树内不得引用或编排工作区项目专有套件测试（夹具扫描禁词）。
