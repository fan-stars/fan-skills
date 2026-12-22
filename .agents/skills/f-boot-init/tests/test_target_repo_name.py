import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "target_repo_name.py"


def run_cli(url):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--url", url],
        check=False,
        capture_output=True,
        text=True,
    )


class TargetRepoNameTest(unittest.TestCase):
    def assert_repo_name(self, url, expected):
        result = run_cli(url)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), expected)

    def test_parses_ssh_https_and_strips_git_suffix(self):
        cases = (
            ("git@gitee.com:zengfanju/fan-idc.git", "fan-idc"),
            ("git@gitee.com:zengfanju/fan-idc", "fan-idc"),
            ("https://gitee.com/zengfanju/fan-idc-vue3.git", "fan-idc-vue3"),
            ("https://gitee.com/zengfanju/fan-idc", "fan-idc"),
            ("https://github.com/owner/repo.git", "repo"),
        )
        for url, expected in cases:
            with self.subTest(url=url):
                self.assert_repo_name(url, expected)

    def test_rejects_unsupported_url(self):
        cases = (
            "/tmp/fan-idc",
            "./fan-idc.git",
            "file:///tmp/fan-idc.git",
            "https://gitee.com/fan-idc",
            "https://gitee.com/zengfanju/",
            "https://gitee.com/zengfanju",
            "git@gitee.com:fan-idc.git",
            "git@github.com:zengfanju/",
            "ssh://git@gitee.com/zengfanju/fan-idc.git",
            "",
        )
        for url in cases:
            with self.subTest(url=url):
                result = run_cli(url)
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(result.stderr.strip())
                self.assertEqual(result.stdout.strip(), "")


    def test_rejects_whitespace_and_malformed_names(self):
        cases = (
            "https://gitee.com/owner/repo name",
            "https://gitee.com/owner/repo\tname",
            "https://gitee.com/owner/repo\n",
            " https://gitee.com/owner/repo",
            "https://gitee.com/owner name/repo",
            "https://gitee.com/own\x01er/repo",
            "https://gitee.com/owner/repo\x7f",
            "git@gitee.com:owner/repo name",
            "https://gitee.com/owner/.",
            "https://gitee.com/owner/..",
            "https://gitee.com/owner/.git",
            "https://gitee.com/owner/..git",
            "https://gitee.com/owner/...git",
            "https://gitee.com/owner/repo.git.git",
            "git@gitee.com:owner/.",
            "git@gitee.com:owner/..",
            "git@gitee.com:owner/.git",
            "git@gitee.com:owner/..git",
            "git@gitee.com:owner/repo.git.git",
            "https://gitee.com/./repo",
            "https://gitee.com/../repo",
        )
        for url in cases:
            with self.subTest(url=url):
                result = run_cli(url)
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(result.stderr.strip())
                self.assertEqual(result.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
