#!/usr/bin/env python3
"""在隔离临时目录预检前端 package.json 的 Node engines 约束。"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROBE_NAME = "fan-node-engine-probe"
UNSUPPORTED_ENGINE_MARKER = "ERR_PNPM_UNSUPPORTED_ENGINE"
PNPM_INSTALL_ARGS = [
    "install",
    "--ignore-scripts",
    "--ignore-workspace",
    "--config.engine-strict=true",
]
PNPM_TIMEOUT_SECONDS = 30
PACKAGE_MANAGER_RE = re.compile(
    r"pnpm@([0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?)(?:\+[0-9A-Za-z._-]+)?"
)
PNPM_VERSION_RE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?")


class GateError(Exception):
    pass


def _load_package(path):
    try:
        if not path.is_file():
            raise GateError("package.json not found or not a file: {}".format(path))
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise GateError("cannot read package.json: {}".format(error))
    try:
        data = json.loads(text)
    except ValueError as error:
        raise GateError("invalid package.json: {}".format(error))
    if not isinstance(data, dict):
        raise GateError("package.json root must be an object")
    return data


def _build_probe(data):
    if "engines" not in data:
        return None
    engines = data["engines"]
    if not isinstance(engines, dict):
        raise GateError("package.json engines must be an object")
    if "node" not in engines:
        return None
    node = engines["node"]
    if not isinstance(node, str):
        raise GateError("package.json engines.node must be a string")
    if not node.strip():
        return None
    probe = {
        "name": PROBE_NAME,
        "private": True,
        "engines": engines,
    }
    if "packageManager" in data:
        package_manager = data["packageManager"]
        if not isinstance(package_manager, str) or not package_manager.strip():
            raise GateError("package.json packageManager must be a non-empty string")
        probe["packageManager"] = package_manager
    return probe


def _declared_pnpm_version(probe):
    if "packageManager" not in probe:
        return None
    package_manager = probe["packageManager"]
    match = PACKAGE_MANAGER_RE.fullmatch(package_manager)
    if match is None:
        raise GateError(
            "package.json packageManager must be pnpm@<version>, got: {!r}".format(
                package_manager
            )
        )
    return match.group(1)


def _text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _summarize(stdout, stderr):
    parts = []
    for part in (stderr, stdout):
        text = _text(part).strip()
        if text:
            parts.append(text)
    return "\n".join(parts)


def _run_version(executable, cwd):
    try:
        result = subprocess.run(
            [executable, "--version"],
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=PNPM_TIMEOUT_SECONDS,
        )
    except FileNotFoundError as error:
        raise GateError("pnpm not found: {}".format(error))
    except subprocess.TimeoutExpired as error:
        summary = "pnpm --version timed out after {} seconds".format(
            PNPM_TIMEOUT_SECONDS
        )
        partial = _summarize(error.output, error.stderr)
        if partial:
            summary = "{}\n{}".format(summary, partial)
        raise GateError(summary)
    except OSError as error:
        raise GateError("pnpm --version failed to start: {}".format(error))
    stdout = _text(result.stdout)
    stderr = _text(result.stderr)
    summary = _summarize(stdout, stderr)
    if result.returncode != 0:
        detail = summary or "pnpm --version exited with status {}".format(
            result.returncode
        )
        raise GateError(detail)
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    if len(lines) != 1 or PNPM_VERSION_RE.fullmatch(lines[0]) is None:
        detail = summary or stdout.strip() or "<empty>"
        raise GateError("invalid pnpm version output: {}".format(detail))
    return lines[0]


def _resolve_pnpm(declared, cwd, explicit=None):
    if explicit is not None:
        executable = str(Path(explicit).expanduser())
        if not Path(executable).is_absolute():
            executable = str(Path(executable).resolve())
        if not Path(executable).is_file():
            raise GateError("pnpm not found: {}".format(explicit))
    else:
        executable = shutil.which("pnpm")
        if not executable:
            raise GateError("pnpm not found in PATH")
    version = _run_version(executable, cwd)
    if declared is not None:
        if version != declared:
            raise GateError(
                "declared packageManager pnpm@{} does not match actual pnpm version {}".format(
                    declared, version
                )
            )
        source = "packageManager"
    else:
        source = "PATH"
    metadata = "pnpm: version={} source={}".format(version, source)
    return executable, metadata


def _run_probe(probe, explicit_pnpm=None):
    temp_dir = None
    try:
        declared = _declared_pnpm_version(probe)
    except GateError as error:
        return 1, "error", str(error)
    try:
        temp_dir = tempfile.mkdtemp(prefix="fan-node-engine-probe-")
        try:
            executable, metadata = _resolve_pnpm(
                declared, temp_dir, explicit=explicit_pnpm
            )
        except GateError as error:
            return 1, "error", str(error)
        probe_path = Path(temp_dir) / "package.json"
        probe_path.write_text(
            json.dumps(probe, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        try:
            result = subprocess.run(
                [executable] + PNPM_INSTALL_ARGS,
                cwd=temp_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=PNPM_TIMEOUT_SECONDS,
            )
        except FileNotFoundError as error:
            return 1, "error", "{}\npnpm not found: {}".format(metadata, error)
        except subprocess.TimeoutExpired as error:
            summary = "pnpm timed out after {} seconds".format(PNPM_TIMEOUT_SECONDS)
            partial = _summarize(error.output, error.stderr)
            if partial:
                summary = "{}\n{}".format(summary, partial)
            return 1, "error", "{}\n{}".format(metadata, summary)
        except OSError as error:
            return 1, "error", "{}\npnpm failed to start: {}".format(
                metadata, error
            )
        stdout = _text(result.stdout)
        stderr = _text(result.stderr)
        combined = "{}\n{}".format(stdout, stderr)
        summary = _summarize(stdout, stderr)
        if UNSUPPORTED_ENGINE_MARKER in combined:
            if summary:
                summary = "{}\n{}".format(metadata, summary)
            else:
                summary = metadata
            return 3, "unsupported_engine", summary
        if result.returncode != 0:
            if not summary:
                summary = "pnpm exited with status {}".format(result.returncode)
            return 1, "error", "{}\n{}".format(metadata, summary)
        return 0, "pass", metadata
    except Exception as error:
        return 1, "error", "node engine precheck failed: {}".format(error)
    finally:
        if temp_dir is not None:
            shutil.rmtree(temp_dir, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-json", required=True)
    parser.add_argument("--pnpm")
    args = parser.parse_args(argv)
    try:
        data = _load_package(Path(args.package_json))
        probe = _build_probe(data)
        if probe is not None:
            _declared_pnpm_version(probe)
    except Exception as error:
        print("NODE_ENGINE_GATE=error")
        print("check_node_engines: {}".format(error), file=sys.stderr)
        return 1
    if probe is None:
        print("NODE_ENGINE_GATE=skip")
        return 0
    try:
        code, status, summary = _run_probe(probe, explicit_pnpm=args.pnpm)
    except Exception as error:
        code, status, summary = (
            1,
            "error",
            "node engine precheck failed: {}".format(error),
        )
    print("NODE_ENGINE_GATE={}".format(status))
    if summary:
        print(summary, file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
