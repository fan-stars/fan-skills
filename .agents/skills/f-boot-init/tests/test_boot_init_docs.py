import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


INIT_ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = INIT_ROOT.parent
INIT_SKILL = INIT_ROOT / "SKILL.md"
RUNTIME_ROOT = SKILLS_ROOT / "f-project-runtime-manager"
RUNTIME_SKILL = RUNTIME_ROOT / "SKILL.md"
RUNTIME_REFERENCE = RUNTIME_ROOT / "reference.md"
WINDOWS_TEMPLATE = (
    RUNTIME_ROOT / "templates" / "windows" / "common.ps1"
)

OLD_MANUAL_KILL = "用户明确授权才杀：先记录 PID 与命令行，再杀该 PID"
OLD_RUNTIME_LIMIT = "不改 `f-project-runtime-manager`"


def read(path):
    return path.read_text(encoding="utf-8-sig")


def function_body(text, name):
    start = text.index("function " + name)
    end = text.find("\nfunction ", start + 1)
    if end < 0:
        end = len(text)
    return text[start:end]


def strip_comment_lines(text):
    return "\n".join(
        line
        for line in text.splitlines()
        if not line.lstrip().startswith("#")
    )


def paragraph_with(text, *needles):
    for paragraph in re.split(r"\n\s*\n", text):
        if all(needle in paragraph for needle in needles):
            return paragraph
    raise AssertionError("未找到同时包含 %r 的段落" % (needles,))


class BootInitPortFlowDocsTest(unittest.TestCase):
    def setUp(self):
        self.skill = read(INIT_SKILL)

    def test_authorized_opt_in_writes_both_real_envs_once(self):
        stage5 = paragraph_with(self.skill, "阶段 5 返回后", "ALLOW_KILL_PORT")
        for token in (
            "ALLOW_KILL_PORT",
            "ALLOW_KILL_PORT=1",
            "用户明确授权",
            "一次授权",
            "后端",
            "前端",
            "env",
            "空",
            "非空",
            "不覆盖",
            "example",
            "默认关闭",
        ):
            with self.subTest(token=token):
                self.assertIn(token, stage5)
        self.assertIn("example、模板或脚本", stage5)
        self.assertIn("不手工杀 PID", stage5)

    def test_phase7_defers_all_cleanup_to_runtime(self):
        stage7 = paragraph_with(self.skill, "`status-all` 之前", "start-all")
        for token in (
            "不得人工 kill",
            "f-project-runtime-manager",
            "统一",
            "字面规则",
            "复核",
            "PID",
            "监听",
            "命令行",
            "外来 PID",
            "清理失败",
            "不转为人工 kill",
            "未授权",
            "不启动",
            "start-all",
            "报告",
            "不改仓库端口",
            "本次授权或既有设置",
            "既有设置",
            "不要求本次重新授权",
            "即使本次已授权也不改写",
        ):
            with self.subTest(token=token):
                self.assertIn(token, stage7)
        self.assertNotIn("只有用户已明确授权端口清理，且", stage7)

    def test_existing_enabled_env_is_enough_without_new_authorization(self):
        stage7 = paragraph_with(self.skill, "`status-all` 之前", "start-all")
        self.assertIn("本次授权或既有设置", stage7)
        self.assertIn("本次未授权且 env 未开启", stage7)
        rationale = self.skill.split("## 合理化", 1)[1]
        row = paragraph_with(rationale, "端口被占用，先杀掉再验证")
        for token in (
            "默认不杀",
            "本次授权写入的 `1` 或既有设置",
            "未开启或探测不可读",
            "不改仓库端口",
            "已有非空值不是 `1`",
        ):
            with self.subTest(token=token):
                self.assertIn(token, row)
        self.assertNotIn("仅在用户明确授权且", rationale)

    def test_old_absolute_limit_and_manual_kill_are_removed(self):
        self.assertNotIn(OLD_RUNTIME_LIMIT, self.skill)
        self.assertNotIn(OLD_MANUAL_KILL, self.skill)
        self.assertNotIn("再杀该 PID", self.skill)
        self.assertNotIn("不改 `f-project-runtime-manager`", self.skill)

    def test_report_lists_both_env_keys_and_values(self):
        report = self.skill.split("## 报告", 1)[1]
        report_line = paragraph_with(report, "ALLOW_KILL_PORT", "键名与值")
        for token in (
            "后端",
            "前端",
            "两个 env",
            "ALLOW_KILL_PORT",
            "键名与值",
            "未授权",
            "空值",
            "不写其它 env 内容或口令",
        ):
            with self.subTest(token=token):
                self.assertIn(token, report_line)


class RuntimePortCleanupDocsTest(unittest.TestCase):
    def test_runtime_docs_and_windows_template_name_switch_and_default(self):
        skill = read(RUNTIME_SKILL)
        reference = read(RUNTIME_REFERENCE)
        template = read(WINDOWS_TEMPLATE)
        for name, text in (
            ("SKILL.md", skill),
            ("reference.md", reference),
            ("windows/common.ps1", template),
        ):
            with self.subTest(doc=name):
                self.assertIn("ALLOW_KILL_PORT", text)
                self.assertRegex(text, r"默认关闭|默认.{0,20}关闭")
        self.assertIn("ALLOW_KILL_PORT=", skill)
        self.assertIn("ALLOW_KILL_PORT=", reference)
        self.assertNotIn("macOS/Linux 运行时才", skill)
        self.assertNotIn("### 6.8 端口清理开关（macOS/Linux）", reference)
        self.assertRegex(reference, r"### 6\.8[^\n]*macOS/Linux/Windows")
        self.assertIn("Windows", skill)
        section_68 = reference.split("### 6.8", 1)[1].split("\n## 7", 1)[0]
        for token in ("Windows", "Unreadable", "默认关闭", "Stop-Process -Id"):
            with self.subTest(section="6.8", token=token):
                self.assertIn(token, section_68)

    def test_windows_template_keeps_utf8_bom_for_powershell51(self):
        raw = WINDOWS_TEMPLATE.read_bytes()
        self.assertTrue(
            raw.startswith(b"\xef\xbb\xbf"),
            "Windows PowerShell 5.1 按 ANSI 代码页解释无 BOM 的 UTF-8 脚本；"
            "common.ps1 必须保留 UTF-8 BOM",
        )
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"))
        text = raw.decode("utf-8-sig")
        self.assertIn("ALLOW_KILL_PORT", text)
        self.assertTrue(text.startswith("# Windows 进程库"))

    def test_windows_template_has_literal_parser_and_fail_closed_probe(self):
        template = read(WINDOWS_TEMPLATE)
        parser = function_body(template, "Test-AllowKillPortFromEnvFile")
        self.assertIn("ReadAllLines", parser)
        self.assertIn("ALLOW_KILL_PORT", parser)
        self.assertNotRegex(parser, r"\$env:|Env:|GetEnvironmentVariable")
        self.assertIn("-cne 'ALLOW_KILL_PORT'", parser)
        self.assertIn("-ceq '1'", parser)
        self.assertIn("$count -eq 1", parser)
        probe = function_body(template, "Get-ListenInfo")
        for token in ("Pids", "Occupied", "Unreadable", "Get-NetTCPConnection"):
            with self.subTest(token=token):
                self.assertIn(token, probe)
        self.assertIn("Occupied = $false", probe)
        self.assertIn("Unreadable = $false", probe)
        self.assertIn("$info.Occupied = $saw", probe)
        self.assertIn("$info.Unreadable = $true", probe)

    def test_windows_cleanup_revalidates_before_signal_and_fails_closed(self):
        template = read(WINDOWS_TEMPLATE)
        match = function_body(template, "Test-PortPidMatch")
        stop = function_body(template, "Stop-PortPid")
        cleanup = function_body(template, "cleanup_port_conflicts")
        for token in (
            "Test-PidAlive",
            "Get-ListenInfo",
            "Unreadable",
            "Occupied",
            "Test-IdInList",
            "Get-ProcessCommandLine",
            "-cne",
        ):
            with self.subTest(function="Test-PortPidMatch", token=token):
                self.assertIn(token, match)
        first_check = stop.index("Test-PortPidMatch")
        term = stop.index("Stop-Process -Id $id -ErrorAction Stop")
        second_check = stop.index("Test-PortPidMatch", term)
        force = stop.index("Stop-Process -Id $id -Force")
        self.assertLess(first_check, term)
        self.assertLess(term, second_check)
        self.assertLess(second_check, force)
        self.assertGreaterEqual(cleanup.count("Get-ListenInfo"), 3)
        self.assertGreaterEqual(cleanup.count("Get-ProcessCommandLine"), 2)
        stop_at = cleanup.index("Stop-PortPid $pidText $port $cmd")
        before = cleanup[:stop_at]
        after = cleanup[stop_at:]
        for token in (
            "Test-PidAlive",
            "Test-IdInList",
            "Get-ListenInfo",
            "Get-ProcessCommandLine",
            "Test-ProcessMatch",
            "Unreadable",
        ):
            with self.subTest(phase="before-signal", token=token):
                self.assertIn(token, before)
        for token in ("Get-ListenInfo", "Unreadable", "-eq $pidText"):
            with self.subTest(phase="after-stop", token=token):
                self.assertIn(token, after)
        self.assertIn("Stop-Process -Id", stop)
        self.assertIn("Stop-PortPid", cleanup)
        self.assertIn("die", cleanup)

    def test_windows_default_refusal_does_not_stop_processes(self):
        template = read(WINDOWS_TEMPLATE)
        refuse = strip_comment_lines(
            function_body(template, "refuse_port_conflict")
        )
        self.assertIn("Test-AllowKillPortFromEnvFile", refuse)
        self.assertIn("cleanup_port_conflicts", refuse)
        self.assertNotRegex(refuse, r"\bStop-(Process|OnePid|PortPid)\b")
        self.assertIn("Get-ListenInfo", refuse)
        self.assertIn("die", refuse)

    def test_windows_template_avoids_powershell7_only_operators(self):
        template = read(WINDOWS_TEMPLATE)
        self.assertNotIn("&&", template)
        self.assertNotIn("??", template)
        self.assertIsNone(
            re.search(r"(?m)\s\?\s[^\n:]+\s:\s", template),
            "Windows 模板使用了三元运算符",
        )

    def test_windows_template_parses_with_powershell_when_available(self):
        candidates = [shutil.which("pwsh"), shutil.which("powershell")]
        executable = next((item for item in candidates if item), None)
        if executable is None:
            print(
                "提示：未找到 PowerShell，跳过 Parser 语法检查；"
                "Windows 模板仅做静态核对，未在 Windows 实机运行。",
                file=sys.stderr,
            )
            return
        script = "\n".join(
            (
                "$tokens = $null",
                "$errors = $null",
                "[void][System.Management.Automation.Language.Parser]::ParseFile("
                "$env:DSH_BOOT_INIT_PS1, [ref]$tokens, [ref]$errors)",
                "if ($errors.Count -gt 0) {",
                "  foreach ($item in $errors) {",
                "    [Console]::Error.WriteLine($item.Message)",
                "  }",
                "  exit 1",
                "}",
            )
        )
        env = os.environ.copy()
        env["DSH_BOOT_INIT_PS1"] = str(WINDOWS_TEMPLATE)
        result = subprocess.run(
            [executable, "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            env=env,
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class RuntimePreflightChecklistDocsTest(unittest.TestCase):
    def test_runtime_reference_has_shared_preflight_checklist(self):
        ref = read(RUNTIME_REFERENCE)
        self.assertIn("## 7. 生成前复查", ref)
        self.assertIn("JAVA_REQUIRED", ref)
        self.assertIn("Parser.ParseFile", ref)
        self.assertIn("bash -n", ref)
        self.assertIn("*-status", ref)
        self.assertIn("## 7. 生成前复查", read(RUNTIME_SKILL))


class BootInitConfirmFlowDocsTest(unittest.TestCase):
    def setUp(self):
        self.skill = read(INIT_SKILL)
        self.reference = read(INIT_ROOT / "reference.md")
        self.rationale = self.skill.split("## 合理化", 1)[1]
        self.report = self.skill.split("## 报告", 1)[1].split("## 合理化", 1)[0]

    def test_opening_asks_port_cleanup_and_create_database(self):
        self.assertIn("开场询问端口清理和是否允许建库", self.skill)
        self.assertIn("阶段 1 在收取项目名之后、clone 之前", self.skill)
        self.assertIn("启动验证时若端口被占用，是否允许清理对应进程", self.skill)
        self.assertIn("若项目库不存在，是否允许创建并导入基线 SQL", self.skill)
        self.assertIn("弹出选择框", self.skill)
        self.assertIn("未答复视为未授权", self.skill)

    def test_missing_docker_dir_searches_host_and_docker_mysql(self):
        self.assertIn("没给 Docker 目录时查找宿主机 MySQL 与 Docker MySQL", self.skill)
        self.assertIn("resolve_mysql.py", self.skill)
        self.assertIn("resolve_mysql.py", self.reference)
        self.assertIn("Docker 与宿主机同时存在", self.skill)
        self.assertIn("禁止静默挑选", self.skill)
        self.assertIn("未选定前建库", self.skill)

    def test_skip_verification_still_runs_stage6_and_stage8(self):
        self.assertIn("跳过启动验证后继续阶段 6", self.skill)
        self.assertIn("阶段 8 仍做身份迁移提交询问和完成报告", self.skill)
        self.assertIn("不跑 `start-all`", self.skill)

    def test_port_change_writes_runtime_env_and_syncs_proxy(self):
        self.assertIn("换端口只写运行时 env", self.skill)
        self.assertIn("后端换端口同步 `VITE_PROXY_TARGET`", self.skill)
        self.assertIn("VITE_PROXY_TARGET=http://127.0.0.1:<新端口>", self.skill)
        self.assertIn("先读运行时 env 的非空 `SERVER_PORT`", self.skill)
        self.assertIn("清理占用进程、改用新端口、停止", self.skill)
        stage5 = paragraph_with(self.skill, "技能返回后", "SERVER_PORT")
        self.assertIn("已有非空值不覆盖", stage5)
        self.assertIn("用户确认换端口", stage5)
        self.assertIn("覆盖写入", stage5)
        change = paragraph_with(self.skill, "选换端口", "SERVER_PORT")
        for token in (
            "SERVER_PORT=<新端口>",
            "VITE_PORT=<新端口>",
            "VITE_PROXY_TARGET=http://127.0.0.1:<新端口>",
            "覆盖",
        ):
            with self.subTest(token=token):
                self.assertIn(token, change)
        ref_change = paragraph_with(self.reference, "换端口", "SERVER_PORT")
        for token in (
            "SERVER_PORT=<新端口>",
            "VITE_PORT=<新端口>",
            "VITE_PROXY_TARGET=http://127.0.0.1:<新端口>",
            "覆盖",
        ):
            with self.subTest(doc="reference", token=token):
                self.assertIn(token, ref_change)

    def test_pnpm_mismatch_asks_corepack_then_reruns_with_pnpm_flag(self):
        self.assertIn("pnpm 与 `packageManager` 不一致时询问 corepack", self.skill)
        self.assertIn("--pnpm", self.skill)
        self.assertIn("禁止 `corepack enable`", self.skill)

    def test_runtime_start_resolves_declared_pnpm_in_process_library(self):
        resolve = "由运行时进程库按 `packageManager` 解析"
        for name, text in (
            ("SKILL.md", self.skill),
            ("reference.md", self.reference),
        ):
            with self.subTest(doc=name):
                self.assertNotIn("把该 pnpm 所在目录放到 PATH 前面", text)
                self.assertNotIn("运行时启动沿用已验证 pnpm", text)
                self.assertIn(resolve, text)

    def test_jdk_search_includes_home_devenvi(self):
        self.assertIn("$HOME/devenvi", self.skill)
        self.assertIn("bin/java", self.skill)

    def test_identity_commit_ask_has_three_options(self):
        stage8 = self.skill.split("## 身份迁移提交询问", 1)[1].split("## 报告", 1)[0]
        for token in (
            "阶段 8",
            "现在提交",
            "待后续提交",
            "先看文件清单再决定",
            "chore(init): 迁移项目身份",
            "分仓",
            "不 push",
            "不把脏工作树写入 `known-issues.md`",
        ):
            with self.subTest(token=token):
                self.assertIn(token, stage8)
        self.assertIn(
            "`known-issues.md` 只记录当前未解决、且尚无规范覆盖的实施缺口",
            self.skill,
        )

    def test_rationale_no_longer_stops_without_search_or_forbids_create(self):
        self.assertNotIn("没给目录就停", self.rationale)
        self.assertNotIn("不猜测本机容器", self.rationale)
        self.assertNotIn("不执行建库", self.rationale)
        self.assertIn("开场或现场授权后允许建库并导入", self.rationale)
        self.assertIn("没给目录时先查找", self.rationale)

    def test_remote_name_mismatch_confirmation_and_template_writer(self):
        self.assertIn(
            "python3 <skills-root>/f-boot-init/scripts/target_repo_name.py --url <目标地址>",
            self.skill,
        )
        self.assertIn(
            "python3 <skills-root>/f-workspace-git/scripts/write_templates.py --workspace <工作区根>",
            self.skill,
        )
        self.assertIn("仓库名去掉 `.git`", self.skill)
        self.assertIn("仍使用该目标远程", self.skill)
        self.assertIn("停止", self.skill)

    def test_runtime_checklist_and_stage8_reports(self):
        self.assertIn(
            "脚本按 `f-project-runtime-manager` 的 `reference.md` 的 `## 7. 生成前复查`",
            self.skill,
        )
        self.assertIn(
            "- [ ] 8. 身份迁移提交询问、按 `RED-CO-04` 报告脏工作树与测试线状态后写完成报告",
            self.skill,
        )
        self.assertIn(
            "后续任务按 `RED-CO-04` 从开发线建该子仓根下的 `.worktrees/`，不在主检出上直接开发",
            self.skill,
        )
        self.assertIn(
            "有值但子仓本地 heads 没有该测试线时，报告写「测试线尚未建立」",
            self.skill,
        )
        self.assertIn("默认浏览器工具", self.skill)
        self.assertIn("command -v agent-browser", self.skill)
        self.assertIn("Windows", self.skill)

    def test_mysql_write_empty_password_and_existing_db_choices(self):
        self.assertIn("FAN_DB_HOST", self.skill)
        self.assertIn("FAN_DB_PASSWORD", self.skill)
        self.assertIn("空的 `FAN_DB_PASSWORD`", self.skill)
        self.assertIn("沿用现库", self.skill)
        self.assertIn("^[A-Za-z0-9_]+$", self.skill)
        self.assertIn("<原库名>_init", self.skill)
        self.assertIn("fan-module-system.sql", self.skill)
        self.assertIn("fan-module-infra.sql", self.skill)
        self.assertIn("fan-quartz.sql", self.skill)
        self.assertNotIn("fan-drop.sql", self.skill)

    def test_browser_fallback_and_report_fields(self):
        self.assertIn("备用浏览器工具", self.skill)
        self.assertIn("选择结果", self.report)
        self.assertIn("是否跳过验证", self.report)
        self.assertIn("浏览器工具", self.report)
        self.assertIn("不写口令", self.report)

    def test_reference_covers_choice_password_port_and_import_failure(self):
        for token in (
            "结构化选择工具",
            "MYSQL_ROOT_PASSWORD",
            "docker inspect",
            "1024",
            "65535",
            "导入失败则停止",
            "不自动 DROP",
            "PATH",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.reference)

    def test_onsite_mysql_answers_rerun_resolve_mysql_with_flags(self):
        rerun = "用户给出目录、宿主机端口或口令后，先带对应参数重跑 `resolve_mysql.py`，再写 `FAN_DB_*` 或导入"
        for text in (self.skill, self.reference):
            with self.subTest(doc="skill" if text is self.skill else "reference"):
                self.assertIn(rerun, text)
                self.assertIn("--docker-dir", text)
                self.assertIn("--host-port", text)
                self.assertIn("MYSQL_PWD", text)
                self.assertIn("--password-file", text)
                self.assertNotIn("[--password <口令>]", text)
                self.assertNotIn("有口令传 `--password`", text)
                self.assertNotIn("带 `--password` 重跑", text)
        self.assertIn("未设置 `MYSQL_PWD` 且未传 `--password-file` 时宿主机预检按空口令", self.skill)
        self.assertIn("未传 `--host-port` 时忽略已记录的非 3306 端口", self.skill)
        self.assertIn("MYSQL_PWD=<口令>", self.skill)
        self.assertIn("MYSQL_PWD=<口令>", self.reference)
        self.assertNotIn("[--password <口令>]", self.skill)
        self.assertNotIn("[--password <口令>]", self.reference)
        pin_host = "用户选定宿主机后，带 `--source host` 与该端口的 `--host-port` 重跑"
        pin_docker = "用户选定无目录的 Docker 容器后，带 `--source docker` 与 `--container` 重跑"
        for text in (self.skill, self.reference):
            with self.subTest(doc="skill" if text is self.skill else "reference"):
                self.assertIn(pin_host, text)
                self.assertIn(pin_docker, text)
                self.assertIn("--source", text)
                self.assertIn("--container", text)

    def test_docker_inspect_password_is_not_logged(self):
        ban = "不要打印或记录 `docker inspect` 的环境变量，包括 `MYSQL_ROOT_PASSWORD`"
        self.assertIn("docker inspect", self.skill)
        self.assertIn(ban, self.skill)
        self.assertIn(ban, self.reference)
        self.assertIn("报告只写 `FAN_DB_*` 键名", self.reference)

    def test_package_manager_check_runs_even_when_engines_node_empty(self):
        phrase = "只要声明了 `packageManager`，即使 `engines.node` 为空也要核验 pnpm 并在不一致时询问 corepack"
        self.assertIn(phrase, self.skill)
        self.assertIn(phrase, self.reference)
        self.assertNotIn(
            "仅当前端 `package.json` 的 `engines.node` 存在且非空时运行独立 Node engines 预检",
            self.skill,
        )
        stage4 = self.skill.split("## 构建与脚本", 1)[1].split("## 库查找与预检", 1)[0]
        self.assertIn("packageManager", stage4)
        self.assertIn("询问 corepack", stage4)
        self.assertIn("`engines.node` 缺失或为空时跳过预检", stage4)


if __name__ == "__main__":
    unittest.main()
