#!/usr/bin/env python3
"""解析后端或前端目标远程地址，输出去掉 .git 后缀的仓库名。"""

import argparse
import re
import sys

SSH_RE = re.compile(r"^git@([^@/:]+):([^@/:]+)/([^@/:]+?)(?:\.git)?$")
HTTPS_RE = re.compile(r"^https://([^@/:]+)/([^@/:]+)/([^@/:]+?)(?:\.git)?$")


def repo_name(url):
    url = url.strip()
    if "://" in url and not url.startswith("https://"):
        raise ValueError("unsupported url scheme: {!r}".format(url))
    match = SSH_RE.fullmatch(url) if "://" not in url else HTTPS_RE.fullmatch(url)
    if match is None:
        raise ValueError("not a supported SSH or HTTPS repository url: {!r}".format(url))
    name = match.group(3)
    if name in (".git", ""):
        raise ValueError("repository name is empty: {!r}".format(url))
    return name


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    args = parser.parse_args(argv)
    try:
        print(repo_name(args.url))
    except ValueError as error:
        print("target_repo_name: {}".format(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
