# 裁剪白名单

裁剪只回答一个问题：上游这次带进来的文件里，哪些必须继续不存在。

## 唯一来源

- 清单只有一份：`.fan-skills/f-yudao-upstream-upgrade/manifest.json` 的 `trim.<repo>.deletePaths`（`repo` = `backend` | `frontend`）；manifest 与 `.fan-skills/f-yudao-upstream-upgrade/README.md`、`vYYYY.MM.md` 同属工作区台账。
- `SKILL.md`、`.fan-skills/f-yudao-upstream-upgrade/README.md`、本文件都不复制清单；改范围只改 manifest。
- `scripts/prepare-merge.sh` 只按该数组删除；数组缺失或为空退出 1：`trim.<repo>.deletePaths missing or empty`。
- 条目是相对 `repos.<repo>.path` 的仓库路径，不用绝对路径，不带 `./`，不带通配符。
- 增删条目是人工决策：先写进本轮台账 `## 增量决策`，再改 manifest。脚本不猜、不自动补。

```bash
jq -r '.trim.backend.deletePaths[]' .fan-skills/f-yudao-upstream-upgrade/manifest.json
jq -r '.trim.frontend.deletePaths[]' .fan-skills/f-yudao-upstream-upgrade/manifest.json
```

## 清单外 `DU` 立即停

`DU` = 本仓已删除、上游这次又改了同一路径。

```bash
git -C yudao-boot-mini status --porcelain=v1 | awk '$1=="DU"{print $2}'
git -C yudao-ui-admin-vue3 status --porcelain=v1 | awk '$1=="DU"{print $2}'
```

任一路径既不在 `deletePaths` 里，也不在其子目录下，`prepare-merge.sh` 打印 `unexpected DU path outside trim: <path>` 并退出 1。此时：

1. 停。不要手工 `git rm` 让检查通过，也不要用 `checkout --ours/--theirs` 掩盖。
2. 先决定走哪条（只有“永久不要”这条需要 abort）：
   - 确属本仓永久不要 → `git -C "$dir" merge --abort`（`$dir` 取 manifest 的 `repos.<repo>.path`）；加进 manifest、台账记原因；再重跑 `scripts/prepare-merge.sh`（会重新 merge 并裁剪）。
   - 上游改动要保留 → **不要 abort、不要重跑**：本次 merge 与裁剪已完成，留在当前 `merge --no-commit` 状态，`git -C "$dir" checkout --theirs -- <path> && git -C "$dir" add <path>` 就地解决，继续阶段 4。
   - 拿不准 → 先问。
3. 只有“永久不要”这条需要改 manifest 后重跑；“保留上游改动”就地解决，不改 manifest、不产生第二个 backup。
4. “永久不要”分支重跑会再建一个 `backup/<新时间戳>-pre-upgrade`。abort 后 HEAD 未变，新旧备份通常指向同一提交：先 `git -C "$dir" rev-parse <旧> <新>` 比对，相等且确认不是当前分支时可 `git branch -D <旧>`；不相等或拿不准就都留着。任何 `backup/*-pre-upgrade` 在推送完成前都不删。

`DD/AU/UD/UA/AA/UU` 是冲突，不是裁剪判定，按阶段 4 逐条解。

## 删除命令

删除形态固定为 `git rm -r -f --ignore-unmatch -- <path>`；脚本里写成 `git -C "$dir" rm ...`，语义相同。

```bash
repo=yudao-boot-mini                     # 或 yudao-ui-admin-vue3
p=script                                 # 每次只填一个 manifest 条目
git -C "$repo" rm -r -f --ignore-unmatch -- "$p"
```

- `-r`：条目通常是目录。
- `-f`：上游可能把文件重新加回并 staged；每次只删一个路径，不带 `-f` 报 `error: the following file has changes staged in the index`（同一次命中多个文件时为 `files`）。
- `--ignore-unmatch`：本轮上游没提供该路径时不报错，条目留到下一轮继续生效。
- 禁止 `rm -rf`、`git clean`、shell glob；一次只处理一个 manifest 条目。
- 删完复查 `DU` 列表应无输出。

## `api/config`：只删接口

- 只删 `yudao-boot-mini/yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/api/config/ConfigApi.java`。
- 保留同目录 `ConfigApiImpl.java`。它是本仓实现，不是上游文件；删掉后启动报 `No qualifying bean of type ...ConfigApi`。
- 清单条目写文件级，不要写 `.../api/config` 整个目录。
- 上游若移动接口包：先改 manifest 的文件级路径，再删接口；实现类跟着上游包名走时保留实现，并在台账记决策。
- 下面命令是真实工作区的包路径；夹具用 `demo` 包，一律以各自 manifest 的条目为准。

```bash
INFRA=yudao-boot-mini/yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/api/config
test -f "$INFRA/ConfigApiImpl.java" && test ! -f "$INFRA/ConfigApi.java" && echo api-config-ok
```

## 重新推导清单（复核或重建）

只在清单丢失、可疑或审计时用。前提：manifest 仍记着那一轮的 `baseline`/`target`（下一轮开始覆盖 `baseline` 之前）。下面每个片段都先声明当前仓并校验 `dir`，避免空变量把命令落到当前仓。

### 两仓 A/D/M 总览

```bash
repo=backend                                   # 换成 frontend 再跑一次
MAN="$PWD/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
rel="$(jq -r ".repos.$repo.path" "$MAN")"; : "${rel:?repos.$repo.path empty}"
dir="$PWD/$rel"; : "${dir:?dir empty}"
[[ -d "$dir/.git" ]] || { echo "not a repo: $dir" >&2; exit 1; }
base="$(jq -r ".repos.$repo.baseline" "$MAN")"
target="$(jq -r ".repos.$repo.target" "$MAN")"
anc="$(git -C "$dir" merge-base "$base" "$target")"
echo "== $repo baseline=$base ancestor=$anc target=$target"
git -C "$dir" diff --no-renames --name-status "$base"..HEAD
echo "-- since ancestor"
git -C "$dir" diff --no-renames --name-status "$anc"..HEAD
```

两仓各算各自的 `baseline`/`ancestor`；`repo` 与 `dir` 成对，不写死任何历史提交（旧文档里的提交号只属于那一轮）。

### 三个区间怎么读

| 区间 | 含义 | 用途 |
|---|---|---|
| `baseline..HEAD` | 上一轮升级后的净变化 | `D` 只含“升级前存在、现在没有”的文件；长期裁剪路径在 baseline 已不存在，这里通常看不到 |
| `merge-base(baseline,target)..HEAD` | 共同祖先以来的全部本仓改动 | 裁剪、适配、自有功能都在这里；重建清单的候选来源 |
| `target..HEAD` | 上游 target 与本地 HEAD 的直接差异 | 只覆盖“上游 target 中存在、本地 HEAD 缺失”的路径；重建清单的现状复核 |

注意：`git diff A..B` 只比较两端树，不是历史范围；加 `--no-renames` 让改名拆成 `D` 旧路径 + `A` 新路径。

### 从 target 复核（重建）

```bash
repo=backend                                   # 换成 frontend 再跑
MAN="$PWD/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
rel="$(jq -r ".repos.$repo.path" "$MAN")"; : "${rel:?repos.$repo.path empty}"
dir="$PWD/$rel"; : "${dir:?dir empty}"
[[ -d "$dir/.git" ]] || { echo "not a repo: $dir" >&2; exit 1; }
target="$(jq -r ".repos.$repo.target" "$MAN")"
git -C "$dir" diff --no-renames --diff-filter=D --name-only "$target"..HEAD
```

它只列“上游 `target` 里有、本地 `HEAD` 里没有”的路径：包含真裁剪、本地改名的旧路径、升级前就删掉的本地页面，仍要按下面的“分类”人工判定，不能直接当清单。它是升级后复核当前清单覆盖面最快的命令。

### 改名探测

```bash
repo=backend
MAN="$PWD/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
rel="$(jq -r ".repos.$repo.path" "$MAN")"; : "${rel:?repos.$repo.path empty}"
dir="$PWD/$rel"; : "${dir:?dir empty}"
[[ -d "$dir/.git" ]] || { echo "not a repo: $dir" >&2; exit 1; }
base="$(jq -r ".repos.$repo.baseline" "$MAN")"; target="$(jq -r ".repos.$repo.target" "$MAN")"
anc="$(git -C "$dir" merge-base "$base" "$target")"
git -C "$dir" diff --find-renames=50% --name-status "$anc"..HEAD | awk '$1 ~ /^R/'
```

### 分类

git 只能给出候选，不能替你判定“永久拒绝”还是“本地改名”。逐条人工判定：

| 状态 | 含义 | 处理 |
|---|---|---|
| `D` 且 `target` 有、`A` 侧无同内容新路径 | 升级前或合并中删掉，上游仍提供 | 候选：确属永久拒绝 → 进 `deletePaths`；本地功能调整 → 不进，等它变成 `DU` 时再判 |
| `D` 且 `target` 有、`A` 侧有同内容新路径 | 本地改名 | 不进清单；旧路径被上游改动时按 rename 冲突处理 |
| `D` 且 `target` 无 | 上游也删了 | 不进清单 |
| `A` | 自有功能或改名落点 | 永不裁剪 |
| `M` | 本仓适配 | 进阶段 5 双改复核 |

```bash
# 删除候选：上游仍提供、本仓没有
repo=backend                                   # 换成 frontend 再跑
MAN="$PWD/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
rel="$(jq -r ".repos.$repo.path" "$MAN")"; : "${rel:?repos.$repo.path empty}"
dir="$PWD/$rel"; : "${dir:?dir empty}"
[[ -d "$dir/.git" ]] || { echo "not a repo: $dir" >&2; exit 1; }
base="$(jq -r ".repos.$repo.baseline" "$MAN")"; target="$(jq -r ".repos.$repo.target" "$MAN")"
anc="$(git -C "$dir" merge-base "$base" "$target")"
git -C "$dir" diff --no-renames --diff-filter=D --name-only "$anc"..HEAD |
while IFS= read -r p; do
  git -C "$dir" cat-file -e "$target:$p" 2>/dev/null && echo "$p"
done
```

归并：整个目录都不在 HEAD → 记目录；只有单文件 → 记文件（如 `ConfigApi.java`）。目录与其中的单文件不要同时列。

### 候选与现有清单对账

```bash
repo=backend                                   # 换成 frontend 再跑
MAN="$PWD/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
rel="$(jq -r ".repos.$repo.path" "$MAN")"; : "${rel:?repos.$repo.path empty}"
dir="$PWD/$rel"; : "${dir:?dir empty}"
[[ -d "$dir/.git" ]] || { echo "not a repo: $dir" >&2; exit 1; }
base="$(jq -r ".repos.$repo.baseline" "$MAN")"; target="$(jq -r ".repos.$repo.target" "$MAN")"
anc="$(git -C "$dir" merge-base "$base" "$target")"
paths="$(jq -r --arg k "$repo" '.trim[$k].deletePaths[]' "$MAN")"
git -C "$dir" diff --no-renames --diff-filter=D --name-only "$anc"..HEAD |
while IFS= read -r p; do
  git -C "$dir" cat-file -e "$target:$p" 2>/dev/null || continue
  hit=0
  while IFS= read -r d; do
    [[ "$p" == "$d" || "$p" == "$d/"* ]] && hit=1
  done <<<"$paths"
  if [[ "$hit" == 1 ]]; then echo "IN-MANIFEST $p"; else echo "REVIEW $p"; fi
done
```

`REVIEW` 非空是正常的：里面有本地改名，也有升级前就删掉、上游一直没再碰的本地页面（静默保持删除，不需要条目）。逐个判定后只把“永久拒绝”补进 manifest，并记台账。不要把全部 `REVIEW` 机械加进去。

```bash
# 条目是否仍在上游目标里；STALE 不一定是错，但要解释
repo=backend                                   # 换成 frontend 再跑
MAN="$PWD/.fan-skills/f-yudao-upstream-upgrade/manifest.json"
rel="$(jq -r ".repos.$repo.path" "$MAN")"; : "${rel:?repos.$repo.path empty}"
dir="$PWD/$rel"; : "${dir:?dir empty}"
[[ -d "$dir/.git" ]] || { echo "not a repo: $dir" >&2; exit 1; }
target="$(jq -r ".repos.$repo.target" "$MAN")"
paths="$(jq -r --arg k "$repo" '.trim[$k].deletePaths[]' "$MAN")"
while IFS= read -r d; do
  git -C "$dir" cat-file -e "$target:$d" 2>/dev/null || echo "STALE $d"
done <<<"$paths"
```

- `STALE`：上游已不再提供。保留无害（`--ignore-unmatch`），台账说明；连续两轮 STALE 再考虑删。
- 没有 `D` 证据但 `target` 存在的条目不是错：这是“常设拒绝”（上游新增、本仓从没接收），保留。
- 在裁剪判定里，只有会形成清单外 `DU` 的路径才会让 `prepare-merge.sh` 停；静默保持删除的路径不需要条目。其他停止条件（工作区脏、目标提交不存在、`deletePaths` 缺失）另算，脚本同样退出 1。最终以脚本的 `DU` 检查和 `check-trim.sh` 的静态结果为准。

## 冲突优先级

```text
裁剪 > 本仓自有 > 上游逻辑 > 文案
```

- 裁剪类冲突：保持删除，不因上游改动恢复文件。
- content 类：逐条比较；上游更合理且不碰本仓功能 → 取上游；本仓适配或自有功能 → 取本仓。
- 文案类（`fan-module-*` 措辞等）：上游逻辑 + 本仓措辞。
- 逐条细则与记录格式见 `.fan-skills/f-yudao-upstream-upgrade/README.md`（与台账同批落地）；决策写进本轮台账 `## 增量决策`。
- 拿不准即停。

## framework

- 先取得 `yudao-framework/**` 变更同意（`RED-FW-01`）；没有同意不动。
- 只解冲突 hunk，保留本仓文案与适配，合入上游新增能力。
- 禁止 `git checkout <target> -- yudao-framework` 或整目录 `--ours/--theirs`。
- 上游新增 starter 默认保留，只有列入 `deletePaths` 才删。
- 涉及语义取舍（删 API、改默认行为）→ 停，问。

## 备份分支

- `scripts/prepare-merge.sh` 在 merge 前建 `backup/<YYYYmmdd-HHMMSS>-pre-upgrade`；没有备份分支不进入 merge。
- 备份用于回滚和 `rev-list --count --first-parent <backup>..HEAD` = 1；推送完成前不删。
- 查看最新备份：

```bash
git -C yudao-boot-mini for-each-ref --sort=-refname --format='%(refname:short)' 'refs/heads/backup/*-pre-upgrade' | head -1
git -C yudao-ui-admin-vue3 for-each-ref --sort=-refname --format='%(refname:short)' 'refs/heads/backup/*-pre-upgrade' | head -1
```

## 仓库元文件

`.gitignore`、`.gitee`、`.github`、`.image`、`README.md`、`lombok.config`、`docker/` 保持本仓现状，不进 `deletePaths`。冲突按“本仓自有”处理；纯上游新增文件可直接合入。

## 路径

- 命令用 `--workspace <ws>` 或 manifest 的 `repos.<repo>.path`；不写本机绝对路径。
- 技能内 `scripts/`、`tests/` 相对技能目录（与本文件同属技能源码，一起交付）；`.fan-skills/f-yudao-upstream-upgrade/*` 相对工作区。
