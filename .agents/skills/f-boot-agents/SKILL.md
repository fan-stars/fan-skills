---
name: f-boot-agents
description: 维护 yudao 与 fan 工作区共用的 AGENTS 红线、通用章节和 OpenSpec 骨架。初始化、向已有 AGENTS 追加缺失 RED-*、或在 openspec/config.yaml 不存在时写出骨架时使用。
---

# f-boot-agents

持有通用红线、通用章节和 OpenSpec 骨架。正文在 `references/`，不在本文件展开。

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

### init

不写 `AGENTS.md`。调用：

```bash
python3 scripts/render.py --dialect <dialect> --categories <cats> --agents-version <ver>
```

stdout 顺序：`moduleChain`、`---MODULE---`、通用章节、`---CHAPTERS---`、`## 红线` 与所选分类条文、`---REDLINES---`、完成标准、`---DONE---`。

调用方按设计规格第 4.1 节的 16 步合成文件：文件头、工作区、技术栈快照、模块依赖、分支、规范地图、包结构地图、阅读路由、协作关系、使用方式、红线、模板来源、数据库安全边界、运行与编码期配置、完成标准、修订记录。技能返回的三段分别落入第 6–10、11、15 节；`moduleChain` 放入调用方写的「模块依赖」。

### sync

调用：

```bash
python3 scripts/sync_agents.py --agents <agentsPath> --dialect <dialect> --categories <cats>
```

缺失的 `RED-*` 追加到 `## 红线` 末尾。已有编号正文不同则保留本地。不改规范版本行，不重排已有条文。

### openspec

调用：

```bash
python3 scripts/write_openspec.py --out <openspecPath> --dialect <dialect> --project <n> --backend <b> --frontend <f> --group <g> --base-package <pkg> --modules <m>
```

`--dialect` 必填（`fan` 或 `yudao`）。写出前替换 `{server}`、`{dependencies}`、`{common}`、`{frameworkGlob}`、`{mqModule}`、`BASE_PACKAGE`。其中消息模块来自 `dialects.yaml` 的 `mqModule`，基础包来自 `--base-package`。目标已存在则停、不改。缺任何调用方事实或未知方言则停、不写。

## 停机条件

- 不认识的 `dialect` 或 category id：停，不写文件
- `sync`：目标不是文件，或没有 `## 红线`：退出码 2，不创建文件
- `openspec`：未知方言或任一事实为空：退出码 2，不写文件

## 报告字段

每次给出：`dialect`、`categories`、`mode`、目标路径。

- `init`：三段文字，外加所用红线编号
- `sync`：追加的编号、因正文不同而保留的编号、未改时的说明
- `openspec`：写出或因已存在而停止
