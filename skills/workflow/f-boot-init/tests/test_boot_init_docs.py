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


if __name__ == "__main__":
    unittest.main()
