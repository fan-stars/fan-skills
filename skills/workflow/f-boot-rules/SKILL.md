---
name: f-boot-rules
description: 组装 Boot 项目需要哪些入口。编排路由、项目边界和 spec 提供的产物片段。
requires:
  - f-boot-core
  - f-boot-spec
  - f-workspace-rules
---

# f-boot-rules

持有通用红线、通用章节和 OpenSpec 的 boot 事实片段。正文在 `references/`，不在本文件展开。第 10 节只在 `references/boundaries.md`。`RED-CO-*` 不在 `references/redlines.md`，本技能不写入这五条。

## 参数

| 参数 | 说明 |
|---|---|
| `dialect` | `fan` 或 `yudao` |
| `categories` | `workspace`、`backend`、`admin-vue3`，可多选；空列表停 |
| `mode` | `init`、`sync` 或 `openspec` |
| `agentsPath` | `sync` 需要 |
| `openspecPath` | `openspec` 需要目标路径。文件已存在时只读校验结构、缺键与残留，不追加 |
| `agentsVersion` | `init` 调用 `render.py` 时必填，写入协作关系声明句 |

## 模式

`init`、`sync`、`openspec` 开始前先读目标 `AGENTS.md`。没有 `RED-CO-01` 就停，说明先跑 `f-workspace-git`。不调用脚本，也不自己写入这五条。

### init

不写 `AGENTS.md`。调用方不得用 16 节顺序覆盖已有骨架。stdout 仍给出片段，只供缺失插入使用。

调用：

```bash
python3 scripts/render.py --dialect <dialect> --categories <cats> --agents-version <ver>
```

stdout 顺序：`moduleChain`、`---MODULE---`、通用章节、`---CHAPTERS---`、`## 红线` 与所选分类条文、`---REDLINES---`、完成标准、`---DONE---`。

片段只插入骨架里还没有的章节。`moduleChain` 放入调用方写的「模块依赖」。

### sync

在 `f-workspace-rules` 的 `sync.py --prepare`、子智能体合并、`sync.py --apply` 之后运行。只追加缺失的 boot `RED-*`。

调用：

```bash
python3 scripts/sync_agents.py --agents <agentsPath> --dialect <dialect> --categories <cats>
```

缺失的 boot `RED-*` 追加到第一个含 `## 红线` 的标题下、下一个 `## ` 标题之前。已有编号正文不同则保留本地。不改规范版本行，不重排已有条文。

### openspec

配置不存在时退出码 2，不在这里创建。文件已存在时只读校验结构、缺键与残留，不改文件。`--apply` 之后，`openspec/config.yaml` 已存在时运行：

```bash
python3 scripts/write_openspec.py --out <openspec/config.yaml> --dialect <fan|yudao> --project <name> --backend <dir> --frontend <dir> --group <groupId> --modules <list> --base-package <pkg>
```

标准输出只有一行：

- `结构错误：` 接上以英文逗号连接的结构错误路径，退出码 1。YAML 解析失败或根不是 mapping 时路径为 `YAML`；`schema`、`context` 必须是非空字符串；`rules` 必须是非空 mapping，每个值必须是非空列表且元素为非空字符串；`operations` 必须是非空 mapping，每个 operation 必须是非空 mapping，出现的 `guidance` 必须是非空字符串列表。路径如 `context`、`rules.proposal[1]`、`rules.specs`、`operations.apply`、`operations.apply.guidance[0]`。
- `缺键：` 接上缺失的名字，退出码 0。仅在没有结构错误时报告。名字可以是 `schema`、`context`、`rules`、`operations`、`BASE_PACKAGE`，也可以是因正文未出现带 `后端`/`前端` 标签的目录名，或 `当前启用` 列表（含换行续行）未出现模块名而报告的 `BACKEND_DIR`、`FRONTEND_DIR`、`MODULE_LIST`；残留 token 沿用原来的名字。
- `没有缺键`，退出码 0：结构与缺键检查都通过。

顶层键缺失属于缺键；结构错误优先于缺键报告。结构校验不代表覆盖 OpenSpec 的全部语义检查。文件不改。骨架写入仍由 `sync.py --apply` 与 `f-workspace-git` 负责。

## 停机条件

- 目标 `AGENTS.md` 没有 `RED-CO-01`：停，不调用脚本，也不自己写入这五条。说明先跑 `f-workspace-git`
- 不认识的 `dialect` 或 category id：停，不写文件
- `sync`：目标不是文件，或没有 `## 红线`：退出码 2，不创建文件
- `openspec`：配置不存在时退出码 2，不创建文件。文件已存在时只读校验，不追加

## 报告字段

每次给出：`dialect`、`categories`、`mode`、目标路径。

- `init`：三段文字，外加所用红线编号
- `sync`：追加的编号、因正文不同而保留的编号、未改时的说明
- `openspec`：标准输出一行，`没有缺键`、`缺键：` 接上缺失的名字，或 `结构错误：` 接上结构错误路径。文件已存在时只报告，不改文件
