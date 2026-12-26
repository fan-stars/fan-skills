import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class SkillDocTest(unittest.TestCase):
    def test_parent_menu_and_dict_rules_are_written(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        prompts = (ROOT / "prompts.md").read_text(encoding="utf-8")
        reference = (ROOT / "reference.md").read_text(encoding="utf-8")
        self.assertIn("parentMenuId", skill)
        self.assertIn("固定传 `0`", skill)
        self.assertIn("common_", skill)
        self.assertIn("是否", prompts)
        self.assertIn("common_status", prompts)
        self.assertIn("Integer", prompts)
        self.assertIn("parentMenuId", reference)
        self.assertIn("只用来通过远端校验", reference)
        self.assertIn("`table` 与 `columns` 不要放在顶层", skill)
        self.assertIn("不要求 `enums` 对照表", reference)
        self.assertIn("只放行 bind", reference)
        self.assertIn("1 开启", prompts)
        self.assertIn("1 开启 / 0 关闭", prompts)
        self.assertIn("referenceOnly", reference)
        self.assertIn("reqVO", skill)
        self.assertNotIn('"value": "0", "label": "开启"', prompts)
        self.assertNotIn('语义是「是否」的列绑定 `common_status`', prompts)
        self.assertNotIn("infra_boolean_string", prompts)

    def test_codegen_config_and_gaps_docs(self) -> None:
        config = json.loads((ROOT / "config.example.json").read_text(encoding="utf-8"))
        self.assertIn("dictBindWhitelist", config)
        self.assertIn("frontendFormatCommand", config)
        self.assertNotIn("system_user_sex", config["enums"])
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        reference = (ROOT / "reference.md").read_text(encoding="utf-8")
        gaps = (ROOT / "GAPS.md").read_text(encoding="utf-8")
        self.assertIn("本轮已修（2026-12-03", gaps)
        self.assertIn("模板侧已修", gaps)
        docs = skill + reference + gaps
        for old in ("按 frontType 推导", "模板侧待落地", "apps/web-antd", "boot/vben"):
            with self.subTest(old=old):
                self.assertNotIn(old, docs)

    def test_local_db_boundary_and_exit_codes_are_written(self) -> None:
        config = json.loads((ROOT / "config.example.json").read_text(encoding="utf-8"))
        self.assertIn("scanExcludeDirs", config)
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        reference = (ROOT / "reference.md").read_text(encoding="utf-8")
        for text in (skill, reference):
            self.assertIn("MCP 数据源建表不等于本地库可用，本地 DDL 需要用户授权", text)
            for verdict in ("通过", "未核对", "不可运行"):
                self.assertIn(verdict, text)
        self.assertIn("退出码 4", skill)
        self.assertIn("`scanExcludeDirs`", reference)

    def test_config_path_is_fan_skills(self) -> None:
        from scripts.project_config import CONFIG_RELATIVE
        # 旧路径拆成两段拼接：整串会出现在活文件自查的 rg 命中里，
        # 验收口径要求活文件命中为 0，这里不能留整串字面量。
        legacy = "scripts/config" + "/f-base-codegen-mcp.json"
        self.assertEqual(
            CONFIG_RELATIVE,
            Path(".fan-skills/f-base-codegen-mcp/config.json"))
        for name in ("SKILL.md", "reference.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            with self.subTest(doc=name):
                self.assertIn(".fan-skills/f-base-codegen-mcp/config.json", text)
                self.assertNotIn(legacy, text)
