import importlib.util
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SYNC = ROOT / "scripts" / "sync.py"

NINE = [
    "## 版本与优先级",
    "## 工作区与仓库边界",
    "## 项目概览与目录",
    "## 命令与分支",
    "## 检出与提交",
    "## 阅读与协作",
    "## 红线",
    "## 完成标准",
    "## 修订记录",
]


def load_sync():
    spec = importlib.util.spec_from_file_location("workspace_rules_sync", SYNC)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sync(args, stdin=None):
    return subprocess.run(
        ["python3", str(SYNC), *args],
        input=stdin,
        text=True,
        capture_output=True,
    )


def facts_of(text):
    start = text.index("<facts>") + len("<facts>")
    end = text.index("</facts>")
    return text[start:end]


def nine_agents(version="v1.0.0"):
    text = """# AGENTS.md

## 版本与优先级

- 规范版本：__VERSION__
- 优先级：本文件的红线高于各技能。

## 工作区与仓库边界

本工作区承载 ${线名}。
独立 Git 仓：${子仓目录}。只读目录：${只读目录}。

## 项目概览与目录

${项目一句话}
技术栈以仓库为准，此处不抄版本号。
${目录表}

## 命令与分支

| 事项 | 命令 |
|---|---|
| 安装 | 无 |
| 启动 | 无 |
| 测试 | 无 |
| 构建 | 无 |

分支公式：${分支公式}。
测试写在 ${测试所在分支}。
祖先仓 scope：${祖先仓scope}。

## 检出与提交

本工作区只有一个 Git 仓，仓根即工作区根。提交只包含当前会话改过的路径。不用 `git add -A`。未点名不 push。不在仓根建 `.worktrees/`。分支见第 4 节。

## 阅读与协作

| 要做的事 | 读 |
|---|---|
| 判断能不能做 | 本文件红线 |

产物写明已遵循本文件 ${规范版本}。

## 红线

- ${项目红线}

## 完成标准

- 本次改动的相对链接能打开。

## 修订记录

| 版本 | 日期 | 说明 |
|---|---|---|
| ${规范版本} | ${修订日期} | 按模板合并 |
"""
    text = text.replace("__VERSION__", version)
    missing = [title for title in NINE if title not in text]
    if missing:
        raise AssertionError(missing)
    return text


def settle_agents(text):
    table = (
        "| 目录 | 用途 | 可写或只读 |\n"
        "|---|---|---|\n"
        "| docs | 规划与证据 | 可写 |"
    )
    return (
        text.replace("${项目一句话}", "本工作区是 demo 的 Boot 后端与 Vue3 管理端。")
        .replace("${线名}", "demo")
        .replace("${子仓目录}", "无")
        .replace("${只读目录}", "无")
        .replace("${目录表}", table)
        .replace("${分支公式}", "feature/${YYYYMM}/${DD}-${NNN}_${slug}")
        .replace("${测试所在分支}", "feature/${YYYYMM}/${DD}-${NNN}_${slug}-test")
        .replace("${祖先仓scope}", "demo")
        .replace("${规范版本}", "v1.0.0")
        .replace("${修订日期}", "2026-12-21")
        .replace("${项目红线}", "保持本地边界。")
        .replace("| ${额外阅读行} | |", "| 额外 | 无 |")
    )


def wrap(agents, config="无", report="保留未决：骨架"):
    return (
        "<<<AGENTS>>>\n"
        + agents.rstrip("\n")
        + "\n<<<END>>>\n"
        + "<<<CONFIG>>>\n"
        + config.rstrip("\n")
        + "\n<<<END>>>\n"
        + "<<<REPORT>>>\n"
        + report.rstrip("\n")
        + "\n<<<END>>>\n"
    )


class PrepareApplyTest(unittest.TestCase):
    def test_rule_item_quote_roundtrip(self):
        sync = load_sync()
        text = "必须写 'x': ## 标题"
        line = sync.format_item(text, 4)
        self.assertEqual(sync.list_item(line), text)
        self.assertEqual(
            yaml.safe_load("rules:\n  proposal:\n" + line)["rules"]["proposal"][0],
            text,
        )
        self.assertEqual(sync.format_item("纯文本", 4), "    - '纯文本'")
        self.assertEqual(sync.list_item("    - '纯文本'"), "纯文本")
        self.assertEqual(sync.list_item('    - "纯文本"'), "纯文本")

    def test_standalone_copy_help_and_non_boot_prepare_apply(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            standalone = root / "only-skill" / "f-workspace-rules"
            shutil.copytree(ROOT / "scripts", standalone / "scripts")
            shutil.copytree(ROOT / "references", standalone / "references")
            self.assertFalse((standalone.parent / "f-boot-rules").exists())
            script = standalone / "scripts" / "sync.py"

            def standalone_run(args, stdin=None):
                return subprocess.run(
                    ["python3", "-B", str(script), *args],
                    input=stdin,
                    text=True,
                    capture_output=True,
                )

            helped = standalone_run(["--help"])
            self.assertEqual(helped.returncode, 0, helped.stderr + helped.stdout)
            self.assertIn("--scaffold", helped.stdout)
            self.assertNotIn("FileNotFoundError", helped.stderr + helped.stdout)

            workspace = root / "plain-workspace"
            workspace.mkdir()
            prepared = standalone_run(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(prepared.returncode, 0, prepared.stderr + prepared.stdout)
            self.assertNotIn("Traceback", prepared.stderr + prepared.stdout)
            applied = standalone_run(
                ["--apply", "--workspace", str(workspace)],
                stdin=wrap(settle_agents(nine_agents())),
            )
            self.assertEqual(applied.returncode, 0, applied.stderr + applied.stdout)
            self.assertTrue((workspace / "AGENTS.md").is_file())
            self.assertFalse((workspace / "openspec").exists())

    def test_empty_git_directory_does_not_use_ancestor(self):
        with tempfile.TemporaryDirectory() as raw:
            ancestor = Path(raw) / "ancestor-root"
            ancestor.mkdir()
            subprocess.check_call(["git", "init", "-q", str(ancestor)])
            marker = ancestor / "AGENTS.md"
            marker.write_text("ANCESTOR_ONLY_MARKER\n", encoding="utf-8")
            before = marker.read_bytes()
            workspace = ancestor / "workspace-leaf"
            workspace.mkdir()
            (workspace / ".git").mkdir()
            top = subprocess.check_output(
                ["git", "-C", str(workspace), "rev-parse", "--show-toplevel"],
                text=True,
            ).strip()
            self.assertEqual(Path(top).resolve(), ancestor.resolve())
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertEqual(marker.read_bytes(), before)
            self.assertFalse((workspace / "AGENTS.md").exists())
            self.assertNotIn("ANCESTOR_ONLY_MARKER", result.stdout)
            facts = facts_of(result.stdout)
            self.assertIn("workspace-leaf", facts)
            self.assertIn("子仓个数：0", facts)
            self.assertNotIn("RED-CO-03", facts)

    def test_orphan_h3_exits_before_materials(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "orphan-h3"
            workspace.mkdir()
            (workspace / "AGENTS.md").write_text(
                "### 模板来源\n正文甲\n"
                "### 数据库安全边界\n正文乙\n"
                "### 运行与编码期配置\n正文丙\n",
                encoding="utf-8",
            )
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            combined = result.stdout + result.stderr
            self.assertNotIn("由 f-workspace-rules 写出骨架", combined)
            self.assertNotIn("<template>", combined)
            self.assertNotIn("<facts>", combined)
            self.assertIn("模板来源", result.stdout)
            self.assertIn("父标题", result.stdout)
            self.assertNotIn("Traceback", combined)

    def test_no_openspec_dir_skips_config_file(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "no-openspec"
            workspace.mkdir()
            prepared = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(prepared.returncode, 0, prepared.stderr + prepared.stdout)
            self.assertIn("不写 config", facts_of(prepared.stdout))
            self.assertNotIn("## 包结构地图", prepared.stdout)
            self.assertNotIn("## 模板、数据库与运行边界", prepared.stdout)
            applied = run_sync(
                ["--apply", "--workspace", str(workspace)],
                stdin=wrap(settle_agents(nine_agents())),
            )
            self.assertEqual(applied.returncode, 0, applied.stderr + applied.stdout)
            self.assertIn("行数差", applied.stdout)
            self.assertTrue((workspace / "AGENTS.md").is_file())
            self.assertFalse((workspace / "openspec").exists())
            self.assertFalse((workspace / "openspec" / "config.yaml").exists())

    def test_apply_without_agents_marker_does_not_write(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "keep-bytes"
            workspace.mkdir()
            target = workspace / "AGENTS.md"
            target.write_text("原文件保持不变\n", encoding="utf-8")
            before = target.read_bytes()
            result = run_sync(
                ["--apply", "--workspace", str(workspace)],
                stdin="<<<CONFIG>>>\n无\n<<<END>>>\n",
            )
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertEqual(target.read_bytes(), before)
            combined = result.stdout + result.stderr
            self.assertIn("校验失败", result.stdout)
            self.assertIn("<<<AGENTS>>>", result.stdout)
            self.assertNotIn("Traceback", combined)

    def test_version_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "version-lock"
            workspace.mkdir()
            target = workspace / "AGENTS.md"
            target.write_text("- 规范版本：v1.10.2\n旧句子保留\n", encoding="utf-8")
            before = target.read_bytes()
            result = run_sync(
                ["--apply", "--workspace", str(workspace)],
                stdin=wrap(nine_agents("v1.0.0")),
            )
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertEqual(target.read_bytes(), before)
            self.assertIn("校验失败", result.stdout)
            self.assertIn("规范版本", result.stdout)
            self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_one_child_repo_materials_include_red_co_03(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "one-child"
            child = workspace / "child-repo"
            child.mkdir(parents=True)
            subprocess.check_call(["git", "init", "-q", str(child)])
            top = subprocess.check_output(
                ["git", "-C", str(child), "rev-parse", "--show-toplevel"],
                text=True,
            ).strip()
            self.assertEqual(Path(top).resolve(), child.resolve())
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            facts = facts_of(result.stdout)
            self.assertIn("子仓个数：1", facts)
            self.assertIn("RED-CO-03", facts)
            self.assertIn("child-repo", facts)

    def test_omitted_database_name_has_no_value(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "db-slot"
            workspace.mkdir()
            omitted = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(omitted.returncode, 0, omitted.stderr + omitted.stdout)
            self.assertIn("${库名} 无值", facts_of(omitted.stdout))
            named = run_sync(
                ["--prepare", "--workspace", str(workspace), "--database-name", "demo_db"]
            )
            self.assertEqual(named.returncode, 0, named.stderr + named.stdout)
            named_facts = facts_of(named.stdout)
            self.assertNotIn("${库名} 无值", named_facts)
            self.assertIn("demo_db", named_facts)

    def test_non_boot_rejects_boot_section_list(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "plain"
            workspace.mkdir()
            agents = nine_agents().replace(
                "## 检出与提交\n",
                "## 检出与提交\n\n## 包结构地图\n\n地图\n",
                1,
            )
            result = run_sync(
                ["--apply", "--workspace", str(workspace)],
                stdin=wrap(agents),
            )
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("二级标题", result.stdout)
            self.assertFalse((workspace / "AGENTS.md").exists())
            self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_boot_prepare_includes_render_and_boundaries(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "boot-ws"
            nest = workspace / ".fan-skills" / "f-boot"
            nest.mkdir(parents=True)
            (nest / "project.yaml").write_text(
                "project:\n  name: boot-mini\n  dialect: yudao\n",
                encoding="utf-8",
            )
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            sections = result.stdout.split("<sections>", 1)[1].split("</sections>", 1)[0]
            self.assertLess(sections.index("## 包结构地图"), sections.index("## 阅读与协作"))
            self.assertLess(sections.index("## 完成标准"), sections.index("## 模板、数据库与运行边界"))
            self.assertIn(
                "yudao-server → yudao-module-* → yudao-spring-boot-starter-* → yudao-common",
                result.stdout,
            )
            self.assertIn("## 模板、数据库与运行边界", result.stdout)
            self.assertIn("### 数据库安全边界", result.stdout)

    def test_fan_prepare_includes_substituted_boot_config_context(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "fan-ws"
            nest = workspace / ".fan-skills" / "f-boot"
            nest.mkdir(parents=True)
            (nest / "project.yaml").write_text(
                "project:\n"
                "  name: fan-demo\n"
                "  dialect: fan\n"
                "repositories:\n"
                "  backend:\n"
                "    path: fan-boot\n"
                "  frontend:\n"
                "    path: fan-vue3\n"
                "java:\n"
                "  groupId: cn.fanstars.demo\n"
                "  basePackage: cn.fanstars.demo\n",
                encoding="utf-8",
            )
            backend = workspace / "fan-boot"
            backend.mkdir()
            (backend / "pom.xml").write_text(
                "<project><modules>\n"
                "  <module>fan-server</module>\n"
                "  <module>fan-module-demo</module>\n"
                "</modules></project>\n",
                encoding="utf-8",
            )
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            template_end = result.stdout.index("</template>")
            label = result.stdout.index("config context：")
            sentence = result.stdout.index("新模块在根 pom、fan-server、fan-dependencies 三处登记。")
            self.assertLess(template_end, label)
            self.assertLess(label, sentence)
            self.assertIn("<!-- boot-context -->", result.stdout)
            self.assertIn("根 pom 当前启用 fan-server、fan-module-demo。", result.stdout)
            self.assertIn("groupId cn.fanstars.demo，基础包 cn.fanstars.demo。", result.stdout)
            self.assertIn("保留 fan-framework-mq。", result.stdout)
            self.assertNotIn("{server}", result.stdout)
            self.assertNotIn("{dependencies}", result.stdout)
            self.assertNotIn("{mqModule}", result.stdout)
            self.assertNotIn("MODULE_LIST", result.stdout)
            self.assertNotIn("BACKEND_DIR", result.stdout)
            self.assertNotIn("## config context", result.stdout)
            sections = result.stdout.split("<sections>", 1)[1].split("</sections>", 1)[0]
            self.assertNotIn("config context", sections)

    def test_other_dialect_does_not_attach_boot_sections(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "other-dialect"
            nest = workspace / ".fan-skills" / "f-boot"
            nest.mkdir(parents=True)
            (nest / "project.yaml").write_text(
                "project:\n  name: plain\n  dialect: other\n",
                encoding="utf-8",
            )
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertNotIn("## 包结构地图", result.stdout)
            self.assertNotIn("## 模板、数据库与运行边界", result.stdout)

    def test_apply_keeps_maven_revision_property(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "maven-prop"
            workspace.mkdir()
            agents = settle_agents(nine_agents().replace(
                "- ${项目红线}\n",
                "- ${项目红线}\n- 在 dependencyManagement 登记 `${revision}`。\n",
                1,
            ))
            result = run_sync(
                ["--apply", "--workspace", str(workspace)],
                stdin=wrap(agents),
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            written = (workspace / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("${revision}", written)

    def test_prepare_quotes_branch_formula_and_lists_directories(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "fan-idc"
            (workspace / "docs").mkdir(parents=True)
            nest = workspace / ".fan-skills" / "f-boot"
            nest.mkdir(parents=True)
            (nest / "project.yaml").write_text(
                "project:\n  name: fan-idc\n  dialect: other\n"
                "git:\n  branches:\n"
                "    feature: 'feature/<YYYYMM>/<DD>-<NNN>_<slug>'\n",
                encoding="utf-8",
            )
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            facts = facts_of(result.stdout)
            self.assertIn("| 目录 | 用途 | 可写或只读 |", facts)
            self.assertIn("| docs | 规划与证据 | 可写 |", facts)
            self.assertIn("feature/${YYYYMM}/${DD}-${NNN}_${slug}", facts)
            self.assertNotIn("<YYYYMM>", facts)
            self.assertNotIn("- docs", facts)

    def test_apply_database_name_keeps_one_revision_and_backticks(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "init-out"
            workspace.mkdir()
            agents = settle_agents(nine_agents().replace(
                "分支公式：${分支公式}。",
                "分支公式：feature/<YYYYMM>/<DD>-<NNN>_<slug>。",
            ).replace(
                "${目录表}",
                "| 目录 | 用途 | 可写或只读 |\n|---|---|---|\n| docs | 规划与证据 | 可写 |",
            ).replace(
                "| ${规范版本} | ${修订日期} | 按模板合并 |",
                "| v1.0.0 | 2026-01-01 | 由 f-workspace-rules 写出骨架 |\n"
                "| v1.0.0 | 2026-01-01 | 按模板合并 |",
            ))
            result = run_sync(
                ["--apply", "--workspace", str(workspace), "--database-name", "fan_idc"],
                stdin=wrap(agents),
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            written = (workspace / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("分支公式：feature/${YYYYMM}/${DD}-${NNN}_${slug}。", written)
            self.assertNotIn("`f`", written)
            self.assertNotIn("<YYYYMM>", written)
            self.assertIn("| 由 f-boot-init 生成 |", written)
            self.assertNotIn("写出骨架", written)
            self.assertNotIn("按模板合并", written)

    def test_project_sentence_placeholder_is_not_a_fact(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "slot-sentence"
            workspace.mkdir()
            (workspace / "AGENTS.md").write_text(nine_agents(), encoding="utf-8")
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            facts = facts_of(result.stdout)
            self.assertIn("${项目一句话}：本工作区是 slot-sentence 的 Boot 后端与 Vue3 管理端。", facts)
            self.assertNotIn("${项目一句话}：无", facts)
            self.assertNotIn("${项目一句话}：${项目一句话}", facts)

    def test_existing_overview_wu_is_not_a_fact(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "wu-sentence"
            workspace.mkdir()
            nest = workspace / ".fan-skills" / "f-boot"
            nest.mkdir(parents=True)
            (nest / "project.yaml").write_text(
                "project:\n  name: demo\n  dialect: fan\n",
                encoding="utf-8",
            )
            agents = nine_agents().replace("${项目一句话}", "无")
            (workspace / "AGENTS.md").write_text(agents, encoding="utf-8")
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            facts = facts_of(result.stdout)
            self.assertIn("${项目一句话}：本工作区是 demo 的 Boot 后端与 Vue3 管理端。", facts)
            self.assertNotIn("${项目一句话}：无", facts)

    def test_apply_rejects_overview_wu(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "wu-apply"
            workspace.mkdir()
            agents = settle_agents(nine_agents()).replace(
                "本工作区是 demo 的 Boot 后端与 Vue3 管理端。",
                "无",
            )
            result = run_sync(["--apply", "--workspace", str(workspace)], stdin=wrap(agents))
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("项目一句话不能为无", result.stdout)

    def test_existing_overview_wu_period_is_not_a_fact(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "wu-period-sentence"
            workspace.mkdir()
            nest = workspace / ".fan-skills" / "f-boot"
            nest.mkdir(parents=True)
            (nest / "project.yaml").write_text(
                "project:\n  name: demo\n  dialect: fan\n",
                encoding="utf-8",
            )
            agents = nine_agents().replace("${项目一句话}", "无。")
            (workspace / "AGENTS.md").write_text(agents, encoding="utf-8")
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            facts = facts_of(result.stdout)
            self.assertIn("${项目一句话}：本工作区是 demo 的 Boot 后端与 Vue3 管理端。", facts)
            self.assertNotIn("${项目一句话}：无。", facts)
            self.assertNotIn("${项目一句话}：无", facts)

    def test_apply_rejects_overview_wu_period(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "wu-period-apply"
            workspace.mkdir()
            agents = settle_agents(nine_agents()).replace(
                "本工作区是 demo 的 Boot 后端与 Vue3 管理端。",
                "无。",
            )
            result = run_sync(["--apply", "--workspace", str(workspace)], stdin=wrap(agents))
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("项目一句话不能为无", result.stdout)
            self.assertFalse((workspace / "AGENTS.md").exists())

    def test_reference_install_is_not_a_project_command(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "ref-ws"
            nest = workspace / ".fan-skills" / "f-boot"
            nest.mkdir(parents=True)
            (nest / "project.yaml").write_text(
                "project:\n  name: demo\n  dialect: fan\n"
                "repositories:\n  backend:\n    path: backend\n"
                "  frontend:\n    path: fan-vue3\n",
                encoding="utf-8",
            )
            script = workspace / "reference" / "caiwu" / "old_backend" / "scripts"
            script.mkdir(parents=True)
            (script / "install_db.py").write_text("print('no')\n", encoding="utf-8")
            result = run_sync(["--prepare", "--workspace", str(workspace)])
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            facts = facts_of(result.stdout)
            self.assertNotIn("reference/caiwu", facts)
            self.assertIn("| reference | 目录 | 只读 |", facts)
            self.assertIn("${只读目录}：reference", facts)

    def test_restart_is_not_a_start_script(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "start-ws"
            runtime = workspace / "scripts" / "runtime" / "linux"
            runtime.mkdir(parents=True)
            (runtime / "start-all.sh").write_text("#!/bin/sh\n", encoding="utf-8")
            (runtime / "fan-server-restart.sh").write_text("#!/bin/sh\n", encoding="utf-8")
            found = load_sync().start_scripts(workspace)
            self.assertTrue(any(item.endswith("start-all.sh") for item in found))
            self.assertFalse(any("restart" in item for item in found))

    def test_frontend_build_uses_build_prod(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "build-ws"
            front = workspace / "fan-vue3"
            front.mkdir(parents=True)
            (front / "pnpm-lock.yaml").write_text("lockfileVersion: 9\n", encoding="utf-8")
            (front / "package.json").write_text(
                '{"name":"fan-vue3","scripts":{"build:prod":"vite build"}}\n',
                encoding="utf-8",
            )
            self.assertEqual(
                load_sync().frontend_command(workspace, "fan-vue3", "build"),
                "在 fan-vue3 执行 pnpm build:prod",
            )

    def test_apply_rejects_leftover_fill_slot(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "slot-apply"
            workspace.mkdir()
            result = run_sync(
                ["--apply", "--workspace", str(workspace), "--database-name", "fan_idc"],
                stdin=wrap(nine_agents()),
            )
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("校验失败", result.stdout)
            self.assertIn("项目一句话", result.stdout)

    def test_apply_allows_red_citation(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "cite-apply"
            workspace.mkdir()
            agents = settle_agents(nine_agents()).replace(
                "- 保持本地边界。\n",
                "- `RED-MOD-02` 三处登记。\n"
                "- `RED-MOD-03` 模块构件的登记见 RED-MOD-02。\n",
            )
            result = run_sync(["--apply", "--workspace", str(workspace)], stdin=wrap(agents))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_path_token_error_boot_requires_existing_platform_start(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "no-runtime"
            workspace.mkdir()
            self.assertIsNotNone(
                sync.path_token_error(
                    "scripts/runtime/${os}/start-all.sh", workspace, True
                )
            )
            windows = workspace / "scripts" / "runtime" / "windows"
            windows.mkdir(parents=True)
            (windows / "start-all.ps1").write_text("# ps\n", encoding="utf-8")
            self.assertIsNone(
                sync.path_token_error(
                    "scripts/runtime/${os}/start-all.ps1", workspace, True
                )
            )
            self.assertIsNotNone(
                sync.path_token_error(
                    "scripts/runtime/${os}/start-all.sh", workspace, False
                )
            )
            problem = sync.path_token_error(
                "scripts/runtime/${os}/other.sh", workspace, True
            )
            self.assertIn("scripts/runtime/${os}/start-all.ps1", problem)

    def test_path_token_error_uses_posix_path_even_on_windows_host(self):
        import ntpath
        from unittest import mock

        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            windows = workspace / "scripts" / "runtime" / "windows"
            windows.mkdir(parents=True)
            (windows / "start-all.ps1").write_text("# ps\n", encoding="utf-8")
            with mock.patch.object(sync.os, "path", ntpath):
                self.assertIsNone(
                    sync.path_token_error(
                        "scripts/runtime/${os}/start-all.sh", workspace, True
                    )
                )
                self.assertIsNone(
                    sync.path_token_error(
                        "scripts/runtime/${os}/start-all.ps1", workspace, True
                    )
                )

    def test_apply_rejects_missing_build_script(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "build-apply"
            app = workspace / "app"
            app.mkdir(parents=True)
            (app / "package.json").write_text(
                '{"scripts":{"build:prod":"vite build"}}\n',
                encoding="utf-8",
            )
            agents = settle_agents(nine_agents()).replace(
                "| 构建 | 无 |",
                "| 构建 | 在 app 执行 pnpm build |",
            )
            result = run_sync(["--apply", "--workspace", str(workspace)], stdin=wrap(agents))
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("校验失败", result.stdout)

    def test_apply_accepts_package_manager_install(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "install-apply"
            app = workspace / "app"
            app.mkdir(parents=True)
            (app / "package.json").write_text(
                '{"scripts":{"build:prod":"vite build"}}\n',
                encoding="utf-8",
            )
            agents = settle_agents(nine_agents()).replace(
                "| 安装 | 无 |",
                "| 安装 | 在 app 执行 pnpm install |",
            )
            result = run_sync(["--apply", "--workspace", str(workspace)], stdin=wrap(agents))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_apply_rejects_missing_and_dotted_reference_paths(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "path-apply"
            workspace.mkdir()
            missing = settle_agents(nine_agents()).replace(
                "| 安装 | 无 |",
                "| 安装 | scripts/missing.sh |",
            )
            dotted = settle_agents(nine_agents()).replace(
                "| 安装 | 无 |",
                "| 安装 | ./reference/caiwu/scripts/install_db.py |",
            )
            missing_result = run_sync(
                ["--apply", "--workspace", str(workspace)],
                stdin=wrap(missing),
            )
            dotted_result = run_sync(
                ["--apply", "--workspace", str(workspace)],
                stdin=wrap(dotted),
            )
            self.assertEqual(missing_result.returncode, 2, missing_result.stdout)
            self.assertEqual(dotted_result.returncode, 2, dotted_result.stdout)
            self.assertIn("校验失败", missing_result.stdout)
            self.assertIn("校验失败", dotted_result.stdout)
