#!/usr/bin/env bash
# MCP 线 API 冒烟：登录、codegen 分页、/mcp 无钥、用户分页。口令仅环境变量。
set -euo pipefail
BASE_URL="${BASE_URL:?BASE_URL required}"
TENANT_ID="${TENANT_ID:-1}"
ADMIN_USER="${ADMIN_USER:?ADMIN_USER required}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:?ADMIN_PASSWORD required}"
TOKEN=""
fail=0

request() {
  local method="$1" path="$2" body="${3:-}"
  local args=(-sS -X "$method" "$BASE_URL$path" -H "tenant-id: $TENANT_ID")
  [[ -n "$TOKEN" ]] && args+=(-H "Authorization: Bearer $TOKEN")
  [[ -n "$body" ]] && args+=(-H 'Content-Type: application/json' -d "$body")
  curl "${args[@]}"
}

expect_code() {
  local name="$1" body="$2" want="${3:-0}"
  local code
  code="$(printf '%s' "$body" | jq -r '.code // "null"')"
  if [[ "$code" == "$want" ]]; then
    echo "PASS $name (code=$code)"
  else
    echo "FAIL $name (want=$want got=$code)"
    printf '%s\n' "$body" | head -c 400
    echo
    fail=1
  fi
}

login_body="$(jq -nc --arg u "$ADMIN_USER" --arg p "$ADMIN_PASSWORD" '{username:$u,password:$p}')"
login="$(request POST /admin-api/system/auth/login "$login_body")"
expect_code "login" "$login" 0
TOKEN="$(printf '%s' "$login" | jq -r '.data.accessToken // empty')"
[[ -n "$TOKEN" ]] || { echo "FAIL login token missing"; fail=1; }

codegen="$(request GET '/admin-api/infra/codegen/table/page?pageNo=1&pageSize=10')"
expect_code "codegen page" "$codegen" 0

mcp="$(request POST /mcp '{}')"
mcp_code="$(printf '%s' "$mcp" | jq -r '.code // "null"')"
# 无密钥应业务失败，非 5xx 空体
if [[ "$mcp_code" != "null" && "$mcp_code" != "0" ]]; then
  echo "PASS mcp no-key (code=$mcp_code)"
else
  echo "FAIL mcp no-key (code=$mcp_code)"
  fail=1
fi

users="$(request GET '/admin-api/system/user/page?pageNo=1&pageSize=5')"
expect_code "user page" "$users" 0

if [[ "$fail" -ne 0 ]]; then
  echo "SMOKE FAILED"
  exit 1
fi
echo "SMOKE PASSED"
