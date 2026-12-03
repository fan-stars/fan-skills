# 踩坑

## 过早 commit

阶段 3 必须 `merge --no-commit`。若已 commit，`diff --cached` 双改复核失效。应 abort/reset 到 backup 重来，或确认仍处于可复核状态后再继续。

## lease 漂移

阶段 0 记录的远端 tip 在推送前必须再 `fetch` 比对。漂移 → 停，不 `--force` 盲推。

## 端口占用

同机常有 demo 线占用默认端口。smoke/UI/runtime **一律**用环境变量配端口与 `BASE_URL`，不要写死并提交口令。

## 误用 upstream 技能

`f-yudao-upstream-upgrade` 会裁剪 codegen；MCP 线要保留。认准本技能与 `release/mcp/master`。

## framework 未授权

无本轮 `RED-FW-01` 同意不得改 `yudao-framework/**`。冲突拿不准就停。

## 整目录覆盖 codegen

`checkout` 上游白名单后必须合成；vue 保留 SearchForm/操作区/colWidth；默认不恢复 doc-alert。

## worktree 的 `.git` 是文件

子仓若是 `git worktree`，`.git` 为文件不是目录。预检/备份用 `git rev-parse --is-inside-work-tree`，不要 `test -d .git`。

## 预检 revision 看 tip 不是 baseline

`version`/V 对齐的是 **`origin/master` tip** 的 `<revision>`。合并前工作树仍是旧版，拿 HEAD pom 比对会假失败。

## MCP 模块跟 master 依赖改名

合入后 `yudao-module-mcp` 常不冲突但仍要改：

- `spring-ai-starter-mcp-server-webmvc` 的 groupId 跟 BOM（现为 `cn.iocoder.spring-ai`）
- Excel 注解包跟系统模块（现为 `org.apache.fesod.sheet.annotation`）

只解 `yudao-dependencies` 冲突不够；中间门 compile 前扫一遍 MCP 独有源码的过期 import。

## 模板整批覆盖（b17f6389cb）

`b17f6389cb` 把 83 个 `.vm` 整份换成上游逐字副本（实测：83 个与 `db3358e8ff` 的 md5 完全一致，仅 `vue3/views/index.vue.vm` 被漏改），同时保留 `CodegenEngine` 的 MCP 绑定。`mvn compile` 全绿，因为 Velocity 模板不参与 Java 编译。结果：`businessNamePackage` 33→0、`*.vm` 内 `exportEnable` 出现数 63→4、`baseDOSimpleName` 只剩引擎侧 2 处（只写不读）。

补充：上游 `db3358e8ff` 的 `*.vm` 里 `exportEnable` 出现数为 0。上游把「是否生成导出」从模板整体移除了。所以「取上游以减少 diff」这条经验对 `I-04` 是反作用。

教训三条：

1. `baseDOSimpleName=2` 这种非零计数会骗过「存在性」检查，必须查成对（写入方与读方）。
2. 判「哪个是上游增量」不能看 `mcpBase..yudaoTip` 的 diff。上游 tip 可能已是 mcpBase 的祖先。
3. 判据必须能在一正一反两个 ref 上分别给出 PASSED / FAILED，否则门禁是装饰。

## vue `ts:check` 缺 auto-imports

`src/types/auto-imports.d.ts` / `auto-components.d.ts` 由 Vite serve 生成、通常不入库。干净 worktree 先有这两份（本机曾 `pnpm dev` 或从可复现环境拷入）再跑 `pnpm ts:check`。

## codegen 技能只改内容库

`f-base-codegen-mcp` 的改动先落在 `fan-skills` 内容库，再用 `f-skills-catalog` 的 `sync.py` 渲染到 `~/.agents`、`~/.cursor`。直接改安装目录会被下一次 sync 覆盖，也不进内容库的 git。

## 本技能两份安装目录都要改

升级技能不在 git 里：`~/.agents/skills/f-yudao-mcp-upgrade` 是 SSOT，改完逐份 `cp` 到 `~/.cursor/skills/f-yudao-mcp-upgrade` 的同名路径，并用 `diff -q` 确认字节一致。只改一份，另一份运行的就是旧门禁。

## grep 只数文件

`need_count` 数的是 `rg -l` / `git grep -l` 命中的文件数，不证明同一文件里的每个分支都改了。I-11…I-14 与前面的计数项一样，新增或删除分支必须人工复核；非零计数会骗过「存在性」检查。

## 技能树不写套件目录名

技能树（含 `codegen.md`、`gates.md`）不写工作区项目专有套件目录名，统一写「工作区套件」。`tests/fixture-checks.sh` 会扫该禁词，写进去夹具直接 FAIL。
