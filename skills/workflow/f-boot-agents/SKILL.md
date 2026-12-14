---
name: f-boot-agents
description: 维护 yudao 与 fan 工作区共用的 AGENTS 红线、通用章节，并向已有 openspec/config.yaml 追加 boot 事实。目标 AGENTS.md 没有 RED-CO-01 时停，先跑 f-workspace-checkout。配置不存在时退出码 2、不创建；已有本次基础包时停；没有基础包才追加片段。
---

# f-boot-agents

持有通用红线、通用章节和 OpenSpec 的 boot 事实片段。正文在 `references/`，不在本文件展开。`RED-CO-*` 不在 `references/redlines.md`，本技能不写入这五条。

## 参数

| 参数 | 说明 |
|---|---|
| `dialect` | `fan` 或 `yudao` |
| `categories` | `workspace`、`backend`、`admin-vue3`，可多选；空列表停 |
| `mode` | `init`、`sync` 或 `openspec` |
| `agentsPath` | `sync` 需要 |
| `openspecPath` | `openspec` 需要；另加必填 `dialect`、项目名、后端目录、前端目录、`groupId`、基础包、模块列表 |
| `agentsVersion` | `init` 调用 `render.py` 时必填，写入协作关系声明句 |

## 模式

`init`、`sync`、`openspec` 开始前先读目标 `AGENTS.md`。没有 `RED-CO-01` 就停，说明先跑 `f-workspace-checkout`。不调用脚本，也不自己写入这五条。

### init

不写 `AGENTS.md`。调用方不得用 16 节顺序覆盖已有骨架。stdout 仍给出片段，只供缺失插入使用。

调用：

```bash
python3 scripts/render.py --dialect <dialect> --categories <cats> --agents-version <ver>
```

stdout 顺序：`moduleChain`、`---MODULE---`、通用章节、`---CHAPTERS---`、`## 红线` 与所选分类条文、`---REDLINES---`、完成标准、`---DONE---`。

片段只插入骨架里还没有的章节。`moduleChain` 放入调用方写的「模块依赖」。

### sync

调用：

```bash
python3 scripts/sync_agents.py --agents <agentsPath> --dialect <dialect> --categories <cats>
```

缺失的 boot `RED-*` 追加到第一个含 `## 红线` 的标题下、下一个 `## ` 标题之前。已有编号正文不同则保留本地。不改规范版本行，不重排已有条文。

### openspec

配置不存在时退出码 2，不在这里创建。已存在且本次 `--base-package` 已在 `context` 时停，并报告「已有 boot 事实，不追加」。没有基础包时才追加片段和 `<!-- boot-context -->`。标记已在同样停。

调用：

```bash
python3 scripts/write_openspec.py --out <openspecPath> --dialect <dialect> --project <n> --backend <b> --frontend <f> --group <g> --base-package <pkg> --modules <m>
```

`--dialect` 必填（`fan` 或 `yudao`）。追加前替换 `{server}`、`{dependencies}`、`{common}`、`{frameworkGlob}`、`{mqModule}`、`BASE_PACKAGE`。其中消息模块来自 `dialects.yaml` 的 `mqModule`，基础包来自 `--base-package`。缺任何调用方事实或未知方言则停、不写。

## 停机条件

- 目标 `AGENTS.md` 没有 `RED-CO-01`：停，不调用脚本，也不自己写入这五条。说明先跑 `f-workspace-checkout`
- 不认识的 `dialect` 或 category id：停，不写文件
- `sync`：目标不是文件，或没有 `## 红线`：退出码 2，不创建文件
- `openspec`：配置不存在、未知方言或任一事实为空：退出码 2，不写文件。本次 `--base-package` 已在 `context`，或 `<!-- boot-context -->` 已在：停，不追加

## 报告字段

每次给出：`dialect`、`categories`、`mode`、目标路径。

- `init`：三段文字，外加所用红线编号
- `sync`：追加的编号、因正文不同而保留的编号、未改时的说明
- `openspec`：追加的片段，或因配置不存在、已有基础包、标记已在而停止
