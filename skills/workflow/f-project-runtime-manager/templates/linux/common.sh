# Linux 进程库。生成时原样复制为 scripts/runtime/linux/lib/common.sh。
# 适用于 bash 3.2。这里没有项目名；身份和命令数组由 lib/app-<app>.sh 提供。

die() {
  echo "$*" >&2
  exit 1
}

runtime_prepare() {
  RUN_DIR="$SCRIPT_DIR/run"
  LOG_DIR="$SCRIPT_DIR/logs"
  CONFIG_DIR="$SCRIPT_DIR/config"
  PID_FILE="$RUN_DIR/${APP_NAME}.pid"
  LAUNCHER_FILE="$RUN_DIR/${APP_NAME}.launcher.pid"
  MODE_FILE="$RUN_DIR/${APP_NAME}.mode"
  LOG_FILE="$LOG_DIR/${APP_NAME}.log"
  ENV_FILE="$CONFIG_DIR/${APP_NAME}.env"
  EXAMPLE_FILE="$CONFIG_DIR/${APP_NAME}.env.example"
  if [[ "$APP_KIND" == "java" ]]; then
    REACTOR_DIR="$WORKSPACE_ROOT/$REACTOR_REL"
    UNIT_DIR="$WORKSPACE_ROOT/$UNIT_REL"
    JAR_PATH="$WORKSPACE_ROOT/$JAR_REL"
    if [[ -z "${APP_CMD_MARKER:-}" && -n "${MAIN_CLASS:-}" ]]; then
      APP_CMD_MARKER="$MAIN_CLASS"
    fi
    if [[ -n "${FINAL_NAME:-}" ]]; then
      APP_JAR_MARKER="target/${FINAL_NAME}.jar"
    fi
  else
    WORK_DIR="$WORKSPACE_ROOT/$WORK_REL"
    PACKAGE_DIR="$WORKSPACE_ROOT/$PACKAGE_REL"
  fi
  mkdir -p "$RUN_DIR" "$LOG_DIR" "$CONFIG_DIR"
}

ensure_env_file() {
  if [[ ! -f "$ENV_FILE" && -f "$EXAMPLE_FILE" ]]; then
    cp "$EXAMPLE_FILE" "$ENV_FILE"
  fi
}

load_env_file() {
  local file="$1" line key value
  [[ -f "$file" ]] || return 0
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line#"${line%%[![:space:]]*}"}"
    [[ -z "$line" || "${line:0:1}" == "#" ]] && continue
    [[ "$line" == *=* ]] || continue
    key="${line%%=*}"
    value="${line#*=}"
    key="${key%"${key##*[![:space:]]}"}"
    value="${value#"${value%%[![:space:]]*}"}"
    value="${value%"${value##*[![:space:]]}"}"
    [[ "$key" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || continue
    if [[ "$value" == "change-me" ]]; then
      continue
    fi
    if [[ -z "$value" && "$key" != "FAN_DB_PASSWORD" ]]; then
      continue
    fi
    export "$key=$value"
  done < "$file"
}

allow_kill_port_from_env_file() {
  local file="${1:-}" line key value count=0 matched=0
  [[ -n "$file" && -f "$file" && -r "$file" ]] || return 1
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line#"${line%%[![:space:]]*}"}"
    [[ -z "$line" || "${line:0:1}" == "#" ]] && continue
    [[ "$line" == *=* ]] || continue
    key="${line%%=*}"
    value="${line#*=}"
    key="${key%"${key##*[![:space:]]}"}"
    value="${value#"${value%%[![:space:]]*}"}"
    value="${value%"${value##*[![:space:]]}"}"
    [[ "$key" == "ALLOW_KILL_PORT" ]] || continue
    count=$((count + 1))
    if [[ "$value" == "1" ]]; then
      matched=1
    else
      matched=0
    fi
  done < "$file"
  [[ "$count" -eq 1 && "$matched" -eq 1 ]]
}

app_port() {
  local value=""
  if [[ -n "${APP_PORT_VAR:-}" ]]; then
    value="${!APP_PORT_VAR-}"
  fi
  if [[ -z "$value" || "$value" == "change-me" ]]; then
    value="${APP_PORT_DEFAULT:-}"
  fi
  printf '%s' "$value"
}

pid_alive() {
  local pid="$1"
  [[ -n "$pid" ]] || return 1
  kill -0 "$pid" 2>/dev/null
}

read_pid_file() {
  local file="$1"
  [[ -f "$file" ]] || return 0
  tr -d '[:space:]' < "$file"
}

process_cwd() {
  local pid="$1" path=""
  if [[ -d "/proc/$pid" ]]; then
    path="$(readlink "/proc/$pid/cwd" 2>/dev/null || true)"
  fi
  printf '%s' "$path"
}

process_cmd() {
  local pid="$1"
  if [[ -r "/proc/$pid/cmdline" ]]; then
    tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true
  fi
  return 0
}

is_scan_tool() {
  local cmd="$1"
  case "$cmd" in
    pgrep*|*/pgrep\ *|*\ pgrep\ *)
      return 0
      ;;
  esac
  return 1
}

cwd_is() {
  local cwd="$1" dir="$2"
  [[ -n "$dir" && ( "$cwd" == "$dir" || "$cwd" == "$dir/"* ) ]]
}

process_matches() {
  local pid="$1" cmd cwd
  pid_alive "$pid" || return 1
  cmd="$(process_cmd "$pid")"
  is_scan_tool "$cmd" && return 1
  cwd="$(process_cwd "$pid")"
  if [[ "$APP_KIND" == "java" ]]; then
    if [[ -n "${APP_CMD_MARKER:-}" && "$cmd" == *"$APP_CMD_MARKER"* ]]; then
      cwd_is "$cwd" "$UNIT_DIR"
      return $?
    fi
    if [[ -n "${APP_JAR_MARKER:-}" && "$cmd" == *"$APP_JAR_MARKER"* ]]; then
      [[ "$cwd" == "$REACTOR_DIR" || "$cwd" == "$UNIT_DIR" || "$cwd" == "$UNIT_DIR/"* ]]
      return $?
    fi
    return 1
  fi
  [[ -n "${APP_CMD_MARKER:-}" && "$cmd" == *"$APP_CMD_MARKER"* ]] || return 1
  [[ "$cwd" == "$PACKAGE_DIR" ]]
}

launcher_matches() {
  local pid="$1" cmd cwd
  pid_alive "$pid" || return 1
  cmd="$(process_cmd "$pid")"
  is_scan_tool "$cmd" && return 1
  cwd="$(process_cwd "$pid")"
  if [[ "$APP_KIND" == "java" ]]; then
    [[ "$cwd" == "$REACTOR_DIR" ]] || return 1
    [[ "$cmd" == *mvn* || "$cmd" == *gradle* || "$cmd" == *classworlds* ]]
    return $?
  fi
  [[ -n "${NODE_PM:-}" ]] || return 1
  [[ "$cwd" == "$WORK_DIR" || "$cwd" == "$PACKAGE_DIR" ]] || return 1
  [[ "$cmd" == *"$NODE_PM"* ]]
}

descendants_of() {
  local root="$1"
  local snapshot pid ppid seen changed=1
  [[ -n "$root" ]] || return 0
  seen=" $root "
  snapshot="$(ps -axww -o pid=,ppid= 2>/dev/null || true)"
  while [[ "$changed" -eq 1 ]]; do
    changed=0
    while read -r pid ppid; do
      [[ -n "${pid:-}" ]] || continue
      if [[ "$seen" == *" $ppid "* && "$seen" != *" $pid "* ]]; then
        seen="$seen$pid "
        changed=1
      fi
    done <<< "$snapshot"
  done
  for pid in $seen; do
    [[ "$pid" == "$root" ]] && continue
    printf '%s\n' "$pid"
  done
}

find_matching_pids() {
  local launcher="${1:-}" pid marker cmd result="" pid_dir=""
  if [[ -n "$launcher" ]]; then
    for pid in $(descendants_of "$launcher"); do
      [[ "$pid" == "$launcher" ]] && continue
      if process_matches "$pid"; then
        case " $result " in
          *" $pid "*) ;;
          *) result="$result $pid" ;;
        esac
      fi
    done
    printf '%s' "${result# }"
    return 0
  fi
  if command -v pgrep >/dev/null 2>&1; then
    for marker in "${APP_CMD_MARKER:-}" "${APP_JAR_MARKER:-}"; do
      [[ -n "$marker" ]] || continue
      for pid in $(pgrep -f "$marker" 2>/dev/null || true); do
        [[ "$pid" == "$$" ]] && continue
        cmd="$(process_cmd "$pid")"
        is_scan_tool "$cmd" && continue
        if process_matches "$pid"; then
          case " $result " in
            *" $pid "*) ;;
            *) result="$result $pid" ;;
          esac
        fi
      done
    done
    printf '%s' "${result# }"
    return 0
  fi
  for pid_dir in /proc/[0-9]*; do
    [[ -d "$pid_dir" ]] || continue
    pid="${pid_dir#/proc/}"
    [[ "$pid" == "$$" ]] && continue
    cmd="$(process_cmd "$pid")"
    is_scan_tool "$cmd" && continue
    if process_matches "$pid"; then
      case " $result " in
        *" $pid "*) ;;
        *) result="$result $pid" ;;
      esac
    fi
  done
  printf '%s' "${result# }"
}

word_count() {
  local value="$1"
  [[ -n "$value" ]] || { echo 0; return 0; }
  # shellcheck disable=SC2086
  set -- $value
  echo $#
}

port_pid_matches() {
  local pid="$1" port="$2" expected="$3" current=""
  [[ -n "$pid" && -n "$port" && -n "$expected" ]] || return 1
  pid_alive "$pid" || return 1
  port_probe "$port"
  if [[ "$PORT_UNREADABLE" -eq 1 || "$PORT_OCCUPIED" -ne 1 || -z "$PORT_PIDS" ]]; then
    return 1
  fi
  pid_list_contains "$pid" "$PORT_PIDS" || return 1
  current="$(process_cmd "$pid" 2>/dev/null || true)"
  [[ -n "$current" && "$current" == "$expected" ]]
}

stop_pid() {
  local pid="$1" port="${2:-}" expected_cmd="${3:-}" waited=0
  pid_alive "$pid" || return 0
  if [[ -n "$port" || -n "$expected_cmd" ]]; then
    port_pid_matches "$pid" "$port" "$expected_cmd" || return 1
  fi
  echo "stopping pid $pid" >&2
  kill -TERM "$pid" 2>/dev/null || true
  while [[ "$waited" -lt 25 ]]; do
    pid_alive "$pid" || return 0
    sleep 1
    waited=$((waited + 1))
  done
  if [[ -n "$port" || -n "$expected_cmd" ]]; then
    port_pid_matches "$pid" "$port" "$expected_cmd" || return 1
  fi
  kill -KILL "$pid" 2>/dev/null || true
  sleep 1
  if pid_alive "$pid"; then
    return 1
  fi
  return 0
}

stop_parents_of() {
  local pid="$1" parent next guard=0
  parent="$(ps -p "$pid" -o ppid= 2>/dev/null | tr -d '[:space:]' || true)"
  stop_pid "$pid" || return 1
  while [[ -n "$parent" && "$parent" != "0" && "$parent" != "1" && "$guard" -lt 8 ]]; do
    next="$(ps -p "$parent" -o ppid= 2>/dev/null | tr -d '[:space:]' || true)"
    if launcher_matches "$parent"; then
      stop_pid "$parent" || return 1
    else
      break
    fi
    parent="$next"
    guard=$((guard + 1))
  done
  return 0
}

runtime_stop() {
  local pid launcher found count left
  runtime_prepare
  pid="$(read_pid_file "$PID_FILE")"
  launcher="$(read_pid_file "$LAUNCHER_FILE")"
  if [[ -n "$pid" ]] && pid_alive "$pid" && process_matches "$pid"; then
    stop_parents_of "$pid" || die "$APP_NAME 停止失败"
  elif [[ -n "$pid" ]] && pid_alive "$pid"; then
    echo "$APP_NAME 的 pid $pid 与应用命令行或工作目录不符，未停止该进程" >&2
  else
    found="$(find_matching_pids)"
    count="$(word_count "$found")"
    if [[ "$count" -gt 1 ]]; then
      echo "$APP_NAME 匹配到多个进程，未停止: $found" >&2
      exit 1
    fi
    if [[ "$count" -eq 1 ]]; then
      stop_parents_of "$found" || die "$APP_NAME 停止失败"
    fi
  fi
  if [[ -n "$launcher" ]] && pid_alive "$launcher" && launcher_matches "$launcher"; then
    stop_pid "$launcher" || die "$APP_NAME 启动器停止失败"
  fi
  rm -f "$PID_FILE" "$LAUNCHER_FILE"
  left="$(find_matching_pids)"
  if [[ -n "$left" ]]; then
    echo "$APP_NAME 停止后仍有进程: $left" >&2
    exit 1
  fi
  echo "$APP_NAME: stopped"
}

port_pids_from_inodes() {
  local inodes="${1:-}" proc_root="${PROC_ROOT:-/proc}"
  local pid_dir="" fd_dir="" pid="" link="" target="" inode=""
  local target_inodes="" mapped_inodes=" " pids="" incomplete=0
  PORT_MAPPING_PIDS=""
  PORT_MAPPING_INCOMPLETE=1
  for inode in $inodes; do
    case "$inode" in
      ''|*[!0-9]*)
        incomplete=1
        ;;
      *)
        target_inodes="$target_inodes $inode "
        ;;
    esac
  done
  [[ -n "$target_inodes" ]] || return 0
  for pid_dir in "$proc_root"/[0-9]*; do
    [[ -d "$pid_dir" ]] || continue
    pid="${pid_dir##*/}"
    case "$pid" in
      ''|*[!0-9]*) continue ;;
    esac
    fd_dir="$pid_dir/fd"
    [[ -d "$fd_dir" ]] || continue
    if [[ ! -r "$fd_dir" || ! -x "$fd_dir" ]]; then
      incomplete=1
      continue
    fi
    for link in "$fd_dir"/[0-9]*; do
      [[ -e "$link" || -L "$link" ]] || continue
      target="$(readlink "$link" 2>/dev/null)" || {
        incomplete=1
        continue
      }
      case "$target" in
        socket:\[*\])
          inode="${target#socket:[}"
          inode="${inode%]}"
          case "$target_inodes" in
            *" $inode "*)
              case "$mapped_inodes" in
                *" $inode "*) ;;
                *) mapped_inodes="$mapped_inodes$inode " ;;
              esac
              case " $pids " in
                *" $pid "*) ;;
                *) pids="$pids $pid" ;;
              esac
              ;;
          esac
          ;;
      esac
    done
  done
  for inode in $inodes; do
    case "$mapped_inodes" in
      *" $inode "*) ;;
      *) incomplete=1 ;;
    esac
  done
  PORT_MAPPING_PIDS="${pids# }"
  PORT_MAPPING_INCOMPLETE="$incomplete"
  return 0
}

port_probe() {
  local port="${1:-}" raw_inodes="" line="" inodes=""
  local proc_unreadable=0 sorted=""
  PORT_PIDS=""
  PORT_OCCUPIED=0
  PORT_UNREADABLE=0
  [[ -n "$port" ]] || port="$(app_port)"
  [[ -n "$port" ]] || return 0
  case "$port" in
    ''|*[!0-9]*)
      PORT_UNREADABLE=1
      return 0
      ;;
  esac
  if (( 10#$port < 1 || 10#$port > 65535 )); then
    PORT_UNREADABLE=1
    return 0
  fi
  raw_inodes="$(PORT_PROBE_INODES=1 port_listen_inodes "$port" 2>/dev/null || true)"
  while IFS= read -r line; do
    [[ -n "$line" ]] || continue
    if [[ "$line" == "__UNREADABLE__" ]]; then
      proc_unreadable=1
      continue
    fi
    case "$line" in
      ''|*[!0-9]*)
        proc_unreadable=1
        continue
        ;;
    esac
    inodes="$inodes $line"
  done <<< "$raw_inodes"
  if [[ -z "$inodes" ]]; then
    if [[ "$proc_unreadable" -eq 1 ]]; then
      PORT_UNREADABLE=1
    fi
    return 0
  fi
  PORT_OCCUPIED=1
  port_pids_from_inodes "${inodes# }"
  if [[ -n "${PORT_MAPPING_PIDS:-}" ]]; then
    # shellcheck disable=SC2086
    sorted="$(printf '%s\n' $PORT_MAPPING_PIDS | sort -n -u | tr '\n' ' ')"
    PORT_PIDS="${sorted% }"
  fi
  if [[ "$proc_unreadable" -eq 1 || "${PORT_MAPPING_INCOMPLETE:-1}" -ne 0 || -z "$PORT_PIDS" ]]; then
    PORT_UNREADABLE=1
  fi
  return 0
}

port_listen_inodes() {
  local port="${1:-}" hex="" file="" local_addr="" state="" line_inode=""
  local proc_dir="${PROC_NET_DIR:-${PROC_ROOT:-/proc}/net}" readable=0 unreadable=0
  case "$port" in
    ''|*[!0-9]*)
      return 0
      ;;
  esac
  hex="$(printf '%04X' "$port" 2>/dev/null || true)"
  [[ -n "$hex" ]] || return 0
  for file in "$proc_dir/tcp" "$proc_dir/tcp6"; do
    [[ -e "$file" ]] || continue
    if [[ ! -r "$file" ]]; then
      unreadable=1
      continue
    fi
    readable=$((readable + 1))
    while read -r _ local_addr _ state _ _ _ _ _ line_inode _; do
      [[ "$state" == "0A" ]] || continue
      [[ -n "$line_inode" && "$line_inode" != "0" ]] || continue
      case "$local_addr" in
        *:"$hex")
          printf '%s\n' "$line_inode"
          ;;
      esac
    done < "$file"
  done
  if [[ "$readable" -eq 0 ]]; then
    unreadable=1
  fi
  if [[ "$unreadable" -eq 1 && "${PORT_PROBE_INODES:-0}" == "1" ]]; then
    printf '%s\n' "__UNREADABLE__"
  fi
  return 0
}

port_pids() {
  local port="$1" pid
  [[ -n "$port" ]] || return 0
  case "$port" in
    ''|*[!0-9]*)
      return 0
      ;;
  esac
  port_probe "$port"
  if [[ "$PORT_OCCUPIED" -ne 1 ]]; then
    return 0
  fi
  for pid in $PORT_PIDS; do
    printf '%s\n' "$pid"
  done
  return 0
}

port_conflict_pids() {
  local port="$1" pid out=""
  for pid in $(port_pids "$port"); do
    if process_matches "$pid"; then
      continue
    fi
    out="$out $pid"
  done
  printf '%s' "${out# }"
}

pid_list_contains() {
  local needle="$1" list="$2" pid
  for pid in $list; do
    [[ "$pid" == "$needle" ]] && return 0
  done
  return 1
}

cleanup_port_conflicts() {
  local port="${1:-}" pid="" cmd="" trimmed="" other="" now_cmd="" own_pids=""
  local i=0 count=0 j=0 known=0
  local -a clean_pids
  local -a clean_cmds
  [[ -n "$port" ]] || port="$(app_port)"
  [[ -n "$port" ]] || return 0
  port_probe "$port"
  if [[ "$PORT_UNREADABLE" -eq 1 || ( "$PORT_OCCUPIED" -eq 1 && -z "$PORT_PIDS" ) ]]; then
    die "端口 $port 探测不完整，未清理占用进程"
  fi
  if [[ "$PORT_OCCUPIED" -ne 1 ]]; then
    return 0
  fi
  for pid in $PORT_PIDS; do
    case "$pid" in
      ''|*[!0-9]*)
        die "端口 $port 探测到无效 PID: $pid"
        ;;
    esac
    if process_matches "$pid"; then
      own_pids="$own_pids $pid"
      continue
    fi
    cmd="$(process_cmd "$pid" 2>/dev/null || true)"
    trimmed="$cmd"
    trimmed="${trimmed#"${trimmed%%[![:space:]]*}"}"
    trimmed="${trimmed%"${trimmed##*[![:space:]]}"}"
    if [[ -z "$trimmed" ]]; then
      die "端口 $port 的监听 PID $pid 读不到命令行，未清理"
    fi
    clean_pids[$count]="$pid"
    clean_cmds[$count]="$cmd"
    echo "端口 $port 被外来 pid $pid 占用，命令: $cmd" >&2
    count=$((count + 1))
  done
  if [[ "$count" -eq 0 ]]; then
    return 0
  fi
  i=0
  while [[ "$i" -lt "$count" ]]; do
    pid="${clean_pids[$i]}"
    cmd="${clean_cmds[$i]}"
    # 读取命令行与发信号之间仍存在操作系统级 PID 复用窗口；
    # 在紧邻发信号前复核 PID 存活、仍在监听及命令行未变，且只终止这个 PID。
    port_probe "$port"
    if [[ "$PORT_UNREADABLE" -eq 1 || ( "$PORT_OCCUPIED" -eq 1 && -z "$PORT_PIDS" ) ]]; then
      die "发送终止信号前探测端口 $port 不完整，未终止 pid $pid"
    fi
    if ! pid_alive "$pid" || ! pid_list_contains "$pid" "$PORT_PIDS"; then
      die "pid $pid 已退出或不再监听端口 ${port}，未终止该进程"
    fi
    now_cmd="$(process_cmd "$pid" 2>/dev/null || true)"
    if [[ -z "$now_cmd" || "$now_cmd" != "$cmd" ]]; then
      die "pid $pid 的命令行已变化，未终止该进程: $cmd"
    fi
    if process_matches "$pid"; then
      die "pid $pid 现在属于本应用，未终止该进程"
    fi
    for other in $PORT_PIDS; do
      known=0
      j=0
      while [[ "$j" -lt "$count" ]]; do
        if [[ "${clean_pids[$j]}" == "$other" ]]; then
          known=1
          break
        fi
        j=$((j + 1))
      done
      if [[ "$known" -eq 0 ]]; then
        case " $own_pids " in
          *" $other "*) ;;
          *)
            die "端口 $port 在清理前出现新的监听 PID ${other}，未终止 pid $pid"
            ;;
        esac
      else
        j=0
        while [[ "$j" -lt "$i" ]]; do
          if [[ "${clean_pids[$j]}" == "$other" ]]; then
            die "已停止的 pid $other 仍在监听端口 ${port}，未终止 pid $pid"
          fi
          j=$((j + 1))
        done
      fi
    done
    if ! stop_pid "$pid" "$port" "$cmd"; then
      die "端口 $port 的占用进程 pid $pid 终止失败: $cmd"
    fi
    echo "端口 $port 的占用进程 pid $pid 终止成功: $cmd" >&2
    port_probe "$port"
    if [[ "$PORT_UNREADABLE" -eq 1 || ( "$PORT_OCCUPIED" -eq 1 && -z "$PORT_PIDS" ) ]]; then
      die "停止 pid $pid 后探测端口 $port 不完整"
    fi
    for other in $PORT_PIDS; do
      if [[ "$other" == "$pid" ]]; then
        die "停止 pid $pid 后端口 $port 仍被该进程监听"
      fi
      known=0
      j=0
      while [[ "$j" -lt "$count" ]]; do
        if [[ "${clean_pids[$j]}" == "$other" ]]; then
          known=1
          break
        fi
        j=$((j + 1))
      done
      if [[ "$known" -eq 0 ]]; then
        case " $own_pids " in
          *" $other "*) ;;
          *)
            die "停止 pid $pid 后端口 $port 出现新的监听 PID $other"
            ;;
        esac
      elif [[ "$j" -le "$i" ]]; then
        die "停止 pid $pid 后已停止的 pid $other 又出现在端口 $port"
      fi
    done
    i=$((i + 1))
  done
  port_probe "$port"
  if [[ "$PORT_UNREADABLE" -eq 1 || ( "$PORT_OCCUPIED" -eq 1 && -z "$PORT_PIDS" ) ]]; then
    die "端口 $port 清理后探测不完整"
  fi
  for other in $PORT_PIDS; do
    case " $own_pids " in
      *" $other "*) ;;
      *) die "端口 $port 清理后仍有监听 PID $other" ;;
    esac
  done
  return 0
}

refuse_port_conflict() {
  local port="" pid="" conflicts=""
  port="$(app_port)"
  [[ -n "$port" ]] || return 0
  port_probe "$port"
  if [[ "$PORT_UNREADABLE" -eq 1 || ( "$PORT_OCCUPIED" -eq 1 && -z "$PORT_PIDS" ) ]]; then
    die "端口 $port 探测不完整，拒绝启动"
  fi
  for pid in $PORT_PIDS; do
    if ! process_matches "$pid"; then
      conflicts="$conflicts $pid"
    fi
  done
  conflicts="${conflicts# }"
  if allow_kill_port_from_env_file "${ENV_FILE:-}"; then
    cleanup_port_conflicts "$port"
    return $?
  fi
  if [[ -n "$conflicts" ]]; then
    die "端口 $port 已被其他 PID 占用: $conflicts"
  fi
}

tail_log() {
  if [[ -f "$LOG_FILE" ]]; then
    echo "last lines of $LOG_FILE:" >&2
    tail -n 80 "$LOG_FILE" >&2 || true
  fi
}

launch_in_session() {
  local logfile="$1"
  shift
  [[ $# -gt 0 ]] || die "缺少启动命令"
  if command -v python3 >/dev/null 2>&1; then
    python3 - "$logfile" "$@" <<'PY'
import os
import sys

logfile = sys.argv[1]
cmd = sys.argv[2:]
fd = os.open(logfile, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
pid = os.fork()
if pid == 0:
    try:
        os.setsid()
    except OSError:
        pass
    devnull = os.open(os.devnull, os.O_RDONLY)
    os.dup2(devnull, 0)
    os.dup2(fd, 1)
    os.dup2(fd, 2)
    os.close(fd)
    try:
        os.execvpe(cmd[0], cmd, os.environ)
    except OSError:
        os._exit(127)
os.close(fd)
sys.stdout.write(str(pid) + "\n")
sys.stdout.flush()
PY
    return 0
  fi
  if command -v setsid >/dev/null 2>&1; then
    setsid "$@" >>"$logfile" 2>&1 </dev/null &
    printf '%s\n' "$!"
    return 0
  fi
  die "没有 python3，也没有 setsid，无法把进程放入新会话"
}

valid_pid() {
  local pid="$1"
  case "$pid" in
    ''|*[!0-9]*)
      return 1
      ;;
  esac
  return 0
}

fail_launcher() {
  local launcher="$1"
  echo "$APP_NAME 未能在 60 秒内确认唯一的应用进程" >&2
  if valid_pid "$launcher" && pid_alive "$launcher"; then
    stop_pid "$launcher" || true
  fi
  rm -f "$PID_FILE" "$LAUNCHER_FILE" "$MODE_FILE"
  tail_log
  exit 1
}

wait_for_descendant() {
  local launcher="$1" elapsed=0 found count
  while [[ "$elapsed" -lt 60 ]]; do
    found="$(find_matching_pids "$launcher")"
    count="$(word_count "$found")"
    if [[ "$count" -eq 1 ]]; then
      printf '%s\n' "$found" > "$PID_FILE"
      printf 'run\n' > "$MODE_FILE"
      printf '%s' "$found"
      return 0
    fi
    if [[ "$count" -gt 1 ]]; then
      echo "$APP_NAME 匹配到多个子孙进程: $found" >&2
      fail_launcher "$launcher"
    fi
    sleep 1
    elapsed=$((elapsed + 1))
  done
  fail_launcher "$launcher"
}

port_wait_limit() {
  local raw=""
  raw="${PORT_WAIT_SECONDS-}"
  case "$raw" in
    ''|change-me)
      printf '180\n'
      return 0
      ;;
  esac
  case "$raw" in
    *[!0-9]*|0*)
      printf '180\n'
      return 0
      ;;
  esac
  printf '%s\n' "$raw"
}

confirm_port() {
  local pid="$1" port="" elapsed=0 limit=""
  port="$(app_port)"
  [[ -n "$port" ]] || return 0
  limit="$(port_wait_limit)"
  while [[ "$elapsed" -lt "$limit" ]]; do
    if ! pid_alive "$pid"; then
      rm -f "$PID_FILE" "$LAUNCHER_FILE" "$MODE_FILE"
      tail_log
      die "$APP_NAME 在监听端口 $port 前退出"
    fi
    port_probe "$port"
    if pid_list_contains "$pid" "$PORT_PIDS"; then
      echo "port $port is listening (pid $pid)"
      return 0
    fi
    if [[ -n "$PORT_PIDS" ]]; then
      die "端口 $port 由其他 PID 监听: $PORT_PIDS"
    fi
    if [[ "$PORT_UNREADABLE" -eq 1 || "$PORT_OCCUPIED" -eq 1 ]]; then
      die "端口 $port 探测不完整，尚未确认 PID $pid 在监听"
    fi
    sleep 1
    elapsed=$((elapsed + 1))
  done
  if ! pid_alive "$pid"; then
    rm -f "$PID_FILE" "$LAUNCHER_FILE" "$MODE_FILE"
    tail_log
    die "$APP_NAME 在监听端口 $port 前退出"
  fi
  die "端口 $port 在 ${limit} 秒内尚未监听，进程 $pid 仍保留"
}

java_major_of() {
  local home="$1" version major
  [[ -n "$home" && -x "$home/bin/java" ]] || return 1
  version="$("$home/bin/java" -version 2>&1 | awk -F'"' '/version/ { print $2; exit }')"
  [[ -n "$version" ]] || return 1
  case "$version" in
    1.*)
      major="$(printf '%s' "$version" | sed 's/^1\.//; s/[^0-9].*$//')"
      ;;
    *)
      major="${version%%.*}"
      ;;
  esac
  case "$major" in
    ''|*[!0-9]*)
      return 1
      ;;
  esac
  printf '%s\n' "$major"
}

java_home_ok() {
  local home="$1" required="$2" major
  major="$(java_major_of "$home" 2>/dev/null || true)"
  [[ -n "$major" ]] || return 1
  if [[ -n "$required" && "$major" -lt "$required" ]]; then
    return 1
  fi
  printf '%s\n' "$home"
}

java_home_from_bin() {
  local bin="$1" resolved=""
  [[ -n "$bin" ]] || return 1
  resolved="$(readlink -f "$bin" 2>/dev/null || true)"
  if [[ -z "$resolved" ]]; then
    resolved="$bin"
  fi
  case "$resolved" in
    */bin/java)
      printf '%s\n' "${resolved%/bin/java}"
      ;;
    *)
      return 1
      ;;
  esac
}

resolve_java_home() {
  local required="$1" cand="" major="" best="" best_major=999 bin=""
  if [[ -n "${JAVA_HOME:-}" ]]; then
    cand="$(java_home_ok "$JAVA_HOME" "$required" || true)"
    if [[ -n "$cand" ]]; then
      printf '%s\n' "$cand"
      return 0
    fi
  fi
  [[ -n "$required" ]] || return 1
  bin="$(command -v java 2>/dev/null || true)"
  if [[ -n "$bin" ]]; then
    cand="$(java_home_from_bin "$bin" || true)"
    if [[ -n "$cand" ]]; then
      cand="$(java_home_ok "$cand" "$required" || true)"
      if [[ -n "$cand" ]]; then
        printf '%s\n' "$cand"
        return 0
      fi
    fi
  fi
  for cand in \
    /usr/lib/jvm/* \
    /usr/lib64/jvm/* \
    /usr/java/* \
    "$HOME"/.sdkman/candidates/java/* \
    "$HOME"/devenvi \
    "$HOME"/devenvi/jdk*; do
    [[ -d "$cand" && -x "$cand/bin/java" ]] || continue
    major="$(java_major_of "$cand" 2>/dev/null || true)"
    [[ -n "$major" && "$major" -ge "$required" && "$major" -lt "$best_major" ]] || continue
    best="$cand"
    best_major="$major"
  done
  [[ -n "$best" ]] || return 1
  printf '%s\n' "$best"
}

setup_java() {
  local home required="${JAVA_REQUIRED:-}"
  [[ "$APP_KIND" == "java" ]] || return 0
  [[ -n "$required" || -n "${JAVA_HOME:-}" ]] || return 0
  home="$(resolve_java_home "$required" || true)"
  if [[ -z "$home" ]]; then
    die "找不到 JDK ${required}+；把 JAVA_HOME 写到 $ENV_FILE"
  fi
  export JAVA_HOME="$home"
  export PATH="$JAVA_HOME/bin:$PATH"
  echo "JAVA_HOME=$JAVA_HOME"
}

cmd_is_mvn() {
  case "$1" in
    mvn|mvn.cmd) return 0 ;;
  esac
  return 1
}

java_arrays_call_mvn() {
  if array_ready JAVA_PREPARE_ARGV && [[ "${#JAVA_PREPARE_ARGV[@]}" -gt 0 ]] && cmd_is_mvn "${JAVA_PREPARE_ARGV[0]}"; then
    return 0
  fi
  if array_ready JAVA_RUN_ARGV && [[ "${#JAVA_RUN_ARGV[@]}" -gt 0 ]] && cmd_is_mvn "${JAVA_RUN_ARGV[0]}"; then
    return 0
  fi
  if array_ready JAVA_PACKAGE_ARGV && [[ "${#JAVA_PACKAGE_ARGV[@]}" -gt 0 ]] && cmd_is_mvn "${JAVA_PACKAGE_ARGV[0]}"; then
    return 0
  fi
  return 1
}

maven_home_from_bin() {
  local bin="$1" resolved=""
  [[ -n "$bin" ]] || return 1
  resolved="$(readlink -f "$bin" 2>/dev/null || true)"
  if [[ -z "$resolved" ]]; then
    resolved="$bin"
  fi
  case "$resolved" in
    */bin/mvn|*/bin/mvn.cmd)
      printf '%s\n' "${resolved%/bin/mvn*}"
      ;;
    *)
      return 1
      ;;
  esac
}

resolve_maven_home() {
  local cand=""
  for cand in "$HOME"/devenvi/apache-maven-*; do
    [[ -d "$cand" && -x "$cand/bin/mvn" ]] || continue
    printf '%s\n' "$cand"
    return 0
  done
  return 1
}

setup_maven() {
  local home="" bin="" bindir=""
  java_arrays_call_mvn || return 0
  if [[ -n "${MAVEN_HOME:-}" && -x "$MAVEN_HOME/bin/mvn" ]]; then
    export MAVEN_HOME
    export PATH="$MAVEN_HOME/bin:$PATH"
    echo "MAVEN_HOME=$MAVEN_HOME"
    return 0
  fi
  bin="$(command -v mvn 2>/dev/null || true)"
  if [[ -n "$bin" && -x "$bin" ]]; then
    home="$(maven_home_from_bin "$bin" || true)"
    if [[ -n "$home" && -x "$home/bin/mvn" ]]; then
      export MAVEN_HOME="$home"
      export PATH="$MAVEN_HOME/bin:$PATH"
      echo "MAVEN_HOME=$MAVEN_HOME"
      return 0
    fi
    bindir="${bin%/*}"
    [[ "$bindir" != "$bin" ]] || bindir="."
    export PATH="$bindir:$PATH"
    return 0
  fi
  home="$(resolve_maven_home || true)"
  if [[ -z "$home" ]]; then
    die "找不到 Maven；把 MAVEN_HOME 写到 ${ENV_FILE:-该应用真实 env}"
  fi
  export MAVEN_HOME="$home"
  export PATH="$MAVEN_HOME/bin:$PATH"
  echo "MAVEN_HOME=$MAVEN_HOME"
}

pnpm_shell_quote() {
  printf "'%s'" "${1//\'/\'\\\'\'}"
}

read_package_manager_field() {
  local file="$1" py=""
  [[ -f "$file" ]] || return 2
  if command -v python3 >/dev/null 2>&1; then
    py="python3"
  elif command -v python >/dev/null 2>&1; then
    py="python"
  else
    die "需要 python3 才能读取 package.json 的 packageManager"
  fi
  "$py" - "$file" <<'PY'
import json
import sys

path = sys.argv[1]
try:
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
except Exception as error:
    sys.stderr.write("无法读取 package.json: %s (%s)\n" % (path, error))
    sys.exit(1)
if not isinstance(data, dict) or "packageManager" not in data:
    sys.exit(2)
value = data.get("packageManager")
if not isinstance(value, str):
    sys.stdout.write("\n")
    sys.exit(0)
sys.stdout.write(value + "\n")
PY
}

parse_declared_pnpm() {
  local raw="$1"
  if [[ "$raw" =~ ^pnpm@([0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?)(\+[0-9A-Za-z._-]+)?$ ]]; then
    printf '%s\n' "${BASH_REMATCH[1]}"
    return 0
  fi
  return 1
}

pnpm_resolved_path() {
  local bin="$1" resolved=""
  resolved="$(readlink -f "$bin" 2>/dev/null || true)"
  if [[ -z "$resolved" ]]; then
    resolved="$bin"
  fi
  printf '%s\n' "$resolved"
}

pnpm_is_corepack() {
  local bin="$1" resolved=""
  resolved="$(pnpm_resolved_path "$bin" || true)"
  [[ -n "$resolved" ]] || resolved="$bin"
  case "$resolved" in
    */corepack/v1/pnpm/*) return 1 ;;
    */corepack/dist/pnpm|*/corepack/dist/pnpm.*|*/corepack/dist/pnpx|*/corepack/dist/pnpx.*) return 0 ;;
    */corepack/shims/pnpm|*/corepack/shims/pnpm.*|*/corepack/shims/pnpx|*/corepack/shims/pnpx.*) return 0 ;;
  esac
  case "$bin" in
    */corepack/v1/pnpm/*) return 1 ;;
    */corepack/dist/pnpm|*/corepack/dist/pnpm.*|*/corepack/dist/pnpx|*/corepack/dist/pnpx.*) return 0 ;;
    */corepack/shims/pnpm|*/corepack/shims/pnpm.*|*/corepack/shims/pnpx|*/corepack/shims/pnpx.*) return 0 ;;
  esac
  case "$resolved" in
    *.cjs|*.mjs|*.js) return 1 ;;
  esac
  if [[ -f "$resolved" ]] && grep -a -q -E 'corepack[/\\](dist|shims)[/\\]pnpm' "$resolved" 2>/dev/null; then
    return 0
  fi
  return 1
}

run_pnpm_bin() {
  local bin="$1" probe_dir="" rc=0
  shift
  [[ -n "$bin" && -f "$bin" ]] || return 1
  probe_dir="$(mktemp -d "${TMPDIR:-/tmp}/fan-pnpm-probe.XXXXXX")" || return 1
  if [[ -x "$bin" ]]; then
    (
      cd "$probe_dir" || exit 1
      COREPACK_ENABLE_NETWORK=0 "$bin" "$@"
    )
    rc=$?
  else
    case "$bin" in
      *.cjs|*.mjs|*.js)
        command -v node >/dev/null 2>&1 || {
          rm -rf "$probe_dir"
          return 1
        }
        (
          cd "$probe_dir" || exit 1
          COREPACK_ENABLE_NETWORK=0 node "$bin" "$@"
        )
        rc=$?
        ;;
      *)
        rm -rf "$probe_dir"
        return 1
        ;;
    esac
  fi
  rm -rf "$probe_dir"
  return "$rc"
}

pnpm_reported_version() {
  local bin="$1" out="" line=""
  out="$(run_pnpm_bin "$bin" --version 2>/dev/null || true)"
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    [[ -n "$line" ]] || continue
    if [[ "$line" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?$ ]]; then
      printf '%s\n' "$line"
      return 0
    fi
    return 1
  done <<< "$out"
  return 1
}

find_cached_pnpm() {
  local version="$1" root="" name="" cand=""
  for root in \
    "${COREPACK_HOME:-}" \
    "${XDG_CACHE_HOME:+$XDG_CACHE_HOME/node/corepack}" \
    "$HOME/.cache/node/corepack" \
    "$HOME/Library/Caches/node/corepack"; do
    [[ -n "$root" ]] || continue
    for name in pnpm pnpm.exe pnpm.cmd pnpm.cjs pnpm.mjs pnpm.js; do
      cand="$root/v1/pnpm/$version/bin/$name"
      [[ -f "$cand" ]] || continue
      printf '%s\n' "$cand"
      return 0
    done
  done
  return 1
}

activate_pnpm() {
  local bin="$1" name="" dir="" shimdir="" quoted=""
  name="$(basename "$bin")"
  if [[ "$name" == "pnpm" || "$name" == "pnpm.exe" || "$name" == "pnpm.cmd" ]]; then
    dir="${bin%/*}"
    [[ "$dir" != "$bin" ]] || dir="."
    export PATH="$dir:$PATH"
    return 0
  fi
  shimdir="$(mktemp -d "${TMPDIR:-/tmp}/fan-pnpm.XXXXXX")" || die "无法创建 pnpm 临时垫片目录"
  quoted="$(pnpm_shell_quote "$bin")"
  if [[ -x "$bin" ]]; then
    printf '#!/bin/sh\nexec %s "$@"\n' "$quoted" > "$shimdir/pnpm"
  else
    printf '#!/bin/sh\nexec node %s "$@"\n' "$quoted" > "$shimdir/pnpm"
  fi
  chmod 755 "$shimdir/pnpm"
  export PATH="$shimdir:$PATH"
}

setup_pnpm() {
  local raw="" status=0 declared="" path_bin="" path_ver="" cached="" cached_ver="" seen=""
  if [[ -z "${NODE_PM:-}" ]] && array_ready NODE_ARGV && [[ "${#NODE_ARGV[@]}" -gt 0 ]]; then
    NODE_PM="${NODE_ARGV[0]}"
  fi
  [[ "${NODE_PM:-}" == "pnpm" ]] || return 0
  if [[ -n "${WORK_DIR:-}" && -f "$WORK_DIR/package.json" ]]; then
    status=0
    raw="$(read_package_manager_field "$WORK_DIR/package.json")" || status=$?
    if [[ "$status" -eq 1 ]]; then
      die "无法读取 $WORK_DIR/package.json 的 packageManager"
    fi
    if [[ "$status" -eq 0 ]]; then
      declared="$(parse_declared_pnpm "$raw" || true)"
      if [[ -z "$declared" ]]; then
        die "packageManager 必须是 pnpm@<semver> 或 pnpm@<semver>+<hash>，实际是 $raw"
      fi
    fi
  fi
  if [[ -z "$declared" && -n "${PACKAGE_DIR:-}" && -f "$PACKAGE_DIR/package.json" ]]; then
    status=0
    raw="$(read_package_manager_field "$PACKAGE_DIR/package.json")" || status=$?
    if [[ "$status" -eq 1 ]]; then
      die "无法读取 $PACKAGE_DIR/package.json 的 packageManager"
    fi
    if [[ "$status" -eq 0 ]]; then
      declared="$(parse_declared_pnpm "$raw" || true)"
      if [[ -z "$declared" ]]; then
        die "packageManager 必须是 pnpm@<semver> 或 pnpm@<semver>+<hash>，实际是 $raw"
      fi
    fi
  fi
  if [[ -z "$declared" ]]; then
    return 0
  fi
  path_bin="$(command -v pnpm 2>/dev/null || true)"
  if [[ -n "$path_bin" ]] && ! pnpm_is_corepack "$path_bin"; then
    path_ver="$(pnpm_reported_version "$path_bin" || true)"
    if [[ "$path_ver" == "$declared" ]]; then
      activate_pnpm "$path_bin"
      return 0
    fi
    seen="$path_ver"
  fi
  cached="$(find_cached_pnpm "$declared" || true)"
  if [[ -n "$cached" ]]; then
    cached_ver="$(pnpm_reported_version "$cached" || true)"
    if [[ "$cached_ver" == "$declared" ]]; then
      activate_pnpm "$cached"
      return 0
    fi
    if [[ -n "$cached_ver" ]]; then
      seen="$cached_ver"
    fi
  fi
  if [[ -z "$seen" ]]; then
    seen="未找到"
  fi
  die "需要 pnpm $declared，实际看到的是 $seen"
}

run_logged() {
  if ! "$@" >>"$LOG_FILE" 2>&1; then
    tail_log
    die "命令失败: $*"
  fi
}

array_ready() {
  local name="$1"
  declare -p "$name" >/dev/null 2>&1
}

start_java_run() {
  local app_pid
  [[ -d "$REACTOR_DIR" ]] || die "缺少目录 $REACTOR_DIR"
  cd "$REACTOR_DIR"
  if array_ready JAVA_PREPARE_ARGV && [[ "${#JAVA_PREPARE_ARGV[@]}" -gt 0 ]]; then
    run_logged "${JAVA_PREPARE_ARGV[@]}"
  fi
  array_ready JAVA_RUN_ARGV || die "缺少 JAVA_RUN_ARGV"
  [[ "${#JAVA_RUN_ARGV[@]}" -gt 0 ]] || die "缺少 JAVA_RUN_ARGV"
  app_pid="$(launch_in_session "$LOG_FILE" "${JAVA_RUN_ARGV[@]}")"
  valid_pid "$app_pid" || die "$APP_NAME 启动失败"
  printf '%s\n' "$app_pid" > "$LAUNCHER_FILE"
  wait_for_descendant "$app_pid" >/dev/null
}

start_java_jar() {
  local app_pid cmd=()
  [[ -d "$REACTOR_DIR" ]] || die "缺少目录 $REACTOR_DIR"
  cd "$REACTOR_DIR"
  array_ready JAVA_PACKAGE_ARGV || die "缺少 JAVA_PACKAGE_ARGV"
  run_logged "${JAVA_PACKAGE_ARGV[@]}"
  [[ -f "$JAR_PATH" ]] || die "打包后找不到 $JAR_PATH"
  cmd=(java)
  if [[ -n "${JAVA_OPTS:-}" && "$JAVA_OPTS" != "change-me" ]]; then
    # JAVA_OPTS 按空白拆成多个 JVM 参数。
    # shellcheck disable=SC2206
    cmd+=($JAVA_OPTS)
  fi
  cmd+=(-jar "$JAR_PATH")
  rm -f "$LAUNCHER_FILE"
  app_pid="$(launch_in_session "$LOG_FILE" "${cmd[@]}")"
  valid_pid "$app_pid" || die "$APP_NAME 启动失败"
  printf '%s\n' "$app_pid" > "$PID_FILE"
  printf 'jar\n' > "$MODE_FILE"
  sleep 1
  if ! pid_alive "$app_pid" || ! process_matches "$app_pid"; then
    rm -f "$PID_FILE" "$MODE_FILE"
    tail_log
    die "$APP_NAME jar 进程没有留下来"
  fi
}

start_node() {
  local app_pid
  [[ -d "$WORK_DIR" ]] || die "缺少目录 $WORK_DIR"
  [[ -d "$PACKAGE_DIR" ]] || die "缺少目录 $PACKAGE_DIR"
  [[ -n "${APP_CMD_MARKER:-}" ]] || die "缺少 APP_CMD_MARKER"
  cd "$WORK_DIR"
  if [[ -z "${NODE_PM:-}" ]] && array_ready NODE_ARGV && [[ "${#NODE_ARGV[@]}" -gt 0 ]]; then
    NODE_PM="${NODE_ARGV[0]}"
  fi
  if [[ ! -d "$WORK_DIR/node_modules" ]]; then
    [[ -n "${NODE_PM:-}" ]] || die "缺少 NODE_PM"
    run_logged "$NODE_PM" install
  fi
  array_ready NODE_ARGV || die "缺少 NODE_ARGV"
  app_pid="$(launch_in_session "$LOG_FILE" "${NODE_ARGV[@]}")"
  valid_pid "$app_pid" || die "$APP_NAME 启动失败"
  printf '%s\n' "$app_pid" > "$LAUNCHER_FILE"
  wait_for_descendant "$app_pid" >/dev/null
}

print_running() {
  local mode pid launcher port
  mode="$(tr -d '[:space:]' < "$MODE_FILE" 2>/dev/null || echo unknown)"
  pid="$(read_pid_file "$PID_FILE")"
  launcher="$(read_pid_file "$LAUNCHER_FILE")"
  port="$(app_port)"
  echo "$APP_NAME mode=$mode pid=${pid:-none} launcher=${launcher:-none} port=${port:-none} log=$LOG_FILE config=$ENV_FILE"
}

usage_and_exit() {
  if [[ "$APP_KIND" == "java" ]]; then
    echo "用法: $(basename "$0") [run|jar]" >&2
  else
    echo "用法: $(basename "$0") [run]" >&2
  fi
  exit 2
}

runtime_start() {
  local mode="run" app_pid=""
  runtime_prepare
  if [[ $# -ge 1 ]]; then
    mode="$1"
  fi
  case "$mode" in
    run|jar) ;;
    *) usage_and_exit ;;
  esac
  if [[ "$APP_KIND" != "java" && "$mode" == "jar" ]]; then
    echo "$APP_NAME 没有 jar 模式" >&2
    usage_and_exit
  fi
  runtime_stop
  ensure_env_file
  load_env_file "$ENV_FILE"
  setup_java
  setup_maven
  refuse_port_conflict
  printf '\n===== %s %s =====\n' "$mode" "$(date '+%Y-%m-%d %H:%M:%S')" >> "$LOG_FILE"
  if [[ "$APP_KIND" == "java" && "$mode" == "jar" ]]; then
    start_java_jar
    app_pid="$(read_pid_file "$PID_FILE")"
  elif [[ "$APP_KIND" == "java" ]]; then
    start_java_run
    app_pid="$(read_pid_file "$PID_FILE")"
  else
    setup_pnpm
    start_node
    app_pid="$(read_pid_file "$PID_FILE")"
  fi
  confirm_port "$app_pid"
  if [[ -n "$(app_port)" ]]; then
    print_running
  fi
}

runtime_restart() {
  local mode="run"
  runtime_prepare
  if [[ $# -ge 1 ]]; then
    case "$1" in
      run|jar) mode="$1" ;;
      *) usage_and_exit ;;
    esac
  elif [[ -f "$MODE_FILE" ]]; then
    mode="$(tr -d '[:space:]' < "$MODE_FILE")"
  fi
  if [[ "$APP_KIND" != "java" && "$mode" == "jar" ]]; then
    echo "$APP_NAME 没有 jar 模式" >&2
    usage_and_exit
  fi
  runtime_start "$mode"
}

runtime_status() {
  local pid
  runtime_prepare
  ensure_env_file
  load_env_file "$ENV_FILE"
  pid="$(read_pid_file "$PID_FILE")"
  if [[ -n "$pid" ]] && pid_alive "$pid" && process_matches "$pid"; then
    print_running
    return 0
  fi
  echo "$APP_NAME: stopped port=$(app_port)"
}
