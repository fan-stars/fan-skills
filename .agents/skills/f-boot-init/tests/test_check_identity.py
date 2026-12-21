import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_identity.py"
REFERENCE = ROOT / "reference.md"
SKILL = ROOT / "SKILL.md"
SYNC = ROOT.parent / "f-workspace-rules" / "scripts" / "sync.py"
AGENTS_TEMPLATE = (ROOT.parent / "f-workspace-rules" / "references" / "AGENTS.md").read_text(
    encoding="utf-8"
)
OPENSPEC_TEMPLATE = (ROOT.parent / "f-workspace-rules" / "references" / "openspec.yaml").read_text(
    encoding="utf-8"
)


def load_checker():
    spec = importlib.util.spec_from_file_location("check_identity_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def run_cli(workspace, *extra, project="fan-idc", backend="fan-idc", frontend="fan-idc-vue3"):
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--workspace",
            str(workspace),
            "--project",
            project,
            "--backend",
            backend,
            "--frontend",
            frontend,
            *extra,
        ],
        check=False,
        capture_output=True,
        text=True,
    )


def build_scaffold_workspace(raw):
    workspace = Path(raw) / "fan-idc"
    workspace.mkdir()
    nest = workspace / ".fan-skills" / "f-boot"
    nest.mkdir(parents=True)
    write(
        nest / "project.yaml",
        "project:\n"
        "  name: fan-idc\n"
        "  dialect: fan\n"
        "repositories:\n"
        "  backend:\n"
        "    path: fan-idc\n"
        "  frontend:\n"
        "    path: fan-idc-vue3\n"
        "  reference:\n"
        "    path: reference\n"
        "    readOnly: true\n"
        "java:\n"
        "  groupId: cn.fanstars.idc\n"
        "  basePackage: cn.fanstars.idc\n"
        "git:\n"
        "  branches:\n"
        "    feature: 'feature/${YYYYMM}/${DD}-${NNN}_${slug}'\n"
        "    featureTest: 'feature/${YYYYMM}/${DD}-${NNN}_${slug}-test'\n"
        "  commit:\n"
        "    ancestorScope: fan-idc\n",
    )
    backend = workspace / "fan-idc"
    backend.mkdir()
    write(
        backend / "pom.xml",
        "<project><modules>\n"
        "  <module>fan-server</module>\n"
        "  <module>fan-module-demo</module>\n"
        "</modules>\n"
        "<url>https://gitee.com/fan-stars/fan-base</url></project>\n",
    )
    frontend = workspace / "fan-idc-vue3"
    frontend.mkdir()
    write(frontend / "pnpm-lock.yaml", "lockfileVersion: '9.0'\n")
    write(
        frontend / "package.json",
        '{"name": "fan-idc-vue3", "scripts": {"build:prod": "vite build"}}\n',
    )
    for name in ("fan-idc", "fan-idc-vue3"):
        subprocess.check_call(["git", "init", "-q", str(workspace / name)])
    runtime = workspace / "scripts" / "runtime" / "macos"
    runtime.mkdir(parents=True)
    write(runtime / "start-all.sh", "#!/bin/sh\n")
    (workspace / "reference").mkdir()
    (workspace / "openspec").mkdir()
    write(workspace / "AGENTS.md", AGENTS_TEMPLATE)
    write(workspace / "openspec" / "config.yaml", OPENSPEC_TEMPLATE)
    return workspace


class ScanRepoTokensTest(unittest.TestCase):
    def test_pom_template_url_allowed_and_generated_dirs_ignored(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            write(
                workspace / "fan-idc" / "pom.xml",
                "<project>\n"
                "  <url>https://gitee.com/fan-stars/fan-base</url>\n"
                "  <scm><url>https://gitee.com/fan-stars/fan-base/fan-module-demo</url></scm>\n"
                "</project>\n",
            )
            ignored = (
                "fan-idc/pom.xml.flattened",
                "fan-idc/.flattened-pom.xml",
                "fan-idc/target/classes/app.txt",
                "fan-idc-vue3/dist-prod/app.js",
                "fan-idc-vue3/dist/app.js",
                "fan-idc-vue3/node_modules/pkg/index.js",
                "fan-idc-vue3/.cache/cache.txt",
                "fan-idc/.git/config",
                "fan-idc/fan-module-demo/.git",
                "fan-idc/debug.log",
                "fan-idc-vue3/pnpm-lock.yaml",
                "fan-idc-vue3/package-lock.json",
            )
            for rel in ignored:
                write(workspace / rel, "fan-base fan_base cn.fanstars.base fan-base-vue3\n")
            self.assertEqual(
                checker.scan_repo_tokens(workspace, "fan-idc", "fan-idc-vue3"),
                [],
            )
            proc = run_cli(workspace, "--scope", "repos")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "PASS\n")
            self.assertEqual(proc.stderr, "")

    def test_repo_source_template_tokens_report_path_line_category(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            write(
                workspace / "fan-idc-vue3" / "src" / "x.ts",
                "// ok\n"
                "const a = 'fan-base';\n"
                "const b = 'fan_base';\n"
                "const c = 'cn.fanstars.base';\n"
                "const d = 'fan-base-vue3';\n",
            )
            expected = [
                f"fan-idc-vue3/src/x.ts:{line}:repo-token" for line in range(2, 6)
            ]
            self.assertEqual(
                checker.scan_repo_tokens(workspace, "fan-idc", "fan-idc-vue3"),
                expected,
            )
            proc = run_cli(workspace, "--scope", "repos")
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(proc.stdout, "")
            for item in expected:
                self.assertIn(item, proc.stderr)

    def test_package_json_template_metadata_allowed_without_frontend_target(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            package = {
                "name": "fan-idc-vue3",
                "repository": {
                    "type": "git",
                    "url": "git+https://gitee.com/fan-stars/fan-base-vue3",
                },
                "bugs": {"url": "https://gitee.com/fan-stars/fan-base-vue3/issues"},
                "homepage": "https://gitee.com/fan-stars/fan-base-vue3",
            }
            write(
                workspace / "fan-idc-vue3" / "package.json",
                json.dumps(package, indent=2) + "\n",
            )
            self.assertEqual(
                checker.scan_repo_tokens(workspace, "fan-idc", "fan-idc-vue3"),
                [],
            )
            proc = run_cli(workspace, "--scope", "repos")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "PASS\n")

    def test_package_json_template_metadata_hits_with_frontend_target(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            package = {
                "name": "fan-idc-vue3",
                "repository": {
                    "type": "git",
                    "url": "git+https://gitee.com/fan-stars/fan-base-vue3",
                },
                "bugs": {"url": "https://gitee.com/fan-stars/fan-base-vue3/issues"},
                "homepage": "https://gitee.com/fan-stars/fan-base-vue3",
            }
            write(
                workspace / "fan-idc-vue3" / "package.json",
                json.dumps(package, indent=2) + "\n",
            )
            target = "git@gitee.com:zengfanju/fan-idc-vue3.git"
            hits = checker.scan_repo_tokens(
                workspace,
                "fan-idc",
                "fan-idc-vue3",
                frontend_target_url=target,
            )
            self.assertTrue(hits)
            self.assertTrue(
                all(item.startswith("fan-idc-vue3/package.json:") for item in hits)
            )
            self.assertTrue(all(item.endswith(":repo-token") for item in hits))
            proc = run_cli(
                workspace,
                "--scope",
                "repos",
                "--frontend-target-url",
                target,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("fan-idc-vue3/package.json:", proc.stderr)

    def test_package_json_rewritten_metadata_passes_with_frontend_target(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            package = {
                "name": "fan-idc-vue3",
                "repository": {
                    "type": "git",
                    "url": "git+https://gitee.com/zengfanju/fan-idc-vue3.git",
                },
                "bugs": {"url": "https://gitee.com/zengfanju/fan-idc-vue3/issues"},
                "homepage": "https://gitee.com/zengfanju/fan-idc-vue3",
            }
            write(
                workspace / "fan-idc-vue3" / "package.json",
                json.dumps(package, indent=2) + "\n",
            )
            self.assertEqual(
                checker.scan_repo_tokens(
                    workspace,
                    "fan-idc",
                    "fan-idc-vue3",
                    frontend_target_url="git@gitee.com:zengfanju/fan-idc-vue3.git",
                ),
                [],
            )

    def test_nginx_example_old_names_hit_and_migrated_names_pass(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            nginx = workspace / "fan-idc-vue3" / "scripts" / "deploy-fan" / "nginx.conf.example"
            write(
                nginx,
                "server_name fan-base.example.com;\n"
                "root /www/wwwroot/fan-base-vue3;\n"
                "# 上传到 /www/wwwroot/fan-base-vue3\n",
            )
            expected = [
                f"fan-idc-vue3/scripts/deploy-fan/nginx.conf.example:{line}:repo-token"
                for line in (1, 2, 3)
            ]
            self.assertEqual(
                checker.scan_repo_tokens(workspace, "fan-idc", "fan-idc-vue3"),
                expected,
            )
            write(
                nginx,
                "server_name fan-idc.example.com;\n"
                "root /www/wwwroot/fan-idc-vue3;\n"
                "# 上传到 /www/wwwroot/fan-idc-vue3\n",
            )
            self.assertEqual(
                checker.scan_repo_tokens(workspace, "fan-idc", "fan-idc-vue3"),
                [],
            )

    def test_agents_and_workspace_docs_are_not_repo_token_scan_input(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            write(
                workspace / "AGENTS.md",
                "# 合法说明\n正文提到 fan-base、fan_base、cn.fanstars.base、fan-base-vue3。\n",
            )
            write(
                workspace / ".fan-skills" / "f-boot" / "README.md",
                "相对路径 `.fan-skills/f-boot/project.yaml` 与 `<skills-root>`；说明 fan-base。\n",
            )
            self.assertEqual(
                checker.scan_repo_tokens(workspace, "fan-idc", "fan-idc-vue3"),
                [],
            )
            self.assertEqual(checker.scan_doc_paths(workspace), [])


class ScanDocPathsTest(unittest.TestCase):
    def test_home_absolute_paths_hit_only_doc_roots(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            write(
                workspace / "AGENTS.md",
                "# 说明\n命令在 /Users/stars/.agents/skills 下。\n",
            )
            write(
                workspace / "openspec" / "config.yaml",
                "context: |\n  /home/bob/work/bin\n",
            )
            write(
                workspace / ".fan-skills" / "f-boot" / "known-issues.md",
                "样例 C:\\Users\\alice\\project\\bin\n",
            )
            write(
                workspace / ".fan-skills" / "f-boot" / "README.md",
                "python3 <skills-root>/f-boot-core/scripts/check-project.py \\\n"
                "  --file .fan-skills/f-boot/project.yaml --workspace .\n",
            )
            write(
                workspace / "scripts" / "runtime" / "macos" / "config" / "fan-idc.env",
                "JAVA_HOME=/Users/stars/.sdkman/candidates/java/current\n"
                "HOME=/home/bob/\n",
            )
            write(
                workspace / "scripts" / "runtime" / "macos" / "run.log",
                "/Users/stars/private\n",
            )
            expected = {
                "AGENTS.md:2:absolute-path",
                "openspec/config.yaml:2:absolute-path",
                ".fan-skills/f-boot/known-issues.md:1:absolute-path",
            }
            items = checker.scan_doc_paths(workspace)
            self.assertEqual(set(items), expected)
            self.assertEqual(len(items), len(expected))
            proc = run_cli(workspace, "--scope", "docs")
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(proc.stdout, "")
            for item in sorted(expected):
                self.assertIn(item, proc.stderr)
            proc = run_cli(workspace, "--scope", "all")
            self.assertEqual(proc.returncode, 1)
            self.assertIn(".fan-skills/f-boot/known-issues.md:1:absolute-path", proc.stderr)

    def test_readme_bad_path_hits_and_relative_or_placeholder_passes(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            readme = workspace / ".fan-skills" / "f-boot" / "README.md"
            write(
                readme,
                "# f-boot\n\n## 校验\n\n"
                "python3 /Users/stars/.agents/skills/f-boot-core/scripts/check-project.py \\\n"
                "  --file .fan-skills/f-boot/project.yaml --workspace .\n",
            )
            self.assertEqual(
                checker.scan_doc_paths(workspace),
                [".fan-skills/f-boot/README.md:5:absolute-path"],
            )
            proc = run_cli(workspace, "--scope", "all")
            self.assertEqual(proc.returncode, 1)
            self.assertIn(".fan-skills/f-boot/README.md:5:absolute-path", proc.stderr)
            write(
                readme,
                "# f-boot\n\n## 校验\n\n"
                "python3 <skills-root>/f-boot-core/scripts/check-project.py \\\n"
                "  --file .fan-skills/f-boot/project.yaml --workspace .\n",
            )
            self.assertEqual(checker.scan_doc_paths(workspace), [])
            proc = run_cli(workspace, "--scope", "all")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "PASS\n")
            self.assertEqual(proc.stderr, "")

    def test_scope_repos_ignores_doc_paths_and_scope_docs_ignores_repo_tokens(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            write(
                workspace / ".fan-skills" / "f-boot" / "README.md",
                "python3 /Users/stars/.agents/skills/f-boot-core/scripts/check-project.py\n",
            )
            self.assertEqual(checker.scan_doc_paths(workspace), [
                ".fan-skills/f-boot/README.md:1:absolute-path"
            ])
            proc = run_cli(workspace, "--scope", "repos")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "PASS\n")
            write(
                workspace / "fan-idc" / "src" / "Demo.java",
                "// fan-base\n",
            )
            proc = run_cli(workspace, "--scope", "docs")
            self.assertEqual(proc.returncode, 1)
            self.assertIn(".fan-skills/f-boot/README.md:1:absolute-path", proc.stderr)
            self.assertNotIn("fan-idc/src/Demo.java", proc.stderr)
            proc = run_cli(workspace, "--scope", "repos")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("fan-idc/src/Demo.java:1:repo-token", proc.stderr)
            self.assertNotIn(".fan-skills/f-boot/README.md", proc.stderr)

    def test_default_scope_is_all(self):
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            write(
                workspace / ".fan-skills" / "f-boot" / "README.md",
                "python3 /home/bob/f-boot-core/scripts/check-project.py\n",
            )
            proc = run_cli(workspace)
            self.assertEqual(proc.returncode, 1)
            self.assertIn(".fan-skills/f-boot/README.md:1:absolute-path", proc.stderr)


class Stage6OrderTest(unittest.TestCase):
    def test_scope_all_catches_bad_readme_after_scaffold_but_repos_does_not(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = build_scaffold_workspace(raw)
            result = subprocess.run(
                [
                    sys.executable,
                    str(SYNC),
                    "--scaffold",
                    "--workspace",
                    str(workspace),
                    "--database-name",
                    "fan_idc",
                ],
                cwd=str(workspace),
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            agents = (workspace / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("fan-base", agents)
            before = run_cli(workspace, "--scope", "all")
            self.assertEqual(before.returncode, 0, before.stdout + before.stderr)
            self.assertEqual(before.stdout, "PASS\n")

            write(
                workspace / ".fan-skills" / "f-boot" / "README.md",
                "# f-boot\n\n"
                "python3 /Users/stars/.agents/skills/f-boot-core/scripts/check-project.py \\\n"
                "  --file .fan-skills/f-boot/project.yaml --workspace .\n",
            )
            repos_only = run_cli(workspace, "--scope", "repos")
            self.assertEqual(repos_only.returncode, 0, repos_only.stdout + repos_only.stderr)
            self.assertEqual(repos_only.stdout, "PASS\n")

            full = run_cli(workspace, "--scope", "all")
            self.assertEqual(full.returncode, 1)
            self.assertEqual(full.stdout, "")
            self.assertIn(".fan-skills/f-boot/README.md:3:absolute-path", full.stderr)
            self.assertNotIn("AGENTS.md:", full.stderr)

            write(
                workspace / "fan-idc" / "src" / "Leftover.java",
                "// fan-base-vue3\n",
            )
            still_repos = run_cli(workspace, "--scope", "repos")
            self.assertEqual(still_repos.returncode, 1)
            self.assertIn("fan-idc/src/Leftover.java:1:repo-token", still_repos.stderr)


class DocsTest(unittest.TestCase):
    def test_reference_documents_nginx_package_and_readme_template(self):
        reference = REFERENCE.read_text(encoding="utf-8")
        for text in (
            "nginx.conf.example",
            "server_name fan-base.example.com",
            "fan-idc.example.com",
            "<FRONTEND_DIR>",
            "/www/wwwroot/fan-base-vue3",
            "repository.url",
            "homepage",
            "bugs",
            "Gitee",
            "GitHub",
            "GitLab",
            "未知主机",
            "<skills-root>",
            ".fan-skills/f-boot/README.md",
            "check_identity.py",
        ):
            self.assertIn(text, reference)
        self.assertNotIn("/Users/stars/", reference)

    def test_skill_documents_remote_and_identity_gates_and_readonly_contract(self):
        skill = SKILL.read_text(encoding="utf-8")
        for text in (
            "目标远程",
            "两个独立可选",
            "origin",
            "不设置 tracking",
            "不推送",
            "--scope repos",
            "--scope all",
            "check_identity.py",
            "只读校验结构、缺键与残留，不改文件",
        ):
            self.assertIn(text, skill)
        self.assertNotIn("用户明确授权才杀：先记录 PID 与命令行，再杀该 PID", skill)
        self.assertNotIn("文件已存在时只报告缺键", skill)


if __name__ == "__main__":
    unittest.main()
