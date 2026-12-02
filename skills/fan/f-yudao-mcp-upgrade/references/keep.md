# keep 清单

keep 只回答：合入后哪些 MCP 信号必须仍在。条目在工作区 `.fan-skills/f-yudao-mcp-upgrade/manifest.json` 的 `keep` / `codegen.mcpOnly`；本文件是语义说明。脚本不猜。

## 模块与依赖信号

- 根 pom / `yudao-server` 仍依赖 `yudao-module-mcp`
- `yudao-module-infra` pom 仍含 `mybatis-plus-generator`、`velocity-engine-core`
- BOM / MCP starter 不混用错误的 Spring AI groupId（与当前 master 约定一致）

## yaml 信号

在 `yudao-server` 的 `application.yaml`（及本线实际生效的 profile 文件）中仍能找到：

- `spring.ai.mcp`（或等价 MCP server 配置段）
- 安全链路对 `/mcp` 的放行（permit-all 或同等）
- `yudao.codegen`

## codegen MCP-only（boot）

下列路径若曾存在于 MCP 线，合入后必须仍在（与先验合入设计对齐）：

- `.../framework/codegen/CodegenBusinessNameUtils.java`
- `.../service/codegen/bo/CodegenMenuPlan.java`
- `.../service/codegen/inner/CodegenCallOptions.java`
- `.../service/codegen/inner/CodegenCallOptionsHolder.java`
- `.../service/codegen/inner/CodegenColumnSync.java`
- `.../service/codegen/inner/CodegenMenuPlanBuilder.java`

## 模板语义不可省

`mcpOnly` 只验这六个 Java 文件在不在，验不到「绑定在、模板不用」。`b17f6389cb` 的 `baseDOSimpleName` 仍有 2 处，全在引擎写入侧，模板读方已经没了。数字非零不等于链路通。

合入后必须再跑 `scripts/check-codegen-invariants.sh`。它查 I-01…I-10：包名片段、父类、`exportEnable`、`KeySequence` 守卫、`colWidth`、Excel 注解包、MCP-only 六文件、绑定与读方成对，以及子表 DO 是否跟主表的包和目录。

## 冲突表

完整冲突优先级见技能 `SKILL.md` 判定原则与先验设计 `docs/superpowers/specs/2026-12-01-master-to-mcp-and-codegen-sync-design.md` §4；**不得弱化**。摘要：

- 根 pom / dependencies：跟 master；MCP 另保留 `velocity.version` 与 generator/velocity 坐标
- infra pom：跟 master + 强制保留 generator/velocity
- application*.yaml：MCP 底 + 合入 master 新段
- framework：仅解冲突，需本轮 `RED-FW-01`
- vue `dict.ts`：逐段合成
- MCP 独有路径：保留，并适配 master 依赖改名（Spring AI groupId、Excel/fesod 包名等）
- `yudao-module-mcp/pom.xml`：starter 的 groupId 与 BOM 一致（无冲突也要改）
