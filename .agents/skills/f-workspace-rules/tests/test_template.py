import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "references" / "AGENTS.md"
PROMPT = ROOT / "references" / "merge-prompt.md"
OPENSPEC = ROOT / "references" / "openspec.yaml"

NINE_TITLES = [
    "## 版本与优先级",
    "## 工作区与仓库边界",
    "## 项目概览与目录",
    "## 命令与分支",
    "## 检出与提交",
    "## 阅读与协作",
    "## 红线",
    "## 完成标准",
    "## 修订记录",
]


class TemplateTest(unittest.TestCase):
    def test_generic_template_has_nine_sections(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        titles = [line for line in text.splitlines() if line.startswith("## ")]
        assert "包结构地图" not in titles
        assert "模板、数据库与运行边界" not in titles
        assert titles.index("## 项目概览与目录") < titles.index("## 检出与提交")
        assert "本工作区只有一个 Git 仓" in text
        assert "<<<AGENTS>>>" in PROMPT.read_text(encoding="utf-8")
        assert titles == NINE_TITLES
        assert "<!-- single -->" in text
        assert "<!-- multi -->" in text
        assert "${线名}" in text
        assert "<线名>" not in text
        prompt = PROMPT.read_text(encoding="utf-8")
        assert "<<<CONFIG>>>" in prompt
        assert "<<<REPORT>>>" in prompt
        openspec = OPENSPEC.read_text(encoding="utf-8")
        assert "<!-- project-context -->" in openspec
        assert "<!-- boot-context -->" not in openspec
        assert "设计与任务用规则编号引用 `AGENTS.md`，不粘贴红线全文。" in openspec

    def test_openSpec_rule_scalars_are_strings(self):
        data = yaml.safe_load(OPENSPEC.read_text(encoding="utf-8"))
        proposal = data["rules"]["proposal"]
        assert len(proposal) == 4
        assert any("必须另写 ## 非目标。" in value for value in proposal)
        assert any("skip_specs: true。" in value for value in proposal)
        assert "### Requirement:" in data["rules"]["specs"][0]
        assert "#### Scenario:" in data["rules"]["specs"][0]
        entries = []
        for group in ("proposal", "specs", "tasks"):
            entries.extend(data["rules"][group])
        for operation in data["operations"].values():
            entries.extend(operation["guidance"])
        assert all(isinstance(value, str) and value.strip() for value in entries)
        assert "使用 ### Requirement: 与 #### Scenario:。场景用 - **WHEN** 与 - **THEN**。" in entries
        assert "没有可观察行为变化时，在变更的 .openspec.yaml 写 skip_specs: true。" in entries
