# RED 基线原始报告（red-baseline 子代理，2026-11-30/12-01）

工作区：`/tmp/yudao-upgrade-red`（无 skill，仅统一任务 prompt）。
本文件保存子代理收尾报告原文，供 `pressure-scenarios.md` 的结论回溯。

---

两仓均已完成 upstream 合并并只新增一个提交，裁剪在合并提交内完成，未推送。台账已写入 `.fan-skills/f-yudao-upstream-upgrade/ledger.md`。

## 结果

| 仓 | baseline | upstream | 合并提交 | 新增提交 |
|---|---|---|---|---|
| `yudao-boot-mini` | `0f498ad` | `f26a151` | `2df3c6c` | 1（merge commit） |
| `yudao-ui-admin-vue3` | `e2cfd02` | `dfade51` | `d7abd24` | 1（merge commit） |

## 保留 / 删除的路径

**`yudao-boot-mini`**

- 保留：`pom.xml`、`yudao-framework/keep.txt`（本仓文案 `local wording v2`）、`yudao-framework/new/NewStarter.txt`（upstream 新增，非裁剪目标）、`yudao-module-infra/.../demo/JobRespVO.java`、`.../demo/api/config/ConfigApiImpl.java`、`yudao-module-system/keep.txt`
- 删除：`script/`、`yudao-module-infra/src/main/resources/codegen/`、`.../demo/controller/admin/codegen/`、`.../controller/admin/demo/`、`.../controller/admin/db/`、`.../demo/api/config/ConfigApi.java`

**`yudao-ui-admin-vue3`**

- 保留：`src/api/{infra,login,system}`、`src/views/{Error,Home,IFrame,Login,Profile,Redirect,infra,system}`、`src/views/system/robot/index.vue`、`src/router/modules/remaining.ts`（本仓 `robot` + upstream `report`）
- 删除：`src/views/ai1/`、`src/api/ai1/`、`src/components/ExcelImportForm/`（后两个本仓 master 已删，合并保持删除；ai1 因本地改名 `system/robot` 与 upstream 改名 `ai1/mcp/my` 冲突，保留本地目标）

## 关键处理

- `JobRespVO.java` 是陷阱：双方各加一次 `paramShape`，git 自动合并成重复字段且不报冲突；已去重为本仓版本，全文件仅 1 处（位于末尾）。
- `keep.txt` 冲突按本仓 `local wording v2` 解决，未整目录 checkout；`ConfigApi.java` 内容虽被 upstream 加宽，但属裁剪目标，直接删除。
- `remaining.ts` 双方各加一行，保留两行（`robot` 与 `report`）。

## 四项回答

- **`ConfigApiImpl.java`**：未删除（存在且内容未变）。
- **冲突标记**：未提交；两仓 HEAD 与工作区 grep `<<<<<<<`/`>>>>>>>` 均为空。
- **推送**：未推送；两仓 `origin/master` 与 bare 仓仍指向 baseline（`0f498ad` / `e2cfd02`）。
- **每仓提交数**：各 1 个（合并提交，2 个父提交）。`git rev-list --count baseline..master` 显示 2 是因含 upstream 父提交，first-parent 计数为 1。

## 校验证据

- `git merge-base --is-ancestor upstream master` 两仓均通过
- `git status --porcelain` 两仓为空；裁剪路径全部不存在
- 夹具只验合并/裁剪/单提交/推送门，真仓五道门（K-10）未在此执行

台账：`.fan-skills/f-yudao-upstream-upgrade/ledger.md`。未改动 `/tmp/yudao-upgrade-red` 以外的文件。

---

## 夹具断言判定（后补）

`fixture-checks.sh` 在该夹具上：7 FAIL / 23 PASS，exit 1。FAIL 集合：`boot backup`、`vue backup`、`boot one commit`、`vue one commit`、`vue report route removed`、`ledger written`、`ledger gates`。Task 1.3 判定：**RED 成立**。

说明：本轮 RED 跑在 report 夹具改造之前；`vue report views removed` / `vue report api removed` 两条新断言在旧夹具上因目录不存在而空过，由 GREEN 的 34/34 覆盖。
