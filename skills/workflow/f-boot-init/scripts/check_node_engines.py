#!/usr/bin/env python3
"""在隔离临时目录预检前端 package.json 的 Node engines 约束。"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROBE_NAME = "fan-node-engine-probe"
UNSUPPORTED_ENGINE_MARKER = "ERR_PNPM_UNSUPPORTED_ENGINE"
PNPM_COMMAND = [
    "pnpm",
    "install",
    "--ignore-scripts",
    "--ignore-workspace",
    "--config.engine-strict=true",
]
PNPM_TIMEOUT_SECONDS = 30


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


def _run_probe(probe):
    temp_dir = None
    try:
        temp_dir = tempfile.mkdtemp(prefix="fan-node-engine-probe-")
        probe_path = Path(temp_dir) / "package.json"
        probe_path.write_text(
            json.dumps(probe, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        try:
            result = subprocess.run(
                PNPM_COMMAND,
                cwd=temp_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=PNPM_TIMEOUT_SECONDS,
            )
        except FileNotFoundError as error:
            return 1, "error", "pnpm not found: {}".format(error)
        except subprocess.TimeoutExpired as error:
            summary = "pnpm timed out after {} seconds".format(PNPM_TIMEOUT_SECONDS)
            partial = _summarize(error.output, error.stderr)
            if partial:
                summary = "{}\n{}".format(summary, partial)
            return 1, "error", summary
        except OSError as error:
            return 1, "error", "pnpm failed to start: {}".format(error)
        stdout = _text(result.stdout)
        stderr = _text(result.stderr)
        combined = "{}\n{}".format(stdout, stderr)
        summary = _summarize(stdout, stderr)
        if UNSUPPORTED_ENGINE_MARKER in combined:
            return 3, "unsupported_engine", summary
        if result.returncode != 0:
            if not summary:
                summary = "pnpm exited with status {}".format(result.returncode)
            return 1, "error", summary
        return 0, "pass", ""
    except Exception as error:
        return 1, "error", "node engine precheck failed: {}".format(error)
    finally:
        if temp_dir is not None:
            shutil.rmtree(temp_dir, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-json", required=True)
    args = parser.parse_args(argv)
    try:
        data = _load_package(Path(args.package_json))
        probe = _build_probe(data)
    except Exception as error:
        print("NODE_ENGINE_GATE=error")
        print("check_node_engines: {}".format(error), file=sys.stderr)
        return 1
    if probe is None:
        print("NODE_ENGINE_GATE=skip")
        return 0
    try:
        code, status, summary = _run_probe(probe)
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
