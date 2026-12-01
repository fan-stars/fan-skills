#!/usr/bin/env bash
# v2026.11 后端接口冒烟：登录、字典、任务、机器人、文件配置、初始化守卫。
set -uo pipefail
BASE_URL="${BASE_URL:-http://127.0.0.1:48080}"
TENANT_ID="${TENANT_ID:-1}"
USERNAME="${USERNAME:-admin}"
PASSWORD="${SMOKE_PASSWORD:?SMOKE_PASSWORD required}"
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
    printf '%s\n' "$body" | head -c 500
    echo
    fail=1
  fi
}

login_body="$(jq -nc --arg u "$USERNAME" --arg p "$PASSWORD" '{username:$u,password:$p}')"
login="$(request POST /admin-api/system/auth/login "$login_body")"
expect_code "login" "$login"
TOKEN="$(printf '%s' "$login" | jq -r '.data.accessToken // empty')"
[[ -z "$TOKEN" ]] && { echo "FAIL login token missing"; fail=1; }

dict="$(request GET '/admin-api/system/dict-type/page?pageNo=1&pageSize=10')"
expect_code "dict-type page" "$dict"
dict_id="$(printf '%s' "$dict" | jq -r '.data.list[0].id // empty')"
if [[ -n "$dict_id" ]]; then
  expect_code "dict-type get" "$(request GET "/admin-api/system/dict-type/get?id=$dict_id")"
else
  echo "FAIL dict-type page empty"; fail=1
fi

jobs="$(request GET '/admin-api/infra/job/page?pageNo=1&pageSize=10')"
expect_code "job page" "$jobs"
job_id="$(printf '%s' "$jobs" | jq -r '.data.list[0].id // empty')"
if [[ -n "$job_id" ]]; then
  job="$(request GET "/admin-api/infra/job/get?id=$job_id")"
  expect_code "job get" "$job"
  if printf '%s' "$job" | jq -e '.data | has("paramShape")' >/dev/null; then
    echo "PASS job paramShape"
  else
    echo "FAIL job paramShape missing"; fail=1
  fi
else
  echo "FAIL job page empty"; fail=1
fi

expect_code "robot webhook page" "$(request GET '/admin-api/system/robot-group-webhook/page?pageNo=1&pageSize=10')"
expect_code "file config page" "$(request GET '/admin-api/infra/file-config/page?pageNo=1&pageSize=10')"

setup="$(request POST /admin-api/system/setup '{"token":"invalid-token","username":"smoke","password":"smoke-only"}')"
setup_code="$(printf '%s' "$setup" | jq -r '.code // "null"')"
if [[ "$setup_code" == "1002030001" || "$setup_code" == "1002030000" ]]; then
  echo "PASS setup guard (code=$setup_code)"
else
  echo "FAIL setup guard (got=$setup_code)"
  printf '%s\n' "$setup" | head -c 500
  echo
  fail=1
fi

if [[ "$fail" -ne 0 ]]; then echo "SMOKE FAILED"; exit 1; fi
echo "SMOKE PASSED"
