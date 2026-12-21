import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INIT = ROOT.parent / "f-boot-init"
RENDER = [sys.executable, str(ROOT / "scripts/render.py")]
SYNC = [sys.executable, str(ROOT / "scripts/sync_agents.py")]


def run_render(dialect):
    proc = subprocess.run(
        RENDER + [
            "--dialect", dialect,
            "--categories", "workspace,backend,admin-vue3",
            "--agents-version", "v1.10.2",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise AssertionError(proc.stderr)
    return proc.stdout


def run_sync(path, categories="workspace"):
    return subprocess.run(
        SYNC + [
            "--agents", str(path),
            "--dialect", "fan",
            "--categories", categories,
        ],
        check=False,
        capture_output=True,
        text=True,
    )


class RenderOrderTest(unittest.TestCase):
    def test_render_order(self):
        out = run_render("fan")
        assert out.index("包结构地图") < out.index("阅读与协作")
        assert "模板来源" in (ROOT / "references/boundaries.md").read_text(encoding="utf-8")
        assert "红线后三节" not in (INIT / "reference.md").read_text(encoding="utf-8")
        assert out.index("fan-server →") < out.index("## 包结构地图")
        assert out.index("## 包结构地图") < out.index("## 阅读与协作")
        assert out.index("## 阅读与协作") < out.index("\n## 红线\n")
        assert out.index("\n## 红线\n") < out.index("\n## 完成标准")

    def test_boundaries_has_three_headings(self):
        text = (ROOT / "references/boundaries.md").read_text(encoding="utf-8")
        assert text.index("### 模板来源") < text.index("### 数据库安全边界")
        assert text.index("### 数据库安全边界") < text.index("### 运行与编码期配置")
        assert "${库名}" in text

    def test_sync_matches_exact_redline_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AGENTS.md"
            path.write_text(
                "- 规范版本：v1.10.2\n\n"
                "说明里出现 ## 红线 这几个字。\n\n"
                "## 红线\n\n"
                "## 完成标准\n\n"
                "- 一条\n",
                encoding="utf-8",
            )
            proc = run_sync(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            text = path.read_text(encoding="utf-8")
            self.assertIn("说明里出现 ## 红线 这几个字。", text)
            heading = text.index("\n## 红线\n")
            git = text.index("- `RED-GIT-01`")
            done = text.index("## 完成标准")
            self.assertLess(heading, git)
            self.assertLess(git, done)
            self.assertNotIn("RED-MOD-01", text)
            self.assertNotIn("退回子串匹配", proc.stdout)

    def test_fan_profile_names(self):
        out = run_render("fan")
        self.assertIn("application-fan-local.yaml", out)
        self.assertIn("${business}", out)
        self.assertNotIn("${业务}", out)
        self.assertNotIn("application-local.yaml", out)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AGENTS.md"
            path.write_text(
                "- 规范版本：v1.0.0\n\n## 红线\n\n## 完成标准\n",
                encoding="utf-8",
            )
            proc = run_sync(path, "workspace,backend,admin-vue3")
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            text = path.read_text(encoding="utf-8")
            self.assertIn("application-fan-local.yaml", text)
            self.assertNotIn("application-local.yaml", text)

    def test_sync_falls_back_to_substring(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AGENTS.md"
            path.write_text(
                "- 规范版本：v1.10.2\n\n"
                "## 红线与完成标准\n\n"
                "## 其他\n",
                encoding="utf-8",
            )
            proc = run_sync(path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("退回子串匹配", proc.stdout)
            text = path.read_text(encoding="utf-8")
            self.assertIn("## 红线与完成标准\n", text)
            self.assertLess(text.index("- `RED-GIT-01`"), text.index("## 其他"))
            self.assertNotIn("RED-MOD-01", text)
            self.assertIn("- `RED-SPEC-01`", text)
