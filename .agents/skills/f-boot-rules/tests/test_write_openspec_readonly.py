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
