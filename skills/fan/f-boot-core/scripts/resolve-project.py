#!/usr/bin/env python3
"""按操作返回 project.yaml 的最小字段、工作区根和声明仓根。"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path


def load_checker():
    path = Path(__file__).resolve().with_name("check-project.py")
    spec = importlib.util.spec_from_file_location("check_project", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def resolve_text(text, operation, workspace, repo):
    return load_checker().resolve_text(text, operation, workspace, repo)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--operation", required=True)
    args = parser.parse_args(argv)
    text = Path(args.file).read_text(encoding="utf-8")
    result = resolve_text(text, args.operation, args.workspace, args.repo)
    if not result["ok"]:
        print(json.dumps(result, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result["facts"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
