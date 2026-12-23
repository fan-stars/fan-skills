import json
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
WIN_TEMPLATE = ROOT / "templates" / "windows" / "common.ps1"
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

    def path_without_pnpm(self):
        kept = []
        for part in os.environ.get("PATH", "").split(os.pathsep):
            if not part:
                continue
            hit = False
            for name in ("pnpm", "pnpm.cmd", "pnpm.exe"):
                candidate = Path(part) / name
                if candidate.is_file() and os.access(str(candidate), os.X_OK):
                    hit = True
                    break
            if not hit:
                kept.append(part)
        return os.pathsep.join(kept)

    def write_fake_pnpm(self, path, version):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "#!/bin/sh\n"
            "if [ \"$1\" = \"--version\" ]; then\n"
            "  printf '%%s\\n' '%s'\n"
            "  exit 0\n"
            "fi\n"
            "printf '%%s\\n' 'fake-pnpm-%s'\n" % (version, version),
            encoding="utf-8",
        )
        path.chmod(0o755)
        return path

    def write_package_json(self, directory, package_manager=None):
        directory.mkdir(parents=True, exist_ok=True)
        data = {"name": "fixture", "private": True}
        if package_manager is not None:
            data["packageManager"] = package_manager
        (directory / "package.json").write_text(
            json.dumps(data, indent=2) + "\n",
            encoding="utf-8",
        )

    def write_corepack_pnpm(self, version):
        cached = (
            self.home
            / ".cache"
            / "node"
            / "corepack"
            / "v1"
            / "pnpm"
            / version
            / "bin"
            / "pnpm.cjs"
        )
        return self.write_fake_pnpm(cached, version)

    def write_pnpm11_launcher(self, path, version):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "#!/bin/sh\n"
            "# CommonJS shim for compatibility with older Corepack versions\n"
            "if [ \"$1\" = \"--version\" ]; then\n"
            "  printf '%%s\\n' '%s'\n"
            "  exit 0\n"
            "fi\n"
            "printf '%%s\\n' 'pnpm11-launcher'\n" % version,
            encoding="utf-8",
        )
        path.chmod(0o755)
        return path

    def write_corepack_like_pnpm(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "#!/bin/sh\n"
            "# corepack shim\n"
            "marker=\"$HOME/.cache/node/corepack/FETCHED\"\n"
            "declared=\"\"\n"
            "if [ -f package.json ]; then\n"
            "  case \"$(cat package.json)\" in\n"
            "    *pnpm@10.28.0*) declared=\"10.28.0\" ;;\n"
            "  esac\n"
            "fi\n"
            "if [ \"$1\" = \"--version\" ]; then\n"
            "  if [ -n \"$declared\" ]; then\n"
            "    if [ \"${COREPACK_ENABLE_NETWORK:-1}\" != \"0\" ]; then\n"
            "      mkdir -p \"$HOME/.cache/node/corepack/v1/pnpm/$declared/bin\"\n"
            "      printf '%s\\n' fetched > \"$marker\"\n"
            "      cat > \"$HOME/.cache/node/corepack/v1/pnpm/$declared/bin/pnpm.cjs\" <<'EOF'\n"
            "#!/bin/sh\n"
            "printf '%s\\n' 10.28.0\n"
            "EOF\n"
            "      chmod 755 \"$HOME/.cache/node/corepack/v1/pnpm/$declared/bin/pnpm.cjs\"\n"
            "    fi\n"
            "    printf '%s\\n' \"$declared\"\n"
            "    exit 0\n"
            "  fi\n"
            "  printf '%s\\n' '11.16.0'\n"
            "  exit 0\n"
            "fi\n"
            "printf '%s\\n' 'corepack-shim'\n",
            encoding="utf-8",
        )
        path.chmod(0o755)
        return path

    def run_linux_setup_pnpm(
        self,
        work_pm=None,
        package_pm=None,
        cache_version=None,
        path_version="11.16.0",
        node_pm="pnpm",
        path_corepack=False,
        path_corepack_shims=False,
        path_pnpm11=False,
        chdir_work=False,
    ):
        work_dir = self.home / "order-web"
        package_dir = work_dir / "apps" / "shop-console"
        self.write_package_json(work_dir, work_pm)
        self.write_package_json(package_dir, package_pm)
        path_dir = self.home / "path-bin"
        path_dir.mkdir(parents=True, exist_ok=True)
        if path_corepack or path_corepack_shims:
            shim_dir = "shims" if path_corepack_shims else "dist"
            shim_name = "pnpm" if path_corepack_shims else "pnpm.js"
            shim = (
                self.home
                / "lib"
                / "node_modules"
                / "corepack"
                / shim_dir
                / shim_name
            )
            self.write_corepack_like_pnpm(shim)
            link = path_dir / "pnpm"
            if link.exists() or link.is_symlink():
                link.unlink()
            link.symlink_to(shim)
        elif path_pnpm11:
            self.write_pnpm11_launcher(path_dir / "pnpm", path_version)
        else:
            self.write_fake_pnpm(path_dir / "pnpm", path_version)
        if cache_version:
            self.write_corepack_pnpm(cache_version)
        cd_line = ""
        if chdir_work:
            cd_line = "cd %s\n" % shlex.quote(str(work_dir))
        script = (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            ". %s\n"
            "WORK_DIR=%s\n"
            "PACKAGE_DIR=%s\n"
            "NODE_PM=%s\n"
            "%s"
            "setup_pnpm\n"
            "printf 'PNPM_VERSION=%%s\\n' \"$(pnpm --version)\"\n"
            "command -v pnpm\n"
            % (
                shlex.quote(str(LINUX_TEMPLATE)),
                shlex.quote(str(work_dir)),
                shlex.quote(str(package_dir)),
                shlex.quote(node_pm),
                cd_line,
            )
        )
        env = os.environ.copy()
        env["HOME"] = str(self.home)
        env.pop("COREPACK_HOME", None)
        env.pop("XDG_CACHE_HOME", None)
        env["PATH"] = str(path_dir) + os.pathsep + self.path_without_pnpm()
        return subprocess.run(
            [BASH, "-c", script],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=30,
            check=False,
        )

    def pnpm_version_from_stdout(self, stdout):
        for line in stdout.splitlines():
            if line.startswith("PNPM_VERSION="):
                return line.split("=", 1)[1]
        return ""

    def test_linux_reads_package_manager_from_work_dir_first(self):
        result = self.run_linux_setup_pnpm(
            work_pm="pnpm@10.28.0",
            package_pm=None,
            cache_version="10.28.0",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.pnpm_version_from_stdout(result.stdout),
            "10.28.0",
            "WORK_DIR packageManager must win when PACKAGE_DIR has no field, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )

    def test_linux_package_manager_hash_compares_semver(self):
        result = self.run_linux_setup_pnpm(
            work_pm="pnpm@10.28.0+sha512.deadbeef",
            package_pm=None,
            cache_version="10.28.0",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.pnpm_version_from_stdout(result.stdout),
            "10.28.0",
            "hash suffix must be ignored when comparing --version, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )

    def test_linux_invalid_package_manager_fails(self):
        result = self.run_linux_setup_pnpm(
            work_pm="pnpm@^10",
            package_pm=None,
            cache_version="10.28.0",
        )
        self.assertNotEqual(
            result.returncode,
            0,
            "invalid packageManager must fail instead of using PATH pnpm, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )
        self.assertNotIn("PNPM_VERSION=11.16.0", result.stdout)
        combined = (result.stderr or "") + (result.stdout or "")
        self.assertIn(
            "pnpm@^10",
            combined,
            "invalid packageManager must be named in the failure, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )

    def test_linux_uses_cached_declared_pnpm_when_path_mismatches(self):
        result = self.run_linux_setup_pnpm(
            work_pm="pnpm@10.28.0",
            package_pm=None,
            cache_version="10.28.0",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.pnpm_version_from_stdout(result.stdout),
            "10.28.0",
            "PATH 11.16.0 must yield to cached declared 10.28.0, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )

    def test_linux_missing_declared_pnpm_fails(self):
        result = self.run_linux_setup_pnpm(
            work_pm="pnpm@10.28.0",
            package_pm=None,
            cache_version=None,
        )
        self.assertNotEqual(
            result.returncode,
            0,
            "missing declared pnpm must fail, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )
        combined = (result.stderr or "") + (result.stdout or "")
        self.assertIn("10.28.0", combined)
        self.assertIn("11.16.0", combined)
        fetched = self.home / ".cache" / "node" / "corepack" / "FETCHED"
        cached = (
            self.home / ".cache" / "node" / "corepack" / "v1" / "pnpm" / "10.28.0"
        )
        self.assertFalse(fetched.exists(), "missing declared pnpm must not fetch")
        self.assertFalse(cached.exists(), "missing declared pnpm must not create a cache entry")

    def test_linux_corepack_path_shim_missing_declared_fails_without_fetch(self):
        result = self.run_linux_setup_pnpm(
            work_pm="pnpm@10.28.0",
            package_pm=None,
            cache_version=None,
            path_corepack=True,
            chdir_work=True,
        )
        fetched = self.home / ".cache" / "node" / "corepack" / "FETCHED"
        cached = (
            self.home / ".cache" / "node" / "corepack" / "v1" / "pnpm" / "10.28.0"
        )
        self.assertNotEqual(
            result.returncode,
            0,
            "Corepack PATH shim must not satisfy a missing declared pnpm, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )
        self.assertFalse(
            fetched.exists(),
            "Corepack PATH --version must not fetch a missing declared pnpm, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )
        self.assertFalse(
            cached.exists(),
            "missing declared pnpm must not create a cache entry, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )
        combined = (result.stderr or "") + (result.stdout or "")
        self.assertIn("10.28.0", combined)

    def test_linux_corepack_path_shim_matching_version_is_not_enough(self):
        result = self.run_linux_setup_pnpm(
            work_pm="pnpm@11.16.0",
            package_pm=None,
            cache_version=None,
            path_corepack=True,
            chdir_work=True,
        )
        self.assertNotEqual(
            result.returncode,
            0,
            "Corepack PATH shim must not satisfy declared pnpm even when versions match, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )
        fetched = self.home / ".cache" / "node" / "corepack" / "FETCHED"
        self.assertFalse(
            fetched.exists(),
            "matching Corepack PATH --version must not fetch, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )

    def test_linux_corepack_shims_path_is_not_treated_as_real_pnpm(self):
        result = self.run_linux_setup_pnpm(
            work_pm="pnpm@11.16.0",
            package_pm=None,
            cache_version=None,
            path_corepack_shims=True,
            chdir_work=True,
        )
        self.assertNotEqual(
            result.returncode,
            0,
            "Corepack shims/pnpm must not satisfy declared pnpm, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )
        fetched = self.home / ".cache" / "node" / "corepack" / "FETCHED"
        self.assertFalse(
            fetched.exists(),
            "Corepack shims PATH --version must not fetch, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )

    def test_linux_real_pnpm11_comment_is_not_treated_as_corepack(self):
        result = self.run_linux_setup_pnpm(
            work_pm="pnpm@11.16.0",
            package_pm=None,
            cache_version=None,
            path_version="11.16.0",
            path_pnpm11=True,
        )
        self.assertEqual(
            result.returncode,
            0,
            "real pnpm 11 launcher whose comment mentions Corepack must satisfy matching PATH pnpm, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )
        self.assertEqual(
            self.pnpm_version_from_stdout(result.stdout),
            "11.16.0",
            "matching real pnpm 11 on PATH must start without a Corepack cache entry, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )

    def test_linux_undeclared_package_manager_keeps_path_pnpm(self):
        result = self.run_linux_setup_pnpm(
            work_pm=None,
            package_pm=None,
            cache_version="10.28.0",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.pnpm_version_from_stdout(result.stdout),
            "11.16.0",
            "undeclared packageManager must keep PATH pnpm, stdout=%r stderr=%r"
            % (result.stdout, result.stderr),
        )

    def test_windows_pnpm_shim_uses_cmd_encoding_without_utf8_bom(self):
        text = WIN_TEMPLATE.read_text(encoding="utf-8")
        start = text.index("function Get-CmdFileEncoding")
        end = text.index("function setup_pnpm")
        body = text[start:end]
        self.assertIn("function Write-PnpmCmdShim", body)
        self.assertIn("function Activate-Pnpm", body)
        self.assertIn("Write-PnpmCmdShim", body[body.index("function Activate-Pnpm") :])
        self.assertNotRegex(
            body,
            r"UTF8Encoding\s+\$true",
            "pnpm.cmd must not be written with a UTF-8 BOM; cmd.exe treats BOM as a bad first command",
        )
        self.assertNotIn(
            "Encoding]::UTF8",
            body,
            "pnpm.cmd must use an encoding cmd.exe on Windows PowerShell 5.1 can parse",
        )
        self.assertTrue(
            ("OEMCP" in body) or ("GetOEMCP" in body) or ("Encoding]::Default" in body),
            "pnpm.cmd must be written as OEM or system ANSI, body=%r" % body,
        )
        self.assertIn(
            "WriteAllBytes",
            body,
            "pnpm.cmd must be written as raw encoded bytes without a BOM",
        )
        self.assertRegex(
            body,
            r"无法把 pnpm 路径写入垫片",
            "unencodable non-ASCII cache paths must fail with a clear message",
        )

    def test_windows_corepack_detection_does_not_scan_pnpm_payload(self):
        text = WIN_TEMPLATE.read_text(encoding="utf-8")
        start = text.index("function Test-CorepackPnpm")
        end = text.index("function Get-PnpmReportedVersion")
        body = text[start:end]
        self.assertIn("corepack", body)
        self.assertIn("dist", body)
        self.assertNotRegex(
            body,
            r"\$text -match 'corepack'",
            "Windows Corepack detection must not classify a pnpm payload just because it mentions Corepack, body=%r"
            % body,
        )
        self.assertNotRegex(
            body,
            r"\$Bin -match 'corepack'",
            "Windows Corepack detection must not treat any path containing corepack as a shim, body=%r"
            % body,
        )


if __name__ == "__main__":
    unittest.main()
