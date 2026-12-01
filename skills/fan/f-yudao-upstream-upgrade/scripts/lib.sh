#!/usr/bin/env bash
set -uo pipefail
die(){ echo "ERROR: $*" >&2; exit 1; }
info(){ echo "[info] $*"; }
need(){ command -v "$1" >/dev/null 2>&1 || die "missing command: $1"; }
manifest_file(){ echo "${WORKSPACE:-$PWD}/.fan-skills/f-yudao-upstream-upgrade/manifest.json"; }
manifest(){ local f; f="$(manifest_file)"; [[ -f "$f" ]] || die "manifest not found: $f"; jq -r "$1" "$f"; }
