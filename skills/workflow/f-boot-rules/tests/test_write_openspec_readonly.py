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


def run(out):
    return subprocess.run(
        SCRIPT + [
            "--out", str(out),
            "--dialect", "fan",
            "--project", "demo",
            "--backend", "demo",
            "--frontend", "demo-vue3",
            "--group", "cn.fanstars.demo",
            "--modules", "demo-server",
            "--base-package", "cn.fanstars",
        ],
        check=False,
        capture_output=True,
        text=True,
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
