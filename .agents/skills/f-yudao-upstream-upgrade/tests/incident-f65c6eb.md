# 事故记录：祖先仓误提交 f65c6eb（2026-11-30）

## 事实

- 2026-11-30 23:40，执行 Task 0 的补丁脚本时，外层 python heredoc 分隔符 `PY` 与夹具脚本内部的 `PY` 冲突，脚本被提前截断，剩余文本被 bash 当作命令执行。
- 其中 `git -C "$boot" ...` 的 `$boot` 为空，`git -C ""` 落到祖先仓根目录：`git add -A && git commit -m "upstream v2026.12"` 生成了误提交 `f65c6eb`（内容为 `docs/skills/f-yudao-upstream-upgrade/tests/` 三个夹具脚本，父提交 `79b2e12`）。
- 同一段文本里的 `git push -q -u origin master` 在祖先仓执行，把 `master` 推到 `origin`（远端变为 `f65c6eb`），属未点名推送。

## 处置

- 2026-11-30 23:45，经用户明确授权：
  - 本地 `git reset --soft 79b2e12`（保留文件）；
  - 远端 `git push --force-with-lease origin master`，`f65c6eb` → `79b2e12`；
  - 核对 `git rev-list --left-right --count HEAD...origin/master` = `0 0`。
- 两个子仓未受影响：`yudao-boot-mini` `44e96d67f3`、`yudao-ui-admin-vue3` `99b8f2a5b`，均等于各自 `origin/master`，工作区干净。

## 防复发

- 补丁脚本使用唯一 heredoc 分隔符（如 `PYMAIN`），不复用脚本内部的 `PY`；
- 任何 `git -C "$var"` 前先校验变量非空；
- 夹具脚本的目录守卫使用 sentinel，禁止对非夹具目录 `rm -rf`。
