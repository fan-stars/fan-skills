import os
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINUX_TEMPLATE = ROOT / "templates" / "linux" / "common.sh"
MAC_TEMPLATE = ROOT / "templates" / "macos" / "common.sh"
BASH = shutil.which("bash") or "/bin/bash"
REAL_READLINK = shutil.which("readlink") or "/usr/bin/readlink"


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

    def path_without_mvn(self):
        kept = []
        for part in os.environ.get("PATH", "").split(os.pathsep):
            if not part:
                continue
            mvn = Path(part) / "mvn"
            if mvn.is_file() and os.access(str(mvn), os.X_OK):
                continue
            kept.append(part)
        return os.pathsep.join(kept)

    def write_fake_mvn(self, maven_home):
        bin_dir = maven_home / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        mvn = bin_dir / "mvn"
        mvn.write_text("#!/bin/sh\nprintf '%s\\n' fixture-mvn\n", encoding="utf-8")
        mvn.chmod(0o755)
        return mvn

    def run_setup_maven(self, template, argv_setup, extra_env=None, path_prefix=None):
        script = (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            ". %s\n"
            "%s\n"
            "setup_maven\n"
            "printf 'MAVEN_HOME=%%s\\n' \"${MAVEN_HOME:-}\"\n"
            "command -v mvn || true\n"
            % (shlex.quote(str(template)), argv_setup)
        )
        env = os.environ.copy()
        env["HOME"] = str(self.home)
        env.pop("MAVEN_HOME", None)
        path = self.path_without_mvn()
        if path_prefix:
            path = path_prefix + os.pathsep + path
        env["PATH"] = path
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [BASH, "-c", script],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=30,
            check=False,
        )

    def run_linux_setup_maven(self, argv_setup, extra_env=None):
        return self.run_setup_maven(LINUX_TEMPLATE, argv_setup, extra_env=extra_env)

    def maven_argv_setup(self):
        return (
            "JAVA_PREPARE_ARGV=(mvn -DskipTests install)\n"
            "JAVA_RUN_ARGV=(mvn spring-boot:run)\n"
            "JAVA_PACKAGE_ARGV=(mvn -DskipTests package)\n"
        )

    def write_path_mvn(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        mvn = directory / "mvn"
        mvn.write_text("#!/bin/sh\nprintf '%s\\n' path-mvn\n", encoding="utf-8")
        mvn.chmod(0o755)
        return mvn

    def test_linux_resolves_maven_from_devenvi_when_path_missing(self):
        fixture_home = self.home / "devenvi" / "apache-maven-fixture"
        fixture_mvn = self.write_fake_mvn(fixture_home)
        result = self.run_linux_setup_maven(
            "JAVA_PREPARE_ARGV=(mvn -DskipTests install)\n"
            "JAVA_RUN_ARGV=(mvn spring-boot:run)\n"
            "JAVA_PACKAGE_ARGV=(mvn -DskipTests package)\n"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        chosen = result.stdout.strip().splitlines()[-1]
        self.assertEqual(
            Path(chosen).resolve(),
            fixture_mvn.resolve(),
            "expected mvn from devenvi fixture, got %r stderr=%r"
            % (chosen, result.stderr),
        )

    def test_linux_gradle_start_skips_maven(self):
        result = self.run_linux_setup_maven(
            "JAVA_PREPARE_ARGV=()\n"
            "JAVA_RUN_ARGV=(./gradlew bootRun)\n"
            "JAVA_PACKAGE_ARGV=(./gradlew bootJar)\n"
        )
        self.assertEqual(
            result.returncode,
            0,
            "gradle start must not fail for missing Maven, stderr=%r"
            % result.stderr,
        )

    def test_linux_path_mvn_without_standard_home_still_starts(self):
        shim_dir = self.home / "mvn-shim"
        shim_mvn = self.write_path_mvn(shim_dir)
        result = self.run_setup_maven(
            LINUX_TEMPLATE,
            self.maven_argv_setup(),
            path_prefix=str(shim_dir),
        )
        self.assertEqual(
            result.returncode,
            0,
            "PATH mvn must count even when it is not under */bin/mvn, stderr=%r"
            % result.stderr,
        )
        lines = result.stdout.strip().splitlines()
        chosen = lines[-1]
        self.assertEqual(
            Path(chosen).resolve(),
            shim_mvn.resolve(),
            "expected PATH shim mvn, got %r stderr=%r" % (chosen, result.stderr),
        )

    def test_macos_restores_maven_home_from_symlink_without_readlink_f(self):
        real_home = self.home / "real-maven"
        real_mvn = self.write_fake_mvn(real_home)
        tools = self.home / "tools"
        tools.mkdir(parents=True, exist_ok=True)
        link = tools / "mvn"
        link.symlink_to(real_mvn)
        stub = self.home / "stub-bin"
        stub.mkdir(parents=True, exist_ok=True)
        stub_readlink = stub / "readlink"
        stub_readlink.write_text(
            "#!/bin/sh\n"
            "if [ \"$1\" = \"-f\" ]; then\n"
            "  exit 1\n"
            "fi\n"
            "exec %s \"$@\"\n" % shlex.quote(REAL_READLINK),
            encoding="utf-8",
        )
        stub_readlink.chmod(0o755)
        result = self.run_setup_maven(
            MAC_TEMPLATE,
            self.maven_argv_setup(),
            path_prefix=str(stub) + os.pathsep + str(tools),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        home_line = ""
        for line in result.stdout.splitlines():
            if line.startswith("MAVEN_HOME="):
                home_line = line.split("=", 1)[1]
        self.assertEqual(
            Path(home_line).resolve() if home_line else None,
            real_home.resolve(),
            "macOS must restore MAVEN_HOME via portable real path, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )

    def test_macos_real_path_stops_on_symlink_cycle(self):
        cycle_a = self.home / "cycle-a"
        cycle_b = self.home / "cycle-b"
        cycle_a.symlink_to(cycle_b.name)
        cycle_b.symlink_to(cycle_a.name)
        script = (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            ". %s\n"
            "real_path %s\n"
            % (shlex.quote(str(MAC_TEMPLATE)), shlex.quote(str(cycle_a)))
        )
        try:
            subprocess.run(
                [BASH, "-c", script],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=3,
                check=False,
            )
        except subprocess.TimeoutExpired:
            self.fail("real_path hung on symlink cycle a -> b -> a")


if __name__ == "__main__":
    unittest.main()
