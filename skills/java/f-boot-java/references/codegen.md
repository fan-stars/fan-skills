# 生成后 8 项核对

本清单只属于 `f-boot-java`。其他入口只转发到本文件，不复制、不执行这些规则。

生成前比较生成器 JSON 的 `targetDirectory`、`basePackage`、`sqlReadme` 与项目解析出的目标目录、包名及双方已声明的 SQL 指针。字段不一致则停止，不改写 JSON。

见仓根 `AGENTS.md` 协作关系。

基础类生成使用技能 `f-base-codegen-mcp`。生成后人工核对：

1. 有 `tenant_id` 的 DO 继承 `TenantBaseDO`；列默认值以 `sqlReadme` 为准。没有 `tenant_id` 的新表 DO 必须 `@TenantIgnore` 并写明平台域。
2. `moduleName` 是显式写入的，不是从表名前缀猜的。
3. 错误码第二段等于 `ServiceErrorCodeRange` 为该模块登记的号。空常量文件不得停在既有已占编号上，示例见 [错误码核对示例](../../f-boot-git/references/workflow-details.md#错误码核对示例)。
4. 菜单号落在 `<sqlReadme>` 的模块号段内。
5. 新模块有 `*WebConfiguration` 的 GroupedOpenApi。
6. 新模块出现在 `<bomPom>` 的 `dependencyManagement`（版本管理 pom 的位置见 [版本管理 pom](../../f-boot-git/references/workflow-details.md#版本管理-pom)）。
7. 建表前表名按 `<sqlReadme>`：一段（如 `member`）、二段（如 `member_level`）或三段及以上（如 `system_sms_channel`、`system_robot_group_webhook`）均可。建表前不写 `moduleName`、`businessName`、`className`。建表后先按默认切段核对详情：一段时模块与业务同名、`className` 为该段 Pascal；二段时模块为第一段、业务与 `className` 为第二段；三段及以上时 `moduleName` 是第一段，`businessName` 是接下来的一段或两段（`sms`、`robot.group` 或 `robot/group`），剩下的段是实体，`className` 是业务各段与实体各段各自 Pascal 后的拼接。特例（如 `order_info` / `order_item` 要同落业务 `order` 且类名为 `OrderInfo` / `OrderItem`）由人用 `codegen_update`（或管理端）覆盖三名字段，工具不猜；覆盖不算违规。覆盖后再拉详情，以人指定值为准核对，不再要求等于自动切段。
8. 下载 bundle 前主键 `id.updateOperation` 保持开启。不需要更新接口时，下载后再删该接口，不把这个开关改回关闭。

codegen 的已知缺口不在本仓修，记录在对应工作区的 `.fan-skills/f-boot/known-issues.md`。不读 `gaps.md`。
