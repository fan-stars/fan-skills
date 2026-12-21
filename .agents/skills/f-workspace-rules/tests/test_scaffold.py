import dataclasses
import importlib.util
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SYNC = ROOT / "scripts" / "sync.py"

AGENTS_TITLES = [
    "## 版本与优先级",
    "## 工作区与仓库边界",
    "## 项目概览与目录",
    "## 命令与分支",
    "## 检出与提交",
    "## 包结构地图",
    "## 阅读与协作",
    "## 红线",
    "## 完成标准",
    "## 模板、数据库与运行边界",
    "## 修订记录",
]


def load_sync():
    spec = importlib.util.spec_from_file_location("workspace_rules_sync_scaffold", SYNC)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_workspace(raw):
    sync = load_sync()
    workspace = Path(raw) / "fan-idc"
    workspace.mkdir()
    nest = workspace / ".fan-skills" / "f-boot"
    nest.mkdir(parents=True)
    (nest / "project.yaml").write_text(
        "project:\n"
        "  name: fan-idc\n"
        "  dialect: fan\n"
        "repositories:\n"
        "  backend:\n"
        "    path: fan-idc\n"
        "  frontend:\n"
        "    path: fan-idc-vue3\n"
        "  reference:\n"
        "    path: reference\n"
        "    readOnly: true\n"
        "java:\n"
        "  groupId: cn.fanstars.idc\n"
        "  basePackage: cn.fanstars.idc\n"
        "git:\n"
        "  branches:\n"
        "    feature: 'feature/${YYYYMM}/${DD}-${NNN}_${slug}'\n"
        "    featureTest: 'feature/${YYYYMM}/${DD}-${NNN}_${slug}-test'\n"
        "  commit:\n"
        "    ancestorScope: fan-idc\n",
        encoding="utf-8",
    )
    backend = workspace / "fan-idc"
    backend.mkdir()
    (backend / "pom.xml").write_text(
        "<project><modules>\n"
        "  <module>fan-server</module>\n"
        "  <module>fan-module-demo</module>\n"
        "</modules></project>\n",
        encoding="utf-8",
    )
    frontend = workspace / "fan-idc-vue3"
    frontend.mkdir()
    (frontend / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
    (frontend / "package.json").write_text(
        '{"name": "fan-idc-vue3", "scripts": {"build:prod": "vite build"}}\n',
        encoding="utf-8",
    )
    for name in ("fan-idc", "fan-idc-vue3"):
        subprocess.check_call(["git", "init", "-q", str(workspace / name)])
    runtime = workspace / "scripts" / "runtime" / "macos"
    runtime.mkdir(parents=True)
    (runtime / "start-all.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    (workspace / "reference").mkdir()
    (workspace / "openspec").mkdir()
    (workspace / "AGENTS.md").write_text(sync.AGENTS_TEMPLATE, encoding="utf-8")
    (workspace / "openspec" / "config.yaml").write_text(sync.OPENSPEC_TEMPLATE, encoding="utf-8")
    return workspace


class ScaffoldTest(unittest.TestCase):
    def test_collect_scaffold_facts_from_boot_profile(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            facts = sync.collect_scaffold_facts(workspace, "fan_idc")
            self.assertEqual(facts.version, "v1.0.0")
            self.assertEqual(facts.project_name, "fan-idc")
            self.assertEqual(facts.dialect, "fan")
            self.assertEqual(facts.children, ("fan-idc", "fan-idc-vue3"))
            self.assertEqual(facts.runtime_os, "macos")
            self.assertEqual(facts.module_list, ("fan-server", "fan-module-demo"))
            self.assertEqual(facts.database_name, "fan_idc")
            self.assertEqual(facts.executable_module, "fan-server")
            self.assertEqual(facts.base_package, "cn.fanstars.idc")
            self.assertEqual(facts.backend_dir, "fan-idc")
            self.assertEqual(facts.frontend_dir, "fan-idc-vue3")
            self.assertEqual(facts.readonly, "reference")
            self.assertEqual(facts.today, sync.datetime.date.today().isoformat())
            self.assertIn(("启动", "scripts/runtime/macos/start-all.sh"), facts.command_rows)
            self.assertEqual(
                facts.module_chain,
                "fan-server → fan-module-* → fan-framework-* → fan-common",
            )
            self.assertTrue(facts.package_map.startswith("## 包结构地图"))
            self.assertTrue(facts.reading.startswith("## 阅读与协作"))
            self.assertTrue(facts.redlines.startswith("## 红线"))
            self.assertTrue(facts.completion.startswith("## 完成标准"))
            self.assertTrue(facts.boundaries.startswith("## 模板、数据库与运行边界"))

    def test_collect_requires_boot_profile(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            project_path = workspace / ".fan-skills" / "f-boot" / "project.yaml"
            project_path.write_text(
                project_path.read_text(encoding="utf-8").replace("dialect: fan", "dialect: other"),
                encoding="utf-8",
            )
            with self.assertRaises(sync.PrepareRejected):
                sync.collect_scaffold_facts(workspace, "fan_idc")

    def test_collect_rejects_missing_or_unidentifiable_start_script(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            script = workspace / "scripts" / "runtime" / "macos" / "start-all.sh"
            script.unlink()
            with self.assertRaises(sync.PrepareRejected):
                sync.collect_scaffold_facts(workspace, "fan_idc")
            (workspace / "scripts" / "runtime" / "start-all.sh").write_text(
                "#!/bin/sh\n", encoding="utf-8"
            )
            with self.assertRaises(sync.PrepareRejected):
                sync.collect_scaffold_facts(workspace, "fan_idc")

    def test_render_scaffold_agents_sections_slots_redlines_revision(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            facts = sync.collect_scaffold_facts(workspace, "fan_idc")
            agents = sync.render_scaffold_agents(facts)
            self.assertEqual(re.findall(r"^## .*$", agents, re.M), AGENTS_TITLES)
            self.assertIn("## 包结构地图", agents)
            self.assertIn("## 模板、数据库与运行边界", agents)
            self.assertIn("scripts/runtime/macos/", agents)
            for slot in (
                "${os}",
                "${库名}",
                "${项目一句话}",
                "${规范版本}",
                "${线名}",
                "${子仓目录}",
                "${只读目录}",
                "${目录表}",
                "${分支公式}",
                "${测试所在分支}",
                "${祖先仓scope}",
                "${修订日期}",
                "${项目红线}",
                "${额外阅读行}",
            ):
                self.assertNotIn(slot, agents)
            self.assertIn("本工作区是 fan-idc 的 Boot 后端与 Vue3 管理端。", agents)
            self.assertIn("模块链：", agents)
            self.assertIn("fan-server → fan-module-* → fan-framework-* → fan-common", agents)
            self.assertIn("| fan-idc-vue3 | 独立 Git 仓 | 可写 |", agents)
            ids = []
            for line in agents.splitlines():
                stripped = line.strip()
                if stripped.startswith("- `RED-"):
                    ids.append(stripped.split("`", 2)[1])
            self.assertEqual(len(ids), 38)
            self.assertEqual(len(set(ids)), 38)
            self.assertEqual(
                {rid for rid in ids if rid.startswith("RED-CO-")},
                {f"RED-CO-0{index}" for index in range(1, 6)},
            )
            revision = sync.section_body(agents, "## 修订记录")
            rows = [
                line for line in revision.splitlines()
                if line.startswith("|") and "版本" not in line and "---" not in line
            ]
            self.assertEqual(
                rows, [f"| v1.0.0 | {facts.today} | 由 f-boot-init 生成 |"]
            )
            self.assertNotIn("写出骨架", revision)
            existing = (workspace / "AGENTS.md").read_text(encoding="utf-8")
            config = sync.render_scaffold_config(facts)
            self.assertIsNone(
                sync.validate_agents(agents, config, workspace, existing, True, "fan_idc")
            )

    def test_render_scaffold_agents_commands_and_declared_facts(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            facts = sync.collect_scaffold_facts(workspace, "fan_idc")
            agents = sync.render_scaffold_agents(facts)
            self.assertIn("| 安装后端 | 无 |", agents)
            self.assertIn("| 启动 | scripts/runtime/macos/start-all.sh |", agents)
            self.assertIn("| 单个测试 | mvn -f fan-idc/pom.xml -pl fan-server test -Dtest=类名 |", agents)
            self.assertIn(
                "| 构建 | mvn -f fan-idc/pom.xml -DskipTests package; "
                "在 fan-idc-vue3 执行 pnpm build:prod |",
                agents,
            )
            self.assertIn("分支公式：feature/${YYYYMM}/${DD}-${NNN}_${slug}。", agents)
            self.assertIn(
                "测试写在 feature/${YYYYMM}/${DD}-${NNN}_${slug}-test。", agents
            )
            self.assertIn("祖先仓 scope：fan-idc。", agents)
            fixed = dataclasses.replace(facts, today="2001-02-03")
            rendered = sync.render_scaffold_agents(fixed)
            self.assertIn("| v1.0.0 | 2001-02-03 | 由 f-boot-init 生成 |", rendered)
            self.assertNotIn(facts.today, sync.section_body(rendered, "## 修订记录"))

    def test_render_scaffold_config_structure_context_and_shared_check(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            facts = sync.collect_scaffold_facts(workspace, "fan_idc")
            config = sync.render_scaffold_config(facts)
            data = yaml.safe_load(config)
            self.assertIsInstance(data, dict)
            self.assertIsInstance(data["schema"], str)
            self.assertIsInstance(data["context"], str)
            self.assertIsInstance(data["rules"], dict)
            self.assertIsInstance(data["operations"], dict)
            for items in data["rules"].values():
                self.assertIsInstance(items, list)
                for item in items:
                    self.assertIsInstance(item, str)
                    self.assertTrue(item.strip())
            for operation in data["operations"].values():
                self.assertIsInstance(operation, dict)
                for item in operation.get("guidance", []):
                    self.assertIsInstance(item, str)
                    self.assertTrue(item.strip())
            context = data["context"]
            self.assertIn("工作区 fan-idc", context)
            self.assertIn("后端：fan-idc/", context)
            self.assertIn("前端：fan-idc-vue3/", context)
            self.assertIn("fan-server", context)
            self.assertIn("fan-module-demo", context)
            self.assertIn("<!-- boot-context -->", context)
            self.assertNotIn("<!-- project-context -->", config)
            self.assertIn("  <!-- boot-context -->", config)
            self.assertNotIn("${名}", config)
            self.assertNotIn("${scope}", config)
            self.assertIn("groupId cn.fanstars.idc，基础包 cn.fanstars.idc。", context)
            errors, missing = sync.check_openspec_config(
                config,
                base_package=facts.base_package,
                backend=facts.backend_dir,
                frontend=facts.frontend_dir,
                modules=list(facts.module_list),
            )
            self.assertEqual(errors, [])
            self.assertEqual(missing, [])

    def test_render_is_deterministic_and_quoted_project_name_is_yaml_safe(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            facts = sync.collect_scaffold_facts(workspace, "fan_idc")
            self.assertEqual(
                sync.render_scaffold_agents(facts).encode("utf-8"),
                sync.render_scaffold_agents(facts).encode("utf-8"),
            )
            self.assertEqual(
                sync.render_scaffold_config(facts).encode("utf-8"),
                sync.render_scaffold_config(facts).encode("utf-8"),
            )
            quoted = dataclasses.replace(facts, project_name="fan's idc")
            agents = sync.render_scaffold_agents(quoted)
            self.assertIn("本工作区承载 fan's idc。", agents)
            config = sync.render_scaffold_config(quoted)
            data = yaml.safe_load(config)
            self.assertIsInstance(data["context"], str)
            self.assertIn("工作区 fan's idc", data["context"])
            for items in data["rules"].values():
                for item in items:
                    self.assertIsInstance(item, str)
                    self.assertTrue(item.strip())
            for operation in data["operations"].values():
                for item in operation.get("guidance", []):
                    self.assertIsInstance(item, str)
                    self.assertTrue(item.strip())
            errors, missing = sync.check_openspec_config(
                config,
                base_package=quoted.base_package,
                backend=quoted.backend_dir,
                frontend=quoted.frontend_dir,
                modules=list(quoted.module_list),
            )
            self.assertEqual(errors, [])
            self.assertEqual(missing, [])

    def test_fact_block_consumes_same_observed_facts(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            project = sync.load_project(workspace)
            children = sync.child_repos(workspace)
            existing = (workspace / "AGENTS.md").read_text(encoding="utf-8")
            facts = sync.collect_scaffold_facts(workspace, "fan_idc")
            block = sync.fact_block(workspace, project, existing, children, "fan_idc")
            self.assertIn(f"${{线名}}：{facts.project_name}", block)
            self.assertIn(
                f"${{子仓目录}}：{'、'.join(facts.children)}", block
            )
            self.assertIn(f"子仓个数：{len(facts.children)}", block)
            self.assertIn(f"${{目录表}}：\n{facts.directory_table}", block)
            self.assertIn(f"${{分支公式}}：{sync.code_span(facts.branch)}", block)
            self.assertIn(
                f"${{测试所在分支}}：{sync.code_span(facts.test_branch)}", block
            )
            self.assertIn(f"${{祖先仓scope}}：{facts.ancestor_scope}", block)
            self.assertIn(f"${{可执行模块}}：{facts.executable_module}", block)
            self.assertIn(f"<修订日期>：{facts.today}", block)
            self.assertIn("${库名}：fan_idc", block)
            for name, command in facts.command_rows:
                self.assertIn(f"| {name} | {command} |", block)
            self.assertIn(f"java.basePackage：{facts.base_package}", block)
            self.assertIn(f"java.groupId：{facts.group_id}", block)


if __name__ == "__main__":
    unittest.main()
