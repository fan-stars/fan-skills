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
        assert "python3 scripts/write_openspec.py" in boot
        assert ".agents/skills/f-boot-rules/scripts/write_openspec.py" not in boot
        assert "缺键：" in boot
        assert "python3 scripts/write_openspec.py" in init
        assert ".agents/skills/f-boot-rules/scripts/write_openspec.py" not in init
        assert "缺键：" in init

    def test_merge_audit_round_is_documented(self):
        rules = (SKILLS / "f-workspace-rules" / "SKILL.md").read_text(encoding="utf-8")
        init = (INIT / "SKILL.md").read_text(encoding="utf-8")
        git = (GIT / "SKILL.md").read_text(encoding="utf-8")
        prompt = SKILLS / "f-workspace-rules" / "references" / "audit-prompt.md"
        self.assertTrue(prompt.is_file())
        self.assertIn("audit-prompt.md", rules)
        self.assertIn("最多再调整 3 轮", rules)
        self.assertIn("最多再调整 3 轮", init)
        self.assertIn("--database-name", init)
        self.assertNotIn("尖括号槽不填", git)
        self.assertIn("${...} 槽不填", git)
        for name in ("f-workspace-git", "f-workspace-rules", "f-project-runtime-manager"):
            self.assertIn(name, init.split("---", 2)[1])
        self.assertIn("只读审计", init)
        self.assertIn("{server}", init)
        self.assertLess(init.index("子智能体"), init.index("只读审计"))
        audit = prompt.read_text(encoding="utf-8")
        self.assertIn("`无`", audit)
        self.assertIn("`无。`", audit)

    def test_init_skill_separates_mysql_and_redis_passwords(self):
        init = (INIT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("MySQL", init)
        self.assertIn("MYSQL_ROOT_PASSWORD", init)
        self.assertIn("--requirepass", init)
        self.assertIn("FAN_REDIS_PASSWORD", init)
        self.assertRegex(init, r"MySQL[^\n]*口令[^\n]*停")
        self.assertRegex(init, r"没有 `--requirepass`[^\n]*空")
        self.assertNotRegex(
            init,
            r"compose 文件不存在、端口映射读不到、口令读不到：停止",
        )
