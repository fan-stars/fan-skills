# MCP

MCP Server 构建与评估

> 本目录由同步脚本从 `.agents/skills` 全量生成，请勿手改。简介与详细说明由 AI 基于各 skill 的 `SKILL.md` 生成。

## 总览

| Skill 名称 | 路径 | 简介 | skills.sh | GitHub |
| --- | --- | --- | --- | --- |
| `f-base-codegen-mcp` | `skills/mcp/f-base-codegen-mcp/` | 远程 MCP 把库表生成 Fan boot/vue3 基础 CRUD，字典中文名必填，菜单与字典种子按 SQL 规范与号段落盘。 | 暂无 | [GitHub](https://github.com/fan-stars/fan-skills/blob/master/.agents/skills/f-base-codegen-mcp/SKILL.md) |
| `mcp-builder` | `skills/mcp/mcp-builder/` | 设计并实现高质量 MCP Server，让模型通过优质工具调用外部服务。 | [skills.sh](https://skills.sh/anthropics/skills/mcp-builder) | [GitHub](https://github.com/anthropics/skills/blob/main/skills/mcp-builder/SKILL.md) |

## 详细介绍

### `f-base-codegen-mcp`

**路径**：`skills/mcp/f-base-codegen-mcp/`

#### 核心能力

用 14 个 Streamable HTTP 工具串行完成列表、详情、导入、更新、建表、改表与 bundle；十二份列结论先写 .tmp，再一次性 codegen_update。字典 creates[].name 必填 2–8 个汉字且不能等于 dictType，写入 system_dict_type.name，并同步 vue3 dict.ts 的 DICT_TYPE 中文注释，新成员不加尾逗号。菜单与字典 INSERT 的 creator/updater 固定 '1'，增量按表包 BEGIN/COMMIT 事务，记录段顺序为字典类型→字典数据→菜单；新父菜单 sort 取号段起点除以 100。本页菜单名 2–6 个汉字且不带「管理」，按钮名保持模板原文；同父级同 path 跳过整组菜单，同父级同名但 path 不同则停止。默认 frontType=20；manifest 非 20 时只跳过 ZIP 前端，后端、SQL 与 dict.ts 仍写。frontendDictFlavor 必填且必须是 vue3。vben 已停止维护，写入分支保留但不再调用。MCP 侧已落地：application.yaml 默认 front-type: 20 → CodegenProperties → 导入/建表预览；CodegenMenuPlanBuilder 本页名不再加「管理」，按钮仍是类注释加操作。dry-run 也会校验全部 creates[] 的 name（含已存在、将被跳过的字典类型），不再只校验待新建项。

#### 适用场景

用于把数据库表生成 boot/vue3 基础 CRUD；导入后定稿列注释、字典、查询、列表、表单、列宽与菜单；给新模块登记号段与错误码区间；二次生成后核对字典注解、列宽、菜单名是否被生成器默认值冲掉；同 businessName 已有另一 className 的前端 index 时避免误盖；以及用户显式传 frontType=40 的兼容场景。

#### 主要覆盖内容

十二份结论与 prompts.md 列宽定稿、字典 bind/create/none 与 .tmp 结论文件、单表/树表/主子表判定、三字段切段与人工覆盖、register_module 号段登记、apply_bundle 按基线/当前文件/新结果三方合并、菜单种子与字典 SQL 及按表事务与号段取号排序、同父级同 path 跳过与同名异 path 停止、前端字典两种形态（vben dict-enum.ts 保留但停用、vue3 dict.ts 生效）、manifest 非 20 只跳前端、frontendFormatCommand 落盘前格式化、152 项脚本单测 + 1 项 MCP 源码检查（需 MCP_WS）覆盖。

#### 注意事项

每列都要给出字典结论：绑定、新建或不绑，不按列名猜。仅用 Streamable HTTP /mcp。未登记的模块先跑 register_module。用户没点名时三字段不偏离 SQL README 切段；不说树表或主子表就用 templateType=1。缺一份结论、漏列或出现「其余不要」立即停止。不展示的列 colWidth 传 null。.tmp 结论与基线不提交；不删表、不写密钥。frontendDictFlavor 必填 vue3；vbenRoot 仍是 vue3 工程根的字段名；vben 模板保留但不维护。codegen/sql/sql.vm 的参考 SQL 本页菜单仍拼「管理」（5 处），技能只读 menu.plan.json，以菜单计划为准；该缺口已记入 GAPS，本轮不改模板。CLI 必须配置 sqlRulesPath，未配置时拒绝落盘；函数级 sort=10 与全局最大编号回退只用于直接调用与单测。十二步各交一个新的子智能体。查询方式和显示类型附上查询结论，显示类型再附上字典结论，列宽附上列表结论。同一次回复含两个或更多步骤标题就停止，不调用 codegen_update。

### `mcp-builder`

**路径**：`skills/mcp/mcp-builder/`

#### 核心能力

覆盖从调研规划到实现评估的全流程：工具命名与可发现性、工作流工具与 API 覆盖平衡、分页过滤、可操作错误信息，以及 Python FastMCP / Node MCP SDK 实现指引。

#### 适用场景

要把外部 API 或服务暴露给 LLM、新建或重构 MCP Server、评估工具设计是否利于完成真实任务时启用。

#### 主要覆盖内容

四阶段工作流（调研规划、设计、实现、评估）、工具命名与错误信息原则；强调以真实任务完成度而非端点堆砌作为质量标尺。

#### 注意事项

优先清晰前缀与面向动作的命名。返回宜精炼可过滤；错误信息要给出下一步建议，避免无上下文失败。
