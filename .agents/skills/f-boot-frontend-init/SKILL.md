---
name: f-boot-frontend-init
description: "Use when adding a frontend to the current Boot workspace or generating its red lines. Triggers: 新增前端, 接入前端, 用户端, 前端红线."
requires:
  - f-boot-core
---

# f-boot-frontend-init

给当前 Boot 工作区登记用户端，并按用户原文分出项目红线与共用候选。

## 步骤

1. 没有 `project.yaml` 就停。先经 `f-boot-core` 读规范化列表：对其 `scripts/resolve-project.py` 传入 `--file`、`--workspace`、`--repo` 与 `--operation read-facts`。成功时事实里的 `frontends` 第一项是合成的管理端，`id` 为 `admin`，`role` 为 `admin`，`skill` 为 `f-boot-` 加管理端框架；后面是用户端，省略的 `skill` 已按框架补上。这个列表不写回 `project.yaml`。解析失败就停。
2. 用户要登记的前端缺 `id`、`framework` 或 `path` 时停下来问，不猜。
3. 用 `references/generate.md` 里的 prompt 拉起一个子智能体。
4. 子智能体只返回 `## 项目红线` 与 `## 共用候选`。每条是 `条文 | 出处`，出处只能是用户原话或项目字段名。它不写文件，不补用户没说的红线，不创建 Git 仓库，不改分支策略，不提交。

## 父智能体

- 把项目组写进与 `project.yaml` 同目录的 `frontends/<id>.md`。一组一条子弹，子弹是 `条文 | 出处` 里的条文。文件只有一个标题和这些子弹。标题下只有「无」，或没有这种行时，不建这个文件。
- 把共用候选列给用户。标题下只有「无」时，不把这一组交给用户，也不写入框架技能。用户留下的那些才写进框架技能 `f-boot-<framework>`。用户不要的改记入项目文件。未确认前不改框架技能里已有的共用红线。
- 框架技能还不存在时，按平时新增技能的方式建立 `f-boot-<framework>` 的骨架。骨架只有：`Use when` 描述、`requires` 为 `f-boot-core` 与 `f-boot-git`、按路径选定前端 id、项目文件存在则读取。骨架里不放红线。共用红线仍等用户确认再写入。
- 把通过 `f-boot-core` 的 `scripts/check-project.py` 校验的用户端条目写进 `project.yaml` 的 `frontends`。校验失败则不写。
