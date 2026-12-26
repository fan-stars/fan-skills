# f-base-codegen-mcp 缺口

记录日期 2026-11-15。这里记未修缺口与已修状态（含模板侧）；技能行为以 `SKILL.md`、`reference.md` 和脚本为准。远程模板的对应条目在 MCP 工作区 `.fan-skills/f-boot/known-issues.md`。

vben 已停止维护：vben Velocity 模板保留，但技能后处理不再调用 vben 写入分支；`vbenRoot` 仍是 vue3 工程根的字段名。

## 技能侧已处理（2026-12-26）

生成模板在远程 MCP 服务端，下面几项由 `scripts/bundle_rewrite.py` 在落盘前改解压副本，模板本身没有改。

1. 路径前缀映射到配置的 `backendPathPrefix` / `frontendPathPrefix`。
2. `exportEnable=false` 时去掉导入、导出、批量删除；形状不匹配就停止。
3. `@Schema` 写死的示例值换成中性值。
4. Controller 缺类级 Javadoc 时补上。

## 服务端仍需修（2026-12-26）

依据是对服务端模板与 `CodegenEngine` 源码的只读检查，没有拿到真实 bundle 复核。服务端修好后，对应的技能侧改写自然不再命中，可以删除。

1. `CodegenEngine` 的落盘路径写死 `yudao-module-*`、`yudao-ui-admin-vue3/`，不接受项目前缀。
2. `exportEnable=false` 只关导出：批量删除由 `deleteBatchEnable` 控制，导入取服务端配置，调用方没有参数可以关导入；菜单计划仍带导入按钮。
3. `CodegenBuilder#processColumnExample` 写死姓名、网址和口语示例。
4. Controller 模板没有类级 Javadoc。
5. `voType=20` 时 DO 模板不看 `exportEnable`，总写 Excel 注解；技能侧会去掉。
6. 主子表（`templateType=12`）的子表列表组件带一行用不到的 `isEmpty` 导入；不是关闭导出造成的，技能侧不处理。

## 三方合并的已知限制（2026-12-26）

生成的 Controller、ServiceImpl 里，人工改过的方法体、类注释和 import 都不会被识别为合并单元：再次落盘会用新结果覆盖，而且不报冲突。用模板渲染样本验证过，是原有合并器的缺口，本轮没有改。重复生成前先提交当前代码，落盘后看 diff。

## 本轮已修（2026-12-03）

1. 空串：字典 `creates[].values[].value` 允许空串，`label` 与 `constant` 仍必填。
2. 白名单只读绑定：`dictBindWhitelist` 支持 bind-only，只写本模块 `DictTypeConstants`，不写对方模块 `{@link}`。
3. vue3 对齐：列表按列宽类别写 `header-align` / `align`。
4. 落盘前格式化：对解压副本跑 Prettier，`--dry-run` 也执行。
5. 字典中文名：`creates[].name` 必填（2–8 个汉字，不能等于 `dictType`），写入 `system_dict_type.name` 与 vue3 `dict.ts` 注释，不再等于 `type`。
6. 技能侧已修：`manifest.frontType` 不是 `20` 时不写 ZIP 前端，`dict.ts` 仍更新。MCP 侧已落地：application.yaml `front-type: 20` → `CodegenProperties` → 导入/建表预览；`CodegenMenuPlanBuilder` 本页名不再加「管理」。
7. vben 后处理停止维护：vben Velocity 模板保留，技能后处理不再调用 vben 写入分支；`frontendDictFlavor` 必填且只能是 `vue3`。
8. `importExcelVO.vm` / `importRespVO.vm` 的 package 改用 `businessNamePackage`；模板侧已修，见 MCP 工作区 `.fan-skills/f-boot/known-issues.md`。

## 模板侧已修（2026-12-03）

以下 4 条模板侧已修，技能不改模板；依据 MCP 工作区 `.fan-skills/f-boot/known-issues.md` 的 codegen 通用修复记录。

1. API 可选性与只读列表列（模板侧已修）：vue3 接口按 `nullable` 标记可选，`create=false` / `update=false` 但 `listOperationResult=true` 的只读列表列进入 interface。
2. datetime 表单（模板侧已修）：`htmlType=datetime` 的四处表单控件改用 `type="datetime"`。
3. DO import 重复（模板侧已修）：`do.vm` / `do_sub.vm` 去重 `BigDecimal` 与 `LocalDateTime` 导入。
4. 普通列自闭合空格（模板侧已修）：`index.vue.vm` 普通列补自闭合空格。

## 仍未修（2026-12-03）

1. `codegen/sql/sql.vm` 的参考 SQL 本页菜单仍拼 `${table.classComment}管理`（5 处）；技能落盘只读 `menu.plan.json`，不读该 reference SQL，本轮不改模板，以菜单计划为准。按设计 §5，这里记为发现但本轮不改的缺口，不算已修。

## 历史记录（2026-11-15）

以下条目记录于 2026-11-15；除第 4 条按本轮 `frontType` 规则改写外，其余保留原文。

1. `reference.md` 把 `codegen_import` 的 `dataSourceConfigId` 写成可选。服务端可能拒绝缺少该字段的请求。技能说明和服务端本次都不改。
2. 菜单和按钮 id 以本地 SQL 规范为准，由人对照本地 SQL 补全。父级 INSERT 已存在就用那条 id；不存在则按号段取号。按钮同样对照已有 INSERT。远程 MCP 看不到本地 SQL，不要把「脚本自动发号」写成已经可靠。
3. `sql/mysql/README.md` 的删表条数、表张数、菜单下一个由人维护。脚本不改这些计数。
4. 前端文件按 bundle 落盘；`manifest.frontType` 不是 `20` 时不写 ZIP 前端，但 `dict.ts` 仍更新。
5. 空的 Mapper XML 要保留。脚本只是照 manifest 复制；远程会带上这个空文件。不要改成跳过空 XML。
