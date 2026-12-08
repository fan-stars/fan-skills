# google-java-format 契约

无 IDEA 时，用固定版本的 google-java-format 做兜底。它和 IDEA 的输出不一致，不能当成逐字节相同。精确格式化仍在 IDE 里手动完成。

## 钉死版本与校验

| 项 | 值 |
|---|---|
| 版本 | `1.28.0` |
| Maven 坐标 | `com.google.googlejavaformat:google-java-format:1.28.0` |
| 构件名 | `google-java-format-1.28.0-all-deps.jar` |
| SHA-256 | `32342e7c1b4600f80df3471da46aee8012d3e1445d5ea1be1fb71289b07cc735` |
| 默认缓存 | `~/.cache/fan-base/gjf/google-java-format-1.28.0-all-deps.jar` |
| 下载 URL | `https://repo1.maven.org/maven2/com/google/googlejavaformat/google-java-format/1.28.0/google-java-format-1.28.0-all-deps.jar` |

jar **不进**内容库。`ensure-gjf.sh`：已有文件则 SHA；不符即停；缺失则按上表 URL 下载到缓存再 SHA。允许预置同路径，或环境变量 `GJF_JAR` 指向本机 jar——**仍强制 SHA**，不符 exit 2。

## IDEA 样式路径

唯一源是本 skill 的 `references/idea-codestyle.xml`。说明形状（可并列常见全局根）：

- `~/.agents/skills/f-fan-base-workflow/references/idea-codestyle.xml`
- `~/.cursor/skills/f-fan-base-workflow/references/idea-codestyle.xml`
- `~/.codex/skills/f-fan-base-workflow/references/idea-codestyle.xml`

禁止把 `/` 开头的本机绝对路径写入仓库文档。

## 与 IDEA 的已知差异

链式调用逐个换行、record 空体、text block 缩进、数组初始化花括号前的空格、try-with-resources 的换行。GJF 没有列宽或这些换行策略的参数。

## 平台

只提供 macOS/Linux 的 `.sh`。Windows 的 `.ps1` / `.cmd` 不在本 skill 交付。
