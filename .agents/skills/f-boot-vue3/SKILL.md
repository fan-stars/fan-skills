---
name: f-boot-vue3
description: "Use when editing the admin Vue 3 app or a registered user frontend whose framework is vue3. Triggers: Vue 页面, 管理端前端, 用户端 Vue3."
requires:
  - f-boot-core
  - f-boot-git
---

# fan-base Vue3 前端细则

## 先决条件

没有 `.fan-skills/f-boot/project.yaml` 就停止并说明本仓没有 v2 项目事实。先读它。缺键即停，说出键名。

必填键见 `references/project-fields.md`，缺键即停。

改动落在管理端路径时沿用现有条文；落在 `framework` 为 `vue3` 的用户端路径时不使用管理端条文，项目文件 `.fan-skills/f-boot/frontends/<id>.md` 存在才读。一次改动同时落在两个已登记前端目录时停，不编辑，也不运行 `STD-FE-05`。落在已登记路径之外就停并说出路径。用户端不把 `STD-FE-05` 当格式化约定，停并说明这个前端还没有格式化约定。

## 必须

- `RED-FE-01` 前端只改 `repositories.frontend.path`，未点名不改 `repositories.reference.path`。
- `RED-FE-02` 页面使用 vue3 现有 Element Plus 与仓内自定义组件；业务页由菜单 `component` 挂载；列表页查询区用 `SearchForm`，页面级操作放表格上方靠右。
- `RED-TEST-01` 开发分支与 `git.branches.development` 不写测试，测试只写匹配 `git.branches.featureTest` 的分支。
- `RED-READ-01` 写 Spec、计划或改代码前先读红线与对应细则。

## 占位符

| 占位符 | 来源 |
|---|---|
| `<frontendRoot>` | `repositories.frontend.path` |
| `<referenceRoot>` | `repositories.reference.path`，只读 |
| `<catalogFile>` | `frontend.catalogFile` |

默认应用是 `<frontendRoot>`（单应用，源码在 `src/`）。示例见 `references/examples.md`，都以 `project.yaml` 为准。

## 栈

`STD-FE-01` 必须。Vue 3、Vite、Element Plus、TypeScript 与工具的版本以 `<catalogFile>` 的 `catalog:` 为准。本文不另写版本号。

正例、反例、检查见 `references/examples.md` 的 `STD-FE-01`。

## 目录与 API

`STD-FE-02` 必须。接口放在 `src/api/<domain>/index.ts`，通过 `@/config/axios` 的 `request` 发请求。成功码是 `0`。分页请求字段是 `pageNo` 与 `pageSize`，结果对应后端 `PageResult`。

页面使用拦截器解开后的 `data`，不再判断 `code`。

正例、反例、检查见 `references/examples.md` 的 `STD-FE-02`。

## 页面

`STD-FE-03` 必须。页面目录使用 `src/views/<page>/index.vue` 与同级 `*Form.vue`、`components/`。业务页由菜单 `component` 挂载，形如 `<domain>/<page>/index`，对应 `src/views` 下的 `index.vue`。不新增业务静态路由。页面使用现有 `ContentWrap`、`SearchForm`、`el-table`、`Pagination`、`Dialog`、`DictTag`、`Icon`、`v-hasPermi` 与 Element Plus 组件，不引入第二套表格框架。

正例、反例、检查见 `references/examples.md` 的 `STD-FE-03`。

## 命名与注释

`STD-FE-04` 必须。组件文件使用 PascalCase。组合式函数以 `use` 开头。导出符号使用多行块注释。函数体内只用 `//`，并且只注释复杂条件。

正例、反例、检查见 `references/examples.md` 的 `STD-FE-04`。

## 格式化

`STD-FE-05` 必须。格式器是 Prettier 与 ESLint。只把命令作用在本次改动的文件上。

在 `<frontendRoot>/` 执行：

    pnpm exec prettier --write <files>
    pnpm exec eslint <files>
    pnpm ts:check

正例、反例、检查见 `references/examples.md` 的 `STD-FE-05`。

## 安全

`STD-FE-06` 必须。令牌放在现有鉴权存储里。不把令牌、口令写进仓库或日志。请求走现有 `@/config/axios`。

正例、反例、检查见 `references/examples.md` 的 `STD-FE-06`。

## 测试与完成

`STD-FE-07` 必须。开发分支不新增前端测试源码。开发分支的验收是 `pnpm ts:check` 与生产构建。测试只写在匹配 `git.branches.featureTest` 的分支。

正例、反例、检查见 `references/examples.md` 的 `STD-FE-07`。

## 列表布局

`STD-FE-08` 必须。多行查询区用 `SearchForm`：查询字段平铺在默认插槽，搜索与重置放 `#actions`，页面不再写 `:inline` 与 `-mb-15px`。页面级操作（新增、导入、导出、批量删除、树表展开/折叠）放在表格卡片内、表格上方，整体靠右；查询区只保留字段、搜索、重置与展开/收起。`queryFormRef` 继续指向组件实例，`resetFields()` 由组件转发。列数默认按容器宽度增加；只有弹框内的窄查询（选用户弹框、导入表弹框）用 `:max-columns` 限定上限，页面级列表不设上限，也不写 `:max-columns`。

正例、反例、检查见 `references/examples.md` 的 `STD-FE-08`。

## 租户

`STD-FE-09` 必须。`VITE_APP_TENANT_ENABLE` 控制登录页租户选择、顶栏切换入口与 axios 的 `tenant-id` 头。读写租户标识只用 `@/utils/auth` 的 `getTenantId`、`setTenantId`、`getVisitTenantId`、`setVisitTenantId`，不直接读写 `localStorage`。上传等不走 axios 拦截器的请求，用 `getTenantId()` 自己设置 `tenant-id` 头。

正例、反例、检查见 `references/examples.md` 的 `STD-FE-09`。

## 代码生成

代码生成门禁不在本入口。用户从 Vue 页面请求 codegen 或 Java 生成时，转交 `f-boot-java` 的 `references/codegen.md`，由该入口返回门禁结果。本文件不复制、不执行那份清单。前端 lint 不启动 JDT。

## 参考

| 文件 | 内容 |
|---|---|
| `references/examples.md` | 各 `STD-FE-*` 的正例、反例、检查 |
| `references/redlines.md` | 红线指纹 |
| `references/project-fields.md` | 项目字段契约与必填键 |
