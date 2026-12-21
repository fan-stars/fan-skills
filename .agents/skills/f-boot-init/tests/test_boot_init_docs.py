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
    return path.read_text(encoding="utf-8")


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


class BootInitPortFlowDocsTest(unittest.TestCase):
    def setUp(self):
        self.skill = read(INIT_SKILL)

    def test_authorized_opt_in_writes_both_real_envs_once(self):
        for token in (
            "ALLOW_KILL_PORT",
            "`ALLOW_KILL_PORT=1`",
            "只有用户明确授权端口清理",
            "一次授权",
            "后端与前端两个 env",
            "两份真实运行时 env",
            "键不存在或值为空时写入",
            "已有非空值不覆盖",
            "example 的空值默认关闭",
        ):
            with self.subTest(token=token):
                self.assertTrue(token in self.skill, token)

    def test_phase7_defers_all_cleanup_to_runtime(self):
        for token in (
            "本技能在启动前不得人工 kill 进程",
            "统一由 `f-project-runtime-manager` 的运行时按各应用真实 env 的字面规则处理",
            "发信号前后逐项复核 PID、监听端口与命令行",
            "只终止占用该应用端口的外来 PID",
            "清理失败立即停止验证并报告",
            "不转为人工 kill",
            "未授权，或授权后该应用 env 仍未按字面规则开启",
            "不启动 `start-all`",
            "才把清理交给 `start-all`",
        ):
            with self.subTest(token=token):
                self.assertTrue(token in self.skill, token)

    def test_old_absolute_limit_and_manual_kill_are_removed(self):
        self.assertNotIn(OLD_RUNTIME_LIMIT, self.skill)
        self.assertNotIn(OLD_MANUAL_KILL, self.skill)
        self.assertNotIn("再杀该 PID", self.skill)
        self.assertNotIn("不改 `f-project-runtime-manager`", self.skill)

    def test_report_lists_both_env_keys_and_values(self):
        for token in (
            "后端与前端两个 env",
            "两份真实运行时 env 的 `ALLOW_KILL_PORT` 键名与值",
            "未授权或空值也要列出",
            "只写键名与值，不写其它 env 内容或口令",
        ):
            with self.subTest(token=token):
                self.assertTrue(token in self.skill, token)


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
        self.assertIn("### 6.8 端口清理开关（macOS/Linux/Windows）", reference)
        self.assertIn("Windows", skill)
        self.assertIn("Windows", reference)

    def test_windows_template_has_literal_parser_and_fail_closed_probe(self):
        template = read(WINDOWS_TEMPLATE)
        parser = function_body(template, "Test-AllowKillPortFromEnvFile")
        self.assertIn("ReadAllLines", parser)
        self.assertIn("ALLOW_KILL_PORT", parser)
        self.assertNotIn("Env:ALLOW_KILL_PORT", parser)
        self.assertNotIn("$env:ALLOW_KILL_PORT", parser)
        probe = function_body(template, "Get-ListenInfo")
        for token in ("Pids", "Occupied", "Unreadable", "Get-NetTCPConnection"):
            with self.subTest(token=token):
                self.assertIn(token, probe)

    def test_windows_cleanup_revalidates_before_signal_and_fails_closed(self):
        template = read(WINDOWS_TEMPLATE)
        stop = function_body(template, "Stop-PortPid")
        cleanup = function_body(template, "cleanup_port_conflicts")
        self.assertIn("Stop-Process -Id", stop)
        self.assertIn("Test-PortPidMatch", stop)
        self.assertIn("Get-ListenInfo", cleanup)
        self.assertIn("Get-ProcessCommandLine", cleanup)
        self.assertIn("Stop-PortPid", cleanup)
        self.assertIn("Unreadable", cleanup)
        self.assertIn("die", cleanup)
        for token in ("字面读取", "Unreadable", "发信号前复核", "默认不杀", "默认关闭"):
            with self.subTest(token=token):
                self.assertTrue(token in template, token)

    def test_windows_default_refusal_does_not_stop_processes(self):
        template = read(WINDOWS_TEMPLATE)
        refuse = strip_comment_lines(
            function_body(template, "refuse_port_conflict")
        )
        self.assertIn("Test-AllowKillPortFromEnvFile", refuse)
        self.assertIn("cleanup_port_conflicts", refuse)
        self.assertNotIn("Stop-Process", refuse)
        self.assertNotIn("Stop-OnePid", refuse)
        self.assertNotIn("Stop-PortPid", refuse.split("cleanup_port_conflicts")[0])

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
