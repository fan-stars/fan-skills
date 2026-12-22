import contextlib
import dataclasses
import importlib.util
import io
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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


def run_sync(args, cwd=None, stdin=None):
    return subprocess.run(
        ["python3", str(SYNC), *args],
        cwd=str(cwd) if cwd is not None else None,
        input=stdin,
        text=True,
        capture_output=True,
    )


def target_bytes(workspace):
    agents_path = workspace / "AGENTS.md"
    config_path = workspace / "openspec" / "config.yaml"
    return (
        agents_path.read_bytes() if agents_path.exists() else None,
        config_path.read_bytes() if config_path.exists() else None,
    )


def run_main(sync, args):
    output = io.StringIO()
    with mock.patch.object(sys, "argv", ["sync.py", *args]):
        with contextlib.redirect_stdout(output):
            code = sync.main()
    return code, output.getvalue()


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
            self.assertEqual(facts.module_list, ("fan-server", "fan-module-demo"))
            self.assertEqual(facts.database_name, "fan_idc")
            self.assertEqual(facts.executable_module, "fan-server")
            self.assertEqual(facts.base_package, "cn.fanstars.idc")
            self.assertEqual(facts.backend_dir, "fan-idc")
            self.assertEqual(facts.frontend_dir, "fan-idc-vue3")
            self.assertEqual(facts.readonly, "reference")
            self.assertEqual(facts.today, sync.datetime.date.today().isoformat())
            self.assertIn(
                ("启动", "scripts/runtime/${os}/start-all.sh"), facts.command_rows
            )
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

    def test_non_boot_prepare_without_runtime_scripts_still_succeeds(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw) / "plain-ws"
            workspace.mkdir()
            nest = workspace / ".fan-skills" / "f-boot"
            nest.mkdir(parents=True)
            (nest / "project.yaml").write_text(
                "project:\n  name: plain\n  dialect: other\n",
                encoding="utf-8",
            )
            self.assertFalse((workspace / "scripts" / "runtime").exists())
            text = sync.prepare(workspace)
            self.assertIn("<facts>", text)
            self.assertNotIn("scripts/runtime/", text)

    def test_path_token_error_accepts_os_slot_only_in_boot_with_runtime_scripts(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            self.assertIsNone(
                sync.path_token_error(
                    "scripts/runtime/${os}/start-all.sh。", workspace, True
                )
            )
            self.assertIsNone(
                sync.path_token_error(
                    "scripts/runtime/${os}/start-all.ps1", workspace, True
                )
            )
            self.assertIsNotNone(
                sync.path_token_error(
                    "scripts/runtime/${os}/other.sh", workspace, True
                )
            )
            self.assertIsNotNone(
                sync.path_token_error(
                    "scripts/runtime/${os}/../x/start-all.sh", workspace, True
                )
            )
            self.assertIsNotNone(
                sync.path_token_error(
                    "reference/scripts/runtime/${os}/start-all.sh", workspace, True
                )
            )
            self.assertIsNotNone(
                sync.path_token_error(
                    "/abs/scripts/runtime/${os}/start-all.sh", workspace, True
                )
            )
            self.assertIsNotNone(
                sync.path_token_error(
                    "scripts/runtime/${os}/start-all.sh", workspace, False
                )
            )

    def test_path_token_error_rejects_angle_os_and_disallowed_os_slot(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            for token in (
                "scripts/runtime/<os>/start-all.sh",
                "scripts/runtime/${os}/other.sh",
                r"scripts\runtime\${os}\other.sh",
            ):
                with self.subTest(token=token):
                    self.assertIsNotNone(
                        sync.path_token_error(token, workspace, True)
                    )

    def test_path_token_error_rejects_windows_absolute_and_unc_paths(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            nested = workspace / "C:" / "tools" / "run.bat"
            nested.parent.mkdir(parents=True)
            nested.write_text("@echo off\n", encoding="utf-8")
            for token in (
                r"C:\tools\run.bat",
                "C:/tools/run.bat",
                r"\\server\share\run.bat",
                "//server/share/run.bat",
                r"\\server\share",
                "D:",
            ):
                with self.subTest(token=token):
                    self.assertEqual(
                        sync.path_token_error(token, workspace, False),
                        "校验失败：安装路径越出工作区",
                    )

    def test_scaffold_keeps_os_slot_and_windows_note(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            facts = sync.collect_scaffold_facts(workspace, "fan_idc")
            agents = sync.render_scaffold_agents(facts)
            self.assertIn("scripts/runtime/${os}/start-all.sh", agents)
            self.assertIn("scripts/runtime/${os}/start-all.ps1", agents)
            self.assertNotIn("scripts/runtime/macos/", agents)
            self.assertNotIn("scripts/runtime/linux/", agents)
            self.assertNotIn("scripts/runtime/windows/", agents)

    def test_render_scaffold_agents_sections_slots_redlines_revision(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            facts = sync.collect_scaffold_facts(workspace, "fan_idc")
            agents = sync.render_scaffold_agents(facts)
            self.assertEqual(re.findall(r"^## .*$", agents, re.M), AGENTS_TITLES)
            self.assertIn("## 包结构地图", agents)
            self.assertIn("## 模板、数据库与运行边界", agents)
            self.assertIn("scripts/runtime/${os}/", agents)
            for slot in (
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
            self.assertIn(
                "fan-server → fan-module-* → fan-framework-* → fan-common\n\n| 目录 |",
                agents,
            )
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
            self.assertIn(
                "| 安装后端 | mvn -f fan-idc/pom.xml -DskipTests package |",
                agents,
            )
            install_back = next(
                line for line in agents.splitlines() if line.startswith("| 安装后端 |")
            )
            self.assertIn("mvn -f", install_back)
            self.assertIn("package", install_back)
            self.assertNotIn("| 安装后端 | 无 |", agents)
            self.assertIn("| 启动 | scripts/runtime/${os}/start-all.sh |", agents)
            self.assertIn("Windows 当前系统使用 scripts/runtime/${os}/start-all.ps1。", agents)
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

    def test_cli_scaffold_replaces_original_templates_with_boot_skeleton(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            before_agents, before_config = target_bytes(workspace)
            result = run_sync(
                ["--scaffold", "--workspace", ".", "--database-name", "fan_idc"],
                cwd=workspace,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(result.stdout.strip())
            self.assertNotIn("<<<REPORT>>>", result.stdout)
            agents_path = workspace / "AGENTS.md"
            config_path = workspace / "openspec" / "config.yaml"
            agents = agents_path.read_text(encoding="utf-8")
            config_text = config_path.read_text(encoding="utf-8")
            self.assertNotEqual(agents_path.read_bytes(), before_agents)
            self.assertNotEqual(config_path.read_bytes(), before_config)
            self.assertEqual(re.findall(r"^## .*$", agents, re.M), AGENTS_TITLES)
            self.assertIn("scripts/runtime/${os}/start-all.sh", agents)
            self.assertNotIn("scripts/runtime/macos/", agents)
            self.assertNotIn("${库名}", agents)
            self.assertIn("fan_idc", agents)
            self.assertNotIn("${os}", config_text)
            self.assertNotIn("${库名}", config_text)
            data = yaml.safe_load(config_text)
            self.assertIsInstance(data, dict)
            errors, missing = sync.check_openspec_config(
                config_text,
                base_package="cn.fanstars.idc",
                backend="fan-idc",
                frontend="fan-idc-vue3",
                modules=["fan-server", "fan-module-demo"],
            )
            self.assertEqual(errors, [])
            self.assertEqual(missing, [])

            first_agents = agents_path.read_bytes()
            first_config = config_path.read_bytes()
            second = run_sync(
                ["--scaffold", "--workspace", ".", "--database-name", "fan_idc"],
                cwd=workspace,
            )
            self.assertEqual(second.returncode, 3, second.stdout + second.stderr)
            self.assertEqual(agents_path.read_bytes(), first_agents)
            self.assertEqual(config_path.read_bytes(), first_config)

    def test_scaffold_missing_workspace_returns_one_and_usage_errors_stay_two(self):
        with tempfile.TemporaryDirectory() as raw:
            missing = Path(raw) / "does-not-exist"
            result = run_sync(
                ["--scaffold", "--workspace", str(missing), "--database-name", "fan_idc"]
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("工作区不存在", result.stdout)
            self.assertNotIn("Traceback", result.stdout + result.stderr)
            self.assertFalse(missing.exists())

            usage = run_sync(["--scaffold"])
            self.assertEqual(usage.returncode, 2, usage.stdout + usage.stderr)
            combined = run_sync(
                [
                    "--scaffold",
                    "--prepare",
                    "--workspace",
                    str(missing),
                    "--database-name",
                    "fan_idc",
                ]
            )
            self.assertEqual(combined.returncode, 2, combined.stdout + combined.stderr)

            for mode in ("--prepare", "--apply"):
                with self.subTest(mode=mode):
                    missing_mode = run_sync(
                        [mode, "--workspace", str(missing)],
                        stdin="",
                    )
                    self.assertEqual(
                        missing_mode.returncode,
                        2,
                        missing_mode.stdout + missing_mode.stderr,
                    )

    def test_scaffold_rejects_missing_or_invalid_boot_profile(self):
        for mutation in ("missing", "dialect"):
            with self.subTest(mutation=mutation):
                with tempfile.TemporaryDirectory() as raw:
                    workspace = build_workspace(raw)
                    project_path = workspace / ".fan-skills" / "f-boot" / "project.yaml"
                    if mutation == "missing":
                        project_path.unlink()
                    else:
                        project_path.write_text(
                            project_path.read_text(encoding="utf-8").replace(
                                "dialect: fan", "dialect: yuo"
                            ),
                            encoding="utf-8",
                        )
                    before = target_bytes(workspace)
                    result = run_sync(
                        [
                            "--scaffold",
                            "--workspace",
                            str(workspace),
                            "--database-name",
                            "fan_idc",
                        ],
                        cwd=workspace,
                    )
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertEqual(target_bytes(workspace), before)
                    self.assertNotIn(
                        "## 包结构地图",
                        (workspace / "AGENTS.md").read_text(encoding="utf-8"),
                    )

    def test_scaffold_rejects_modified_targets_without_writing(self):
        for rel in ("AGENTS.md", "openspec/config.yaml"):
            with self.subTest(target=rel):
                with tempfile.TemporaryDirectory() as raw:
                    workspace = build_workspace(raw)
                    path = workspace / rel
                    data = path.read_bytes()
                    path.write_bytes(data[:-1] + (b" " if data[-1:] != b" " else b"\n"))
                    before = target_bytes(workspace)
                    result = run_sync(
                        [
                            "--scaffold",
                            "--workspace",
                            str(workspace),
                            "--database-name",
                            "fan_idc",
                        ],
                        cwd=workspace,
                    )
                    self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
                    self.assertEqual(target_bytes(workspace), before)

    def test_scaffold_rejects_missing_or_symlink_targets(self):
        for mutation in ("missing", "symlink"):
            with self.subTest(mutation=mutation):
                with tempfile.TemporaryDirectory() as raw:
                    workspace = build_workspace(raw)
                    agents_path = workspace / "AGENTS.md"
                    if mutation == "missing":
                        agents_path.unlink()
                    else:
                        raw_copy = workspace / "raw-agents.md"
                        raw_copy.write_bytes(agents_path.read_bytes())
                        agents_path.unlink()
                        agents_path.symlink_to(raw_copy.name)
                    before = target_bytes(workspace)
                    result = run_sync(
                        [
                            "--scaffold",
                            "--workspace",
                            str(workspace),
                            "--database-name",
                            "fan_idc",
                        ],
                        cwd=workspace,
                    )
                    self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
                    self.assertEqual(target_bytes(workspace), before)

    def test_scaffold_rejects_blank_required_profile_facts(self):
        removals = {
            "branch": "    feature: 'feature/${YYYYMM}/${DD}-${NNN}_${slug}'\n",
            "test_branch": "    featureTest: 'feature/${YYYYMM}/${DD}-${NNN}_${slug}-test'\n",
            "ancestor_scope": "  commit:\n    ancestorScope: fan-idc\n",
        }
        for fact, snippet in removals.items():
            with self.subTest(fact=fact):
                with tempfile.TemporaryDirectory() as raw:
                    workspace = build_workspace(raw)
                    project_path = workspace / ".fan-skills" / "f-boot" / "project.yaml"
                    text = project_path.read_text(encoding="utf-8")
                    self.assertIn(snippet, text)
                    project_path.write_text(text.replace(snippet, ""), encoding="utf-8")
                    before = target_bytes(workspace)
                    result = run_sync(
                        [
                            "--scaffold",
                            "--workspace",
                            str(workspace),
                            "--database-name",
                            "fan_idc",
                        ],
                        cwd=workspace,
                    )
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertEqual(target_bytes(workspace), before)

    def test_scaffold_requires_nonempty_database_name(self):
        for extra in ([], ["--database-name", "   "]):
            with self.subTest(extra=extra):
                with tempfile.TemporaryDirectory() as raw:
                    workspace = build_workspace(raw)
                    before = target_bytes(workspace)
                    result = run_sync(
                        ["--scaffold", "--workspace", str(workspace), *extra],
                        cwd=workspace,
                    )
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertEqual(target_bytes(workspace), before)

    def test_scaffold_is_mutually_exclusive_with_prepare_and_apply(self):
        for mode in ("--prepare", "--apply"):
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as raw:
                    workspace = build_workspace(raw)
                    before = target_bytes(workspace)
                    result = run_sync(
                        [
                            mode,
                            "--scaffold",
                            "--workspace",
                            str(workspace),
                            "--database-name",
                            "fan_idc",
                        ],
                        cwd=workspace,
                        stdin="",
                    )
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertEqual(target_bytes(workspace), before)

    def test_scaffold_zero_writes_on_render_or_validation_failure(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            facts = sync.collect_scaffold_facts(workspace, "fan_idc")
            good_agents = sync.render_scaffold_agents(facts)
            good_config = sync.render_scaffold_config(facts)
            cases = (
                (
                    "agents_db_slot",
                    "render_scaffold_agents",
                    good_agents.replace(
                        "## 模板、数据库与运行边界",
                        "${库名}\n\n## 模板、数据库与运行边界",
                        1,
                    ),
                ),
                (
                    "config_db_slot",
                    "render_scaffold_config",
                    good_config + "\n# ${库名}\n",
                ),
                (
                    "config_invalid_structure",
                    "render_scaffold_config",
                    "schema: []\ncontext: ''\n",
                ),
                (
                    "agents_render_raises",
                    "render_scaffold_agents",
                    RuntimeError("agents render failed"),
                ),
                (
                    "config_render_raises",
                    "render_scaffold_config",
                    RuntimeError("config render failed"),
                ),
            )
            before = target_bytes(workspace)
            for case, function_name, outcome in cases:
                with self.subTest(case=case):
                    if isinstance(outcome, Exception):
                        patcher = mock.patch.object(
                            sync, function_name, side_effect=outcome
                        )
                    else:
                        patcher = mock.patch.object(
                            sync, function_name, return_value=outcome
                        )
                    with patcher:
                        code, output = run_main(
                            sync,
                            [
                                "--scaffold",
                                "--workspace",
                                str(workspace),
                                "--database-name",
                                "fan_idc",
                            ],
                        )
                    self.assertEqual(code, 1, output)
                    self.assertEqual(target_bytes(workspace), before)

    def test_scaffold_rejects_bad_template_copies_without_writing(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            before = target_bytes(workspace)
            anchor = "- 规范版本：${规范版本}"
            self.assertIn(anchor, sync.AGENTS_TEMPLATE)
            cases = (
                (
                    "agents_template_db_slot",
                    "AGENTS_TEMPLATE",
                    sync.AGENTS_TEMPLATE.replace(
                        anchor, anchor + "\n- 数据库：${库名}", 1
                    ),
                ),
                (
                    "config_template_invalid_structure",
                    "OPENSPEC_TEMPLATE",
                    sync.OPENSPEC_TEMPLATE.replace(
                        "schema: spec-driven", "schema: []", 1
                    ),
                ),
            )
            for case, attribute, bad_value in cases:
                with self.subTest(case=case):
                    with mock.patch.object(sync, attribute, bad_value):
                        code, output = run_main(
                            sync,
                            [
                                "--scaffold",
                                "--workspace",
                                str(workspace),
                                "--database-name",
                                "fan_idc",
                            ],
                        )
                    self.assertEqual(code, 1, output)
                    self.assertEqual(target_bytes(workspace), before)

    def test_scaffold_restores_first_file_when_second_replace_fails(self):
        sync = load_sync()
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_workspace(raw)
            before = target_bytes(workspace)
            real_replace = sync.os.replace
            destinations = []

            def replace(src, dst):
                destinations.append(Path(dst).name)
                if len(destinations) == 2:
                    raise OSError("simulated second replace failure")
                return real_replace(src, dst)

            with mock.patch.object(sync.os, "replace", side_effect=replace):
                code, output = run_main(
                    sync,
                    [
                        "--scaffold",
                        "--workspace",
                        str(workspace),
                        "--database-name",
                        "fan_idc",
                    ],
                )
            self.assertEqual(code, 1, output)
            self.assertEqual(destinations, ["AGENTS.md", "config.yaml"])
            self.assertEqual(target_bytes(workspace), before)
            self.assertEqual(list(workspace.glob(".AGENTS.md.*")), [])
            self.assertEqual(list((workspace / "openspec").glob(".config.yaml.*")), [])


if __name__ == "__main__":
    unittest.main()
