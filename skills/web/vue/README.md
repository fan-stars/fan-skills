# Web / Vue

Vue、Nuxt 与 Vben Admin 相关 skills

> 本目录由同步脚本从 `.agents/skills` 全量生成，请勿手改。简介与详细说明由 AI 基于各 skill 的 `SKILL.md` 生成。

## 总览

| Skill 名称 | 路径 | 简介 | skills.sh | GitHub |
| --- | --- | --- | --- | --- |
| `f-boot-vue3` | `skills/web/vue/f-boot-vue3/` | fan-base 派生项目的 Vue3 前端细则，含租户标识读写约定，目录与版本以 project.yaml 为准。 | 暂无 | [本仓库](../../../.agents/skills/f-boot-vue3/SKILL.md) |
| `nuxt` | `skills/web/vue/nuxt/` | Nuxt 4 全栈 Vue：目录约定、路由、数据获取、模块与混合渲染。 | [skills.sh](https://skills.sh/antfu/skills/nuxt) | [GitHub](https://github.com/antfu/skills/blob/main/skills/nuxt/SKILL.md) |
| `vben` | `skills/web/vue/vben/` | Vben Admin 5.0 中后台开发：Vue3、Vite、路由权限与 Monorepo 约定。 | [skills.sh](https://skills.sh/vbenjs/skills/vben) | [GitHub](https://github.com/vbenjs/skills/blob/main/skills/SKILL.md) |

## 详细介绍

### `f-boot-vue3`

**路径**：`skills/web/vue/f-boot-vue3/`

#### 核心能力

约束前端改动范围、Element Plus 组件与 SearchForm 列表约定、API 目录与分页字段，以及 catalog 版本来源；租户按 STD-FE-09 只用 @/utils/auth 的 getTenantId/setTenantId/getVisitTenantId/setVisitTenantId，上传等绕过 axios 拦截器的请求自己设 tenant-id 头；测试只写测试分支。

#### 适用场景

派生仓前端页面或 API 开发，且工作区已有 project.yaml 时使用。

#### 主要覆盖内容

project.yaml 先决、RED-FE 与测试红线、STD-FE-09 租户正反例与检查条目、RED-TENANT-05/06/07 的前端口径、catalog 版本栈、src/api 与 axios 约定、pageNo/pageSize 分页、示例与检查条目。

#### 注意事项

没有 project.yaml 立即停止，不读 profile.yaml。VITE_APP_TENANT_ENABLE 控制登录页租户选择与顶栏切换，为假时不渲染入口；禁止直接读写 localStorage 的 tenantId。未点名不改 reference 目录。版本号不写死在技能正文，一律读 catalog 文件。

### `nuxt`

**路径**：`skills/web/vue/nuxt/`

#### 核心能力

提供 Nuxt 4.x 权威向参考：`app/` srcDir、文件路由、useFetch/useAsyncData、中间件、Nitro 服务端、模块与混合渲染部署等，并链到细分 references。

#### 适用场景

开发或改造 Nuxt 应用、写 server routes、配置 SSR/混合渲染、排查自动导入与别名问题时使用。

#### 主要覆盖内容

目录与别名、nuxt.config、CLI、路由、数据获取、模块、部署等核心主题索引（基于 Nuxt 4，默认 srcDir 为 app/）。

#### 注意事项

`~`/`@` 指向 `app/`，根目录用 `~~`/`@@`。细节以 references 为准；勿按 Nuxt 2/3 旧目录假设落文件。

### `vben`

**路径**：`skills/web/vue/vben/`

#### 核心能力

指导在 Vben 5 Monorepo 中开发 Ant Design Vue / Element Plus / Naive 应用：路由菜单 meta、权限模式、请求与状态、常用 pnpm 脚本。

#### 适用场景

基于 Vben Admin 5 做中后台页面、权限路由、多 UI 库应用或 mock 联调时使用。

#### 主要覆盖内容

apps/packages 结构、dev/build 命令、路由模块写法、权限与布局相关核心指南。

#### 注意事项

按实际选用的 UI 应用（antd/ele/naive）启动对应脚本。路由 meta 字段需与框架约定一致，勿混用旧版 Vben 结构。
