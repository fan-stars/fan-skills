#!/usr/bin/env python3
"""解析后端或前端目标远程地址，输出去掉 .git 后缀的仓库名。"""

import argparse
import re
import sys

SSH_RE = re.compile(
    r"^git@([A-Za-z0-9.-]+):([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+)$"
)
HTTPS_RE = re.compile(
    r"^https://([A-Za-z0-9.-]+)/([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+)$"
)


def valid_segment(segment):
    return (
        bool(segment)
        and not segment.startswith(".")
        and not segment.endswith((".", ".git"))
        and segment[-1] != "-"
    )


def valid_host(host):
    return (
        bool(host)
        and ".." not in host
        and host[0] not in ".-"
        and host[-1] not in ".-"
    )


def repo_name(url):
    if not url or url != url.strip():
        raise ValueError("url is empty or contains surrounding whitespace: {!r}".format(url))
    if "://" in url and not url.startswith("https://"):
        raise ValueError("unsupported url scheme: {!r}".format(url))
    match = SSH_RE.fullmatch(url) if "://" not in url else HTTPS_RE.fullmatch(url)
    if match is None:
        raise ValueError("not a supported SSH or HTTPS repository url: {!r}".format(url))
    host, owner, name = match.groups()
    if not valid_host(host) or not valid_segment(owner):
        raise ValueError("invalid host or owner: {!r}".format(url))
    if name.endswith(".git"):
        name = name[:-4]
    if not valid_segment(name):
        raise ValueError("invalid repository name: {!r}".format(url))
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
