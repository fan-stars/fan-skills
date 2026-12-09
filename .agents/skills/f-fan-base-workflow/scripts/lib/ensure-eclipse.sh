#!/usr/bin/env bash
# 下载并校验 Eclipse JDT jar；stdout 输出冒号分隔的绝对路径。
set -euo pipefail
script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
skill_root=$(cd "$script_dir/../.." && pwd)
manifest="$skill_root/references/jdt-jars.sha256"
[[ -f "$manifest" ]] || { echo "manifest not found: $manifest" >&2; exit 2; }
command -v shasum >/dev/null 2>&1 || { echo "shasum not found (required for SHA-256 verification)" >&2; exit 2; }
cache_root="${FAN_BASE_CACHE_ROOT:-$HOME/.cache/fan-base}/eclipse-jdt/3.41.0"
mkdir -p "$cache_root"
paths=()
while IFS=$'\t' read -r gav name sha url; do
  [[ -z "$name" ]] && continue
  target="$cache_root/$name"
  if [[ -f "$target" ]] && [[ "$(shasum -a 256 "$target" | awk '{print $1}')" == "$sha" ]]; then
    paths+=("$target"); continue
  fi
  if [[ "${FAN_BASE_OFFLINE:-0}" == "1" ]]; then
    echo "offline: missing $name in $cache_root" >&2; exit 2
  fi
  curl -fsSL -o "$target.tmp" "$url" || { echo "download failed: $url" >&2; exit 2; }
  actual=$(shasum -a 256 "$target.tmp" | awk '{print $1}')
  if [[ "$actual" != "$sha" ]]; then
    echo "sha mismatch: $name expected=$sha actual=$actual url=$url" >&2
    rm -f "$target.tmp"; exit 2
  fi
  mv "$target.tmp" "$target"
  paths+=("$target")
done < "$manifest"
[[ ${#paths[@]} -eq 0 ]] && { echo "empty manifest" >&2; exit 2; }
IFS=:; echo "${paths[*]}"
