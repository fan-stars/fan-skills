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
        assert "write_templates.py" in git
        assert "--workspace <工作区根>" in git
        assert "只写缺失的" in git
        assert "已有文件不覆盖" in git
        assert "不写规则文件" in git

    def test_merge_audit_round_is_documented(self):
        rules = (SKILLS / "f-workspace-rules" / "SKILL.md").read_text(encoding="utf-8")
        init = (INIT / "SKILL.md").read_text(encoding="utf-8")
        git = (GIT / "SKILL.md").read_text(encoding="utf-8")
        prompt = SKILLS / "f-workspace-rules" / "references" / "audit-prompt.md"
        self.assertTrue(prompt.is_file())
        self.assertIn("audit-prompt.md", rules)
        self.assertIn("最多再调整 3 轮", rules)
        self.assertIn("--prepare", rules)
        self.assertIn("--apply", rules)
        self.assertIn("只读审计", rules)
        self.assertIn("--scaffold", rules)
        self.assertNotIn("尖括号槽不填", git)
        self.assertIn("${...} 槽不填", git)
        for name in ("f-workspace-git", "f-workspace-rules", "f-project-runtime-manager"):
            self.assertIn(name, init.split("---", 2)[1])
        audit = prompt.read_text(encoding="utf-8")
        self.assertIn("`无`", audit)
        self.assertIn("`无。`", audit)

    def test_merge_report_is_informational(self):
        rules = (SKILLS / "f-workspace-rules" / "SKILL.md").read_text(encoding="utf-8")
        init = (INIT / "SKILL.md").read_text(encoding="utf-8")
        merge = (
            SKILLS / "f-workspace-rules" / "references" / "merge-prompt.md"
        ).read_text(encoding="utf-8")
        audit = (
            SKILLS / "f-workspace-rules" / "references" / "audit-prompt.md"
        ).read_text(encoding="utf-8")
        self.assertNotIn("报告段声称删除的句子", audit)
        self.assertIn("报告段只是人类说明", audit)
        checks = audit.split("<checks>", 1)[1].split("</checks>", 1)[0]
        numbered = [
            line.split(".", 1)[0]
            for line in checks.splitlines()
            if line[:1].isdigit()
        ]
        self.assertEqual(numbered, ["1", "2", "3", "4", "5"])
        self.assertIn("5. 允许保留的模式槽", checks)
        self.assertNotIn("6.", checks)
        self.assertIn(
            "`<<<REPORT>>>` 只是人类说明，不参与落盘，不因措辞重试。", merge
        )
        self.assertIn("最多再调整 3 轮", rules)
        self.assertIn("报告措辞不计数", rules)
        self.assertIn("`MODEL_RE`", rules)
        self.assertIn("硬校验", rules)
        self.assertIn("退出码", rules)
        flow = rules.split("## 合并执行", 1)[1]
        steps = [
            "sync.py --prepare",
            "合并子智能体",
            "只读审计子智能体",
            "sync.py --apply",
        ]
        positions = [flow.index(step) for step in steps]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("骨架模式只处理原始模板", rules)
        self.assertIn(
            "已有自定义内容的 `AGENTS.md` 或 `openspec/config.yaml` 不走骨架模式", rules
        )
        self.assertIn("按下面的合并执行处理", rules)
        self.assertNotIn("只读审计", init)
        self.assertNotIn("子智能体", init)

    def test_init_uses_deterministic_scaffold_without_merge_agents(self):
        init = (INIT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("--scaffold", init)
        self.assertIn("--database-name", init)
        self.assertIn("project.yaml", init)
        self.assertIn("check-project.py", init)
        self.assertIn("先写并校验", init)
        self.assertIn("不覆盖", init)
        self.assertNotIn("只读审计", init)
        self.assertNotIn("子智能体", init)
        self.assertNotIn("最多再调整 3 轮", init)
        self.assertNotIn("--prepare", init)
        self.assertNotIn("--apply", init)
        self.assertLess(init.index("project.yaml"), init.index("--scaffold"))
        self.assertLess(init.index("--scaffold"), init.index("check-project.py"))
        self.assertIn("{server}", init)
        self.assertIn("没有缺键", init)
        self.assertIn("结构错误：", init)
        self.assertIn("退出 0", init)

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
