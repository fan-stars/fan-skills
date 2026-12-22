import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = [sys.executable, str(ROOT / "scripts/write_openspec.py")]

FULL = """schema: spec-driven
context: |
  基础包 cn.fanstars
  后端 demo/
  前端 demo-vue3/
  模块 demo-server
rules:
  proposal:
    - 保留
operations:
  apply:
    guidance:
      - 保留
"""

NO_PACKAGE = """schema: spec-driven
context: |
  没有基础包
rules:
  proposal:
    - 保留
operations:
  apply:
    guidance:
      - 保留
"""

FILLED_BOOT = """schema: spec-driven
context: |
  工作区 fan-idc 的 openspec/ 在工作区根。
  祖先仓提交仅在用户明确要求时进行：type(fan-idc): 中文摘要。
  <!-- boot-context -->
  默认改码范围由当次变更点名：
  - 后端：fan-idc/。根 pom 当前启用 fan-dependencies、fan-framework、fan-server、fan-module-system、fan-module-infra。
    新模块在根 pom、fan-server、fan-dependencies 三处登记。
  - 前端：fan-idc-vue3/。单应用，源码在 src/；pnpm-workspace.yaml 的 catalog 为版本来源。
  技术栈以仓库实码为准。版本写在 pom 与 pnpm catalog，context 不抄版本号。
  - JDK、Spring Boot、Maven 多模块。groupId cn.fanstars.fan-idc，基础包 cn.fanstars。
  子仓开发 / 测试分支（适用于 fan-idc、fan-idc-vue3；不约束祖先仓或
  仅改 openspec/docs/scripts 的规划提交）：
rules:
  proposal:
    - 保留
operations:
  apply:
    guidance:
      - 保留
"""

FILLED_MODULES = "fan-dependencies,fan-framework,fan-server,fan-module-system,fan-module-infra"

TEMPLATE = ROOT.parent / "f-workspace-rules/references/openspec.yaml"
CONTEXT_BLOCK = "context: |\n  基础包 cn.fanstars\n  后端 demo/\n  前端 demo-vue3/\n  模块 demo-server\n"
RULES_BLOCK = "rules:\n  proposal:\n    - 保留\n"
OPERATIONS_BLOCK = "operations:\n  apply:\n    guidance:\n      - 保留\n"
CHECK_BASE = FULL + "\n# 基础包 cn.fanstars\n# 后端 demo/\n# 前端 demo-vue3/\n# 模块 demo-server\n"


def shared_checker():
    scripts = str(ROOT / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from openspec_config import check_openspec_config

    return check_openspec_config


def check(text, **overrides):
    facts = {
        "base_package": "cn.fanstars",
        "backend": "demo",
        "frontend": "demo-vue3",
        "modules": ["demo-server"],
    }
    facts.update(overrides)
    return shared_checker()(text, **facts)


def run(out, project="demo", backend="demo", frontend="demo-vue3", group="cn.fanstars.demo", modules="demo-server"):
    return subprocess.run(
        SCRIPT + [
            "--out", str(out),
            "--dialect", "fan",
            "--project", project,
            "--backend", backend,
            "--frontend", frontend,
            "--group", group,
            "--modules", modules,
            "--base-package", "cn.fanstars",
        ],
        check=False,
        capture_output=True,
        text=True,
    )


def run_filled(out):
    return run(
        out,
        project="fan-idc",
        backend="fan-idc",
        frontend="fan-idc-vue3",
        group="cn.fanstars.fan-idc",
        modules=FILLED_MODULES,
    )


class WriteOpenspecReadonlyTest(unittest.TestCase):
    def test_existing_file_with_base_package_is_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text(FULL, encoding="utf-8")
            before = path.read_bytes()
            proc = run(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), before)
            self.assertIn("没有缺键", proc.stdout)

    def test_existing_file_without_base_package_is_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text(NO_PACKAGE, encoding="utf-8")
            before = path.read_bytes()
            proc = run(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), before)
            self.assertIn("BASE_PACKAGE", proc.stdout)

    def test_missing_file_exits_2(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            proc = run(path)
            self.assertEqual(proc.returncode, 2, proc.stdout)
            self.assertIn("先由 `f-workspace-rules` 写出骨架", proc.stdout)
            self.assertFalse(path.exists())

    def test_existing_file_reports_residual_token_without_editing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text(FULL.replace("基础包 cn.fanstars", "基础包 cn.fanstars BACKEND_DIR"), encoding="utf-8")
            before = path.read_bytes()
            proc = run(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), before)
            self.assertIn("缺键：BACKEND_DIR", proc.stdout)

    def test_missing_backend_dir_reports_backend_dir(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            text = FULL.replace("  后端 demo/\n", "")
            path.write_text(text, encoding="utf-8")
            before = path.read_bytes()
            proc = run(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), before)
            self.assertIn("缺键：", proc.stdout)
            self.assertIn("BACKEND_DIR", proc.stdout)

    def test_missing_module_reports_module_list(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            text = FULL.replace("  模块 demo-server\n", "")
            path.write_text(text, encoding="utf-8")
            before = path.read_bytes()
            proc = run(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), before)
            self.assertIn("MODULE_LIST", proc.stdout)

    def test_filled_boot_config_reports_no_missing_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text(FILLED_BOOT, encoding="utf-8")
            before = path.read_bytes()
            proc = run_filled(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(proc.stdout, "没有缺键\n")

    def test_filled_boot_rewritten_backend_reports_backend_dir(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            text = FILLED_BOOT.replace("后端：fan-idc/", "后端：other-backend/")
            path.write_text(text, encoding="utf-8")
            before = path.read_bytes()
            proc = run_filled(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(proc.stdout.count("\n"), 1)
            self.assertIn("缺键：", proc.stdout)
            self.assertIn("BACKEND_DIR", proc.stdout)
            self.assertNotEqual(proc.stdout.strip(), "没有缺键")

    def test_filled_boot_rewritten_frontend_reports_frontend_dir(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            text = FILLED_BOOT.replace("前端：fan-idc-vue3/", "前端：other-vue3/")
            path.write_text(text, encoding="utf-8")
            before = path.read_bytes()
            proc = run_filled(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), before)
            self.assertIn("FRONTEND_DIR", proc.stdout)
            self.assertNotEqual(proc.stdout.strip(), "没有缺键")

    def test_filled_boot_rewritten_enabled_modules_reports_module_list(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            text = FILLED_BOOT.replace(
                "根 pom 当前启用 fan-dependencies、fan-framework、fan-server、fan-module-system、fan-module-infra。",
                "根 pom 当前启用 other-mod。",
            )
            path.write_text(text, encoding="utf-8")
            before = path.read_bytes()
            proc = run(
                path,
                project="fan-idc",
                backend="fan-idc",
                frontend="fan-idc-vue3",
                group="cn.fanstars.fan-idc",
                modules="fan-server",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_bytes(), before)
            self.assertIn("MODULE_LIST", proc.stdout)
            self.assertNotEqual(proc.stdout.strip(), "没有缺键")
            self.assertIn("新模块在根 pom、fan-server、fan-dependencies 三处登记。", text)

    def test_wrapped_enabled_modules_are_present(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            text = FILLED_BOOT.replace(
                "根 pom 当前启用 fan-dependencies、fan-framework、fan-server、fan-module-system、fan-module-infra。",
                "根 pom 当前启用 fan-dependencies、fan-framework、\n    fan-server、fan-module-system、fan-module-infra。",
            )
            path.write_text(text, encoding="utf-8")
            proc = run_filled(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout, "没有缺键\n")

    def test_bare_backend_slash_elsewhere_does_not_count(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            text = FILLED_BOOT.replace("后端：fan-idc/", "后端：other-backend/")
            text = text.replace(
                "工作区 fan-idc 的 openspec/ 在工作区根。",
                "工作区 fan-idc 的 openspec/ 在工作区根。不在 fan-idc/ 内再放一份。",
            )
            path.write_text(text, encoding="utf-8")
            proc = run_filled(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("BACKEND_DIR", proc.stdout)
            self.assertNotEqual(proc.stdout.strip(), "没有缺键")

    def test_invalid_yaml_reports_structure_error_and_exits_1(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text("rules: [bad\n", encoding="utf-8")
            before = path.read_bytes()
            proc = run(path)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertEqual(proc.stdout.splitlines()[0], "结构错误：YAML")
            self.assertNotIn("没有缺键", proc.stdout)
            self.assertEqual(path.read_bytes(), before)

    def test_root_list_reports_yaml_structure_error(self):
        text = (
            "- schema: spec-driven\n"
            "  context: |\n"
            "    基础包 cn.fanstars\n"
            "    后端 demo/\n"
            "    前端 demo-vue3/\n"
            "    模块 demo-server\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text(text, encoding="utf-8")
            before = path.read_bytes()
            proc = run(path)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertEqual(proc.stdout, "结构错误：YAML\n")
            self.assertNotIn("没有缺键", proc.stdout)
            self.assertEqual(path.read_bytes(), before)

    def test_structure_errors_report_paths_and_exit_1(self):
        cases = (
            ("context empty", FULL.replace(CONTEXT_BLOCK, 'context: ""\n'), "context"),
            ("schema null", FULL.replace("schema: spec-driven", "schema:"), "schema"),
            ("rules empty mapping", FULL.replace(RULES_BLOCK, "rules: {}\n"), "rules"),
            ("rules scalar", FULL.replace(RULES_BLOCK, "rules: 文本\n"), "rules"),
            (
                "proposal mapping",
                FULL.replace(RULES_BLOCK, "rules:\n  proposal:\n    - 保留\n    - {a: b}\n"),
                "rules.proposal[1]",
            ),
            (
                "specs empty string",
                FULL.replace(RULES_BLOCK, "rules:\n  proposal:\n    - 保留\n  specs:\n    - ''\n"),
                "rules.specs[0]",
            ),
            (
                "skip_specs mapping",
                FULL.replace(RULES_BLOCK, "rules:\n  proposal:\n    - 保留\n  skip_specs: {a: b}\n"),
                "rules.skip_specs",
            ),
            (
                "proposal empty list",
                FULL.replace(RULES_BLOCK, "rules:\n  proposal: []\n"),
                "rules.proposal",
            ),
            (
                "apply scalar",
                FULL.replace(OPERATIONS_BLOCK, "operations:\n  apply: 标量\n"),
                "operations.apply",
            ),
            (
                "apply empty mapping",
                FULL.replace(OPERATIONS_BLOCK, "operations:\n  apply: {}\n"),
                "operations.apply",
            ),
            (
                "guidance mapping",
                FULL.replace(OPERATIONS_BLOCK, "operations:\n  apply:\n    guidance:\n      - {a: b}\n"),
                "operations.apply.guidance[0]",
            ),
            (
                "guidance empty list",
                FULL.replace(OPERATIONS_BLOCK, "operations:\n  apply:\n    guidance: []\n"),
                "operations.apply.guidance",
            ),
            (
                "guidance null",
                FULL.replace(OPERATIONS_BLOCK, "operations:\n  apply:\n    guidance:\n"),
                "operations.apply.guidance",
            ),
        )
        for label, text, expected_path in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "config.yaml"
                path.write_text(text, encoding="utf-8")
                before = path.read_bytes()
                proc = run(path)
                self.assertEqual(proc.returncode, 1, (label, proc.stderr))
                self.assertEqual(proc.stdout, "结构错误：" + expected_path + "\n", label)
                self.assertNotIn("没有缺键", proc.stdout)
                self.assertEqual(path.read_bytes(), before, label)

    def test_missing_operations_only_reports_missing_key_and_exits_0(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text(FULL.replace(OPERATIONS_BLOCK, ""), encoding="utf-8")
            before = path.read_bytes()
            proc = run(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout, "缺键：operations\n")
            self.assertEqual(path.read_bytes(), before)

    def test_structure_error_wins_over_missing_top_key(self):
        text = FULL.replace(OPERATIONS_BLOCK, "").replace(CONTEXT_BLOCK, 'context: ""\n')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text(text, encoding="utf-8")
            before = path.read_bytes()
            proc = run(path)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertEqual(proc.stdout, "结构错误：context\n")
            self.assertNotIn("缺键：", proc.stdout)
            self.assertNotIn("没有缺键", proc.stdout)
            self.assertEqual(path.read_bytes(), before)

    def test_filled_workspace_template_reports_no_missing_keys(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        text = text.replace("${名}", "fan-idc").replace("${scope}", "fan-idc")
        text = text.replace(
            "  Language: 中文\n",
            "  Language: 中文\n  基础包 cn.fanstars\n  后端 demo/\n  前端 demo-vue3/\n  当前启用 demo-server。\n",
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text(text, encoding="utf-8")
            before = path.read_bytes()
            proc = run(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout, "没有缺键\n")
            self.assertEqual(path.read_bytes(), before)

    def test_shared_checker_returns_structure_errors_and_missing(self):
        self.assertEqual(check(CHECK_BASE), ([], []))
        cases = (
            ("context empty", CHECK_BASE.replace(CONTEXT_BLOCK, 'context: ""\n'), ["context"], []),
            ("schema null", CHECK_BASE.replace("schema: spec-driven", "schema:"), ["schema"], []),
            ("rules empty mapping", CHECK_BASE.replace(RULES_BLOCK, "rules: {}\n"), ["rules"], []),
            (
                "proposal mapping",
                CHECK_BASE.replace(RULES_BLOCK, "rules:\n  proposal:\n    - 保留\n    - {a: b}\n"),
                ["rules.proposal[1]"],
                [],
            ),
            (
                "specs empty string",
                CHECK_BASE.replace(RULES_BLOCK, "rules:\n  proposal:\n    - 保留\n  specs:\n    - ''\n"),
                ["rules.specs[0]"],
                [],
            ),
            (
                "skip_specs mapping",
                CHECK_BASE.replace(RULES_BLOCK, "rules:\n  proposal:\n    - 保留\n  skip_specs: {a: b}\n"),
                ["rules.skip_specs"],
                [],
            ),
            (
                "proposal empty list",
                CHECK_BASE.replace(RULES_BLOCK, "rules:\n  proposal: []\n"),
                ["rules.proposal"],
                [],
            ),
            (
                "apply empty mapping",
                CHECK_BASE.replace(OPERATIONS_BLOCK, "operations:\n  apply: {}\n"),
                ["operations.apply"],
                [],
            ),
            (
                "guidance mapping",
                CHECK_BASE.replace(OPERATIONS_BLOCK, "operations:\n  apply:\n    guidance:\n      - {a: b}\n"),
                ["operations.apply.guidance[0]"],
                [],
            ),
            (
                "guidance null",
                CHECK_BASE.replace(OPERATIONS_BLOCK, "operations:\n  apply:\n    guidance:\n"),
                ["operations.apply.guidance"],
                [],
            ),
            (
                "missing operations",
                CHECK_BASE.replace(OPERATIONS_BLOCK, ""),
                [],
                ["operations"],
            ),
            (
                "missing operations and context error",
                CHECK_BASE.replace(OPERATIONS_BLOCK, "").replace(CONTEXT_BLOCK, 'context: ""\n'),
                ["context"],
                ["operations"],
            ),
            (
                "operation without guidance is allowed",
                CHECK_BASE.replace(OPERATIONS_BLOCK, "operations:\n  apply:\n    other: 值\n"),
                [],
                [],
            ),
        )
        for label, text, errors, missing in cases:
            with self.subTest(label=label):
                self.assertEqual(check(text), (errors, missing))

    def test_shared_checker_reports_yaml_error_without_checking_structure(self):
        errors, missing = check("rules: [bad\n")
        self.assertEqual(errors, ["YAML"])
        self.assertIn("schema", missing)
