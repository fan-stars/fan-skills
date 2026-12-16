# 格式化驱动 fixtures

这些文件是 `selftest.sh` 的输入模板，不是可直接 `javac fixtures/*.java` 的源码树。

## 命名约定

| 名字 | 含义 |
| --- | --- |
| `X.base.java` | 临时仓里已提交的基线版本（`git add` + `commit`） |
| `X.java` | 工作区版本（相对基线有改动），由 `selftest.sh` 复制到临时仓 |
| `golden/X.java` | `format-changed.sh` 在对应档位下的期望输出（逐字节比较） |
| `parse-error.java` / `syntax-error.java` | 故意截断/坏语法，用于断言 `reason=parse` 与退出 2 |

`selftest.sh` 的 `seed` 会把模板复制成真实类名（例如 `deletion.base.java` → `Deletion.java`），
所以文件名与 `public class` 名**不要求一致**，也不能直接批量编译。需要单文件校验时，
按 `selftest.sh` 里的 seed 映射复制到 `fixture/` 目录后再 `javac`；`parse-error.java` 永远不可编译。

## golden 的判别力

- A / javadoc / java25 / multi-good 等 new 档 golden 由 IDEA 2025.2.2（`IU-252.26199.169`）
  默认 scheme（`idea format -allowDefaults`）加 impsort 1.13.0 生成。
- B / C / rename 的 golden 保留了一条**改动 hunk 之外**的非 canonical 语句
  （`System.out.println( total );`、`return  total ;`）。范围模式必须原样保留它，
  其中 `arrayinit` 专测数组初始化花括号间距（profile 键 196/234/289），任一键改回 `insert` 会让 `case33` 失败。
  而 `--mode new` 全量格式化会改成 canonical 形式；`selftest.sh` 用这一点证明
  「只格式化改动语句 / 不整文件重排」的断言确实可失败。
- D / E 的 golden 额外保留 hunk 外的历史 tab，用于证明 B/C 档只检查改动行、
  且 `color.diff=always` 下 `--no-color` 仍能取到区间。

## check C 档与无 ref 回归

- `C.reordered.base.java` / `C.reordered.java`：只交换两个已有 import 的顺序，断言
  `--mode check --tier c` 报 `import-reordered`。
- `C.removed.base.java` / `C.removed.java`：删掉一个已有 import，断言报 `import-removed`。
- `C.added.base.java` / `C.added.java`：只新增 import，断言不报（退出 0）。
- `D.base.java` / `D.java` / `golden/D.java`：临时仓**没有** `yudao/master` 时，
  已跟踪文件必须按 upstream 处理；import 段逐字节不变，随后 `check-changed.sh` 应为
  `check-ok`。B 档用例则用「ref 存在但不含该路径」的空 tree commit 构造。

## 其他回归

- `annotation.base.java` / `annotation.java`：只改注解行，断言 `skip: not a statement`（不是
  `skip: no changed lines`）。
- `E.base.java` / `E.java` / `golden/E.java`：B 档 + `color.diff=always`，历史 tab 在改动行之外。
- 非 ASCII/空格路径（`src/中 文/`）、符号链接、只读目录写回失败由 `selftest.sh` 内联构造。

## 仓库选择 / 解析门 / 选项回归

- 工作区根、祖先仓含其它项目、两边都无 `yudao/master`：`selftest.sh` 的 case21 断言只处理
  `repositories.backend.path`，祖先仓里的 `other/Unrelated.java` 不被改动。
- `syntax-error.java`：`new` 档也必须先过 AST 解析门（case22）。
- `--dry-run` / `--stdout`、`>4000` 字符区间、`import-duplicate`、A/B/C 通配 import
  由 case26–case29 内联构造。
