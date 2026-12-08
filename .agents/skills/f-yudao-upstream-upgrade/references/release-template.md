<!-- 结构契约：scripts/record-release.sh 的 heredoc 按本文件生成 .fan-skills/f-yudao-upstream-upgrade/vYYYY.MM.md。
     改本模板必须同步 record-release.sh，并重跑 tests/fixture-checks.sh 与 tests/fixture-gates.sh。
     台账已存在时的重生成办法见文末。 -->

# vYYYY.MM 升级台账

## 事实

| 项 | backend | frontend |
|---|---|---|
| baseline | | |
| target | | |
| 版本 | | |
| diff 统计 | | |
| 冲突（裁剪前/后） | | |
| 提交 | | |
| fan SQL 提交 | | - |
| fan SQL diff | | - |
| SQL 报告 | | - |

## 门禁

| 门 | 结果 | 证据 |
|---|---|---|
| 静态 | | |
| 编译 | | |
| 构建 | | |
| 冒烟 | | |
| UI | | |

## fan SQL 跟随

| 项 | 值 |
|---|---|
| 报告 | |
| 决策 | 全部不补 / 已补历史 N 项（事实） |
| 提交 | |

## 增量决策

| 编号 | 决策 | 原因 |
|---|---|---|

## 新踩坑

## 例外

<!-- 生成区域结束：从文件首到本行之前由 record-release.sh 写入 .fan-skills/f-yudao-upstream-upgrade/vYYYY.MM.md；
     以下「## 重生成」只作维护说明，不属于生成内容。 -->

---

## 重生成（台账已存在时）

`record-release.sh` 遇到已存在的 `.fan-skills/f-yudao-upstream-upgrade/vYYYY.MM.md` 会退出 1。先备份再重跑，最后把旧台账的 `## 增量决策`、`## 新踩坑`、`## 例外` 手工合回（脚本重生成时这三节为空）：

```bash
mv .fan-skills/f-yudao-upstream-upgrade/vYYYY.MM.md /tmp/vYYYY.MM.md.bak
# 变量 BC/FC/BD/FD/BCF/FCF/BSC/BSD/SR/GATES 的定义见 gates.md 「记录」一节，先执行那一段
bash "$HOME/.agents/skills/f-yudao-upstream-upgrade/scripts/record-release.sh" --workspace "$PWD" --version vYYYY.MM --gates-file "$GATES" \
  --backend-commit "$BC" --frontend-commit "$FC" \
  --backend-diff "$BD" --frontend-diff "$FD" \
  --backend-conflicts "$BCF" --frontend-conflicts "$FCF" \
  --backend-sql-commit "$BSC" --backend-sql-diff "$BSD" --sql-report "$SR"
diff /tmp/vYYYY.MM.md.bak .fan-skills/f-yudao-upstream-upgrade/vYYYY.MM.md
```

重生成只刷新「事实」「门禁」「fan SQL 跟随」与 manifest 的 `lastRelease`，不动 `baseline`/`target`/`trim`；确认 diff 后再删备份。

历史台账若已存在且不重生成，按此格式补三行事实（`| fan SQL 提交 | <sha|无> | - |`、`| fan SQL diff | <shortstat|无> | - |`、`| SQL 报告 | <path|无> | - |`）与 `## fan SQL 跟随` 节，保留原有「增量决策」「新踩坑」「例外」；未来轮次走重生成。`--sql-report` 只记录路径、不校验存在性，路径不存在由人工核对。
