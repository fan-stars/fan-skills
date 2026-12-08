"""check-profile.py 的行为测试。

每个夹具一个用例，断言退出码与关键输出。夹具在 tests/fixtures/ 下，是产品工作区真实
profile 的拷贝，不是引用。
"""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
LIB_ROOT = TESTS_DIR.parent
SCRIPT = LIB_ROOT / ".agents" / "skills" / "f-fan-base-workflow" / "scripts" / "check-profile.py"
FIXTURES = TESTS_DIR / "fixtures"


def run_fixture(name: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(FIXTURES / name / "profile.yaml")],
        capture_output=True,
        text=True,
        check=False,
    )


def load_module():
    spec = importlib.util.spec_from_file_location("check_profile", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ScriptExistsTest(unittest.TestCase):
    def test_script_present(self):
        self.assertTrue(SCRIPT.is_file(), SCRIPT)


class OkFixtureTest(unittest.TestCase):
    def test_ok_demo(self):
        result = run_fixture("ok_demo")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "")

    def test_ok_mcp(self):
        result = run_fixture("ok_mcp")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "")

    def test_local_md_plain_bullet_not_flagged(self):
        """local.md 里没有 RED 编号的普通描述条目不得被判违规。"""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "profile.yaml"
            shutil.copy(FIXTURES / "ok_mcp" / "profile.yaml", target)
            (Path(tmp) / "local.md").write_text(
                "# 本仓加严规则\n\n- 提交前先跑 check-profile.py，不加严任何红线。\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(target)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stdout, "")


class BadFixtureTest(unittest.TestCase):
    def test_bad_version(self):
        result = run_fixture("bad_version")
        self.assertEqual(result.returncode, 1)
        self.assertIn("version 必须为 1", result.stdout)

    def test_bad_missing_key(self):
        result = run_fixture("bad_missing_key")
        self.assertEqual(result.returncode, 1)
        self.assertIn("缺少必填键：paths.sqlReadme", result.stdout)

    def test_profile_with_fmtDir_forbidden(self):
        """退役键 paths.fmtDir 残留必须失败。"""
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(FIXTURES / "profile-with-fmtDir.yaml")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        combined = result.stdout + result.stderr
        self.assertIn("fmtDir", combined)

    def test_bad_errorcode_nested(self):
        """回归点：嵌套形 errorCode 必须被捕获，不能只看末级键名。"""
        result = run_fixture("bad_errorcode")
        self.assertEqual(result.returncode, 1)
        self.assertIn("禁止键：errorCode.next", result.stdout)

    def test_bad_abs_path(self):
        result = run_fixture("bad_abs_path")
        self.assertEqual(result.returncode, 1)
        self.assertIn("/root/x/sql.md", result.stdout)

    def test_bad_secret(self):
        result = run_fixture("bad_secret")
        self.assertEqual(result.returncode, 1)
        self.assertIn("apiKey", result.stdout)
        self.assertIn("疑似口令或令牌", result.stdout)

    def test_bad_local_md(self):
        result = run_fixture("bad_local_md")
        self.assertEqual(result.returncode, 1)
        self.assertIn("未登记", result.stdout)
        self.assertIn("RED-ERR-01", result.stdout)

    def test_bad_missing_localrules(self):
        result = run_fixture("bad_missing_localrules")
        self.assertEqual(result.returncode, 1)
        self.assertIn("localRules 指向的文件不存在", result.stdout)


class RedlineDriftTest(unittest.TestCase):
    """红线互见：id 集合、summary、sha256 与版本区间。"""

    AGENTS = "规范版本：v1.3.0\n\n- `RED-MOD-01` 新 module 只依赖 starter 与 common。\n"

    def run_redlines(self, redlines: str, agents: str = AGENTS):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copy(FIXTURES / "ok_demo" / "profile.yaml", root / "profile.yaml")
            (root / "AGENTS.md").write_text(agents, encoding="utf-8")
            (root / "redlines.md").write_text(redlines, encoding="utf-8")
            return subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    str(root / "profile.yaml"),
                    f"--agents={root / 'AGENTS.md'}",
                    f"--redlines={root / 'redlines.md'}",
                ],
                capture_output=True,
                text=True,
                check=False,
            )

    def header(self, lower="1.3.0", upper="2.0.0"):
        return f"# 红线指纹\n\n适用 `AGENTS.md` 版本区间：`>={lower} <{upper}`\n\n| id | summary | sha256 |\n|---|---|---|\n"

    def test_summary_mismatch(self):
        import hashlib

        digest = hashlib.sha256("- `RED-MOD-01` 新 module 只依赖 starter 与 common。".encode()).hexdigest()
        result = self.run_redlines(self.header() + f"| RED-MOD-01 | 别的摘要 | {digest} |\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("summary 与 AGENTS.md 不一致", result.stdout)

    def test_missing_id_in_table(self):
        result = self.run_redlines(self.header() + "| RED-MOD-02 | 新模块登记 | " + "0" * 64 + " |\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("id 集合与 AGENTS.md 不一致", result.stdout)

    def test_version_out_of_range(self):
        result = self.run_redlines(self.header("1.4.0", "2.0.0") + "| RED-MOD-01 | 新 module 只依赖 starter 与 common | " + "0" * 64 + " |\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("版本区间不含 AGENTS.md", result.stdout)


class SecretHeuristicTest(unittest.TestCase):
    def test_legal_values_are_not_secrets(self):
        """合法值不得被当成 base64 口令：前端目录、release 分支、提交模板、包名。"""
        looks_like_secret = load_module().looks_like_secret
        for value in (
            "yudao-ui-admin-vue3",
            "release/mcp/master",
            "release/mcp/*",
            "master-test",
            "type(boot-mini): 中文摘要",
            "type(boot-mini-mcp): 中文摘要",
            "cn.iocoder.yudao",
        ):
            self.assertFalse(looks_like_secret(value), value)

    def test_secret_markers_are_secrets(self):
        looks_like_secret = load_module().looks_like_secret
        for value in (
            "SECRET123",
            "ghp_abcdefghijklmnop",
            "AbCdEfGhIjKlMnOpQrStUvWxYz0123456789+/abcd",
        ):
            self.assertTrue(looks_like_secret(value), value)

    def test_hex_heuristic_boundary(self):
        """已知边界：全小写十六进制先命中 SAFE_VALUE_RE，纯大写十六进制又因缺小写不命中 B64。

        脚本按任务要求逐字照抄，这里固化当前行为，不作为「口令一定能抓到」的承诺。
        """
        looks_like_secret = load_module().looks_like_secret
        self.assertFalse(looks_like_secret("0123456789abcdef0123456789abcdef"))
        self.assertFalse(looks_like_secret("0123456789ABCDEF0123456789ABCDEF"))


if __name__ == "__main__":
    unittest.main()
