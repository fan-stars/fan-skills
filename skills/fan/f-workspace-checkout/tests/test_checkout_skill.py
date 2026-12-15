#!/usr/bin/env python3
import subprocess
import sys
import tempfile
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
    "remote-tracking",
    "不得自动 fetch",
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
    def test_remote_only_test_line_can_be_discovered_and_tracked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            remote = root / "remote.git"
            seed = root / "seed"
            clone = root / "clone"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            subprocess.run(["git", "init", "-b", "master", str(seed)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.name", "Checkout Test"], check=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.email", "checkout@example.test"], check=True)
            (seed / "base.txt").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "base.txt"], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "base"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "branch", "feature/test"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "push", str(remote), "master", "feature/test"], check=True, capture_output=True)
            subprocess.run(["git", "clone", str(remote), str(clone)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(clone), "config", "user.name", "Checkout Test"], check=True)
            subprocess.run(["git", "-C", str(clone), "config", "user.email", "checkout@example.test"], check=True)

            local = subprocess.run(
                ["git", "-C", str(clone), "show-ref", "--verify", "--quiet", "refs/heads/feature/test"]
            )
            self.assertNotEqual(local.returncode, 0, "test line must initially exist only remotely")
            remote_ref = subprocess.run(
                ["git", "-C", str(clone), "show-ref", "--verify", "--quiet", "refs/remotes/origin/feature/test"]
            )
            self.assertEqual(remote_ref.returncode, 0, "known origin ref should expose remote-only test line")
            self.assertIn("origin/feature/test", read_text("SKILL.md"))

            subprocess.run(
                ["git", "-C", str(clone), "switch", "--track", "-c", "feature/test", "origin/feature/test"],
                check=True,
                capture_output=True,
                text=True,
            )
            config = subprocess.run(
                ["git", "-C", str(clone), "config", "--get", "branch.feature/test.remote"],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(config.stdout.strip(), "origin")
            merge = subprocess.run(
                ["git", "-C", str(clone), "config", "--get", "branch.feature/test.merge"],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(merge.stdout.strip(), "refs/heads/feature/test")
            current = subprocess.run(
                ["git", "-C", str(clone), "branch", "--show-current"],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(current.stdout.strip(), "feature/test")

    def test_skill_locks_checkout_rules(self):
        text = read_text("SKILL.md")
        for phrase in SKILL_PHRASES:
            self.assertIn(phrase, text)

    def test_branch_lookup_sentence_uses_dev_line(self):
        text = read_text("SKILL.md")
        self.assertIn("分支名查询遵守下方 profile 读取限制", text)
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


SCRIPT = ROOT / "scripts" / "sync.py"

CHECKOUT_SENTENCES = (
    "检出与提交遵守本工作区 AGENTS.md 的 RED-CO-01 至 RED-CO-05。",
    "祖仓不切分支、不建 worktree。祖仓提交只包含当前会话在本工作区改过的路径。",
    "子仓主检出被占用时，后到的任务使用该子仓根目录的 .worktrees/，且该目录必须已被忽略。",
)

RED_CO_01 = (
    "祖仓一直停在 `master`。不为任务切分支，不建 worktree。发现祖仓不在 `master` 上就停，不自行切回。"
)


def run_sync(workspace, apply=False):
    command = [sys.executable, str(SCRIPT), "--workspace", str(workspace)]
    if apply:
        command.append("--apply")
    return subprocess.run(command, capture_output=True, text=True)


def headings(text):
    return [line for line in text.splitlines() if line.startswith("## ")]


class TestSyncCheckout(unittest.TestCase):
    def test_apply_missing_agents_writes_eight_block_template(self):
        template = read_text("references/AGENTS.md")
        openspec = read_text("references/openspec.yaml")
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            dry = run_sync(workspace)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn("would-add: ## 检出与提交", dry.stdout)
            self.assertIn("would-add: ## 红线与完成标准", dry.stdout)
            self.assertFalse((workspace / "AGENTS.md").exists())
            self.assertFalse((workspace / "openspec" / "config.yaml").exists())

            applied = run_sync(workspace, apply=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            written = (workspace / "AGENTS.md").read_text(encoding="utf-8")
            for title in AGENTS_TITLES:
                self.assertIn(title, written)
            self.assertEqual(written, template)
            self.assertEqual(
                (workspace / "openspec" / "config.yaml").read_text(encoding="utf-8"),
                openspec,
            )

    def test_existing_file_appends_checkout_section_at_end(self):
        original = "# 已有\n\n## 工作区\n\n正文。\n\n## 红线\n\n- 已有规则。\n"
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            path = workspace / "AGENTS.md"
            path.write_text(original, encoding="utf-8")
            dry = run_sync(workspace)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn("would-add: ## 检出与提交", dry.stdout)
            self.assertNotIn("规范版本", dry.stdout)
            self.assertEqual(path.read_text(encoding="utf-8"), original)

            applied = run_sync(workspace, apply=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            updated = path.read_text(encoding="utf-8")
            self.assertTrue(updated.startswith(original))
            self.assertEqual(
                headings(updated),
                ["## 工作区", "## 红线", "## 检出与提交"],
            )
            self.assertIn(f"- `RED-CO-01` {RED_CO_01}", updated)
            self.assertEqual(updated.count("RED-CO-01"), 1)
            self.assertLess(updated.index("## 红线"), updated.index("## 检出与提交"))

    def test_second_apply_keeps_bytes_and_dry_run_is_unchanged(self):
        original = "# 已有\n\n## 工作区\n\n正文。\n"
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            path = workspace / "AGENTS.md"
            path.write_text(original, encoding="utf-8")
            first = run_sync(workspace, apply=True)
            self.assertEqual(first.returncode, 0, first.stderr)
            snapshot = {
                item.relative_to(workspace).as_posix(): item.read_bytes()
                for item in workspace.rglob("*")
                if item.is_file()
            }
            second = run_sync(workspace, apply=True)
            self.assertEqual(second.returncode, 0, second.stderr)
            again = {
                item.relative_to(workspace).as_posix(): item.read_bytes()
                for item in workspace.rglob("*")
                if item.is_file()
            }
            self.assertEqual(again, snapshot)
            dry = run_sync(workspace)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertEqual(dry.stdout, "unchanged\n")
            self.assertEqual(dry.stderr, "")
            after_dry = {
                item.relative_to(workspace).as_posix(): item.read_bytes()
                for item in workspace.rglob("*")
                if item.is_file()
            }
            self.assertEqual(after_dry, snapshot)

    def test_config_appends_checkout_sentences_without_duplicating_contract_or_package(self):
        config = (
            "schema: spec-driven\n"
            "context: |\n"
            "  OpenSpec 结构标题保持英文：\n"
            "  基础包 cn.iocoder.yudao。\n"
            "  已有 skip_specs: true 与英文 MUST 或 SHALL。\n"
            "rules:\n"
            "  proposal:\n"
            "    - 已有规则\n"
            "  specs:\n"
            "    - 已有规格\n"
        )
        agents = f"# AGENTS.md\n\n## 红线\n\n- `RED-CO-01` {RED_CO_01}\n"
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            (workspace / "AGENTS.md").write_text(agents, encoding="utf-8")
            path = workspace / "openspec" / "config.yaml"
            path.parent.mkdir()
            path.write_text(config, encoding="utf-8")
            applied = run_sync(workspace, apply=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            updated = path.read_text(encoding="utf-8")
            self.assertEqual(config.count("结构标题保持英文"), updated.count("结构标题保持英文"))
            self.assertEqual(config.count("cn.iocoder.yudao"), updated.count("cn.iocoder.yudao"))
            for sentence in CHECKOUT_SENTENCES:
                self.assertIn(sentence, updated)
            self.assertIn("已有规则", updated)
            self.assertIn("已有规格", updated)
            self.assertNotIn("正文中文，英文标题不改写", updated)
            self.assertEqual((workspace / "AGENTS.md").read_text(encoding="utf-8"), agents)

    def test_file_without_version_line_stays_without_version(self):
        original = "# 旧文件\n\n## 项目概述\n\n没有版本行。\n"
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            path = workspace / "AGENTS.md"
            path.write_text(original, encoding="utf-8")
            applied = run_sync(workspace, apply=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            updated = path.read_text(encoding="utf-8")
            self.assertNotIn("规范版本", updated)
            self.assertIn("## 检出与提交", updated)

    def test_keep_local_preserves_different_wording(self):
        agents = "# AGENTS.md\n\n## 红线\n\n- `RED-CO-01` 本地不同措辞。\n"
        config = (
            "schema: spec-driven\n"
            "context: |\n"
            "  OpenSpec 结构标题保持英文：\n"
            "  skip_specs: true\n"
            "  英文 MUST 或 SHALL。\n"
            "  检出与提交遵守本工作区 AGENTS.md 的 RED-CO-01 至 RED-CO-05。\n"
            "  祖仓不切分支、不建 worktree。祖仓提交只包含当前会话在本工作区改过的路径。\n"
            "  子仓主检出被占用时，后到的任务使用该子仓根目录的 .worktrees/，且该目录必须已被忽略。\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            path = workspace / "AGENTS.md"
            path.write_text(agents, encoding="utf-8")
            config_path = workspace / "openspec" / "config.yaml"
            config_path.parent.mkdir()
            config_path.write_text(config, encoding="utf-8")
            applied = run_sync(workspace, apply=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            self.assertIn("keep-local: RED-CO-01", applied.stdout)
            self.assertEqual(path.read_text(encoding="utf-8"), agents)
            self.assertNotIn("祖仓一直停在", path.read_text(encoding="utf-8"))

    def test_version_minor_bump_route_row_and_declaration(self):
        agents = (
            "# AGENTS.md\n"
            "\n"
            "- 规范版本：v1.7.0\n"
            "- 修订：2026-12-12 旧说明。\n"
            "\n"
            "## 阅读路由\n"
            "\n"
            "| 要做的事 | 读 |\n"
            "|---|---|\n"
            "| 判断能不能做 | 本文件红线 |\n"
            "\n"
            "## 协作关系\n"
            "\n"
            "产物已遵循 [AGENTS.md](AGENTS.md) v1.7.0；如有冲突以 AGENTS.md 为准。\n"
            "\n"
            "## 红线\n"
            "\n"
            "- `RED-MOD-01` 旧规则。\n"
            "\n"
            "## 修订记录\n"
            "\n"
            "| 版本 | 日期 | 说明 |\n"
            "|---|---|---|\n"
            "| v1.7.0 | 2026-12-12 | 旧行。 |\n"
        )
        config = (
            "schema: spec-driven\n"
            "context: |\n"
            "  OpenSpec 结构标题保持英文：\n"
            "  skip_specs: true\n"
            "  MUST 或 SHALL\n"
            "  检出与提交遵守本工作区 AGENTS.md 的 RED-CO-01 至 RED-CO-05。\n"
            "  祖仓不切分支、不建 worktree。祖仓提交只包含当前会话在本工作区改过的路径。\n"
            "  子仓主检出被占用时，后到的任务使用该子仓根目录的 .worktrees/，且该目录必须已被忽略。\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            path = workspace / "AGENTS.md"
            path.write_text(agents, encoding="utf-8")
            config_path = workspace / "openspec" / "config.yaml"
            config_path.parent.mkdir()
            config_path.write_text(config, encoding="utf-8")
            dry = run_sync(workspace)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn("would-add: ## 检出与提交", dry.stdout)
            self.assertIn("would-add: 检出和祖仓提交", dry.stdout)
            self.assertIn("would-add: 规范版本：v1.8.0", dry.stdout)
            self.assertEqual(path.read_text(encoding="utf-8"), agents)

            applied = run_sync(workspace, apply=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            updated = path.read_text(encoding="utf-8")
            self.assertIn("- 规范版本：v1.8.0\n", updated)
            self.assertIn("v1.8.0", updated.split("## ", 1)[0])
            revision = next(line for line in updated.splitlines() if line.startswith("- 修订："))
            self.assertIn("v1.8.0", revision)
            self.assertIn("已遵循 [AGENTS.md](AGENTS.md) v1.8.0", updated)
            self.assertIn("| v1.7.0 | 2026-12-12 | 旧行。 |", updated)
            self.assertIn("| v1.8.0 |", updated)
            self.assertIn("| 判断能不能做 | 本文件红线 |", updated)
            self.assertIn("| 检出和祖仓提交 | `f-workspace-checkout` |", updated)
            self.assertEqual(updated.count("RED-CO-01"), 1)
            self.assertLess(updated.index("## 红线"), updated.index("## 检出与提交"))
            self.assertEqual(
                headings(updated),
                ["## 阅读路由", "## 协作关系", "## 红线", "## 修订记录", "## 检出与提交"],
            )
            second = run_sync(workspace, apply=True)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(path.read_text(encoding="utf-8"), updated)
            self.assertEqual(updated.count("规范版本：v1.8.0"), 1)
            self.assertNotIn("规范版本：v1.9.0", path.read_text(encoding="utf-8"))

    def test_spec_planning_root_does_not_create_openspec_config(self):
        original = (
            "# AGENTS.md — fan-idc 工作区\n"
            "\n"
            "| `spec/` | 规范提案目录（OpenSpec 约定）：`spec/changes/{change-id}/` 存提案。 |\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            path = workspace / "AGENTS.md"
            path.write_text(original, encoding="utf-8")
            dry = run_sync(workspace)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertNotIn("openspec/config.yaml", dry.stdout)
            self.assertIn("would-add: ## 检出与提交", dry.stdout)
            applied = run_sync(workspace, apply=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            self.assertFalse((workspace / "openspec" / "config.yaml").exists())
            updated = path.read_text(encoding="utf-8")
            self.assertIn("## 检出与提交", updated)
            self.assertNotIn("规范版本", updated)

    def test_workspace_root_ignores_reference_and_nested_git(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".git").mkdir()
            workspace = root / "ws"
            workspace.mkdir()
            agents = workspace / "AGENTS.md"
            agents.write_text("# 工作区\n\n## 工作区\n\n正文。\n", encoding="utf-8")
            reference = workspace / "reference" / "other"
            reference.mkdir(parents=True)
            reference_agents = reference / "AGENTS.md"
            reference_agents.write_text("# 参考\n\n没有检出节。\n", encoding="utf-8")
            child = workspace / "child"
            (child / ".git").mkdir(parents=True)
            child_agents = child / "AGENTS.md"
            child_agents.write_text("# 子仓\n\n没有检出节。\n", encoding="utf-8")

            from_reference = run_sync(reference, apply=True)
            self.assertEqual(from_reference.returncode, 0, from_reference.stderr)
            self.assertIn("## 检出与提交", agents.read_text(encoding="utf-8"))
            self.assertEqual(reference_agents.read_text(encoding="utf-8"), "# 参考\n\n没有检出节。\n")
            self.assertEqual(child_agents.read_text(encoding="utf-8"), "# 子仓\n\n没有检出节。\n")
            self.assertFalse((reference / "openspec" / "config.yaml").exists())
            self.assertFalse((child / "openspec" / "config.yaml").exists())

            nested = root / "other-ws"
            nested.mkdir()
            nested_agents = nested / "AGENTS.md"
            nested_agents.write_text("# 另一工作区\n\n## 甲\n\n正文。\n", encoding="utf-8")
            nested_child = nested / "repo"
            (nested_child / ".git").mkdir(parents=True)
            nested_child_agents = nested_child / "AGENTS.md"
            nested_child_agents.write_text("# 嵌套\n", encoding="utf-8")
            from_child = run_sync(nested_child, apply=True)
            self.assertEqual(from_child.returncode, 0, from_child.stderr)
            self.assertIn("## 检出与提交", nested_agents.read_text(encoding="utf-8"))
            self.assertEqual(nested_child_agents.read_text(encoding="utf-8"), "# 嵌套\n")

    def test_missing_skip_specs_and_contract_follow_key_sentences(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            (workspace / "AGENTS.md").write_text(
                f"# AGENTS.md\n\n- `RED-CO-01` {RED_CO_01}\n",
                encoding="utf-8",
            )
            path = workspace / "openspec" / "config.yaml"
            path.parent.mkdir()
            path.write_text(
                "schema: spec-driven\n"
                "context: |\n"
                "  OpenSpec 结构标题与规范关键词保持英文（SHALL / MUST）。\n"
                "rules:\n"
                "  proposal:\n"
                "    - 已有\n"
                "  specs:\n"
                "    - 已有规格\n",
                encoding="utf-8",
            )
            applied = run_sync(workspace, apply=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            updated = path.read_text(encoding="utf-8")
            self.assertNotIn("结构标题保持英文", updated)
            self.assertIn("skip_specs: true", updated)
            self.assertNotIn("需求正文必须含有英文 MUST 或 SHALL", updated)
            for sentence in CHECKOUT_SENTENCES:
                self.assertIn(sentence, updated)

        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            (workspace / "AGENTS.md").write_text(
                f"# AGENTS.md\n\n- `RED-CO-01` {RED_CO_01}\n",
                encoding="utf-8",
            )
            path = workspace / "openspec" / "config.yaml"
            path.parent.mkdir()
            path.write_text(
                "schema: spec-driven\n"
                "context: |\n"
                "  行为 SHALL 已写在正文。\n"
                "rules:\n"
                "  proposal:\n"
                "    - 已有\n"
                "  specs:\n"
                "    - 已有规格\n",
                encoding="utf-8",
            )
            applied = run_sync(workspace, apply=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            updated = path.read_text(encoding="utf-8")
            self.assertIn("OpenSpec 结构标题保持英文：", updated)
            self.assertEqual(updated.count("结构标题保持英文"), 1)
            self.assertIn("skip_specs: true", updated)
            self.assertNotIn("需求正文必须含有英文 MUST 或 SHALL", updated)
            for sentence in CHECKOUT_SENTENCES:
                self.assertIn(sentence, updated)

