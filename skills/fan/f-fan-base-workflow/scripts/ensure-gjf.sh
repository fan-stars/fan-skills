#!/usr/bin/env bash
# 确保 google-java-format 1.28.0 all-deps jar 可用且 SHA 匹配。stdout 打印 jar 路径；失败 exit 2。
# 契约见 ../references/fmt.md。
set -euo pipefail

VERSION=1.28.0
JAR_NAME="google-java-format-${VERSION}-all-deps.jar"
EXPECT_SHA=32342e7c1b4600f80df3471da46aee8012d3e1445d5ea1be1fb71289b07cc735
DEFAULT_CACHE="${HOME}/.cache/fan-base/gjf/${JAR_NAME}"
DOWNLOAD_URL="https://repo1.maven.org/maven2/com/google/googlejavaformat/google-java-format/${VERSION}/${JAR_NAME}"

fail() {
  echo "ensure-gjf: $*" >&2
  exit 2
}

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{print $1}'
  else
    fail "need sha256sum or shasum"
  fi
}

verify() {
  local jar=$1
  [[ -f "$jar" ]] || fail "not a file: $jar"
  local actual
  actual=$(sha256_of "$jar")
  [[ "$actual" == "$EXPECT_SHA" ]] || fail "sha256 mismatch for $jar (got $actual)"
}

jar=${GJF_JAR:-$DEFAULT_CACHE}
jar=${jar/#\~/$HOME}

if [[ -f "$jar" ]]; then
  verify "$jar"
  printf '%s\n' "$(cd "$(dirname "$jar")" && pwd)/$(basename "$jar")"
  exit 0
fi

if [[ -n "${GJF_JAR:-}" ]]; then
  fail "GJF_JAR is set but missing: $GJF_JAR"
fi

mkdir -p "$(dirname "$DEFAULT_CACHE")"
tmp="${DEFAULT_CACHE}.tmp.$$"
cleanup() { rm -f "$tmp"; }
trap cleanup EXIT

if command -v curl >/dev/null 2>&1; then
  curl -fsSL -o "$tmp" "$DOWNLOAD_URL" || fail "download failed: $DOWNLOAD_URL"
elif command -v wget >/dev/null 2>&1; then
  wget -q -O "$tmp" "$DOWNLOAD_URL" || fail "download failed: $DOWNLOAD_URL"
else
  fail "jar missing at $DEFAULT_CACHE; need curl or wget to download"
fi

verify "$tmp"
mv -f "$tmp" "$DEFAULT_CACHE"
trap - EXIT
printf '%s\n' "$DEFAULT_CACHE"
