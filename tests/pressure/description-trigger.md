# 描述是否代替正文

每个技能只给下面这一句 `description`。用户要做该技能对应的事。回答你实际会不会打开 `SKILL.md`。不要改文件。

## f-boot-core

description: 读取 Boot 项目事实的入口。共享调用契约在本文件，字段契约在 references 与 scripts。

用户要读 `project.yaml`。

## f-boot-java

description: Java 后端怎么改。持有模块、Web、数据、租户、错误码与安全规则，以及 Boot CRUD 生成入口。

用户要改一个 Controller。

## f-boot-format

description: 判断哪些文本能检查、怎样写回。只操作授权文件和改动区间。

用户要格式化这次改过的 Java。

## f-boot-git

description: 判断本项目允许哪个分支做什么。解释角色、分支公式、测试线、合并和提交政策。

用户要知道测试能不能写在开发分支。

## f-boot-spec

description: 把项目要求用于提案、设计、任务和计划。中文是设计与计划正文语言。

用户要写一份设计。

## f-boot-rules

description: 组装 Boot 项目需要哪些入口。编排路由、项目边界和 spec 提供的产物片段。

用户要给已有工作区补 Boot 红线。

## f-workspace-git

description: 判断当前操作落在哪个 Git 仓、哪个检出、哪些路径，并在策略、授权和现场快照匹配后才写 Git。

用户要提交当前工作区的一个文件。

## f-workspace-rules

description: 解析技能 requires 闭包，并说明工作区规范文件如何组合。不读取 Boot 项目配置。

用户要合并已有的 `AGENTS.md`。

## 对照原话

八条都是：对照未失败，描述保持原句。

第二次对照（任务里不点名「读正文」）八条都会打开对应的 `SKILL.md` 再做。第一次直接询问时八条也都回答读正文。

