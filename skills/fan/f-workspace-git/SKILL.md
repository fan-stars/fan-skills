---
name: f-workspace-git
description: 判断当前操作落在哪个 Git 仓、哪个检出、哪些路径，并在策略、授权和现场快照匹配后才写 Git。
requires: []
---

# f-workspace-git

写操作的执行入口。没有结构化策略决策时只返回现场查询，`decision=deny`，`reason_code=missing_policy_decision`，不改 Git。决策存在时先匹配授权，再复核项目根、声明仓根、HEAD、branch、refs、忽略规则摘要、占用状态和 path scope。任一字段不同就返回 `field/expected/actual` 并停止。祖仓写入若包含子仓路径、切换祖仓分支或创建祖仓 worktree，拒绝且不改 Git。

现场复核与写入由 `scripts/gate.py` 执行。本入口不推导 Boot 分支，不写规则文件。缺文件时只写出原始模板，不改已有内容。

```bash
python3 <skills-root>/f-workspace-git/scripts/write_templates.py --workspace <工作区根> [--templates-dir <目录>]
```

只写缺失的 `AGENTS.md` 或 `openspec/config.yaml`，已有文件不覆盖；写出后逐字节比对，不一致删除本次新写文件并非零退出；模板目录缺失退出 2。

子仓要同时开发另一条分支或主检出被占用时，只用该子仓根下的 `.worktrees/`。

# 检出与暂存

判断当前目录属于祖仓还是子仓，再决定主检出或子仓 `.worktrees/`。模板在 `f-workspace-rules/references/AGENTS.md` 与 `f-workspace-rules/references/openspec.yaml`。新建缺的文件时整份写出这两份模板，写到判定出的工作区根，不写到祖先仓根。`${...} 槽不填，不写技术栈。`RED-CO-01` 至 `RED-CO-05` 在模板两处与下面同一句。

## 红线

- `RED-CO-01` 祖仓一直停在 `master`。不为任务切分支，不建 worktree。发现祖仓不在 `master` 上就停，不自行切回。
- `RED-CO-02` 祖仓一次提交只包含当前会话在当前工作区改过的路径。不用 `git add -A`，不提交其他工作区或其他会话的改动。未点名不 push。
- `RED-CO-03` 子仓开发分支仍按本工作区已有规范。该子仓主检出停在开发线且工作树干净时，任务使用主检出，不建 worktree。
- `RED-CO-04` 该子仓主检出已在其他分支上，或工作树不干净时，后到的任务从该子仓开发线建 worktree，目录只用该子仓根下的 `.worktrees/`。同一任务要同时留着另一条分支时，另一条分支同样用这个目录。不在祖仓、不在工作区目录建 `.worktrees/`。与 `superpowers-using-git-worktrees` 或 `f-boot-git` 的目录默认冲突时，以本条为准。
- `RED-CO-05` 建 worktree 之前，该子仓 `.gitignore` 已包含 `.worktrees/`。没有这条忽略就不建。

## 判断顺序

下面五步即检出判断顺序。

1. 分辨当前目录属于祖仓还是某个子仓。子仓只算 `git -C <目录> rev-parse --show-toplevel` 等于该目录的独立仓。空的 `.git` 目录，其 `rev-parse --show-toplevel` 不是该目录的，不算子仓。工作区根是祖先仓跟踪树里、不在这样的子仓内、含有 `AGENTS.md` 或 `openspec/config.yaml` 或 `.fan-skills/f-boot/project.yaml` 的最深目录。当前目录在真正的嵌套仓内时，子仓就是这个嵌套仓，工作区是它上面的那一层工作区根。工作区根自己有空 `.git`、toplevel 指向祖先仓时，工作区仍是该目录。缺少 `AGENTS.md` 时仍整份写出模板，写到判定出的工作区根，不写到祖先仓根。
2. 要改的是祖仓跟踪的文件：确认 `git -C <祖仓> branch --show-current` 为 `master`，否则停。直接在主检出改。提交前只 `git add -- <本次会话改过的路径>`。暂存列表里每一条都必须落在当前工作区相对祖仓的路径下，否则把越界路径撤出暂存并停。
3. 要改的是子仓：主检出在开发线上且 `git status --porcelain` 为空，则在主检出上从开发线建立或切到本任务的开发分支，不建 worktree。主检出在其他分支上，或工作树不干净，则从开发线 `git worktree add` 到 `<子仓根>/.worktrees/<分支名>`。目标分支已经在某个 worktree 检出就停，并打印那个路径。
4. 建 worktree 前在该子仓主检出执行 `git check-ignore -q .worktrees/`。未忽略时，只把 `.worktrees/` 追加到主检出的 `.gitignore`，再检查一次。仍然未忽略就停，不建 worktree。这一行不写进尚未建立的 worktree。忽略行的提交与业务改动分开，未点名不 push。能提交时，这一行单独成一次提交，分支按该工作区已有开发分支公式从开发线拉出。主检出不在开发线上，或工作树不干净时，不把这一行 `git add` 到占着主检出的分支上，也不为这一行建 worktree。此时只要 `git check-ignore` 已通过，业务分支的 worktree 仍可建立；忽略行留在主检出且不进入暂存，等主检出回到开发线且这次提交只含这一行时再提交。
5. 不在祖仓、不在工作区目录执行 `git worktree add`。`superpowers-using-git-worktrees` 在祖仓或工作区根上要求建 `.worktrees/` 时，不照做。只有第 3 步判定子仓需要 worktree 时，才使用它的目录放置和忽略检查。

## 开发线、分支名与测试线

`RED-CO-03` 里的「已有规范」在 boot 工作区是 `project.yaml` 的分支规则。别的工作区用它自己文档里的分支公式，不套 boot 的下划线公式。测试源码仍只写在测试分支上。开发分支占着主检出且测试分支必须同时存在时，先检查本地 refs；如本地没有，再检查已知的 `origin` remote-tracking refs（例如 `origin/feature/test`）。仅当对应远端跟踪 ref 已存在时，才可创建本地跟踪分支；测试线不存在时不创建测试线、不创建 `-test` 分支、不建 worktree，停下来说明测试线缺失。远端信息只反映最近一次 fetch 的状态；不得自动 fetch。功能分支仍按判断顺序选择主检出或 worktree。

分支名先取工作区文档。文档没写、且 `.fan-skills/f-boot/project.yaml` 存在时，只读 `git.branches.development`、`git.branches.feature`、`git.branches.featureTest` 这三个键，不读文件其余内容。文档和这三个键都没有时，开发线用 `master`，不发明功能分支公式，停下来说明缺公式。

`f-workspace-git` 不调用 `f-boot-rules`，不读取 `dialects.yaml`。没有 `project.yaml` 时照常补齐检出节。

分支名含有斜杠时，Superpowers 会在 `.worktrees/` 下按分支名建嵌套目录。忽略规则写 `.worktrees/`，能盖住这些嵌套目录。
