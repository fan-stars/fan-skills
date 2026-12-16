# 正例与反例

示例，以 `project.yaml` 为准。本文的目录名、菜单路径都是示例，实际取值从 `.fan-skills/f-boot/project.yaml` 读取。规则的强制句子在 `../SKILL.md`，本文只放正例、反例和检查方法。不读 `profile.yaml`。

## `STD-FE-01`

正例：依赖写成 `catalog:`。

反例：在 `package.json` 里写死一个和 catalog 不同的版本。

检查：新增依赖能在 catalog 里找到同名条目。

## `STD-FE-02`

正例：页面调用 `request.get({ url, params })`，不自己 `fetch`。

反例：组件里直接写 axios 实例，或把分页字段改成 `page` / `size`。

检查：新接口文件位于 `src/api/`，并且引用 `@/config/axios`。

## `STD-FE-03`

正例：列表页用 `ContentWrap` + `SearchForm` + `el-table` + `Pagination`，弹窗用 `Dialog`。菜单 `component` 形如 `system/post/index`。

反例：把接口、表格列和弹窗都写进一个 `index.vue`，或用 ant-design-vue 组件。

检查：新页面目录含 `index.vue`；弹窗组件与页面同级或放在 `components/`。

## `STD-FE-04`

正例：导出函数上方是多行注释，函数内只在状态转换处写 `//`。

反例：一行 `/** 获取列表 */`，或者给每个 `const` 都写注释。

检查：新增导出符号的注释含换行。

## `STD-FE-05`

正例：只把改过的 `index.vue` 传给 prettier。

反例：对整个 `src` 跑格式化来「顺手统一」。

检查：命令行里的路径都在本次 diff 中。

## `STD-FE-06`

正例：沿用 `src/config/axios` 的 `request`。

反例：在 `.env*` 里提交真实口令。

检查：本次 diff 没有新增口令字面量。

## `STD-FE-07`

正例：改完页面后对改动文件跑 prettier、eslint，再跑 `pnpm ts:check`。

反例：在开发分支新增 `*.spec.ts`。

## `STD-FE-08`

正例：`<SearchForm :model="queryParams" label-width="68px">` 后接平铺字段与 `#actions`；表格上方一行 `flex justify-end` 放页面级按钮。弹框内窄查询写 `<SearchForm :max-columns="3" :collapsible="false">`（导入表用 2）。

反例：把新增、导出放进查询表单的按钮项，或给 `SearchForm` 再写 `:inline` / `-mb-15px`。

检查：新列表页没有 `el-form :inline` 的搜索区；页面级按钮位于 `el-table` 之前；弹框内查询带 `:max-columns`，页面级列表不带。仓库里 `:inline="true"` 只应出现在 `SearchForm` 内部；存量手写搜索区已全部迁移。

## `STD-FE-09`

正例：请求前用 `getTenantId()` 取当前租户，切换租户走 `setTenantId()` 后刷新页面数据。上传组件自己拼 header 时同样用 `getTenantId()`。

反例：页面里直接 `localStorage.getItem('tenantId')`，或把租户号硬编码进请求参数。

检查：前端出现 `localStorage` 读租户的地方都改为 `@/utils/auth`；`VITE_APP_TENANT_ENABLE` 为假时不渲染切换入口。

