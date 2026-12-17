import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
RULES = SKILLS / "f-boot-rules"
INIT = SKILLS / "f-boot-init"
GIT = SKILLS / "f-workspace-git"


class WriterDocsTest(unittest.TestCase):
    def test_skills_name_the_new_order(self):
        boot = (RULES / "SKILL.md").read_text(encoding="utf-8")
        init = (INIT / "SKILL.md").read_text(encoding="utf-8")
        git = (GIT / "SKILL.md").read_text(encoding="utf-8")
        assert "文件已存在时只报告" in boot
        assert "boundaries.md" in init
        assert "rev-parse --show-toplevel" in git
        assert "write_openspec.py" in boot
        assert "缺键：" in boot
        assert "write_openspec.py" in init
        assert "缺键：" in init
