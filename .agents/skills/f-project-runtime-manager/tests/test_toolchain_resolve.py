import os
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINUX_TEMPLATE = ROOT / "templates" / "linux" / "common.sh"
BASH = shutil.which("bash") or "/bin/bash"


def path_without_qualified_java(required_major):
    kept = []
    for part in os.environ.get("PATH", "").split(os.pathsep):
        if not part:
            continue
        java = Path(part) / "java"
        if java.is_file() and os.access(str(java), os.X_OK):
            version = subprocess.run(
                [str(java), "-version"],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            text = (version.stderr or "") + (version.stdout or "")
            major = None
            if 'version "' in text:
                raw = text.split('version "', 1)[1].split('"', 1)[0]
                if raw.startswith("1."):
                    raw = raw[2:]
                digits = ""
                for ch in raw:
                    if ch.isdigit():
                        digits += ch
                    else:
                        break
                if digits:
                    major = int(digits)
            if major is None or major >= required_major:
                continue
        kept.append(part)
    return os.pathsep.join(kept)


class ToolchainResolveTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="toolchain-resolve-")
        self.home = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write_fake_java(self, jdk_home, major):
        bin_dir = jdk_home / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        java = bin_dir / "java"
        java.write_text(
            "#!/bin/sh\n"
            "printf '%%s\\n' 'openjdk version \"%s.0.1\" 2026-01-01' >&2\n"
            % major,
            encoding="utf-8",
        )
        java.chmod(0o755)

    def test_linux_devenvi_picks_sufficient_jdk(self):
        devenvi = self.home / "devenvi"
        self.write_fake_java(devenvi / "jdk-17", 17)
        self.write_fake_java(devenvi / "jdk-25", 25)
        script = (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            ". %s\n"
            "resolve_java_home 25\n"
            % shlex.quote(str(LINUX_TEMPLATE))
        )
        env = os.environ.copy()
        env["HOME"] = str(self.home)
        env.pop("JAVA_HOME", None)
        env["PATH"] = path_without_qualified_java(25)
        result = subprocess.run(
            [BASH, "-c", script],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        chosen = result.stdout.strip()
        self.assertTrue(
            chosen.endswith("jdk-25"),
            "expected JDK path ending with jdk-25, got %r stderr=%r"
            % (chosen, result.stderr),
        )
        self.assertFalse(chosen.endswith("jdk-17"), chosen)


if __name__ == "__main__":
    unittest.main()
