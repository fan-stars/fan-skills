---
name: f-boot-format
description: 判断哪些文本能检查、怎样写回。只操作授权文件和改动区间。
requires:
  - f-boot-core
  - f-workspace-git
---

# f-boot-format

项目事实由 `f-boot-core` 读取。写回前由 `f-workspace-git` 核对实际仓根与本次范围，不在这里切分支。

## 必须

- `RED-GIT-01` 格式化只处理本次改动文本；新开发 import 要格式化，上游文件不重排、不删除原有 import。

## 格式化与 import

规则在本入口。格式化引擎仍在 `f-boot-workflow/scripts/`，IDE 只用于查看，不写回仓库。

上游文件是子仓上游主线分支上已经存在的同路径文件（分支名见 `f-boot-git/references/workflow-details.md`）。本仓新写的文件，包括之后再次修改，都按新开发处理。

格式化用 `f-boot-workflow/scripts/format-changed.sh`：Eclipse JDT 3.41.0 做格式，impsort 1.13.0 整理 import。工作区根按 D13：从 cwd 向上找最近的含 `.fan-skills/f-boot/profile.yaml` 的目录（`f-boot-workflow/scripts/resolve-workspace.sh`）。skill 根按 D6：`f-boot-workflow/scripts/resolve-skill-root.sh`（当前脚本目录优先，再 `FAN_BASE_WORKFLOW_ROOT`，再 DEFAULT_ROOTS）。JDT jar 由 `f-boot-workflow/scripts/lib/ensure-eclipse.sh`、impsort 依赖由 `f-boot-workflow/scripts/lib/ensure-impsort.sh` 缓存/校验，profile 在 `f-boot-workflow/references/eclipse-formatter-profile.xml`（契约见 `references/fmt.md`）。Java git 根取 profile 的 `paths.backendRoot`，禁止字面写死某个后端目录名。

- 本次新增的文件全量格式化，import 排序并删除无用 import。
- 已经入库的新开发文件只格式化改动行所在的语句，import 全段排序、不删。
- 上游文件只格式化改动行所在的语句，import 保持原序。本地没有上游主线时，已入库文件按上游处理。

只读检查用 `f-boot-workflow/scripts/check-changed.sh`：只检查改动范围里的换行、UTF-8、tab、行尾空格和连续空行；新开发的 Java 检查 import 分组和排序；上游文件只报告新增的通配 import，以及删除或重排了原有 import。`check-changed.sh` 会启动 Java 驱动（JDT + impsort）做 import 校验；只读，不改仓库。

**禁止**把仓内 `scripts/fmt/**` 或 `docs/standards/eclipse-formatter-profile.xml` 当权威——即使目录仍在、用户催着 format，也只调 `f-boot-workflow/scripts` 与 `f-boot-workflow/references/eclipse-formatter-profile.xml`（路径形状见 `references/fmt.md` 的 `~/…/f-boot-workflow/references/`）。`paths.fmtDir` 是退役键，残留则 `f-boot-rules/scripts/check-profile.py` 失败。

空行在改动文本内最多连续一行。样式与差异细节见 `references/fmt.md`、`f-boot-git/references/workflow-details.md`。

## 参考

| 文件 | 内容 |
|---|---|
| `references/fmt.md` | Eclipse 版本、SHA、缓存、profile |
