# Eclipse JDT 格式化契约

Java 格式化只走本 skill 的脚本：`scripts/format-changed.sh` 写回，`scripts/check-changed.sh` 只读检查。引擎是 Eclipse JDT + impsort，IDE 只用于查看，规则以本 skill 的 profile 为准。

本文的 `scripts/…`、`references/…` 均相对**已安装的 skill 根**（如 `~/.agents/skills/f-boot-workflow/`；`DEFAULT_ROOTS` 与 `FAN_BASE_WORKFLOW_ROOT` 见 `scripts/resolve-skill-root.sh`）。`format-changed.sh`、`check-changed.sh` 在**工作区内任意子目录**执行：

```bash
bash ~/.agents/skills/f-boot-workflow/scripts/format-changed.sh
bash ~/.agents/skills/f-boot-workflow/scripts/check-changed.sh
```

两者按 D13 从 cwd 向上找 `.fan-skills/f-boot/profile.yaml`，所以 cwd 要在工作区内；`scripts/lib/format/selftest.sh` 自带临时工作区，与 cwd 无关。

cwd 在 `<工作区>/.tmp/.worktree/<slug>/` 内时（含 slug 根与 `ancestor/`），两个脚本只处理该 slug 下的检出，逐个跑：`ancestor/`、`<backendRoot>/`、`<frontendRoot>/`、`*-test`。这保证从 `ancestor/` 提交文档时，子仓的改动也会被检查到，不会因为祖先仓没有 Java 改动就报 `check-ok`。cwd 不在任务检出内时，仍按主检出选一个 Java 仓。

## 引擎与版本

| 组件 | 坐标 | 版本 |
|---|---|---|
| Eclipse JDT 核心 | `org.eclipse.jdt:org.eclipse.jdt.core` | `3.41.0` |
| impsort | `net.revelc.code:impsort-maven-plugin` | `1.13.0` |
| Java 解析器 | `com.github.javaparser:javaparser-core` | `3.28.1` |

- 格式化通过 `ToolFactory.createCodeFormatter(options, ToolFactory.M_FORMAT_EXISTING)` 调 JDT，输出按 `\n` 换行。
- impsort 用 `LanguageLevel.JAVA_25` 解析 import。
- jar 清单在 `references/jdt-jars.sha256`（11 行）、`references/impsort-jars.sha256`（2 行），四列以 TAB 分隔：`GAV<TAB>文件名<TAB>SHA256<TAB>URL`。
- jar **不进**内容库。`scripts/lib/ensure-eclipse.sh`、`scripts/lib/ensure-impsort.sh` 逐行下载并强制 SHA，stdout 输出冒号分隔的绝对路径。

## 缓存、SHA 与离线

| 项 | 默认位置 |
|---|---|
| JDT jar 缓存 | `~/.cache/fan-base/eclipse-jdt/3.41.0/` |
| impsort jar 缓存 | `~/.cache/fan-base/impsort/1.13.0/` |
| 驱动编译缓存 | `~/.cache/fan-base/format-driver/<源码 SHA256>/` |

- `FAN_BASE_CACHE_ROOT` 覆盖缓存根（上面两处 jar 缓存跟着换根）。
- `FAN_BASE_FORMATTER_DIR` 覆盖驱动编译缓存的基目录；目录名是 `lib/format/*.java` 串联后的 SHA256 加 `javac -version`，两者任一变化都会重新编译。编译先写 `.tmp.$$` 临时目录，成功后再原子替换，并以 `.ok` 标记判定已编译，避免中断留下半成品缓存。
- `ensure-*.sh` 的清单缺失或 `shasum` 不可用时 exit 2（不再以 1 或 127 静默/误导失败）。
- `FAN_BASE_OFFLINE=1` 时不下载；缺缓存退出 2，并打印缺失的 jar 与缓存根（`offline: missing <文件名> in <缓存根>`）。联网重下时 SHA 不符退出 2，打印期望值、实际值与 URL；离线且缓存里文件 SHA 不符按缺失报（同样 `offline: missing <文件名> in <缓存根>`）。

## profile

- 唯一规则来源：`references/eclipse-formatter-profile.xml`，Eclipse 原生 profile XML，399 个 `setting`，值全部显式写入，不依赖引擎默认值。
- 必填键：`lineSplit`、`tabulation.char`、`tabulation.size`、`indentation.size`、`alignment_for_parameters_in_method_declaration`；缺任一键即失败。
- `FormatDriver --dump-defaults` 导出 3.41.0 的默认值，用于校正 profile。
- 3.41.0 没有 `binary_operator` 聚合键，二元运算符空格用 additive / assignment / bitwise / logical / multiplicative 五组 `insert_space_before_*_operator`、`insert_space_after_*_operator` 分别钉死。

## 三档语义

档由 git 状态与 `yudao/master` 决定，驱动 mode 与之对应：

| 档 | 条件 | 处理 | 驱动 mode |
|---|---|---|---|
| A 新增 | 未跟踪，或 `git diff HEAD -M --name-status --diff-filter=ACMR` 里状态为 A / C（copy） | JDT 全量 + impsort 全段（`removeUnused=true`） | `new` |
| B 已入库、本仓新写 | 已跟踪，`yudao/master` 无同路径（rename 用旧路径判定） | JDT 区间 + impsort 全段（`removeUnused=false`） | `modified` |
| C 上游 | 已跟踪，且 `yudao/master` 有同路径**或该 ref 缺失** | JDT 区间；import 保持原序 | `upstream` |

- `yudao/master` 缺失时没有 B 档：已跟踪文件按 C，未跟踪文件按 A。rename 用旧路径判档与取 `HEAD` 版本。
- 仓库选择是两级的：当前仓有 `yudao/master` 用当前仓，否则用 `paths.backendRoot`；两边都没有 ref 时也**不退回祖先仓**，避免误格式化工作区外的项目。
- 区间由 `git -c core.quotePath=false diff HEAD -M -U0 --no-color` 得到，`scripts/lib/hunks.py` 输出 `a:b,c:d`；驱动参数 `--ranges a:b,c:d` 是**新文件行号、1-based、闭区间**。JDT AST 把区间扩到改动行所在的**语句**（`AstRanges`，排除 `Block`、方法、初始化块），合并后单段超过 4000 字符的整段跳过。`core.quotePath=false` 保证非 ASCII/空格路径不被转义，`--no-color` 保证 `color.diff=always` 下仍能解析 hunk。
- 格式化后只保留完全落在区间内的子编辑（`EditFilter`），区间外的文本不动。
- 写回成功输出 `<文件>\t<mode>\tchanged`；格式化后没有改动输出 `<文件>\t<mode>\tno-change`；C 档没有改动行输出 `skip: no changed lines <文件>`，改动行不在语句内（字段、注解、`package`/`import` 等）输出 `skip: not a statement <文件>`；符号链接输出 `skip: symlink <文件>`；超过 4000 字符的区间输出 `skip: range too large <文件>`。`--dry-run` 只报 `changed`、`--stdout` 打印结果，两者都不写回。成功收尾打印 `format-ok`。

## import 规则

- 三组，组间各一个空行：`others` / 空行 / `java`（含 `javax`）/ 空行 / `static`。
- A 档 `removeUnused=true`，同时保留 `import java.util.*;` 这类通配 import 与被 `{@link}` 引用的 import；B/C 档 `removeUnused=false`（module import 例外，见「已知局限」），不删任何 import。
- 不展开、不合并已存在的通配 import。

## 退出码与消息

| 脚本 | 退出码 |
|---|---|
| `scripts/format-changed.sh` | 0 完成（含 `no-change`、没有待处理文件）；2 格式化失败（解析、写回）或环境失败（`paths.backendRoot` 缺失、无 git 仓、profile 缺失、jar 缺失且禁网、驱动编译失败） |
| `scripts/check-changed.sh` | 0 通过；1 有违规；2 环境错误（`paths.backendRoot` 缺失、驱动编译失败） |

失败输出统一为 `<文件>\treason=parse|write\t<detail>`：`parse` 表示读取/解析/格式化失败，`write` 表示写回失败（detail 为异常类名+消息，不拿临时文件名充当 detail），两者都退出 2。

`check` 的消息格式为 `file:line:rule: message`，文件级问题省略行号写成 `file::rule`。rule 集合：`eof-newline`、`blank-lines`、`crlf`、`tab`、`trailing-space`、`utf8`、`import-sort`、`import-duplicate`、`import-wildcard`、`import-removed`、`import-reordered`。驱动返回 2 时 `check-changed.sh` 直接 exit 2（环境错误），不再映射成 `import-check` 违规；old-dir 创建/校验失败同样 exit 2。

## golden 与一致性

- golden 在 `scripts/lib/format/fixtures/golden/`。A、adjacent、java25、javadoc、multi-good、staged 的 new 档 golden 由 IDEA `2025.2.2`（`IU-252.26199.169`，Ultimate）默认 scheme 生成；B/C/rename 的 golden 是范围模式期望输出，故意保留 hunk 外的非 canonical sentinel，D/E 的 golden 故意保留历史 tab，不要用全量格式化重新生成。示例按 macOS 安装位置，其他系统改 `IDEA_HOME`：

  ```bash
  IDEA_HOME="/Applications/IntelliJ IDEA.app"   # 示例值，按本机安装位置改
  timeout 180 env JAVA_TOOL_OPTIONS='-Didea.config.path=/tmp/idea-cli/config -Didea.system.path=/tmp/idea-cli/system -Didea.log.path=/tmp/idea-cli/log' \
    "$IDEA_HOME/Contents/MacOS/idea" format -allowDefaults -r /tmp/idea-inputs
  ```

  重新生成 new 档 golden 时，把 `fixtures/A.java`、`fixtures/adjacent.java`、`fixtures/java25.java`、`fixtures/javadoc.java`、`fixtures/multi-good.java`、`fixtures/staged.java` 拷进 `/tmp/idea-inputs`；`format -r` 是原地写回，执行后从该目录读输出。`-allowDefaults` 表示 IDEA 工厂默认（Default）scheme。A 档 golden 生成后补 impsort（`removeUnused=true`）；B/C/rename/D/E 的期望输出按范围模式维护。
- 自测：`bash ~/.agents/skills/f-boot-workflow/scripts/lib/format/selftest.sh`，165 条断言全部 `PASS`，退出 0。首次运行需要网络下载 jar 或预置缓存。

## 已知局限

- 超长行折不折、javadoc 标签前空行这两类与 IDEA 无法完全配置对齐，用 golden 固化；其余默认值以 `--dump-defaults` + profile 显式钉死。
- 不做全仓基线，只随改动收敛。
- 字段、注解、`package`/`import` 行等不在语句内的改动会跳过，不格式化；C 档打印 `skip: not a statement <文件>`，与纯删除等「无改动行」的 `skip: no changed lines <文件>` 区分。
- 符号链接：三个写回 mode（`new`/`modified`/`upstream`）打印 `skip: symlink <文件>` 并跳过，不会把链接替换成普通文件；`check` 只读，不跳过符号链接。
- 超过 4000 字符的区间输出 `skip: range too large <文件>`，与「不在语句内」的 `skip: not a statement <文件>` 区分。
- 带 BOM 的 Java 文件：`new` 与已跟踪档都报 `ast parse error ... Invalid Character` / exit 2，属已知限制（不做代码修复）。
- module import（如 `import module java.base;`）不是目标：JDT 单独跑（上游档 `--mode upstream`）会原样保留；真正动手的是 impsort——A 档 `removeUnused=true` 整条删除，B 档 `removeUnused=false` 改写成 `import java.base;`（语义已坏但不报错），C 档完全不碰 import。遇到时用上游档（C），或在提交说明里标注。
- 注解里的数组（如 `@SuppressWarnings({"a", "b"})`）只在 new 档受 `golden/arrayinit.java` 保护；B/C 档的改动行若落在注解上会被当成非语句跳过，注解数组间距仍需人工保持。
- 不管 IDE 侧格式化：脚本是唯一权威。
