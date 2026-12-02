# 台账模板字段

`record-release.sh` 生成 `.fan-skills/f-yudao-mcp-upgrade/vYYYY.MM.md`，至少包含：

| 字段 | 说明 |
|---|---|
| `version` | 目标版本 V |
| `baseline` | 每仓升级前 `release/mcp/master` tip |
| `masterTip` | 约定的 `origin/master` tip T |
| `yudaoTip` | 可选；codegen 用 |
| `HEAD` | 升级后每仓 tip |
| `backup` | `backup/<stamp>-pre-mcp-upgrade` |
| `commit1` | merge 提交 hash |
| `commit2` | sync 提交 hash，或 `skipReason` |
| `RED-FW-01` | 是否同意及记录 |
| `gates` | keep/compile/ts/build/api/ui 结果摘要 |
| `pushed` | yes/no |

禁止把口令写入台账。
