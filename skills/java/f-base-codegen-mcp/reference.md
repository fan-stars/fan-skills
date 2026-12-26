# 参考：配置、工具与落地规则

## 配置文件

`.fan-skills/f-base-codegen-mcp/config.json`

| 字段 | 必填 | 默认 | 说明 |
|---|---|---|---|
| `basePackage` | 否 | 从 application.yaml 读取 | Java 基础包；已配置时不读 yaml |
| `basePackageKey` | 否 | `base-package` | yaml 里包名属性路径（点分隔全路径或叶子键名） |
| `applicationConfig` | 否 | boot 下自动查找 | 供 `basePackageKey` 读取包名的 application.yaml |
| `bootRoot` | 是 | 无 | 后端仓库目录 |
| `vbenRoot` | 是 | 无 | 前端工程根目录（vue3；键名保留） |
| `frontType` | 否 | `20` | 前端类型：`20` 为 vue3（默认）；`40` 仅显式传入时保留（vben 已停止维护） |
| `backendPathPrefix` | 是 | 无 | 本项目后端路径前缀（目标）；清单里的 `yudao-module-` 会映射成它 |
| `frontendPathPrefix` | 是 | 无 | 本项目前端路径前缀（目标）；清单里的 `yudao-ui-admin-vue3/` 会映射成它 |
| `scanExcludeDirs` | 否 | `[]` | 在 `bootRoot` 下找 `ServiceErrorCodeRange.java` 时追加排除的目录名，每项只写一段。`.worktrees`、`target`、`node_modules` 始终排除 |
| `frontendAppRoot` | 否 | `src` | 前端工程内源码根；vue3 工程通常就是 `src` |
| `frontendDictFlavor` | 是 | 无 | 必须是 `vue3`：写入默认 `frontendDictFile`（`src/utils/dict.ts`）的 `DICT_TYPE` 枚举；文件缺失或没有该枚举时停止；vben 已停止维护 |
| `frontendDictFile` | 否 | `src/utils/dict.ts` | 覆盖前端字典常量文件路径（相对 `vbenRoot`） |
| `sqlDir` | 是 | 无 | 模块 SQL 目录 |
| `sqlModulePrefix` | 是 | 无 | 模块 SQL 文件名前缀 |
| `sqlRulesPath` | 否 | 无 | SQL 规则文件路径（含 `sql-id-segments` JSON），配置后按模块号段取号 |
| `moduleScaffold` | 否 | 无 | 新模块骨架：`rootPom`、`serverPom`、`bomPom`、`groupId`、`parentArtifactId`、`openApiMethod`、`starters`、`tenantStarter`、`excelStarter`；模块 pom.xml 已存在则不改；只有目录或扁平构建文件时补齐缺失的 pom、分组配置、空错误码接口和三处登记；已有源文件和已有登记行不覆盖；缺键停止 |
| `sqlPrelude` | 是 | 无 | 新模块 SQL 头注释里的前置文件列表，按顺序执行 |
| `menuTable` | 否 | `system_menu` | 菜单表名 |
| `menuStartId` | 否 | 无 | 菜单起始编号下限；配置 `sqlRulesPath` 时不得越过模块段上界 |
| `parentMenuPath` | 否 | 无 | 父菜单路径；缺省使用 bundle/模块路径，不写死 `/system` |
| `enums` | 否 | `{}` | 已有字典类型 → 已有枚举全名对照表（不是列名规则），支持 `{basePackage}`；只写进 Javadoc `{@link}` |
| `dictBindWhitelist` | 否 | `{}` | 跨模块字典只读绑定白名单：键为字典类型，每项必须 `referenceOnly: true`；只放行 bind，不放行 create，且不写对方模块枚举的 `{@link}` |
| `frontendFormatCommand` | 否 | `pnpm exec prettier --write` | 落盘前格式化本次解压出的前端文件；`vbenRoot` 无 `node_modules` 或命令失败时警告并跳过；命令失败时 warning 带上命令和退出码 |
| `frontendPrettierConfig` | 否 | `prettier.config.js` | 落盘格式化时，若命令还没有 `--config`/`-c` 且该文件存在，则追加其绝对路径。空字符串表示不追加。Prettier 从被格式化文件的路径向上找配置，不从 cwd 找 |
| `build.boot` | 否 | 无 | 后端构建命令 |
| `build.vben` | 否 | 无 | 前端构建命令（vue3 工程，键名保留） |

`manifest.frontType` 不是整数 `20`（缺省、字符串或 `40`）时，ZIP 前端不落盘，但后端、SQL 与 `dict.ts` 仍更新；配置里的 `frontType` 只作记录，不参与落盘判定。`40` 只是兼容入口，vben 已停止维护。

配置 `sqlRulesPath` 时，模块必须已登记在 `modules`；JSON 缺失/非法、模块未登记或号段用尽时停止写入。未登记时运行 `scripts/register_module.py --module <名> --readme <sqlRulesPath> --java <ServiceErrorCodeRange>`（先看 diff，再加 `--apply`）。号段写在当前工作区文件里，不检查分支名。

配置文件不能保存 MCP 密钥。

## 工具参数

| 工具 | 参数 |
|---|---|
| `current_time` | 无 |
| `codegen_list` | `pageReqVO: {pageNo, pageSize, tableName}` |
| `codegen_db_tables` | `name?, comment?`；数据源来自当前上下文 |
| `codegen_import` | `author, reqVO: {tableNames}`；数据源来自当前上下文 |
| `codegen_detail` | `tableId` |
| `codegen_update` | `reqVO: {table, columns}`，整表保存 |
| `codegen_sync` | `tableId` |
| `codegen_create_table` | `sql, author`；数据源来自当前上下文 |
| `codegen_alter_table` | `tableId, sql`；改表语句必须匹配当前数据源表 |
| `codegen_capabilities` | 无参数；返回当前密钥 scopes、数据源编号和当前数据源 |

`codegen_db_tables` / `codegen_import` / `codegen_create_table` / `codegen_alter_table` 的 `dataSourceConfigId` 是可选参数；传入时必须等于当前 `X-Mcp-DataSource` 上下文，否则拒绝。
| `codegen_preview` | `tableId, basePackage?, tenantEnabled?, exportEnable?, deleteBatchEnable?` |
| `codegen_bundle` | `tableId, basePackage?, tenantEnabled?, exportEnable?, deleteBatchEnable?`；表必须属于当前数据源；`exportEnable` 为空按开启处理 |
| `menu_by_id` | `id` |
| `dict_by_type` | `dictType` |

`codegen_bundle` 返回 `text + resource`；ZIP 含 `manifest.json`、源码、`menu.plan.json`、`error-codes.json`、`menu.reference.sql`。

## 数据源

- MCP 客户端通过 `X-Mcp-DataSource` 选择数据源；项目配置不保存数据源编号。
- 无请求头使用默认数据源；密钥未分配默认数据源时工具调用失败。
- 默认数据源禁止 CREATE/ALTER 系统表；非默认数据源允许，但仍禁止 DROP 子句和多语句。
- 表重命名只更新物理表名和 `codegen.tableName`，不改类名、菜单、路由。

## 路径映射

生成端的逻辑前缀写死为 `yudao-module-` 与 `yudao-ui-admin-vue3/`。脚本先把清单路径和解压副本换成项目前缀，再计算落盘位置：

```text
prefix map: yudao-module- -> fan-module-
  yudao-module-demo/src/... -> fan-module-demo/src/...
```

已经是项目前缀的路径不变。其他前缀、绝对路径、含 `..` 的路径、映射后重复的路径、清单列出但包内没有的文件都会停止（退出码 2）。

后端：

```text
{bootRoot}/{backendPathPrefix}{module}/... 
```

前端：

```text
{vbenRoot}/{frontendAppRoot}/{去掉 frontendPathPrefix 和 src/ 的剩余路径}
```

示例表名使用 `demo_*`，不得用 `system_*` 作为默认库示例。

默认 `frontendAppRoot` 为 `src`（vue3 工程），逻辑前缀与仓库同名：

```text
{frontendPathPrefix}src/views/demo/demo/index.vue
→ {vbenRoot}/src/views/demo/demo/index.vue
例：yudao-ui-admin-vue3/ + src/ → <工作区>/yudao-ui-admin-vue3/src/views/demo/demo/index.vue
```

扫描 `ServiceErrorCodeRange.java` 时只看 `bootRoot` 之内的目录名，`bootRoot` 自己位于 `.worktrees/` 之下不受影响。排除后仍多于一份就停止，并列出全部路径。

vben 已停止维护，前端路径不再走 vben 子应用；`vbenRoot` 只是前端工程根的字段名。

`frontendPathPrefix` 与 `vbenRoot` 独立：逻辑前缀不一定等于实际仓库目录。

## 落盘前改写

先改写解压副本，再按改写结果合并和更新基线。前缀映射或关闭导出时，三方合并冲突会在写入工程前停止，退出码为 3。现有文件与新结果有差异时需要生成基线，前端也可使用旧模板前缀下的基线。

| 改写 | 触发条件 | 内容 |
|---|---|---|
| 关闭导出 | `manifest.exportEnable` 明确为 `false`；缺省或 `true` 不处理 | 去掉导入、导出、批量删除的接口、Service、Mapper、VO 的 Excel 注解、API 方法、按钮、弹窗、菜单按钮，以及由此不再使用的 import；`XxxImportExcelVO`、`XxxImportRespVO`、`XxxImportForm.vue` 不落盘 |
| 示例文案 | 总是 | 只换 `@Schema` 的 `example`，整值与 `bundle_rewrite.py` 的 `EXAMPLE_REPLACEMENTS` 相同才换；不动 `description` |
| 类注释 | Controller 没有类级 Javadoc | 取 `@Tag` 名称里 ` - ` 之后的部分；没有 `@Tag` 只警告 |

单条删除、分页、按差集删除子表行，以及名字里带 import/export 的业务字段都保留。之前已经落盘的导入专用文件不会被删除，需要人工处理。

## 本地库核对

生成前后各输出一次，只发 SELECT，不改变退出码：

| 结论 | 含义 |
|---|---|
| 通过 | 期望的表、字典类型和字典数据都在本地库，计划中的菜单与按钮的编号、路径、父级和权限都匹配 |
| 未核对 | 没有传 `--db-name`，或查询失败、连不上 |
| 不可运行 | 至少缺一项；逐项列出缺什么和对应的 SQL 文件 |

- 表来自全部 `--ddl` 与 `manifest.tableName`；字典来自 `--dict-decision`，没有时取 `manifest.dicts`；字典数据的期望值和菜单编号来自本地模块 SQL。
- 菜单编号存在但 `path` 不同，报告编号已被占用。本地 SQL 还没有编号的菜单也算缺失，所以新表第一次生成前通常是「不可运行」。
- MCP 数据源建表不等于本地库可用，本地 DDL 需要用户授权。

## 退出码

| 码 | 含义 |
|---|---|
| 0 | 完成；本地库结论看输出 |
| 2 | 配置、号段、错误码区间或路径前缀有误 |
| 3 | 索引归属冲突、目标路径被占用，或前缀映射和关闭导出时缺少基线、三方合并冲突 |
| 4 | `exportEnable=false`，但生成物与已知模板形状不一致 |

## 密钥语义

| 场景 | scopes | 数据源 |
|---|---|---|
| 全能力 | create + alter | 通常 `[0]` 或更多 |
| 仅建表 | create | `[0]` |
| 仅改表 | alter | `[0]` |
| 仅默认源 | 按需 | `[0]`，不是 `[]` |

“无数据源”是误称；空列表创建时归一化为默认源 `0`。

## 多 key 探测

Cursor 一次只能配置一把 key。需要比较多把 key 时，用工作区 `scripts/mcp-test/lib/mcp_client.py` 直连 `/mcp`，只在命令行临时传 key，不写入仓库。

## 能力查询

- 建表/改表前调用 `codegen_capabilities`；
- 缺工具、查询失败或缺 `ddl:create_table` / `ddl:alter_table` 时停止；
- 不接受 keyId 参数，不能猜测。

## 三种表配置

### 单表

- `templateType=1`
- 默认就是单表。存在 `parent_id`、`*_id` 或看起来像子表时仍然是单表，除非用户这次明确说了树表或主子表。
- `columnComment` 是列表标题、搜索标签、表单标签和 Java 注释，只写短句。
- `colWidth` 写入 schema 列表的 `minWidth`。展示列写整数。不展示的列在 `codegen_update` 里显式传 null。省略时模板使用 120。
- vue3 列表按 `.tmp/column-categories.json` 的列宽类别写对齐：编号 / 状态 / 时间 `align="center"`，短名称 / 中等文本 / 长文本 `align="left"`，表头统一 `header-align="center"`；无 `prop` 的选择列、操作列不动。

### 树表

仅当用户这次明确说了树表。
- `templateType=2`
- `treeParentColumnId`：`parent_id` 列 id
- `treeNameColumnId`：名称列 id
- `moduleName` 由 `codegen_update` 显式设置；`demo` 是合法模块。
- 按 `moduleScaffold` 建模块 pom、`ErrorCodeConstants`、`*WebConfiguration`，并写入根 pom、server pom（无 version）、BOM（`${revision}`）；模块 pom.xml 已存在则不改；只有目录或扁平构建文件时补齐缺失的 pom、分组配置、空错误码接口和三处登记；已有源文件和已有登记行不覆盖；缺键停止；不改服务端白名单、不重启 MCP。
- `moduleName=demo` 是合法值。
- 父列必须启用 `createOperation` / `updateOperation`，否则 Service 会调用不存在的 `getParentId()`。
- `codegen_bundle` 前校验：父列增改为 true；否则不要下载，先修配置。

### 主子表

仅当用户这次明确说了主子表。
- 主表：`templateType=12`（内嵌）/ `10` / `11`
- 子表：`templateType=15`
- 子表：`masterTableId`、`subJoinColumnId`、`subJoinMany=true`
- 外键列通常不参与 create/update/list 条件。
- `codegen_bundle` 只返回主表 manifest 元数据；子表源码会包含，但 DDL、字典、错误码需按子表补齐。
- 每个表都传 `--ddl`：`--ddl master.sql --ddl sub.sql`。

## SQL

- 基线：`{sqlDir}/{sqlModulePrefix}{module}.sql`。
- 增量：`{sqlDir}/upgrade/{date}-{moduleName}-{businessName}.sql`；`businessName` 中 `/` 换成 `-`；重名追加 `-2`、`-3`…。
- 基线不包含 `DROP`；删表语句写入 `{sqlDir}/fan-drop.sql` 的注释态清单。
- 增量使用 `CREATE TABLE IF NOT EXISTS`，不带 `DROP`；脚本会删除所有 `DROP TABLE IF EXISTS` 并对全部 `CREATE TABLE` 加 `IF NOT EXISTS`。
- 读取 `sqlRulesPath` 的 `sql-id-segments` JSON 块，菜单编号按模块号段取号。
- 新表 `AUTO_INCREMENT` 统一为 10001；没有自增列时不改写。
- 删表清单只写 `-- DROP TABLE IF EXISTS` 注释行，不生成可执行 DROP。
- 增量脚本随其变更归档时删除；技能写入的脚本在归档前保留。
- `infra_job` 的 DDL 和全部 job 种子行都在 `fan-module-infra.sql`；跨模块 handler（如 system 的 `TokenCleanJob`）在行上方注释标注；job id 按 handler 所属模块号段分配，运行期自增 100001。
- `QRTZ_*`、`infra_job_log` 不写种子行；`TokenCleanJob` 用 id 1，infra 的 3 个清理 job 用 2001–2003。
- 技能当前不写 `infra_job` 行；job 行由模块 SQL 手工维护，直到 codegen bundle 增加 job 元数据。
- 菜单/按钮：显式 ID、全列、`b'1'`、`CURRENT_TIMESTAMP`。
- 配置 `sqlRulesPath` 时：取该模块号段 `[base, upper)` 内 `fan*.sql` 已用最大编号 +1；传入 `--db-name` 时并入目标库同段最大值；`--menu-start-id` / `menuStartId` 只作下限，不得 ≥ 段上界。模块未登记、规则缺失或号段用尽时停止写入。
- 未配置 `sqlRulesPath` 时 CLI 拒绝落盘；函数级回退仅用于直接调用/单测，不作为 CLI 行为。
- `table.parentMenuId` 固定为 `0`，只用来通过远端校验。`menu.plan.json` 不写这个字段。父菜单按 path/name 先查本地 SQL，再查数据库；都没有时创建一级菜单，同一条父 INSERT 写入基线与增量；多条菜单 INSERT 之间不留空行；不写死 `/system`。
- 菜单合并到 `{sqlModulePrefix}{module}.sql`（默认 `fan-module-`）；文件不存在时新建最小骨架。
- 字典：`--dict-decision` 的 `creates` 写入 `system_dict_type` / `system_dict_data` INSERT（两表各自段内最大编号 +1）；枚举与 TODO 也以该结论文件为唯一输入。菜单按 id 有序插入 `menuTable` 记录段，不追加到末尾。
- 多行菜单 INSERT 必须能解析；解析失败直接报错，不默认生成 1。
- 父菜单从本地 SQL 解析；单层挂模块根，多级建目录；不唯一时询问。
- 按菜单名称/路径/组件检查重复；重复应用输出 `already applied`。
- 只执行增量 SQL，不重跑基线。
- 本机无 mysql 时使用 `--docker-container <容器名>`；Docker 模式走容器 socket，密码通过 `docker exec -e MYSQL_PWD=...` 传入。

```bash
docker exec -i -e MYSQL_PWD="$MYSQL_PWD" mysql8 \
  mysql --default-character-set=utf8mb4 -uroot fan_jdk25_mcp < upgrade.sql
```

## 前端 API 的 Dayjs 导入（技能后处理）

- 生成模板会无条件写入 `import type { Dayjs } from 'dayjs';`（`codegen/vue3/api/api.ts.vm`）。**不改模板**，由技能在 `apply_bundle` 落盘后收尾。
- 处理对象：本次写入的 vue3 `src/`（由 `frontendAppRoot` 定位）下对应业务 API `.ts`。
- 判定：文件中若存在 `| Dayjs` 或字段类型 `: Dayjs`（含 `string | Dayjs`），保留 import；否则删除整行 `import type { Dayjs } from 'dayjs';`（含前后空行只留一处合理空白）。
- 日期列范围与模板一致：Java 类型为 `date` / `LocalDate` / `LocalDateTime` 且出现在 create 或 update 契约中时才会用到 `Dayjs`。
- 实现位置：后续可做成 `apply_bundle` 的确定性后处理函数；在此之前由执行技能的 Agent 按上列规则手工改落盘文件并纳入基线。

## 枚举与字典结论

- `dict-decision.json`（`--dict-decision`）是建枚举、消字典 TODO、补 vue3 默认 `frontendDictFile`（`src/utils/dict.ts`）的 `DICT_TYPE` 键的**唯一**输入；不以 ZIP `dicts` 猜常量名，也不写字符串形式的 `@DictFormat("…")`。前端字典文件缺失或没有 `DICT_TYPE` 枚举时停止。
- `creates[].name` 必填：2–8 个汉字，不能等于 `dictType`，不要把列注释原样当作 `name`；它写入 `system_dict_type.name`，vue3 `dict.ts` 的注释也用这个中文名，新枚举成员无尾逗号。
- 未传 `--dict-decision` 时：跳过枚举与 TODO 处理（不猜测、不落盘常量/枚举）；技能流程在 `apply_bundle` 前必须写好 `.tmp/dict-decision.json` 并传入该参数。SQL 字典 INSERT 同样只认该文件的 `creates`。
- `enums` 是「已有字典类型 → 已有枚举全名」对照表，不是列名规则；`{basePackage}` 替换为配置包名。绑定且对照表有类名时：`{@link TODO}` 换成该类名，`@DictFormat` 改成 `DictTypeConstants` 常量并补模块 import；非白名单绑定在 `enums` 对照表没有类名时停止，不编类名。绑定还要求类型名以 `common_` 或当前模块名加下划线开头，或属于 `dictBindWhitelist` 只读白名单；`{@link}` 不写另一个业务模块的枚举类。
- 跨模块字典只读绑定：`dictBindWhitelist` 的键是字典类型，每项必须 `referenceOnly: true`。白名单只放行 bind，不放行 create；绑定时只写本模块 `DictTypeConstants` 常量，不写对方模块的 `{@link}`，也不要求 `enums` 对照表。白名单类型一律走只读路径，`enums` 里的链接只对非白名单 bind 生效。
- `creates[].values[].value` 允许空串（表示空选项），`label` 与 `constant` 仍必填。取值不全是数字时枚举字段是 `String`，不实现 `ArrayValuable`。
- 配置示例把 `common_status` 接到 `CommonStatusEnum`；白名单类型（如 `system_user_sex`）不写 `enums` 链接，走只读路径。类型链接只写完整类名，不向业务模块 import 另一个业务模块的枚举。
- `create`：按结论常量名在 `{basePackage}.module.{module}.enums.{首段}` 新建枚举（数字 → `ArrayValuable<Integer>`；非数字 → `String` 且无该接口）；常量名用结论中的大写标识符，不因值 `1` 命名为 `DISABLE`；并在 vue3 `src/utils/dict.ts` 的 `DICT_TYPE` 枚举末尾补同名键（已存在则跳过），注释用 `creates[].name` 的中文名。
- Javadoc 链接写完整类名，例如 `{@link cn.fanstars.framework.common.enums.CommonStatusEnum}`。
- 字典类型与字典数据 INSERT 编号分别按各自表段内最大值加 1；`system_dict_type.name` 取 `creates[].name`。

## 改表

- 只允许 `ADD`、`MODIFY`、`CHANGE` 和单独的表 `RENAME TO`；
- `DROP` 子句、RENAME 与其他子句混用、多语句、库名限定均拒绝；
- 表重命名后先更新元数据 `tableName`，再同步字段；元数据失败不回滚物理表；
- 独立本地库需再执行本地 `RENAME TO` 并更新 SQL。

## 错误码

- 优先读取 `error-codes.json`；缺失时回退到 `ErrorCodeConstants_手动操作.java`。
- 合并到 `{backendPathPrefix}{module}/src/main/java/**/enums/ErrorCodeConstants.java`。
- 常量文件已存在就合并，包括空接口；不存在且模块已登记错误码区间就新建。没有数字时首码取 ServiceErrorCodeRange 里该模块的段首。未登记则不写入编号。同名跳过并在标准输出报告名字。手工文件名保持 ErrorCodeConstants_手动操作.java。
- 只做本地文件合并，不依赖远程库。

## 失败处理

| 场景 | 行为 |
|---|---|
| 没有 MCP | 停止，给 `mcpServers` 示例 |
| 缺 `codegen_bundle` | 停止，说明 MCP 版本不支持 |
| 缺 `codegen_capabilities` / 查询失败 | 停止 DDL，说明 MCP 版本或能力查询失败 |
| 缺配置 | 停止，给 `config.example.json` |
| 包名非法 | 停止，要求修正 |
| 不可见表/表不存在 | 停止，不生成 |
| ZIP 超限 | 停止，不落盘 |
| SQL/菜单冲突 | 停止该写入，报告冲突 |
| 构建失败 | 保留文件，报告失败命令 |
