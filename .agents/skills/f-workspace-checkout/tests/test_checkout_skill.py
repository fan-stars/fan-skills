#!/usr/bin/env python3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SKILL_PHRASES = (
    "RED-CO-01",
    "git check-ignore",
    "同时开发",
    ".worktrees",
    "featurePattern",
    "停下来说明缺公式",
    "不调用",
    "f-boot-agents",
    "dialects.yaml",
    "测试线不存在",
)

AGENTS_TITLES = (
    "规范版本：v1.0.0",
    "工作区与仓库边界",
    "检出与提交",
    "项目概览与目录",
    "开发、验证与分支",
    "阅读路由与协作",
    "红线与完成标准",
    "修订记录",
)


def read_text(relative):
    path = ROOT / relative
    if not path.is_file():
        raise AssertionError(f"{relative} 不存在")
    return path.read_text(encoding="utf-8")


class TestCheckoutSkillText(unittest.TestCase):
    def test_skill_locks_checkout_rules(self):
        text = read_text("SKILL.md")
        for phrase in SKILL_PHRASES:
            self.assertIn(phrase, text)

    def test_branch_lookup_sentence_uses_dev_line(self):
        text = read_text("SKILL.md")
        self.assertIn("「那三个键」不是查找清单", text)
        lookup = next(
            line for line in text.splitlines() if "要决定子仓开发线或分支名时" in line
        )
        self.assertIn("git.branches.devLine", lookup)

    def test_agents_template_has_eight_blocks(self):
        text = read_text("references/AGENTS.md")
        for title in AGENTS_TITLES:
            self.assertIn(title, text)

    def test_openspec_template_has_project_context_marker(self):
        text = read_text("references/openspec.yaml")
        self.assertIn("<!-- project-context -->", text)

    def test_three_files_omit_boot_package(self):
        for relative in (
            "SKILL.md",
            "references/AGENTS.md",
            "references/openspec.yaml",
        ):
            self.assertNotIn("cn.iocoder.yudao", read_text(relative))
