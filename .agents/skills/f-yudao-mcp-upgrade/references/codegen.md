# codegen 提交 2

## 白名单

| 仓 | tip | 路径 |
|---|---|---|
| `yudao-boot-mini` | `yudao/master-jdk25`（manifest `yudaoTip`） | 所有 `**/codegen/**` |
| `yudao-ui-admin-vue3` | `yudao/master` | `src/api/infra/codegen/**`、`src/views/infra/codegen/**` |

路径外文件默认不进提交 2。

## 合成规则

- 禁止整目录 `checkout` 上游后不审就提交
- 上游修复/能力合入；MCP 扩展保留并适配
- vue：保留 `SearchForm`、表格上方页面级操作、`colWidth`；默认**不**恢复 `doc-alert`
- boot：保留 `codegen.mcpOnly` 六文件；纳入上游-only（如 `CodegenHelper`）时记台账
- 子表 DO / Mapper 的包名和落盘目录跟主表：package 用 `${table.moduleName}` 与 `${table.businessNamePackage}`，目录占位符用 `${table.businessName}`（引擎 `normalizeToPath`）。类名仍用 `${subTable.className}`

## 不变量（I-01…I-10）

完整定义见 `docs/superpowers/specs/2026-12-01-mcp-codegen-resync-design.md` §5.1。2026-12-02 起 I-10 的终态改为「子表跟随主表包和目录」，不再把子表业务名当作另一侧。机器检查：

```bash
scripts/check-codegen-invariants.sh --workspace "$PWD"
```

阈值在 manifest 的 `codegen.invariants`，脚本不写死。

**判读规则（重要）：** 正确终态才 PASSED。`1a4e141ac1`（未吸收上游，且子表目录仍跟子表业务名）与 `b17f6389cb`（丢 MCP 契约）都应是 FAILED，但失败项不同。只跑一个 ref 看不出「取了哪一侧」，必须两个都跑。

**水位口径**（唯一有效算法，换算法就得不出阈值）：

```bash
for k in businessNamePackage baseDOSimpleName exportEnable colWidth; do
  echo -n "$k: "
  git grep -c "$k" "$TIP" -- ':!yudao-module-mcp/*' | awk -F: '{s+=$NF} END{print s+0}'
done
```

## 拓扑必读

`git merge-base 1a4e141ac1 <yudaoTip>` 等于 `<yudaoTip>` —— 上游 tip 是 MCP 底的祖先，不存在「上游增量」。103 文件差异全是「MCP 相对上游的净差异」，只能逐份决定取哪一侧。把它当成「上游新版本」整批替换，就是 `b17f6389cb` 的错法。

U-only 的正确判法：

```bash
comm -23 <(git ls-tree -r --name-only <yudaoTip> | grep '/codegen/' | sort) \
         <(git ls-tree -r --name-only <mcpBase> | grep '/codegen/' | sort)
```

## 跳过条件

白名单相对上游 **无净上游改动**（仅 MCP 有意保留/删除）→ 跳过提交 2，台账写 `skipReason`；vue `first-parent` 可为 1。

## 提交文案

`sync(codegen): 对齐 yudao 上游并保留 MCP 扩展`（vue 可改为 `…页面`）
