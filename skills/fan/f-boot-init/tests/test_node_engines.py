import contextlib
import importlib.util
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_node_engines.py"
SKILL = ROOT / "SKILL.md"

STUB_CAPTURE_BODY = """if [ -n "$STUB_CAPTURE" ]; then
  {
    printf 'ARG=%s\\n' "$@"
    printf 'PWD=%s\\n' "$PWD"
    printf '%s\\n' '---PACKAGE---'
    cat package.json
    printf '%s\\n' '---FILES---'
    ls -A
  } > "$STUB_CAPTURE"
fi
"""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_package(frontend, package):
    write(frontend / "package.json", json.dumps(package, indent=2) + "\n")


def write_stub(bin_dir, body, version="11.16.0", version_handler=None):
    if version_handler is None:
        version_handler = (
            'if [ "$1" = "--version" ]; then\n'
            "  printf '%s\\n' " + shlex.quote(version) + "\n"
            "  exit 0\n"
            "fi\n"
        )
    stub = bin_dir / "pnpm"
    write(stub, "#!/bin/sh\n" + version_handler + STUB_CAPTURE_BODY + body + "\n")
    stub.chmod(0o755)
    return stub


def run_cli(package_json, bin_dir, capture=None, extra_env=None, extra_args=None):
    env = os.environ.copy()
    env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    if capture is not None:
        env["STUB_CAPTURE"] = str(capture)
    if extra_env:
        env.update(extra_env)
    command = [sys.executable, str(SCRIPT), "--package-json", str(package_json)]
    if extra_args:
        command.extend(extra_args)
    return subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )


def parse_capture(path):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    args = []
    pwd = None
    package_lines = []
    files = []
    section = None
    for line in lines:
        if line.startswith("ARG=") and section is None:
            args.append(line[len("ARG="):])
        elif line.startswith("PWD=") and section is None:
            pwd = line[len("PWD="):]
        elif line == "---PACKAGE---":
            section = "package"
        elif line == "---FILES---":
            section = "files"
        elif section == "package":
            package_lines.append(line)
        elif section == "files":
            files.append(line)
    return args, pwd, json.loads("\n".join(package_lines)), files


def load_gate():
    spec = importlib.util.spec_from_file_location("check_node_engines_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class NodeEngineGateTest(unittest.TestCase):
    def test_no_node_engine_skips_without_invoking_pnpm(self):
        packages = (
            {"name": "frontend"},
            {"name": "frontend", "engines": {}},
            {"name": "frontend", "engines": {"pnpm": ">=8"}},
            {"name": "frontend", "engines": {"node": ""}},
            {"name": "frontend", "engines": {"node": "   "}},
        )
        for package in packages:
            with self.subTest(package=package):
                with tempfile.TemporaryDirectory() as raw:
                    root = Path(raw)
                    frontend = root / "frontend"
                    write_package(frontend, package)
                    bin_dir = root / "bin"
                    bin_dir.mkdir()
                    marker = root / "called.txt"
                    write_stub(
                        bin_dir,
                        'printf called > "$STUB_MARKER"\nexit 0',
                        version_handler='printf called > "$STUB_MARKER"\nexit 0\n',
                    )
                    proc = run_cli(
                        frontend / "package.json",
                        bin_dir,
                        extra_env={"STUB_MARKER": str(marker)},
                    )
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                    self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=skip\n")
                    self.assertEqual(proc.stderr, "")
                    self.assertFalse(marker.exists())

    def test_unsupported_engine_exits_3_and_project_is_untouched(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            package = {
                "name": "fan-idc-vue3",
                "private": False,
                "engines": {"node": "^22.22.1 || >=24.11.0"},
                "packageManager": "pnpm@11.16.0+sha512.deadbeef",
                "dependencies": {"vue": "^3.5.0"},
            }
            write_package(frontend, package)
            fake = frontend / "node_modules" / "vue" / "index.js"
            write(fake, "module.exports = 'untouched';\n")
            package_before = (frontend / "package.json").read_bytes()
            fake_before = fake.read_bytes()
            listing_before = sorted(p.relative_to(frontend).as_posix() for p in frontend.rglob("*"))

            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(
                bin_dir,
                "printf 'ERR_PNPM_UNSUPPORTED_ENGINE Unsupported environment' >&2\nexit 1",
            )
            capture = root / "capture.txt"
            proc = run_cli(frontend / "package.json", bin_dir, capture=capture)

            self.assertEqual(proc.returncode, 3, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=unsupported_engine\n")
            self.assertIn("ERR_PNPM_UNSUPPORTED_ENGINE", proc.stderr)
            self.assertEqual((frontend / "package.json").read_bytes(), package_before)
            self.assertEqual(fake.read_bytes(), fake_before)
            listing_after = sorted(p.relative_to(frontend).as_posix() for p in frontend.rglob("*"))
            self.assertEqual(listing_after, listing_before)

            args, probe_dir, probe, files = parse_capture(capture)
            self.assertEqual(
                args,
                [
                    "install",
                    "--ignore-scripts",
                    "--ignore-workspace",
                    "--config.engine-strict=true",
                ],
            )
            self.assertNotEqual(Path(probe_dir).resolve(), frontend.resolve())
            self.assertEqual(files, ["package.json"])
            self.assertTrue(probe["private"])
            self.assertEqual(probe["engines"], package["engines"])
            self.assertEqual(probe["packageManager"], package["packageManager"])
            self.assertFalse(Path(probe_dir).exists())

    def test_fake_project_node_modules_does_not_bypass_gate(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            package = {"name": "frontend", "engines": {"node": ">=99.0.0"}}
            write_package(frontend, package)
            write(frontend / "node_modules" / "fake" / "index.js", "stale\n")
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(
                bin_dir,
                "printf 'ERR_PNPM_UNSUPPORTED_ENGINE Unsupported environment' >&2\nexit 1",
            )
            proc = run_cli(frontend / "package.json", bin_dir)
            self.assertEqual(proc.returncode, 3, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=unsupported_engine\n")
            self.assertTrue((frontend / "node_modules" / "fake" / "index.js").exists())

    def test_ignore_workspace_blocks_ancestor_pnpm_workspace_and_writes(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            workspace = root / "workspace"
            write(workspace / "pnpm-workspace.yaml", "packages:\n  - 'src/*'\n")
            temp_root = workspace / ".tmp"
            temp_root.mkdir(parents=True)
            frontend = workspace / "src" / "frontend"
            write_package(frontend, {"name": "frontend", "engines": {"node": ">=99.0.0"}})
            package_before = (frontend / "package.json").read_bytes()
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(
                bin_dir,
                'case " $* " in\n'
                '  *" --ignore-workspace "*) '
                "printf 'ERR_PNPM_UNSUPPORTED_ENGINE Unsupported environment' >&2; exit 1 ;;\n"
                "esac\n"
                'mkdir -p "$STUB_WORKSPACE/node_modules/fake"\n'
                'printf leak > "$STUB_WORKSPACE/pnpm-lock.yaml"\n'
                "exit 0",
            )
            capture = root / "capture.txt"
            env = os.environ.copy()
            env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
            env["TMPDIR"] = str(temp_root)
            env["STUB_CAPTURE"] = str(capture)
            env["STUB_WORKSPACE"] = str(workspace)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--package-json",
                    str(frontend / "package.json"),
                ],
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(proc.returncode, 3, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=unsupported_engine\n")
            self.assertIn("ERR_PNPM_UNSUPPORTED_ENGINE", proc.stderr)
            self.assertEqual((frontend / "package.json").read_bytes(), package_before)
            self.assertFalse((workspace / "node_modules").exists())
            self.assertFalse((workspace / "pnpm-lock.yaml").exists())
            args, probe_dir, _, _ = parse_capture(capture)
            self.assertEqual(
                args,
                [
                    "install",
                    "--ignore-scripts",
                    "--ignore-workspace",
                    "--config.engine-strict=true",
                ],
            )
            self.assertTrue(
                str(Path(probe_dir).resolve()).startswith(str(temp_root.resolve()))
            )
            self.assertFalse(Path(probe_dir).exists())

    def test_timeout_maps_to_error_gate_without_blocking(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            write_package(frontend, {"name": "frontend", "engines": {"node": ">=99.0.0"}})
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(bin_dir, "exec sleep 5")
            stdout = io.StringIO()
            stderr = io.StringIO()
            path_before = os.environ.get("PATH")
            os.environ["PATH"] = str(bin_dir) + os.pathsep + (path_before or "")
            old_timeout = gate.PNPM_TIMEOUT_SECONDS
            gate.PNPM_TIMEOUT_SECONDS = 0.2
            try:
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    started = time.monotonic()
                    code = gate.main(["--package-json", str(frontend / "package.json")])
                    elapsed = time.monotonic() - started
            finally:
                gate.PNPM_TIMEOUT_SECONDS = old_timeout
                if path_before is None:
                    os.environ.pop("PATH", None)
                else:
                    os.environ["PATH"] = path_before
            self.assertEqual(code, 1)
            self.assertEqual(stdout.getvalue(), "NODE_ENGINE_GATE=error\n")
            self.assertIn("timed out", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertLess(elapsed, 3)

    def test_invalid_utf8_pnpm_output_maps_to_error_gate(self):
        for stream, redirect in (("stderr", ">&2"), ("stdout", "")):
            with self.subTest(stream=stream):
                with tempfile.TemporaryDirectory() as raw:
                    root = Path(raw)
                    frontend = root / "frontend"
                    write_package(
                        frontend,
                        {"name": "frontend", "engines": {"node": ">=99.0.0"}},
                    )
                    bin_dir = root / "bin"
                    bin_dir.mkdir()
                    write_stub(
                        bin_dir,
                        "printf '\\377\\376bad bytes' {} \nexit 1".format(redirect),
                    )
                    proc = run_cli(frontend / "package.json", bin_dir)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=error\n")
                    self.assertIn("bad bytes", proc.stderr)
                    self.assertNotIn("Traceback", proc.stderr)

    def test_probe_setup_errors_map_to_error_gate(self):
        for scenario, target, error in (
            ("mkdtemp", "mkdtemp", PermissionError("tmp denied")),
            ("probe-write", "write_text", OSError("disk full")),
        ):
            with self.subTest(scenario=scenario):
                with tempfile.TemporaryDirectory() as raw:
                    root = Path(raw)
                    frontend = root / "frontend"
                    write_package(
                        frontend,
                        {"name": "frontend", "engines": {"node": ">=99.0.0"}},
                    )
                    gate = load_gate()
                    if target == "mkdtemp":
                        patcher = mock.patch.object(
                            gate.tempfile, "mkdtemp", side_effect=error
                        )
                    else:
                        patcher = mock.patch.object(
                            gate.Path, "write_text", side_effect=error
                        )
                    stdout = io.StringIO()
                    stderr = io.StringIO()
                    with patcher:
                        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                            code = gate.main(
                                ["--package-json", str(frontend / "package.json")]
                            )
                    self.assertEqual(code, 1)
                    self.assertEqual(stdout.getvalue(), "NODE_ENGINE_GATE=error\n")
                    self.assertIn(str(error), stderr.getvalue())
                    self.assertNotIn("Traceback", stderr.getvalue())

    def test_other_pnpm_errors_and_missing_pnpm_exit_1(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            write_package(frontend, {"name": "frontend", "engines": {"node": ">=99.0.0"}})
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(
                bin_dir,
                "printf 'ERR_PNPM_NETWORK_TIMEOUT network unavailable' >&2\nexit 1",
            )
            capture = root / "capture.txt"
            proc = run_cli(frontend / "package.json", bin_dir, capture=capture)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=error\n")
            self.assertIn("ERR_PNPM_NETWORK_TIMEOUT", proc.stderr)
            self.assertNotIn("unsupported", proc.stderr.lower())
            _, probe_dir, _, _ = parse_capture(capture)
            self.assertFalse(Path(probe_dir).exists())

            write_stub(bin_dir, "exit 2")
            proc = run_cli(frontend / "package.json", bin_dir)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=error\n")
            self.assertTrue(proc.stderr.strip())
            self.assertNotIn("unsupported", proc.stderr.lower())

            empty_bin = root / "empty-bin"
            empty_bin.mkdir()
            env = os.environ.copy()
            env["PATH"] = str(empty_bin)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--package-json",
                    str(frontend / "package.json"),
                ],
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=error\n")
            self.assertTrue(proc.stderr.strip())
            self.assertNotIn("unsupported", proc.stderr.lower())

    def test_unsupported_marker_on_pnpm_stdout_is_exit_3(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            write_package(frontend, {"name": "frontend", "engines": {"node": ">=99.0.0"}})
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(
                bin_dir,
                "printf 'ERR_PNPM_UNSUPPORTED_ENGINE Unsupported environment'\nexit 1",
            )
            proc = run_cli(frontend / "package.json", bin_dir)
            self.assertEqual(proc.returncode, 3, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=unsupported_engine\n")
            self.assertIn("ERR_PNPM_UNSUPPORTED_ENGINE", proc.stderr)

    def test_pass_builds_fixed_probe_and_cleans_temp_dir(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(bin_dir, "exit 0")
            probes = []
            for index, package in enumerate(
                (
                    {
                        "name": "fan-idc-vue3",
                        "version": "1.0.0",
                        "engines": {"node": ">=20.0.0", "pnpm": ">=8"},
                        "packageManager": "pnpm@11.16.0+sha512.deadbeef",
                        "dependencies": {"vue": "^3.5.0"},
                    },
                    {
                        "name": "other-frontend",
                        "engines": {"node": ">=20.0.0"},
                    },
                )
            ):
                with self.subTest(package=package):
                    frontend = root / "frontend-{}".format(index)
                    write_package(frontend, package)
                    package_before = (frontend / "package.json").read_bytes()
                    capture = root / "capture-{}.txt".format(index)
                    proc = run_cli(frontend / "package.json", bin_dir, capture=capture)
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                    self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=pass\n")
                    source = "packageManager" if "packageManager" in package else "PATH"
                    self.assertEqual(
                        proc.stderr.strip(),
                        "pnpm: version=11.16.0 source=%s" % source,
                    )
                    self.assertEqual((frontend / "package.json").read_bytes(), package_before)
                    args, probe_dir, probe, files = parse_capture(capture)
                    self.assertEqual(
                        args,
                        [
                            "install",
                            "--ignore-scripts",
                            "--ignore-workspace",
                            "--config.engine-strict=true",
                        ],
                    )
                    self.assertEqual(files, ["package.json"])
                    self.assertEqual(
                        set(probe),
                        {"name", "private", "engines"}
                        | ({"packageManager"} if "packageManager" in package else set()),
                    )
                    self.assertTrue(probe["private"])
                    self.assertEqual(probe["engines"], package["engines"])
                    self.assertNotEqual(probe["name"], package["name"])
                    if "packageManager" in package:
                        self.assertEqual(probe["packageManager"], package["packageManager"])
                    probes.append(probe)
                    self.assertFalse(Path(probe_dir).exists())
            self.assertEqual(probes[0]["name"], probes[1]["name"])

    def test_explicit_pnpm_path_must_match_package_manager(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            package = {
                "name": "frontend",
                "engines": {"node": ">=20.0.0"},
                "packageManager": "pnpm@10.28.0",
            }
            write_package(frontend, package)
            path_bin = root / "path-bin"
            path_bin.mkdir()
            write_stub(
                path_bin,
                'printf path-used > "$STUB_MARKER"\nexit 0',
                version="11.16.0",
            )
            verified_bin = root / "verified-bin"
            verified_bin.mkdir()
            verified = write_stub(
                verified_bin,
                'printf verified-used > "$STUB_MARKER"\nexit 0',
                version="10.28.0",
            )
            corepack = path_bin / "corepack"
            write(
                corepack,
                "#!/bin/sh\n"
                'printf corepack-used > "$STUB_COREPACK"\n'
                "exit 1\n",
            )
            corepack.chmod(0o755)
            marker = root / "used.txt"
            corepack_marker = root / "corepack.txt"
            proc = run_cli(
                frontend / "package.json",
                path_bin,
                extra_env={
                    "STUB_MARKER": str(marker),
                    "STUB_COREPACK": str(corepack_marker),
                },
                extra_args=["--pnpm", str(verified)],
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=pass\n")
            self.assertEqual(
                proc.stderr.strip(),
                "pnpm: version=10.28.0 source=packageManager",
            )
            self.assertEqual(marker.read_text(encoding="utf-8"), "verified-used")
            self.assertFalse(corepack_marker.exists())

    def test_path_mismatch_still_errors_without_explicit_pnpm(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            package = {
                "name": "frontend",
                "engines": {"node": ">=20.0.0"},
                "packageManager": "pnpm@10.28.0",
            }
            write_package(frontend, package)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(bin_dir, "exit 0", version="11.16.0")
            capture = root / "capture.txt"
            proc = run_cli(frontend / "package.json", bin_dir, capture=capture)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=error\n")
            self.assertIn("10.28.0", proc.stderr)
            self.assertIn("11.16.0", proc.stderr)
            self.assertNotIn("unsupported", proc.stderr.lower())
            self.assertFalse(capture.exists())

    def test_explicit_pnpm_mismatch_errors_even_if_path_matches(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            package = {
                "name": "frontend",
                "engines": {"node": ">=20.0.0"},
                "packageManager": "pnpm@10.28.0",
            }
            write_package(frontend, package)
            path_bin = root / "path-bin"
            path_bin.mkdir()
            write_stub(path_bin, "exit 0", version="10.28.0")
            verified_bin = root / "verified-bin"
            verified_bin.mkdir()
            verified = write_stub(verified_bin, "exit 0", version="11.16.0")
            capture = root / "capture.txt"
            proc = run_cli(
                frontend / "package.json",
                path_bin,
                capture=capture,
                extra_args=["--pnpm", str(verified)],
            )
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=error\n")
            self.assertIn("10.28.0", proc.stderr)
            self.assertIn("11.16.0", proc.stderr)
            self.assertNotIn("unsupported", proc.stderr.lower())
            self.assertFalse(capture.exists())

    def test_declared_package_manager_mismatch_with_path_pnpm_is_error(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            package = {
                "name": "frontend",
                "engines": {"node": ">=20.0.0"},
                "packageManager": "pnpm@10.0.0+sha512.deadbeef",
            }
            write_package(frontend, package)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(bin_dir, "exit 0", version="11.16.0")
            capture = root / "capture.txt"
            proc = run_cli(frontend / "package.json", bin_dir, capture=capture)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=error\n")
            self.assertIn("10.0.0", proc.stderr)
            self.assertIn("11.16.0", proc.stderr)
            self.assertNotIn("unsupported", proc.stderr.lower())
            self.assertFalse(capture.exists())

    def test_declared_package_manager_exact_match_is_used_and_recorded(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            package = {
                "name": "frontend",
                "engines": {"node": ">=20.0.0"},
                "packageManager": "pnpm@11.16.0+sha512.deadbeef",
            }
            write_package(frontend, package)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(bin_dir, "exit 0", version="11.16.0")
            capture = root / "capture.txt"
            proc = run_cli(frontend / "package.json", bin_dir, capture=capture)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=pass\n")
            self.assertEqual(
                proc.stderr.strip(),
                "pnpm: version=11.16.0 source=packageManager",
            )
            args, _, probe, _ = parse_capture(capture)
            self.assertEqual(
                args,
                [
                    "install",
                    "--ignore-scripts",
                    "--ignore-workspace",
                    "--config.engine-strict=true",
                ],
            )
            self.assertEqual(probe["packageManager"], package["packageManager"])

    def test_no_declared_package_manager_allows_path_pnpm_and_records_source(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            write_package(frontend, {"name": "frontend", "engines": {"node": ">=20.0.0"}})
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(bin_dir, "exit 0", version="11.15.0")
            proc = run_cli(frontend / "package.json", bin_dir)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=pass\n")
            self.assertEqual(
                proc.stderr.strip(),
                "pnpm: version=11.15.0 source=PATH",
            )

    def test_unavailable_or_failing_pnpm_version_is_preflight_error(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            package = {
                "name": "frontend",
                "engines": {"node": ">=20.0.0"},
                "packageManager": "pnpm@10.0.0",
            }
            write_package(frontend, package)
            empty_bin = root / "empty-bin"
            empty_bin.mkdir()
            env = os.environ.copy()
            env["PATH"] = str(empty_bin)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--package-json",
                    str(frontend / "package.json"),
                ],
                check=False,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=error\n")
            self.assertTrue(proc.stderr.strip())
            self.assertNotIn("unsupported", proc.stderr.lower())

            for label, handler in (
                (
                    "corepack network failure",
                    'printf "Corepack failed: network unavailable\\n" >&2\nexit 1\n',
                ),
                (
                    "invalid version output",
                    'printf "not-a-version\\n"\nexit 0\n',
                ),
            ):
                with self.subTest(case=label):
                    bin_dir = root / ("bin-" + label.replace(" ", "-"))
                    bin_dir.mkdir()
                    write_stub(bin_dir, "exit 0", version_handler=handler)
                    capture = root / ("capture-" + label.replace(" ", "-") + ".txt")
                    proc = run_cli(frontend / "package.json", bin_dir, capture=capture)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=error\n")
                    self.assertTrue(proc.stderr.strip())
                    self.assertNotIn("unsupported", proc.stderr.lower())
                    self.assertFalse(capture.exists())

    def test_pnpm_version_timeout_maps_to_error_gate(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            frontend = root / "frontend"
            write_package(
                frontend,
                {
                    "name": "frontend",
                    "engines": {"node": ">=20.0.0"},
                    "packageManager": "pnpm@10.0.0",
                },
            )
            bin_dir = root / "bin"
            bin_dir.mkdir()
            write_stub(bin_dir, "exit 0", version_handler="exec sleep 5\n")
            stdout = io.StringIO()
            stderr = io.StringIO()
            path_before = os.environ.get("PATH")
            os.environ["PATH"] = str(bin_dir) + os.pathsep + (path_before or "")
            old_timeout = gate.PNPM_TIMEOUT_SECONDS
            gate.PNPM_TIMEOUT_SECONDS = 0.2
            try:
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    started = time.monotonic()
                    code = gate.main(["--package-json", str(frontend / "package.json")])
                    elapsed = time.monotonic() - started
            finally:
                gate.PNPM_TIMEOUT_SECONDS = old_timeout
                if path_before is None:
                    os.environ.pop("PATH", None)
                else:
                    os.environ["PATH"] = path_before
            self.assertEqual(code, 1)
            self.assertEqual(stdout.getvalue(), "NODE_ENGINE_GATE=error\n")
            self.assertIn("timed out", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertLess(elapsed, 3)

    def test_invalid_package_files_exit_1_without_running_pnpm(self):
        cases = (
            "missing",
            "malformed",
            "root-list",
            "engines-string",
            "node-number",
            "package-manager-number",
            "package-manager-pnpm-no-version",
            "package-manager-yarn",
            "package-manager-range",
            "package-manager-short",
            "package-manager-extra",
            "package-manager-empty",
        )
        for case in cases:
            with self.subTest(case=case):
                with tempfile.TemporaryDirectory() as raw:
                    root = Path(raw)
                    frontend = root / "frontend"
                    package_path = frontend / "package.json"
                    if case != "missing":
                        frontend.mkdir()
                    if case == "malformed":
                        write(package_path, '{"engines": ')
                    elif case == "root-list":
                        write(package_path, "[]\n")
                    elif case == "engines-string":
                        write(
                            package_path,
                            json.dumps({"name": "frontend", "engines": ">=20"}),
                        )
                    elif case == "node-number":
                        write(
                            package_path,
                            json.dumps({"name": "frontend", "engines": {"node": 20}}),
                        )
                    elif case == "package-manager-number":
                        write(
                            package_path,
                            json.dumps(
                                {
                                    "name": "frontend",
                                    "engines": {"node": ">=20"},
                                    "packageManager": 11,
                                }
                            ),
                        )
                    elif case.startswith("package-manager-"):
                        values = {
                            "package-manager-pnpm-no-version": "pnpm",
                            "package-manager-yarn": "yarn@4.0.0",
                            "package-manager-range": "pnpm@^11",
                            "package-manager-short": "pnpm@11",
                            "package-manager-extra": "pnpm@11.16.0 extra",
                            "package-manager-empty": "",
                        }
                        write(
                            package_path,
                            json.dumps(
                                {
                                    "name": "frontend",
                                    "engines": {"node": ">=20"},
                                    "packageManager": values[case],
                                }
                            ),
                        )
                    bin_dir = root / "bin"
                    bin_dir.mkdir()
                    marker = root / "called.txt"
                    write_stub(bin_dir, 'printf called > "$STUB_MARKER"\nexit 0')
                    proc = run_cli(
                        package_path,
                        bin_dir,
                        extra_env={"STUB_MARKER": str(marker)},
                    )
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertEqual(proc.stdout, "NODE_ENGINE_GATE=error\n")
                    self.assertTrue(proc.stderr.strip())
                    self.assertFalse(marker.exists())


class SkillStage4DocsTest(unittest.TestCase):
    def test_skill_stage4_documents_node_engine_gate(self):
        skill = SKILL.read_text(encoding="utf-8")
        for text in (
            "check_node_engines.py",
            "--package-json",
            "engines.node",
            "存在且非空",
            "pnpm install --ignore-scripts --ignore-workspace --config.engine-strict=true",
            "pnpm install --frozen-lockfile --config.engine-strict=true",
            "--ignore-workspace",
            "TMPDIR 位于 pnpm workspace 内",
            "NODE_ENGINE_GATE=skip|pass|unsupported_engine|error",
            "ERR_PNPM_UNSUPPORTED_ENGINE",
            "engines` 不满足（node/pnpm 等）",
            "退出 3",
            "退出 1",
            "Node 版本预检未能完成",
            "30 秒超时",
            "记录实际使用的 pnpm 版本",
            "packageManager` 固定版本",
            "PATH`",
            "版本切换或网络",
            "packageManager` 必须为 `pnpm@<版本>`",
            "pnpm --version",
            "与声明版本精确一致",
            "不能退用 PATH 上的其它版本",
            "同一个已验证的 `pnpm` 可执行文件",
            "实际 `pnpm` 版本与来源",
            "build:prod",
            "不修改 `package.json`",
            ".nvmrc",
            "不自行安装 Node",
            "不读取项目 `node_modules`",
            "`engines.node` 缺失或为空时跳过预检",
            "`pnpm install --frozen-lockfile`，不带 `--config.engine-strict=true`",
        ):
            self.assertIn(text, skill)
        self.assertNotIn("报告 Node 不满足 `engines.node` 及当前/要求版本", skill)
        self.assertNotIn("/Users/stars/", skill)

    def test_report_records_pnpm_version_and_source(self):
        skill = SKILL.read_text(encoding="utf-8")
        report = skill.split("## 报告", 1)[1]
        self.assertIn("pnpm", report)
        self.assertIn("版本", report)
        self.assertIn("来源", report)
        self.assertIn("packageManager", report)
        self.assertIn("PATH", report)
        self.assertIn("corepack", report)
        self.assertIn("已验证路径", report)
        self.assertNotIn("来源（`packageManager` 或 `PATH`）", report)


if __name__ == "__main__":
    unittest.main()
