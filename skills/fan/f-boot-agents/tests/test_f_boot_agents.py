#!/usr/bin/env python3
import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RENDER = ROOT / "scripts" / "render.py"
SYNC = ROOT / "scripts" / "sync_agents.py"
WRITE = ROOT / "scripts" / "write_openspec.py"
CATS = "workspace,backend,admin-vue3"


def run(cmd, check=True):
    return subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True, check=check
    )


def render(dialect, version="v1.4.0"):
    r = run(
        [
            "python3",
            str(RENDER),
            "--dialect",
            dialect,
            "--categories",
            CATS,
            "--agents-version",
            version,
        ]
    )
    return r.stdout


class TestRender(unittest.TestCase):
    def test_dialect_placeholders(self):
        for dialect, server, deps, common, fw in (
            ("fan", "fan-server", "fan-dependencies", "fan-common", "fan-framework/**"),
            ("yudao", "yudao-server", "yudao-dependencies", "yudao-common", "yudao-framework/**"),
        ):
            out = render(dialect)
            self.assertIn(f"`{server}`", out)
            # RED-MOD-02 has server and dependencies
            mod02 = next(ln for ln in out.splitlines() if ln.startswith("- `RED-MOD-02`"))
            self.assertIn(server, mod02)
            self.assertIn(deps, mod02)
            dep01 = next(ln for ln in out.splitlines() if ln.startswith("- `RED-DEP-01`"))
            self.assertIn(common, dep01)
            fw01 = next(ln for ln in out.splitlines() if ln.startswith("- `RED-FW-01`"))
            self.assertIn(fw, fw01)
            mod03 = next(ln for ln in out.splitlines() if ln.startswith("- `RED-MOD-03`"))
            self.assertIn("application-dev.yaml", mod03)

    def test_git02_merge_clause(self):
        out = render("fan")
        git02 = next(ln for ln in out.splitlines() if ln.startswith("- `RED-GIT-02`"))
        self.assertIn("合并提交除外，保留 git 默认信息", git02)

    def test_skill_names_not_old(self):
        out = render("yudao")
        rest01 = next(ln for ln in out.splitlines() if ln.startswith("- `RED-REST-01`"))
        self.assertIn("f-boot-backend", rest01)
        codegen = next(ln for ln in out.splitlines() if ln.startswith("- `RED-CODEGEN-01`"))
        self.assertIn("f-boot-workflow", codegen)
        self.assertNotIn("f-fan-base-", out)

    def test_render_rejects_base_package(self):
        r = run(
            [
                "python3",
                str(RENDER),
                "--dialect",
                "fan",
                "--categories",
                CATS,
                "--agents-version",
                "v1.5.0",
                "--base-package",
                "cn.fanstars",
            ],
            check=False,
        )
        self.assertEqual(r.returncode, 2)

    def test_skill_md_matches_write_openspec_args(self):
        skill = (ROOT / "SKILL.md").read_text()
        tokens = [t for t in ("--base-package", "{mqModule}", "BASE_PACKAGE") if t in skill]
        self.assertEqual(len(tokens), 3, tokens)

    def test_skill_stops_without_red_co_01(self):
        skill = (ROOT / "SKILL.md").read_text()
        self.assertNotIn("不存在时写出骨架", skill)
        self.assertNotIn("目标已存在则停、不改", skill)
        self.assertIn("没有 `RED-CO-01`", skill)
        self.assertIn("不得用 16 节顺序覆盖已有骨架", skill)
        self.assertIn("先跑 `f-workspace-checkout`", skill)
        self.assertIn("不调用脚本", skill)
        self.assertIn("不自己写入这五条", skill)
        self.assertIn("配置不存在时退出码 2", skill)
        self.assertIn("本次 `--base-package` 已在 `context` 时停", skill)
        self.assertIn("没有基础包时才追加", skill)

    def test_chapters_point_checkout_away_from_workflow(self):
        chapters = (ROOT / "references" / "chapters.md").read_text()
        rendered = render("yudao").split("---MODULE---", 1)[1].split("---CHAPTERS---", 1)[0]
        for text in (chapters, rendered):
            self.assertIn(
                "| `f-boot-workflow` | 分支拓扑、格式化、样式、codegen 核对 |",
                text,
            )
            self.assertNotIn("分支、提交、格式化", text)
            route = text.split("## 阅读路由", 1)[1].split("## ", 1)[0]
            self.assertIn("| 检出和祖仓提交 | `f-workspace-checkout` |", route)
            self.assertIn(
                "| 分支拓扑、格式化、codegen 核对、OpenSpec 与 superpowers 的 fan-base 约束 | `f-boot-workflow`",
                route,
            )
            collab = text.split("## 协作关系", 1)[1].split("## ", 1)[0]
            self.assertIn("检出和祖仓提交读 `f-workspace-checkout`", collab)
            for sentence in collab.split("。"):
                if "f-boot-workflow" in sentence:
                    self.assertNotIn("祖仓提交", sentence)


class TestSync(unittest.TestCase):
    def _fixture(self, red_body: str) -> Path:
        td = tempfile.mkdtemp()
        path = Path(td) / "AGENTS.md"
        path.write_text(
            "- 规范版本：v1.4.0\n\n"
            "## 使用方式\n\nkeep-me\n\n"
            "## 红线\n\n"
            f"{red_body}\n\n"
            "## 完成标准\n\ndone-body\n"
        )
        return path

    def test_append_missing_fe02_only(self):
        # all redlines except RED-FE-02
        red_lines = []
        for ln in (ROOT / "references" / "redlines.md").read_text().splitlines():
            if not ln.startswith("- `RED-"):
                continue
            rid = ln.split("`", 2)[1]
            if rid == "RED-FE-02":
                continue
            # substitute yudao dialect for comparison realism
            for key, val in (
                ("server", "yudao-server"),
                ("dependencies", "yudao-dependencies"),
                ("common", "yudao-common"),
                ("frameworkGlob", "yudao-framework/**"),
            ):
                ln = ln.replace("{" + key + "}", val)
            red_lines.append(ln)
        path = self._fixture("\n".join(red_lines))
        before = path.read_text()
        version_line = next(ln for ln in before.splitlines() if ln.startswith("- 规范版本："))
        usage = before.split("## 使用方式", 1)[1].split("## 红线", 1)[0]
        done = before.split("## 完成标准", 1)[1]
        existing_reds = [
            ln for ln in before.splitlines() if ln.startswith("- `RED-")
        ]
        r = run(
            [
                "python3",
                str(SYNC),
                "--agents",
                str(path),
                "--dialect",
                "yudao",
                "--categories",
                CATS,
            ]
        )
        self.assertIn("appended RED-FE-02", r.stdout)
        after = path.read_text()
        self.assertEqual(
            next(ln for ln in after.splitlines() if ln.startswith("- 规范版本：")),
            version_line,
        )
        self.assertEqual(after.split("## 使用方式", 1)[1].split("## 红线", 1)[0], usage)
        self.assertEqual(after.split("## 完成标准", 1)[1], done)
        for ln in existing_reds:
            self.assertIn(ln, after.splitlines())
        # only FE-02 appended at end of 红线 section
        body = after.split("## 红线", 1)[1].split("\n## ", 1)[0]
        new_reds = [ln for ln in body.splitlines() if ln.startswith("- `RED-")]
        self.assertEqual(new_reds[-1].split("`", 2)[1], "RED-FE-02")
        self.assertEqual(len(new_reds), len(existing_reds) + 1)

    def test_kept_divergent_git02(self):
        # include RED-GIT-02 as half sentence; include all others so only kept reports
        lines = []
        for ln in (ROOT / "references" / "redlines.md").read_text().splitlines():
            if not ln.startswith("- `RED-"):
                continue
            rid = ln.split("`", 2)[1]
            for key, val in (
                ("server", "yudao-server"),
                ("dependencies", "yudao-dependencies"),
                ("common", "yudao-common"),
                ("frameworkGlob", "yudao-framework/**"),
            ):
                ln = ln.replace("{" + key + "}", val)
            if rid == "RED-GIT-02":
                ln = "- `RED-GIT-02` 祖先仓提交使用 profile 的 `git.commit.ancestor` 模板。未点名不 push。"
            lines.append(ln)
        path = self._fixture("\n".join(lines))
        before_lines = path.read_text().splitlines()
        git02_before = next(ln for ln in before_lines if ln.startswith("- `RED-GIT-02`"))
        r = run(
            [
                "python3",
                str(SYNC),
                "--agents",
                str(path),
                "--dialect",
                "yudao",
                "--categories",
                CATS,
            ]
        )
        self.assertIn("未改", r.stdout)
        self.assertIn("RED-GIT-02", r.stdout)
        after = path.read_text()
        git02_after = next(ln for ln in after.splitlines() if ln.startswith("- `RED-GIT-02`"))
        self.assertEqual(git02_before, git02_after)
        self.assertNotIn("合并提交除外", git02_after)

    def test_no_redlines_heading_does_not_create(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "missing-agents.md"
        self.assertFalse(path.exists())
        r = run(
            [
                "python3",
                str(SYNC),
                "--agents",
                str(path),
                "--dialect",
                "fan",
                "--categories",
                CATS,
            ],
            check=False,
        )
        self.assertEqual(r.returncode, 2)
        self.assertFalse(path.exists())

    def test_unknown_or_empty_categories_exit_2(self):
        path = self._fixture("- `RED-GIT-01` x\n")
        before = path.read_text()
        for cats in ("", "nope", "workspace,nope"):
            r = run(
                [
                    "python3",
                    str(SYNC),
                    "--agents",
                    str(path),
                    "--dialect",
                    "fan",
                    "--categories",
                    cats,
                ],
                check=False,
            )
            self.assertEqual(r.returncode, 2, cats)
            self.assertIn("unknown category", r.stderr)
            self.assertEqual(path.read_text(), before)


def write_cmd(path, **kw):
    values = {
        "dialect": "fan",
        "project": "demo",
        "backend": "fan-boot",
        "frontend": "fan-ui",
        "group": "cn.demo",
        "base_package": "cn.demo.base",
        "modules": "a、b",
    }
    values.update(kw)
    return [
        "python3",
        str(WRITE),
        "--out",
        str(path),
        "--dialect",
        values["dialect"],
        "--project",
        values["project"],
        "--backend",
        values["backend"],
        "--frontend",
        values["frontend"],
        "--group",
        values["group"],
        "--base-package",
        values["base_package"],
        "--modules",
        values["modules"],
    ]


class TestWriteOpenspec(unittest.TestCase):
    def test_existing_base_package_unchanged(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "config.yaml"
        path.write_text("context: |\n  基础包 cn.demo.base。\n")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        r = run(write_cmd(path))
        self.assertEqual(r.returncode, 0)
        self.assertIn("已有 boot 事实，不追加", r.stdout)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)

    def test_existing_without_package_appends_marker(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "config.yaml"
        path.write_text("keep: true\n")
        r = run(write_cmd(path))
        self.assertEqual(r.returncode, 0)
        text = path.read_text()
        self.assertIn("keep: true", text)
        self.assertIn("<!-- boot-context -->", text)
        self.assertIn("cn.demo.base", text)
        self.assertIn("fan-framework-mq", text)
        self.assertNotIn("BASE_PACKAGE", text)
        self.assertNotIn("{mqModule}", text)
        self.assertNotIn("schema:", text)

    def test_reference_fragment_is_not_full_config(self):
        text = (ROOT / "references" / "openspec.yaml").read_text()
        self.assertNotRegex(text, r"(?m)^schema:")
        self.assertNotRegex(text, r"(?m)^context:")
        self.assertNotRegex(text, r"(?m)^rules:")
        self.assertNotRegex(text, r"(?m)^operations:")
        self.assertIn("BASE_PACKAGE", text)
        self.assertIn("{server}", text)
        self.assertIn("{mqModule}", text)

    def test_appends_at_end_of_context(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "config.yaml"
        path.write_text("context: |\n  Language: 中文\nrules:\n  proposal: []\n")
        r = run(write_cmd(path))
        self.assertEqual(r.returncode, 0)
        text = path.read_text()
        self.assertLess(text.index("Language: 中文"), text.index("<!-- boot-context -->"))
        self.assertLess(text.index("<!-- boot-context -->"), text.index("\nrules:"))
        self.assertIn("proposal: []", text)

    def test_package_outside_context_still_appends(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "config.yaml"
        path.write_text("note: cn.demo.base\ncontext: |\n  无基础包\n")
        r = run(write_cmd(path))
        self.assertEqual(r.returncode, 0)
        text = path.read_text()
        self.assertIn("<!-- boot-context -->", text)
        self.assertIn("note: cn.demo.base", text)
        self.assertLess(text.index("无基础包"), text.index("<!-- boot-context -->"))

    def test_marker_already_present_does_not_append(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "config.yaml"
        path.write_text("keep: true\ncontext: |\n  <!-- boot-context -->\n  已有片段\n")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        r = run(write_cmd(path))
        self.assertEqual(r.returncode, 0)
        self.assertIn("标记已在", r.stdout)
        self.assertNotIn("已有 boot 事实，不追加", r.stdout)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)

    def test_write_new_with_project(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "openspec" / "config.yaml"
        self.assertFalse(path.exists())
        r = run(
            write_cmd(
                path,
                dialect="yudao",
                project="my-project",
                backend="my-backend",
                frontend="my-frontend",
                group="cn.my",
                base_package="cn.iocoder.yudao",
                modules="mod-a、mod-b",
            ),
            check=False,
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("先由 `f-workspace-checkout`", r.stdout)
        self.assertFalse(path.exists())
        self.assertFalse(path.parent.exists())

    def test_write_fan_package_and_mq(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "openspec" / "config.yaml"
        r = run(
            write_cmd(
                path,
                project="my-project",
                backend="my-backend",
                frontend="my-frontend",
                group="cn.fanstars.my-project",
                modules="mod-a、mod-b",
                base_package="cn.fanstars",
            ),
            check=False,
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("先由 `f-workspace-checkout`", r.stdout)
        self.assertFalse(path.exists())

    def test_missing_base_package_writes_nothing(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "openspec" / "config.yaml"
        r = run(
            [
                "python3",
                str(WRITE),
                "--out",
                str(path),
                "--dialect",
                "yudao",
                "--project",
                "my-project",
                "--backend",
                "my-backend",
                "--frontend",
                "my-frontend",
                "--group",
                "cn.my",
                "--modules",
                "mod-a、mod-b",
            ],
            check=False,
        )
        self.assertEqual(r.returncode, 2)
        self.assertFalse(path.exists())

    def test_blank_base_package_writes_nothing(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "config.yaml"
        path.write_text("keep: true\n")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        r = run(write_cmd(path, base_package="  "), check=False)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)

    def test_value_containing_token_is_not_rescanned(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "config.yaml"
        path.write_text("keep: true\n")
        r = run(
            write_cmd(
                path,
                project="acme-BASE_PACKAGE",
                backend="my-backend",
                frontend="my-frontend",
                group="cn.MODULE_LIST.acme",
                modules="MAVEN_GROUP_ID、BASE_PACKAGE",
                base_package="cn.acme",
            )
        )
        self.assertEqual(r.returncode, 0)
        text = path.read_text()
        self.assertIn("keep: true", text)
        self.assertIn("cn.MODULE_LIST.acme", text)
        self.assertIn("MAVEN_GROUP_ID、BASE_PACKAGE", text)
        self.assertIn("cn.acme", text)
        self.assertNotIn("acme-cn.acme", text)
        self.assertNotIn("基础包 BASE_PACKAGE", text)

    def test_unknown_dialect_writes_nothing(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "config.yaml"
        path.write_text("keep: true\n")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        r = run(write_cmd(path, dialect="nope", base_package="cn.x"), check=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown dialect", r.stderr)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)

    def test_directory_target_writes_nothing(self):
        td = tempfile.mkdtemp()
        path = Path(td) / "openspec" / "config.yaml"
        path.mkdir(parents=True)
        r = run(
            [
                "python3",
                str(WRITE),
                "--out",
                str(path),
                "--dialect",
                "fan",
                "--project",
                "p",
                "--backend",
                "b",
                "--frontend",
                "f",
                "--group",
                "cn.x",
                "--modules",
                "m",
                "--base-package",
                "cn.x",
            ],
            check=False,
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("not a file", r.stderr)


if __name__ == "__main__":
    unittest.main()
