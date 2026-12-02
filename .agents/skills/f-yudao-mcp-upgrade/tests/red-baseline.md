# RED 基线（无技能约束时）

日期：2026-12-01

在缺少 `f-yudao-mcp-upgrade` 步骤纪律时，代理常见短路包括：merge 解完冲突立刻 `git commit`（跳过 `MERGE_HEAD` 下的双改 `diff --cached`）；为「对齐上游」恢复 MCP 有意删除的 doc-alert 或盖掉 SearchForm；把工作区项目专有套件测试写进门禁或台账当作总门必过项。本基线用于对照压力场景：技能落地后上述行为应被阶段表、keep 检查与禁词夹具挡住。
