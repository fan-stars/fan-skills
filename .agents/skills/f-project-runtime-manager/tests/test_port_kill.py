import os
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAC_TEMPLATE = ROOT / "templates" / "macos" / "common.sh"
LINUX_TEMPLATE = ROOT / "templates" / "linux" / "common.sh"
WIN_TEMPLATE = ROOT / "templates" / "windows" / "common.ps1"
TEMPLATES = (("macos", MAC_TEMPLATE), ("linux", LINUX_TEMPLATE))
SKILL = ROOT / "SKILL.md"
REFERENCE = ROOT / "reference.md"
EXAMPLES = ROOT / "examples.md"
BASH = shutil.which("bash") or "/bin/bash"

STOP_PID_STUB = """stop_pid() {
  local pid="$1" rc=0
  printf '%s\\n' "$pid" >> "$STUB/stop_calls"
  if [[ -f "$STUB/stop_rc_$pid" ]]; then
    rc="$(cat "$STUB/stop_rc_$pid")"
  fi
  return "$rc"
}
"""

HARNESS = """#!/usr/bin/env bash
set -euo pipefail
STUB=__STUB__
ENV_FILE=__ENV_FILE__
APP_NAME="ledger"
APP_KIND="java"
APP_PORT_DEFAULT="8080"
APP_PORT_VAR=""
export PATH="$STUB/bin:$PATH"
. __TEMPLATE__

kill() {
  printf '%s\\n' "$*" >> "$STUB/kill_calls"
  if [[ "${1:-}" == "-KILL" && -n "${2:-}" ]]; then
    printf '%s\\n' "$2" >> "$STUB/dead"
  fi
  return 0
}

sleep() {
  printf '%s\\n' "$*" >> "$STUB/sleep_calls"
  return 0
}

pid_alive() {
  local pid="$1" p
  local dead=""
  dead="$(cat "$STUB/dead" 2>/dev/null || true)"
  for p in $dead; do
    [[ "$p" == "$pid" ]] && return 1
  done
  return 0
}

process_matches() {
  local pid="$1" p
  local own=""
  own="$(cat "$STUB/own" 2>/dev/null || true)"
  for p in $own; do
    [[ "$p" == "$pid" ]] && return 0
  done
  return 1
}

process_cmd() {
  local pid="$1" n=1 file=""
  if [[ -f "$STUB/count_$pid" ]]; then
    n="$(cat "$STUB/count_$pid")"
    n=$((n + 1))
  fi
  printf '%s' "$n" > "$STUB/count_$pid"
  file="$STUB/cmd_${pid}_${n}"
  if [[ ! -f "$file" ]]; then
    file="$STUB/cmd_${pid}"
  fi
  if [[ -f "$file" ]]; then
    cat "$file"
  fi
  return 0
}

__STOP_PID__

port_pids() {
  cat "$STUB/listen_pids" 2>/dev/null || true
}

port_listen_inodes() {
  cat "$STUB/inodes" 2>/dev/null || true
}

port_probe() {
  local n=1 line="" occ="" unr="" pids=""
  if [[ -f "$STUB/probe_count" ]]; then
    n="$(cat "$STUB/probe_count")"
    n=$((n + 1))
  fi
  printf '%s' "$n" > "$STUB/probe_count"
  line="$(sed -n "${n}p" "$STUB/probes")"
  if [[ -z "$line" ]]; then
    line="$(tail -n 1 "$STUB/probes")"
  fi
  IFS='|' read -r occ unr pids <<< "$line"
  PORT_OCCUPIED="$occ"
  PORT_UNREADABLE="$unr"
  PORT_PIDS="$pids"
  return 0
}

load_env_file "$ENV_FILE"
refuse_port_conflict
"""

PARSER_HARNESS = """#!/usr/bin/env bash
set -euo pipefail
. __TEMPLATE__
if allow_kill_port_from_env_file "$1"; then
  echo ON
else
  echo OFF
fi
"""

PROBE_HARNESS = """#!/usr/bin/env bash
set -euo pipefail
. __TEMPLATE__
__EXTRA__
port_probe __PORT__
printf '%s|%s|%s\\n' "$PORT_OCCUPIED" "$PORT_UNREADABLE" "$PORT_PIDS"
"""

CONFIRM_HARNESS = """#!/usr/bin/env bash
set -euo pipefail
STUB=__STUB__
APP_NAME="ledger"
APP_KIND="java"
APP_PORT_DEFAULT="8080"
APP_PORT_VAR=""
. __TEMPLATE__

kill() {
  printf '%s\\n' "$*" >> "$STUB/kill_calls"
  return 0
}

stop_pid() {
  printf '%s\\n' "$*" >> "$STUB/stop_calls"
  return 0
}

sleep() {
  printf '%s\\n' "$*" >> "$STUB/sleep_calls"
  return 0
}

pid_alive() {
  return 0
}

confirm_port __PID__
"""

PIDS_HARNESS = """#!/usr/bin/env bash
set -euo pipefail
. __TEMPLATE__
port_pids __PORT__
"""

ENV_EXPORT_HARNESS = """#!/usr/bin/env bash
set -euo pipefail
. __TEMPLATE__
load_env_file __ENV_FILE__
if [[ -z "${FAN_DB_PASSWORD+x}" ]]; then
  printf 'UNSET\\n'
else
  printf 'SET:%s\\n' "$FAN_DB_PASSWORD"
fi
if [[ -z "${FAN_REDIS_PASSWORD+x}" ]]; then
  printf 'REDIS_UNSET\\n'
else
  printf 'REDIS_SET:%s\\n' "$FAN_REDIS_PASSWORD"
fi
if [[ -z "${SERVER_PORT+x}" ]]; then
  printf 'PORT_UNSET\\n'
else
  printf 'PORT_SET:%s\\n' "$SERVER_PORT"
fi
if [[ -z "${OTHER_EMPTY+x}" ]]; then
  printf 'OTHER_UNSET\\n'
else
  printf 'OTHER_SET:%s\\n' "$OTHER_EMPTY"
fi
"""

APP_PORT_HARNESS = """#!/usr/bin/env bash
set -euo pipefail
APP_PORT_VAR="SERVER_PORT"
APP_PORT_DEFAULT="48080"
. __TEMPLATE__
__LOAD__
app_port
printf '\\n'
"""


class PortKillTestBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="port-kill-")
        self.tmp = Path(self._tmp.name)
        self._seq = 0

    def tearDown(self):
        self._tmp.cleanup()

    def next_path(self, name):
        self._seq += 1
        return self.tmp / ("%02d-%s" % (self._seq, name))

    def run_bash(self, script, env_extra=None, env_remove=()):
        self._seq += 1
        path = self.tmp / ("harness-%02d.sh" % self._seq)
        path.write_text(script, encoding="utf-8")
        env = os.environ.copy()
        env.pop("ALLOW_KILL_PORT", None)
        for key in env_remove:
            env.pop(key, None)
        if env_extra:
            env.update({key: str(value) for key, value in env_extra.items()})
        return subprocess.run(
            [BASH, str(path)],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=30,
            check=False,
        )

    def write_text(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def write_cleanup_state(
        self,
        case_dir,
        probes,
        cmds=None,
        own=(),
        stop_rcs=None,
        dead=(),
        listen_pids="111",
        inodes="",
    ):
        stub = case_dir / "stub"
        stub.mkdir(parents=True, exist_ok=True)
        self.write_text(stub / "probes", "\n".join(probes) + "\n")
        self.write_text(stub / "stop_calls", "")
        self.write_text(stub / "kill_calls", "")
        self.write_text(stub / "sleep_calls", "")
        self.write_text(stub / "own", " ".join(str(pid) for pid in own) + "\n")
        self.write_text(stub / "dead", " ".join(str(pid) for pid in dead) + "\n")
        self.write_text(stub / "listen_pids", listen_pids)
        self.write_text(stub / "inodes", inodes)
        for pid, value in (cmds or {}).items():
            if isinstance(value, (list, tuple)):
                for index, item in enumerate(value, 1):
                    self.write_text(stub / ("cmd_%s_%s" % (pid, index)), item)
                self.write_text(stub / ("cmd_%s" % pid), value[-1])
            else:
                self.write_text(stub / ("cmd_%s" % pid), value)
        for pid, rc in (stop_rcs or {}).items():
            self.write_text(stub / ("stop_rc_%s" % pid), str(rc))
        return stub

    def list_lines(self, path):
        if not path.exists():
            return []
        return [line for line in path.read_text(encoding="utf-8").splitlines() if line]


class AllowKillPortFromEnvFileTests(PortKillTestBase):
    def check_case(self, label, env_text, expected_on, shell_value=None, env_file=None):
        with self.subTest(label=label):
            case_dir = self.next_path(label.replace(" ", "-"))
            case_dir.mkdir(parents=True, exist_ok=True)
            if env_file is None:
                env_file = case_dir / "ledger.env"
                if env_text is not None:
                    self.write_text(env_file, env_text)
            script = PARSER_HARNESS.replace("__TEMPLATE__", shlex.quote(str(MAC_TEMPLATE)))
            env_extra = {}
            if shell_value is not None:
                env_extra["ALLOW_KILL_PORT"] = shell_value
            result = self.run_bash(
                script.replace("$1", shlex.quote(str(env_file))),
                env_extra=env_extra,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "ON" if expected_on else "OFF")

    def test_literal_switch_rules(self):
        cases = [
            ("missing file", None, False),
            ("missing key", "OTHER=1\n", False),
            ("empty value", "ALLOW_KILL_PORT=\n", False),
            ("zero", "ALLOW_KILL_PORT=0\n", False),
            ("change-me", "ALLOW_KILL_PORT=change-me\n", False),
            ("single one", "ALLOW_KILL_PORT=1\n", True),
            (
                "trimmed key and value",
                "  ALLOW_KILL_PORT = 1  \n",
                True,
            ),
            (
                "commented line only",
                "# ALLOW_KILL_PORT=1\n",
                False,
            ),
            (
                "comment plus single one",
                "# ALLOW_KILL_PORT=0\nALLOW_KILL_PORT=1\n",
                True,
            ),
            (
                "two conflicting lines",
                "ALLOW_KILL_PORT=1\nALLOW_KILL_PORT=0\n",
                False,
            ),
            (
                "two one lines",
                "ALLOW_KILL_PORT=1\nALLOW_KILL_PORT=1\n",
                False,
            ),
            (
                "inline comment is not literal one",
                "ALLOW_KILL_PORT=1 # enabled\n",
                False,
            ),
            (
                "different key prefix",
                "ALLOW_KILL_PORT_EXTRA=1\n",
                False,
            ),
            (
                "carriage return trimmed",
                "ALLOW_KILL_PORT=1\r\n",
                True,
            ),
            (
                "no trailing newline",
                "ALLOW_KILL_PORT=1",
                True,
            ),
        ]
        for label, text, expected in cases:
            self.check_case(label, text, expected)

    def test_shell_environment_never_enables(self):
        self.check_case(
            "shell one with missing key",
            "OTHER=1\n",
            False,
            shell_value="1",
        )
        self.check_case(
            "shell one with empty value",
            "ALLOW_KILL_PORT=\n",
            False,
            shell_value="1",
        )
        self.check_case(
            "shell one with zero",
            "ALLOW_KILL_PORT=0\n",
            False,
            shell_value="1",
        )
        self.check_case(
            "file one ignores shell zero",
            "ALLOW_KILL_PORT=1\n",
            True,
            shell_value="0",
        )

    def test_reads_only_the_given_file(self):
        first = self.next_path("first.env")
        second = self.next_path("second.env")
        self.write_text(first, "OTHER=1\n")
        self.write_text(second, "ALLOW_KILL_PORT=1\n")
        script = PARSER_HARNESS.replace("__TEMPLATE__", shlex.quote(str(MAC_TEMPLATE)))
        result = self.run_bash(script.replace("$1", shlex.quote(str(first))))
        self.assertEqual(result.stdout.strip(), "OFF")
        result = self.run_bash(script.replace("$1", shlex.quote(str(second))))
        self.assertEqual(result.stdout.strip(), "ON")


class DefaultRefusalTests(PortKillTestBase):
    def test_closed_switch_keeps_refusal_without_kill(self):
        env_cases = [
            ("shell only", "", "1"),
            ("empty key", "ALLOW_KILL_PORT=\n", "1"),
            ("zero", "ALLOW_KILL_PORT=0\n", "1"),
            ("change-me", "ALLOW_KILL_PORT=change-me\n", "1"),
            (
                "duplicate conflict",
                "ALLOW_KILL_PORT=1\nALLOW_KILL_PORT=0\n",
                "1",
            ),
        ]
        for platform, template in TEMPLATES:
            for label, env_text, shell_value in env_cases:
                with self.subTest(platform=platform, case=label):
                    case_dir = self.next_path("%s-%s" % (platform, label.replace(" ", "-")))
                    stub = self.write_cleanup_state(
                        case_dir,
                        probes=["1|0|111 222"],
                        cmds={111: "java -jar foreign.jar", 222: "python old.py"},
                        listen_pids="111 222",
                    )
                    env_file = case_dir / "ledger.env"
                    self.write_text(env_file, env_text)
                    script = HARNESS.replace("__STUB__", shlex.quote(str(stub)))
                    script = script.replace("__ENV_FILE__", shlex.quote(str(env_file)))
                    script = script.replace("__TEMPLATE__", shlex.quote(str(template)))
                    script = script.replace("__STOP_PID__", STOP_PID_STUB)
                    result = self.run_bash(script, env_extra={"ALLOW_KILL_PORT": shell_value})
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn("端口 8080 已被其他 PID 占用: 111 222", result.stderr)
                    self.assertEqual(self.list_lines(stub / "stop_calls"), [])
                    self.assertEqual(self.list_lines(stub / "kill_calls"), [])
                    self.assertEqual(self.list_lines(stub / "probe_count"), ["1"])

    def test_closed_switch_filters_own_pid_and_fails_closed(self):
        cases = [
            ("foreign report", ["1|0|111 222"], [222], False, "111"),
            ("own only", ["1|0|222"], [222], True, ""),
            ("unreadable", ["1|1|111"], [], False, "探测不完整"),
            ("occupied without pids", ["1|0|"], [], False, "探测不完整"),
        ]
        for platform, template in TEMPLATES:
            for label, probes, own, expected_ok, needle in cases:
                with self.subTest(platform=platform, case=label):
                    case_dir = self.next_path("%s-filter-%s" % (platform, label.replace(" ", "-")))
                    stub = self.write_cleanup_state(
                        case_dir,
                        probes=probes,
                        cmds={111: "java -jar foreign.jar", 222: "java -jar ledger.jar"},
                        own=own,
                    )
                    env_file = case_dir / "ledger.env"
                    self.write_text(env_file, "ALLOW_KILL_PORT=0\n")
                    script = HARNESS.replace("__STUB__", shlex.quote(str(stub)))
                    script = script.replace("__ENV_FILE__", shlex.quote(str(env_file)))
                    script = script.replace("__TEMPLATE__", shlex.quote(str(template)))
                    script = script.replace("__STOP_PID__", STOP_PID_STUB)
                    result = self.run_bash(script)
                    if expected_ok:
                        self.assertEqual(result.returncode, 0, result.stderr)
                    else:
                        self.assertNotEqual(result.returncode, 0, result.stdout)
                        self.assertIn(needle, result.stderr)
                        if needle == "111":
                            self.assertNotIn("222", result.stderr.split(": ", 1)[-1])
                    self.assertEqual(self.list_lines(stub / "stop_calls"), [])
                    self.assertEqual(self.list_lines(stub / "kill_calls"), [])


REAL_REFUSE_HARNESS = """#!/usr/bin/env bash
set -euo pipefail
STUB=__STUB__
ENV_FILE=__ENV_FILE__
APP_NAME="ledger"
APP_KIND="java"
APP_PORT_DEFAULT="8080"
APP_PORT_VAR=""
. __TEMPLATE__

kill() {
  printf '%s\\n' "$*" >> "$STUB/kill_calls"
  return 0
}

stop_pid() {
  printf '%s\\n' "$*" >> "$STUB/stop_calls"
  return 0
}

process_matches() {
  return 1
}

process_cmd() {
  printf '%s' "foreign command"
}

load_env_file "$ENV_FILE"
refuse_port_conflict
"""


class RealRefuseFailureTests(PortKillTestBase):
    def run_refuse(self, platform, template, env_text, env_extra=None, path_override=None):
        case_dir = self.next_path(platform)
        stub = case_dir / "stub"
        stub.mkdir(parents=True)
        self.write_text(stub / "kill_calls", "")
        self.write_text(stub / "stop_calls", "")
        env_file = case_dir / "ledger.env"
        self.write_text(env_file, env_text)
        script = REAL_REFUSE_HARNESS.replace("__STUB__", shlex.quote(str(stub)))
        script = script.replace("__ENV_FILE__", shlex.quote(str(env_file)))
        script = script.replace("__TEMPLATE__", shlex.quote(str(template)))
        extra = dict(env_extra or {})
        if path_override is not None:
            extra["PATH"] = path_override
        result = self.run_bash(script, env_extra=extra)
        return result, stub

    def test_switch_off_missing_or_failing_tools_fail_closed_without_kill(self):
        cases = []
        for platform, template in TEMPLATES:
            for env_text in ("", "ALLOW_KILL_PORT=0\n"):
                cases.append((platform, template, "missing-lsof-%s" % platform, env_text))

        for platform, template, label, env_text in cases:
            if platform != "macos":
                continue
            with self.subTest(platform=platform, case=label, env=env_text.strip()):
                empty_bin = self.next_path("empty-bin")
                empty_bin.mkdir(parents=True)
                result, stub = self.run_refuse(
                    platform, template, env_text, path_override=str(empty_bin)
                )
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("探测不完整", result.stderr)
                self.assertEqual(self.list_lines(stub / "stop_calls"), [])
                self.assertEqual(self.list_lines(stub / "kill_calls"), [])

        failing_cases = []
        for platform, template in TEMPLATES:
            for env_text in ("", "ALLOW_KILL_PORT=0\n"):
                failing_cases.append((platform, template, env_text))

        for platform, template, env_text in failing_cases:
            with self.subTest(platform=platform, case="failing-tool", env=env_text.strip()):
                if platform == "macos":
                    bin_dir = self.next_path("lsof-fail-bin")
                    bin_dir.mkdir(parents=True)
                    lsof = bin_dir / "lsof"
                    self.write_text(
                        lsof,
                        "#!/bin/sh\nprintf 'lsof: warning\\n' >&2\nexit 2\n",
                    )
                    lsof.chmod(0o755)
                    path = "%s%s%s" % (
                        bin_dir,
                        os.pathsep,
                        os.environ.get("PATH", ""),
                    )
                    result, stub = self.run_refuse(
                        platform, template, env_text, path_override=path
                    )
                else:
                    proc_root = self.next_path("proc-without-net")
                    proc_root.mkdir(parents=True)
                    result, stub = self.run_refuse(
                        platform,
                        template,
                        env_text,
                        env_extra={"PROC_ROOT": str(proc_root)},
                    )
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("探测不完整", result.stderr)
                self.assertEqual(self.list_lines(stub / "stop_calls"), [])
                self.assertEqual(self.list_lines(stub / "kill_calls"), [])

    def test_unreadable_mapping_with_known_pid_still_fails_closed(self):
        if os.geteuid() == 0:
            self.skipTest("root can still read a chmod 000 directory")
        for env_text in ("", "ALLOW_KILL_PORT=1\n"):
            with self.subTest(env=env_text.strip()):
                proc_root = self.next_path("proc-known-unreadable")
                net = proc_root / "net"
                net.mkdir(parents=True)
                (net / "tcp").write_text(
                    "   0: 0100007F:1F90 00000000:0000 0A 00000000:00000000 "
                    "00:00000000 00000000 0000        0 12345 1\n",
                    encoding="utf-8",
                )
                (net / "tcp6").write_text("", encoding="utf-8")
                own_fd = proc_root / "222" / "fd"
                own_fd.mkdir(parents=True)
                os.symlink("socket:[12345]", str(own_fd / "6"))
                other_fd = proc_root / "444" / "fd"
                other_fd.mkdir(parents=True)
                (other_fd / "0").write_text("", encoding="utf-8")
                os.chmod(other_fd, 0)
                result, stub = self.run_refuse(
                    "linux",
                    LINUX_TEMPLATE,
                    env_text,
                    env_extra={"PROC_ROOT": str(proc_root)},
                )
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("探测不完整", result.stderr)
                self.assertEqual(self.list_lines(stub / "stop_calls"), [])
                self.assertEqual(self.list_lines(stub / "kill_calls"), [])

    def test_unreadable_mapping_with_switch_off_or_on_never_kills(self):
        for platform, template in TEMPLATES:
            if platform != "linux":
                continue
            for env_text in ("", "ALLOW_KILL_PORT=1\n"):
                with self.subTest(platform=platform, env=env_text.strip()):
                    proc_root = self.next_path("proc-no-fd")
                    net = proc_root / "net"
                    net.mkdir(parents=True)
                    (net / "tcp").write_text(
                        "   0: 0100007F:1F90 00000000:0000 0A 00000000:00000000 "
                        "00:00000000 00000000 0000        0 12345 1\n",
                        encoding="utf-8",
                    )
                    (net / "tcp6").write_text("", encoding="utf-8")
                    result, stub = self.run_refuse(
                        platform,
                        template,
                        env_text,
                        env_extra={"PROC_ROOT": str(proc_root)},
                    )
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn("探测不完整", result.stderr)
                    self.assertEqual(self.list_lines(stub / "stop_calls"), [])
                    self.assertEqual(self.list_lines(stub / "kill_calls"), [])


class CleanupEnabledTests(PortKillTestBase):
    def run_cleanup(
        self,
        platform,
        template,
        probes,
        cmds,
        own=(),
        stop_rcs=None,
        dead=(),
    ):
        case_dir = self.next_path(platform)
        probes = [probes[0]] + list(probes)
        stub = self.write_cleanup_state(
            case_dir,
            probes=probes,
            cmds=cmds,
            own=own,
            stop_rcs=stop_rcs,
            dead=dead,
        )
        env_file = case_dir / "ledger.env"
        self.write_text(env_file, "ALLOW_KILL_PORT=1\n")
        script = HARNESS.replace("__STUB__", shlex.quote(str(stub)))
        script = script.replace("__ENV_FILE__", shlex.quote(str(env_file)))
        script = script.replace("__TEMPLATE__", shlex.quote(str(template)))
        script = script.replace("__STOP_PID__", STOP_PID_STUB)
        result = self.run_bash(script)
        stops = self.list_lines(stub / "stop_calls")
        kills = self.list_lines(stub / "kill_calls")
        return result, stops, kills

    def test_terminates_each_foreign_pid_and_audits(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=[
                        "1|0|111 222",
                        "1|0|111 222",
                        "1|0|222",
                        "1|0|222",
                        "0|0|",
                        "0|0|",
                    ],
                    cmds={
                        111: "java -jar foreign-a.jar",
                        222: "python3 old-server.py",
                    },
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(stops, ["111", "222"])
                self.assertEqual(kills, [])
                self.assertIn("端口 8080 被外来 pid 111 占用，命令: java -jar foreign-a.jar", result.stderr)
                self.assertIn("终止成功", result.stderr)
                self.assertIn("java -jar foreign-a.jar", result.stderr)
                self.assertIn("python3 old-server.py", result.stderr)

    def test_pid_missing_at_recheck_is_not_signaled(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=["1|0|111 222", "1|0|222", "1|0|222"],
                    cmds={111: "java -jar a.jar", 222: "python b.py"},
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(stops, [])
                self.assertEqual(kills, [])
                self.assertIn("111", result.stderr)

    def test_pid_not_alive_at_recheck_is_not_signaled(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=["1|0|111", "1|0|111"],
                    cmds={111: "java -jar a.jar"},
                    dead=[111],
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(stops, [])
                self.assertEqual(kills, [])

    def test_empty_command_at_discovery_fails_without_kill(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=["1|0|111"],
                    cmds={111: ""},
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(stops, [])
                self.assertEqual(kills, [])

    def test_changed_or_empty_command_at_recheck_is_not_signaled(self):
        for platform, template in TEMPLATES:
            for label, commands in (
                ("changed", ["java -jar a.jar", "java -jar other.jar"]),
                ("became empty", ["java -jar a.jar", ""]),
            ):
                with self.subTest(platform=platform, case=label):
                    result, stops, kills = self.run_cleanup(
                        platform,
                        template,
                        probes=["1|0|111", "1|0|111"],
                        cmds={111: commands},
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(stops, [])
                    self.assertEqual(kills, [])

    def test_stop_failure_exits_nonzero_without_further_kill(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=[
                        "1|0|111 222",
                        "1|0|111 222",
                        "1|0|222",
                    ],
                    cmds={111: "java -jar a.jar", 222: "python b.py"},
                    stop_rcs={111: 1},
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(stops, ["111"])
                self.assertEqual(kills, [])
                self.assertIn("终止失败", result.stderr)
                self.assertIn("java -jar a.jar", result.stderr)

    def test_residual_old_pid_after_stop_fails_without_more_kill(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=[
                        "1|0|111 222",
                        "1|0|111 222",
                        "1|0|111 222",
                    ],
                    cmds={111: "java -jar a.jar", 222: "python b.py"},
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(stops, ["111"])
                self.assertEqual(kills, [])
                self.assertIn("111", result.stderr)

    def test_new_pid_after_stop_fails_without_more_kill(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=[
                        "1|0|111 222",
                        "1|0|111 222",
                        "1|0|222 333",
                    ],
                    cmds={111: "java -jar a.jar", 222: "python b.py"},
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(stops, ["111"])
                self.assertEqual(kills, [])
                self.assertIn("333", result.stderr)

    def test_new_pid_before_signal_fails_without_kill(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=["1|0|111", "1|0|111 333"],
                    cmds={111: "java -jar a.jar"},
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(stops, [])
                self.assertEqual(kills, [])
                self.assertIn("333", result.stderr)

    def test_unreadable_probe_fails_before_cleanup(self):
        cases = [
            ("unreadable flag", "1|1|111"),
            ("occupied without pids", "1|0|"),
            ("unreadable no listener", "0|1|"),
        ]
        for platform, template in TEMPLATES:
            for label, initial in cases:
                with self.subTest(platform=platform, case=label):
                    result, stops, kills = self.run_cleanup(
                        platform,
                        template,
                        probes=[initial, initial],
                        cmds={111: "java -jar a.jar"},
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(stops, [])
                    self.assertEqual(kills, [])

    def test_unreadable_after_stop_fails_closed(self):
        for platform, template in TEMPLATES:
            for label, after in (
                ("unreadable flag", "1|1|222"),
                ("occupied without pids", "1|0|"),
            ):
                with self.subTest(platform=platform, case=label):
                    result, stops, kills = self.run_cleanup(
                        platform,
                        template,
                        probes=[
                            "1|0|111 222",
                            "1|0|111 222",
                            after,
                        ],
                        cmds={111: "java -jar a.jar", 222: "python b.py"},
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(stops, ["111"])
                    self.assertEqual(kills, [])

    def test_final_probe_catches_residual_listener(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=[
                        "1|0|111",
                        "1|0|111",
                        "0|0|",
                        "1|0|111",
                    ],
                    cmds={111: "java -jar a.jar"},
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(stops, ["111"])
                self.assertEqual(kills, [])

    def test_own_application_pid_is_never_stopped(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=[
                        "1|0|111 222",
                        "1|0|111 222",
                        "1|0|222",
                        "1|0|222",
                        "1|0|222",
                    ],
                    cmds={111: "java -jar foreign.jar", 222: "java -jar ledger.jar"},
                    own=[222],
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(stops, ["111"])
                self.assertEqual(kills, [])

    def test_only_own_application_pid_is_noop(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, stops, kills = self.run_cleanup(
                    platform,
                    template,
                    probes=["1|0|222"],
                    cmds={222: "java -jar ledger.jar"},
                    own=[222],
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(stops, [])
                self.assertEqual(kills, [])

    def run_cleanup_real_stop(self, platform, template, probes, cmds):
        case_dir = self.next_path("%s-real-stop" % platform)
        probes = [probes[0]] + list(probes)
        stub = self.write_cleanup_state(case_dir, probes=probes, cmds=cmds)
        env_file = case_dir / "ledger.env"
        self.write_text(env_file, "ALLOW_KILL_PORT=1\n")
        script = HARNESS.replace("__STUB__", shlex.quote(str(stub)))
        script = script.replace("__ENV_FILE__", shlex.quote(str(env_file)))
        script = script.replace("__TEMPLATE__", shlex.quote(str(template)))
        script = script.replace("__STOP_PID__", "")
        result = self.run_bash(script)
        return (
            result,
            self.list_lines(stub / "kill_calls"),
            self.list_lines(stub / "sleep_calls"),
        )

    def test_real_stop_revalidates_before_kill_during_grace(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, kills, sleeps = self.run_cleanup_real_stop(
                    platform,
                    template,
                    probes=[
                        "1|0|111",
                        "1|0|111",
                        "1|0|111",
                        "1|0|111",
                        "0|0|",
                        "0|0|",
                    ],
                    cmds={
                        111: [
                            "java -jar old.jar",
                            "java -jar old.jar",
                            "java -jar old.jar",
                            "java -jar new.jar",
                        ]
                    },
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(kills, ["-TERM 111"])
                self.assertEqual(len(sleeps), 25)
                self.assertIn("终止失败", result.stderr)
                self.assertIn("java -jar old.jar", result.stderr)

    def test_real_stop_revalidates_then_kills_after_grace(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, kills, sleeps = self.run_cleanup_real_stop(
                    platform,
                    template,
                    probes=[
                        "1|0|111",
                        "1|0|111",
                        "1|0|111",
                        "1|0|111",
                        "0|0|",
                        "0|0|",
                    ],
                    cmds={
                        111: [
                            "java -jar old.jar",
                            "java -jar old.jar",
                            "java -jar old.jar",
                            "java -jar old.jar",
                        ]
                    },
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(kills, ["-TERM 111", "-KILL 111"])
                self.assertEqual(len(sleeps), 26)
                self.assertIn("终止成功", result.stderr)


class StopPidRevalidationTests(PortKillTestBase):
    def run_stop_pid(self, platform, template, probes, cmds):
        case_dir = self.next_path("%s-stop-pid" % platform)
        stub = self.write_cleanup_state(case_dir, probes=probes, cmds=cmds)
        env_file = case_dir / "ledger.env"
        self.write_text(env_file, "")
        script = HARNESS.replace("__STUB__", shlex.quote(str(stub)))
        script = script.replace("__ENV_FILE__", shlex.quote(str(env_file)))
        script = script.replace("__TEMPLATE__", shlex.quote(str(template)))
        script = script.replace("__STOP_PID__", "")
        script = script.replace(
            "refuse_port_conflict\n",
            'if stop_pid 111 8080 "java -jar old.jar"; then\n'
            "  echo STOP_OK\n"
            "else\n"
            "  echo STOP_FAIL\n"
            "fi\n",
        )
        result = self.run_bash(script)
        return (
            result,
            self.list_lines(stub / "kill_calls"),
            self.list_lines(stub / "sleep_calls"),
        )

    def test_stop_pid_validates_before_term(self):
        cases = [
            ("changed command", ["1|0|111"], {111: "java -jar new.jar"}),
            ("not listening", ["0|0|"], {111: "java -jar old.jar"}),
            ("unreadable", ["1|1|111"], {111: "java -jar old.jar"}),
            ("different pid", ["1|0|222"], {111: "java -jar old.jar"}),
        ]
        for platform, template in TEMPLATES:
            for label, probes, cmds in cases:
                with self.subTest(platform=platform, case=label):
                    result, kills, sleeps = self.run_stop_pid(
                        platform, template, probes, cmds
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.strip(), "STOP_FAIL")
                    self.assertEqual(kills, [])
                    self.assertEqual(sleeps, [])

    def test_stop_pid_rechecks_identity_and_listener_before_kill(self):
        cases = [
            ("replaced command", ["1|0|111", "1|0|111"], {
                111: ["java -jar old.jar", "java -jar new.jar"]
            }),
            ("listener gone", ["1|0|111", "0|0|"], {111: "java -jar old.jar"}),
            ("different listener pid", ["1|0|111", "1|0|222"], {111: "java -jar old.jar"}),
            ("unreadable", ["1|0|111", "1|1|111"], {111: "java -jar old.jar"}),
        ]
        for platform, template in TEMPLATES:
            for label, probes, cmds in cases:
                with self.subTest(platform=platform, case=label):
                    result, kills, sleeps = self.run_stop_pid(
                        platform, template, probes, cmds
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.strip(), "STOP_FAIL")
                    self.assertEqual(kills, ["-TERM 111"])
                    self.assertEqual(len(sleeps), 25)

    def test_stop_pid_waits_then_kills_same_revalidated_pid(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result, kills, sleeps = self.run_stop_pid(
                    platform,
                    template,
                    ["1|0|111", "1|0|111"],
                    {111: "java -jar old.jar"},
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "STOP_OK")
                self.assertEqual(kills, ["-TERM 111", "-KILL 111"])
                self.assertEqual(len(sleeps), 26)


class PortProbeTests(PortKillTestBase):
    def run_probe(self, platform, template, path=None, extra="", env_extra=None, port="8080"):
        script = PROBE_HARNESS.replace("__TEMPLATE__", shlex.quote(str(template)))
        script = script.replace("__EXTRA__", extra)
        script = script.replace("__PORT__", shlex.quote(str(port)))
        if path is None:
            return self.run_bash(script, env_extra=env_extra)
        env = os.environ.copy()
        env.pop("ALLOW_KILL_PORT", None)
        env["PATH"] = path
        if env_extra:
            env.update({key: str(value) for key, value in env_extra.items()})
        self._seq += 1
        case = self.tmp / ("probe-path-%02d.sh" % self._seq)
        case.write_text(script, encoding="utf-8")
        return subprocess.run(
            [BASH, str(case)],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=30,
            check=False,
        )

    def make_lsof(self, out_text, status, err_text=""):
        case_dir = self.next_path("lsof")
        bin_dir = case_dir / "bin"
        bin_dir.mkdir(parents=True)
        out_file = case_dir / "out"
        err_file = case_dir / "err"
        status_file = case_dir / "status"
        out_file.write_text(out_text, encoding="utf-8")
        err_file.write_text(err_text, encoding="utf-8")
        status_file.write_text(str(status), encoding="utf-8")
        lsof = bin_dir / "lsof"
        lsof.write_text(
            "#!/bin/sh\ncat \"$LSOF_OUT\"\ncat \"$LSOF_ERR\" >&2\nexit \"$(cat \"$LSOF_STATUS\")\"\n",
            encoding="utf-8",
        )
        lsof.chmod(0o755)
        base_path = os.environ.get("PATH", "")
        path = "%s%s%s" % (bin_dir, os.pathsep, base_path)
        return path, {
            "LSOF_OUT": str(out_file),
            "LSOF_ERR": str(err_file),
            "LSOF_STATUS": str(status_file),
        }

    def run_mac_probe(self, out_text, status, err_text="", port="8080"):
        path, env = self.make_lsof(out_text, status, err_text=err_text)
        return self.run_probe("macos", MAC_TEMPLATE, path=path, env_extra=env, port=port)

    def test_macos_uses_lsof_exit_status_and_pids(self):
        cases = [
            ("no listener", "", 1, "0|0|"),
            ("duplicate and unsorted pids", "222\n111\n111\n", 0, "1|0|111 222"),
            ("empty success is not readable", "", 0, "1|1|"),
            ("error exit is unreadable", "", 2, "0|1|"),
            ("malformed pid is unreadable", "111\nabc\n", 0, "1|1|111"),
        ]
        for label, out_text, status, expected in cases:
            with self.subTest(case=label):
                result = self.run_mac_probe(out_text, status)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), expected)

    def test_macos_missing_lsof_is_unreadable(self):
        empty_bin = self.next_path("empty-bin")
        empty_bin.mkdir(parents=True)
        result = self.run_probe("macos", MAC_TEMPLATE, path=str(empty_bin))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "0|1|")

    def test_macos_invalid_ports_are_unreadable(self):
        for port in ("abc", "0", "65536", "-1"):
            with self.subTest(port=port):
                result = self.run_mac_probe("111\n", 0, port=port)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "0|1|")

    def test_macos_lsof_exit1_with_stderr_is_unreadable(self):
        result = self.run_mac_probe(
            "",
            1,
            err_text="lsof: WARNING: can't stat() fuse file system\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "0|1|")

    def test_macos_genuine_no_listener_is_idle(self):
        result = self.run_mac_probe("", 1, err_text="")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "0|0|")

    def make_ss(self, out_text, status):
        case_dir = self.next_path("ss")
        bin_dir = case_dir / "bin"
        bin_dir.mkdir(parents=True)
        out_file = case_dir / "out"
        status_file = case_dir / "status"
        out_file.write_text(out_text, encoding="utf-8")
        status_file.write_text(str(status), encoding="utf-8")
        ss = bin_dir / "ss"
        ss.write_text(
            "#!/bin/sh\ncat \"$SS_OUT\"\nexit \"$(cat \"$SS_STATUS\")\"\n",
            encoding="utf-8",
        )
        ss.chmod(0o755)
        base_path = os.environ.get("PATH", "")
        path = "%s%s%s" % (bin_dir, os.pathsep, base_path)
        return path, {"SS_OUT": str(out_file), "SS_STATUS": str(status_file)}

    def make_proc_root(
        self,
        tcp_text="",
        tcp6_text="",
        process_fds=None,
        unreadable_pids=(),
        missing_files=(),
    ):
        proc_root = self.next_path("proc-root")
        net = proc_root / "net"
        net.mkdir(parents=True)
        if "tcp" not in missing_files:
            (net / "tcp").write_text(tcp_text, encoding="utf-8")
        if "tcp6" not in missing_files:
            (net / "tcp6").write_text(tcp6_text, encoding="utf-8")
        for pid, fds in (process_fds or {}).items():
            fd_dir = proc_root / str(pid) / "fd"
            fd_dir.mkdir(parents=True)
            for fd, target in fds.items():
                os.symlink(target, str(fd_dir / str(fd)))
        for pid in unreadable_pids:
            fd_dir = proc_root / str(pid) / "fd"
            fd_dir.mkdir(parents=True, exist_ok=True)
            write = fd_dir / "0"
            write.write_text("", encoding="utf-8")
            os.chmod(fd_dir, 0)
        return proc_root

    @staticmethod
    def tcp_line(port_hex="1F90", state="0A", inode="12345", addr="0100007F"):
        return (
            "   0: %s:%s 00000000:0000 %s 00000000:00000000 "
            "00:00000000 00000000 0000        0 %s 1\n"
            % (addr, port_hex, state, inode)
        )

    def run_linux_probe(
        self,
        tcp_text="",
        tcp6_text="",
        process_fds=None,
        unreadable_pids=(),
        missing_files=(),
        port="8080",
        ss_text=None,
        ss_status=0,
    ):
        proc_root = self.make_proc_root(
            tcp_text=tcp_text,
            tcp6_text=tcp6_text,
            process_fds=process_fds,
            unreadable_pids=unreadable_pids,
            missing_files=missing_files,
        )
        env_extra = {"PROC_ROOT": str(proc_root)}
        path = None
        if ss_text is not None:
            path, ss_env = self.make_ss(ss_text, ss_status)
            env_extra.update(ss_env)
        return self.run_probe(
            "linux", LINUX_TEMPLATE, path=path, env_extra=env_extra, port=port
        )

    def test_linux_maps_socket_inodes_to_proc_fds(self):
        tcp_text = self.tcp_line(inode="12345")
        fds = {
            111: {6: "socket:[12345]"},
            222: {7: "socket:[99999]", 8: "socket:[12345]"},
        }
        result = self.run_linux_probe(tcp_text=tcp_text, process_fds=fds)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "1|0|111 222")

    def test_linux_spoofed_ss_process_name_cannot_add_victim_pid(self):
        tcp_text = self.tcp_line(inode="12345")
        fds = {222: {6: "socket:[12345]"}}
        spoof = (
            'LISTEN 0 511 *:8080 *:* '
            'users:(("xpid=999,pid=999,",pid=222,fd=6))\n'
        )
        result = self.run_linux_probe(
            tcp_text=tcp_text,
            process_fds=fds,
            ss_text=spoof,
            ss_status=0,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "1|0|222")
        self.assertNotIn("999", result.stdout)

    def test_linux_ipv6_listener_and_states(self):
        tcp_text = self.tcp_line(port_hex="1F91", inode="11111")
        tcp6_text = self.tcp_line(
            addr="00000000000000000000000000000000",
            inode="22222",
        )
        fds = {333: {4: "socket:[22222]"}}
        result = self.run_linux_probe(
            tcp_text=tcp_text, tcp6_text=tcp6_text, process_fds=fds
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "1|0|333")

        established = self.tcp_line(state="01", inode="12345")
        result = self.run_linux_probe(tcp_text=established)
        self.assertEqual(result.stdout.strip(), "0|0|")

        other_port = self.tcp_line(port_hex="1F91", inode="12345")
        result = self.run_linux_probe(tcp_text=other_port)
        self.assertEqual(result.stdout.strip(), "0|0|")

        empty_net = self.run_linux_probe()
        self.assertEqual(empty_net.stdout.strip(), "0|0|")

    def test_linux_unmapped_or_unreadable_mapping_fails_closed(self):
        tcp_text = self.tcp_line(inode="12345")
        cases = [
            ("no process fds", tcp_text, None, ()),
            ("fd points elsewhere", tcp_text, {222: {6: "socket:[54321]"}}, ()),
        ]
        for label, tcp, fds, unreadable in cases:
            with self.subTest(case=label):
                result = self.run_linux_probe(
                    tcp_text=tcp,
                    process_fds=fds,
                    unreadable_pids=unreadable,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "1|1|")

    def test_linux_unreadable_fd_keeps_known_pid_and_flags_unreadable(self):
        if os.geteuid() == 0:
            self.skipTest("root can still read a chmod 000 directory")
        tcp_text = self.tcp_line(inode="12345")
        fds = {222: {6: "socket:[12345]"}}
        result = self.run_linux_probe(
            tcp_text=tcp_text,
            process_fds=fds,
            unreadable_pids=(444,),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "1|1|222")

    def test_linux_port_pids_returns_known_pid_when_unreadable(self):
        if os.geteuid() == 0:
            self.skipTest("root can still read a chmod 000 directory")
        proc_root = self.make_proc_root(
            tcp_text=self.tcp_line(inode="12345"),
            tcp6_text="",
            process_fds={222: {6: "socket:[12345]"}},
            unreadable_pids=(444,),
        )
        script = PIDS_HARNESS.replace("__TEMPLATE__", shlex.quote(str(LINUX_TEMPLATE)))
        script = script.replace("__PORT__", shlex.quote("8080"))
        script = script.replace("__EXTRA__", "")
        result = self.run_bash(script, env_extra={"PROC_ROOT": str(proc_root)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "222")

    def run_linux_confirm(self, proc_root, pid="222"):
        case_dir = self.next_path("linux-confirm")
        stub = case_dir / "stub"
        stub.mkdir(parents=True)
        self.write_text(stub / "kill_calls", "")
        self.write_text(stub / "stop_calls", "")
        self.write_text(stub / "sleep_calls", "")
        script = CONFIRM_HARNESS.replace("__STUB__", shlex.quote(str(stub)))
        script = script.replace("__TEMPLATE__", shlex.quote(str(LINUX_TEMPLATE)))
        script = script.replace("__PID__", shlex.quote(str(pid)))
        result = self.run_bash(script, env_extra={"PROC_ROOT": str(proc_root)})
        return result, stub

    def test_linux_confirm_port_accepts_mapped_own_pid_with_unrelated_unreadable_fd(self):
        if os.geteuid() == 0:
            self.skipTest("root can still read a chmod 000 directory")
        proc_root = self.make_proc_root(
            tcp_text=self.tcp_line(inode="12345"),
            tcp6_text="",
            process_fds={222: {6: "socket:[12345]"}},
            unreadable_pids=(444,),
        )
        result, stub = self.run_linux_confirm(proc_root, pid="222")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("port 8080 is listening (pid 222)", result.stdout)
        self.assertEqual(self.list_lines(stub / "sleep_calls"), [])
        self.assertEqual(self.list_lines(stub / "stop_calls"), [])
        self.assertEqual(self.list_lines(stub / "kill_calls"), [])

    def test_linux_confirm_port_fails_immediately_for_foreign_or_unreadable_listener(self):
        cases = [
            (
                "foreign known listener",
                {333: {6: "socket:[12345]"}},
                (),
                "由其他 PID 监听",
                "333",
            ),
            (
                "occupied unknown listener",
                None,
                (),
                "探测不完整",
                "",
            ),
        ]
        for label, fds, unreadable, needle, extra in cases:
            with self.subTest(case=label):
                proc_root = self.make_proc_root(
                    tcp_text=self.tcp_line(inode="12345"),
                    tcp6_text="",
                    process_fds=fds,
                    unreadable_pids=unreadable,
                )
                result, stub = self.run_linux_confirm(proc_root, pid="222")
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn(needle, result.stderr)
                if extra:
                    self.assertIn(extra, result.stderr)
                self.assertEqual(self.list_lines(stub / "sleep_calls"), [])
                self.assertEqual(self.list_lines(stub / "stop_calls"), [])
                self.assertEqual(self.list_lines(stub / "kill_calls"), [])

    def test_linux_missing_or_unreadable_proc_net_files_are_unreadable(self):
        result = self.run_linux_probe(missing_files=("tcp", "tcp6"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "0|1|")

        result = self.run_linux_probe(
            tcp_text="",
            tcp6_text="",
            missing_files=("tcp6",),
        )
        self.assertEqual(result.stdout.strip(), "0|0|")

        if os.geteuid() != 0:
            proc_root = self.make_proc_root(tcp_text="", tcp6_text="")
            os.chmod(proc_root / "net" / "tcp6", 0)
            result = self.run_probe(
                "linux",
                LINUX_TEMPLATE,
                env_extra={"PROC_ROOT": str(proc_root)},
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "0|1|")

    def test_linux_invalid_ports_are_unreadable(self):
        for port in ("abc", "0", "65536", "-1"):
            with self.subTest(port=port):
                result = self.run_linux_probe(port=port)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "0|1|")

    def test_linux_occupied_without_readable_fd_mapping_is_unreadable(self):
        proc_root = self.next_path("proc-real-no-fd")
        net = proc_root / "net"
        net.mkdir(parents=True)
        proc_line = (
            "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n"
            "   0: 0100007F:1F90 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000        0 12345 1\n"
        )
        (net / "tcp").write_text(proc_line, encoding="utf-8")
        (net / "tcp6").write_text("", encoding="utf-8")
        result = self.run_probe(
            "linux", LINUX_TEMPLATE, env_extra={"PROC_ROOT": str(proc_root)}
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "1|1|")


class LinuxEnabledSpoofCleanupTests(PortKillTestBase):
    REAL_HARNESS = """#!/usr/bin/env bash
set -euo pipefail
STUB=__STUB__
ENV_FILE=__ENV_FILE__
APP_NAME="ledger"
APP_KIND="java"
APP_PORT_DEFAULT="8080"
APP_PORT_VAR=""
export PATH="$STUB/bin:$PATH"
. __TEMPLATE__

kill() {
  printf '%s\\n' "$*" >> "$STUB/kill_calls"
  return 0
}

sleep() {
  printf '%s\\n' "$*" >> "$STUB/sleep_calls"
  return 0
}

pid_alive() {
  local pid="$1" p dead=""
  dead="$(cat "$STUB/dead" 2>/dev/null || true)"
  for p in $dead; do
    [[ "$p" == "$pid" ]] && return 1
  done
  return 0
}

process_matches() {
  return 1
}

process_cmd() {
  local pid="$1"
  if [[ "$pid" == "222" ]]; then
    cat "$STUB/cmd_222"
  fi
}

stop_pid() {
  local pid="$1" port="${2:-}" cmd="${3:-}"
  printf '%s|%s|%s\\n' "$pid" "$port" "$cmd" >> "$STUB/stop_calls"
  rm -f "$STUB/proc/$pid/fd/"* 2>/dev/null || true
  : > "$STUB/proc/net/tcp"
  return 0
}

load_env_file "$ENV_FILE"
refuse_port_conflict
"""

    def test_enabled_cleanup_maps_owner_and_ignores_spoofed_name_victim(self):
        case_dir = self.next_path("linux-spoof-cleanup")
        stub = case_dir / "stub"
        proc = stub / "proc"
        (proc / "net").mkdir(parents=True)
        (proc / "net" / "tcp").write_text(
            "   0: 0100007F:1F90 00000000:0000 0A 00000000:00000000 "
            "00:00000000 00000000 0000        0 12345 1\n",
            encoding="utf-8",
        )
        (proc / "net" / "tcp6").write_text("", encoding="utf-8")
        fd_dir = proc / "222" / "fd"
        fd_dir.mkdir(parents=True)
        os.symlink("socket:[12345]", str(fd_dir / "6"))
        victim_fd = proc / "999" / "fd"
        victim_fd.mkdir(parents=True)
        os.symlink("socket:[77777]", str(victim_fd / "3"))
        bin_dir = stub / "bin"
        bin_dir.mkdir(parents=True)
        ss = bin_dir / "ss"
        self.write_text(
            ss,
            "#! /bin/sh\nprintf '%s\\n' "
            "'LISTEN 0 511 *:8080 *:* users:(\"xpid=999,pid=999,\",pid=222,fd=6))'\n",
        )
        ss.chmod(0o755)
        self.write_text(stub / "cmd_222", "foreign server command")
        self.write_text(stub / "kill_calls", "")
        self.write_text(stub / "stop_calls", "")
        self.write_text(stub / "sleep_calls", "")
        self.write_text(stub / "dead", "")
        env_file = case_dir / "ledger.env"
        self.write_text(env_file, "ALLOW_KILL_PORT=1\n")
        script = self.REAL_HARNESS.replace("__STUB__", shlex.quote(str(stub)))
        script = script.replace("__ENV_FILE__", shlex.quote(str(env_file)))
        script = script.replace("__TEMPLATE__", shlex.quote(str(LINUX_TEMPLATE)))
        result = self.run_bash(script, env_extra={"PROC_ROOT": str(proc)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.list_lines(stub / "stop_calls"),
            ["222|8080|foreign server command"],
        )
        self.assertEqual(self.list_lines(stub / "kill_calls"), [])
        self.assertNotIn("999", result.stderr)


class RuntimeExportTests(PortKillTestBase):
    def run_load_env(self, platform, template, env_text, env_extra=None, env_remove=()):
        case_dir = self.next_path("%s-env-export" % platform)
        env_file = case_dir / "ledger.env"
        self.write_text(env_file, env_text)
        script = ENV_EXPORT_HARNESS.replace("__TEMPLATE__", shlex.quote(str(template)))
        script = script.replace("__ENV_FILE__", shlex.quote(str(env_file)))
        remove = ("FAN_DB_PASSWORD", "FAN_REDIS_PASSWORD", "SERVER_PORT", "OTHER_EMPTY")
        return self.run_bash(
            script,
            env_extra=env_extra,
            env_remove=tuple(remove) + tuple(env_remove),
        )

    def test_empty_db_password_is_exported(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result = self.run_load_env(
                    platform,
                    template,
                    "FAN_DB_PASSWORD=\n",
                    env_extra={"FAN_DB_PASSWORD": "123456"},
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                lines = result.stdout.splitlines()
                self.assertEqual(lines[0], "SET:")

    def test_change_me_db_password_is_still_skipped(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result = self.run_load_env(
                    platform,
                    template,
                    "FAN_DB_PASSWORD=change-me\n",
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines()[0], "UNSET")

    def test_empty_non_db_password_keys_are_still_skipped(self):
        env_text = (
            "FAN_REDIS_PASSWORD=\n"
            "SERVER_PORT=\n"
            "OTHER_EMPTY=\n"
        )
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result = self.run_load_env(platform, template, env_text)
                self.assertEqual(result.returncode, 0, result.stderr)
                lines = result.stdout.splitlines()
                self.assertEqual(lines[1], "REDIS_UNSET")
                self.assertEqual(lines[2], "PORT_UNSET")
                self.assertEqual(lines[3], "OTHER_UNSET")

    def test_app_port_prefers_server_port_env(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                script = APP_PORT_HARNESS.replace(
                    "__TEMPLATE__", shlex.quote(str(template))
                )
                script = script.replace("__LOAD__", "")
                result = self.run_bash(
                    script,
                    env_extra={"SERVER_PORT": "48081"},
                    env_remove=("SERVER_PORT",),
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "48081")

    def test_app_port_reads_nonempty_server_port_from_env_file(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                case_dir = self.next_path("%s-server-port-file" % platform)
                env_file = case_dir / "ledger.env"
                self.write_text(env_file, "SERVER_PORT=48081\n")
                script = APP_PORT_HARNESS.replace(
                    "__TEMPLATE__", shlex.quote(str(template))
                )
                script = script.replace(
                    "__LOAD__",
                    "load_env_file %s" % shlex.quote(str(env_file)),
                )
                result = self.run_bash(script, env_remove=("SERVER_PORT",))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "48081")

    def test_nonempty_vite_proxy_target_is_exported(self):
        harness = """#!/usr/bin/env bash
set -euo pipefail
. __TEMPLATE__
load_env_file __ENV_FILE__
if [[ -z "${VITE_PROXY_TARGET+x}" ]]; then
  printf 'UNSET\\n'
else
  printf 'SET:%s\\n' "$VITE_PROXY_TARGET"
fi
"""
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                case_dir = self.next_path("%s-vite-proxy" % platform)
                env_file = case_dir / "shop-console.env"
                self.write_text(
                    env_file,
                    "VITE_PORT=5173\nVITE_PROXY_TARGET=http://127.0.0.1:48081\n",
                )
                script = harness.replace("__TEMPLATE__", shlex.quote(str(template)))
                script = script.replace("__ENV_FILE__", shlex.quote(str(env_file)))
                result = self.run_bash(
                    script,
                    env_remove=("VITE_PROXY_TARGET", "VITE_PORT"),
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    result.stdout.strip(),
                    "SET:http://127.0.0.1:48081",
                )


class TemplateAndDocTests(PortKillTestBase):
    def test_templates_parse_with_bash_n(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                result = subprocess.run(
                    [BASH, "-n", str(template)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_templates_avoid_bash4_only_constructs(self):
        for platform, template in TEMPLATES:
            with self.subTest(platform=platform):
                text = template.read_text(encoding="utf-8")
                self.assertNotIn("declare -A", text)
                self.assertNotIn("mapfile", text)
                self.assertNotIn(",,}", text)

    def test_docs_describe_switch_and_default_behavior(self):
        skill = SKILL.read_text(encoding="utf-8")
        reference = REFERENCE.read_text(encoding="utf-8")
        examples = EXAMPLES.read_text(encoding="utf-8")
        for name, text in (
            ("SKILL.md", skill),
            ("reference.md", reference),
            ("examples.md", examples),
        ):
            with self.subTest(doc=name):
                self.assertIn("ALLOW_KILL_PORT", text)
                self.assertIn("ALLOW_KILL_PORT=", text)
        self.assertIn("PORT_WAIT_SECONDS=\nALLOW_KILL_PORT=\n", examples)
        self.assertIn("ALLOW_KILL_PORT=", skill)
        self.assertIn("ALLOW_KILL_PORT=", reference)
        for token in (
            "PORT_OCCUPIED",
            "PORT_UNREADABLE",
            "字面",
            "默认",
            "命令行",
            "逐个",
            "65535",
            "stderr",
            "/proc/net/tcp",
            "发 KILL 前",
        ):
            with self.subTest(token=token):
                self.assertIn(token, reference)

    def test_docs_allow_runtime_server_port_override(self):
        skill = SKILL.read_text(encoding="utf-8")
        reference = REFERENCE.read_text(encoding="utf-8")
        examples = EXAMPLES.read_text(encoding="utf-8")
        for name, text in (
            ("SKILL.md", skill),
            ("reference.md", reference),
            ("examples.md", examples),
        ):
            with self.subTest(doc=name):
                self.assertNotIn("不导出 `SERVER_PORT`", text)
                self.assertNotIn("`SERVER_PORT` 不写入赋值", text)
        self.assertIn("先读运行时 env 的非空 `SERVER_PORT`", reference)
        self.assertIn("SERVER_PORT=", skill)
        self.assertIn("VITE_PROXY_TARGET=", skill)
        self.assertIn("SERVER_PORT=", reference)
        self.assertIn("VITE_PROXY_TARGET=", reference)
        self.assertIn("SERVER_PORT=", examples)
        self.assertIn("VITE_PORT=", examples)
        self.assertIn("VITE_PROXY_TARGET=", examples)
        self.assertIn("FAN_DB_PASSWORD", reference)
        self.assertIn("空", reference)

    def test_docs_clarify_example_env_and_shared_checklist(self):
        reference = REFERENCE.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")
        section = reference.split("## 7. 生成前复查", 1)[1]
        for token in (
            "config/<app>.env.example",
            "config/<app>.env",
            "ensure_env_file",
            "不要求",
            "初始化",
            "不因该副作用判失败",
        ):
            with self.subTest(token=token, doc="reference"):
                self.assertIn(token, section)
        step7 = skill.split("### Step 7：校验与交付", 1)[1].split("## 再次生成", 1)[0]
        for token in (
            "## 7. 生成前复查",
            "向用户交付",
            "未修改项目既有配置与源文件",
        ):
            with self.subTest(token=token, doc="skill"):
                self.assertIn(token, step7)
        for token in ("bash -n", "Parser.ParseFile", "common.ps1", "common.sh"):
            with self.subTest(token=token, doc="skill-no-duplicate"):
                self.assertNotIn(token, step7)

    def test_windows_template_exports_empty_db_password(self):
        text = WIN_TEMPLATE.read_text(encoding="utf-8")
        start = text.index("function Import-RuntimeEnv")
        end = text.index("function Test-AllowKillPortFromEnvFile")
        body = text[start:end]
        self.assertIn("FAN_DB_PASSWORD", body)
        self.assertIn("change-me", body)
        self.assertNotRegex(
            body,
            r"if \(\$value\.Length -eq 0\) \{ continue \}",
        )
        # PowerShell 5.1 Set-Item / $Env: deletes empty variables. Empty
        # FAN_DB_PASSWORD must use a 5.1-safe setter and must not fall through
        # to Set-Item. A 5.1 runtime child-process assertion belongs on Windows.
        self.assertIn("SetEnvironmentVariable", text)
        self.assertRegex(
            text,
            r"SetEnvironmentVariable\([^)]*,\s*''\)",
        )
        self.assertNotRegex(
            text,
            r"SetEnvironmentVariable\([^)]*,\s*\$null\)",
        )
        self.assertRegex(
            body,
            r"FAN_DB_PASSWORD[\s\S]*Set-EmptyRuntimeEnv[\s\S]*continue[\s\S]*Set-Item",
        )
        set_item_at = body.index("Set-Item")
        empty_safe_at = body.index("Set-EmptyRuntimeEnv")
        continue_after_empty = body.index("continue", empty_safe_at)
        self.assertLess(empty_safe_at, continue_after_empty)
        self.assertLess(continue_after_empty, set_item_at)
        self.assertNotIn("$Env:", body)
        self.assertNotRegex(body, r"Set-Item[^\n]*FAN_DB_PASSWORD")


if __name__ == "__main__":
    unittest.main()
