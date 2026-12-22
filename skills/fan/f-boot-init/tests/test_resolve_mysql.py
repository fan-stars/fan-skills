import importlib.util
import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "resolve_mysql.py"
SECRET = "super-secret-mysql-pass"
IMPORT_FILES = (
    "fan-module-system.sql",
    "fan-module-infra.sql",
    "fan-quartz.sql",
)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load_module():
    spec = importlib.util.spec_from_file_location("resolve_mysql_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def free_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class Listener:
    def __init__(self, port):
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", port))
        self.sock.listen(8)

    def close(self):
        self.sock.close()


def write_stub(path, body):
    write(path, "#!/bin/sh\n" + body)
    path.chmod(0o755)


def docker_stub(bin_dir, log_path, state_path):
    body = r"""
LOG="__LOG__"
STATE="__STATE__"
printf '%s\n' "$*" >> "$LOG"
cmd="$1"
shift
if [ "$cmd" = "ps" ]; then
  all=0
  for arg in "$@"; do
    if [ "$arg" = "-a" ] || [ "$arg" = "--all" ]; then
      all=1
    fi
  done
  python3 - "$STATE" "$all" <<'PY'
import json, sys
state = json.load(open(sys.argv[1], encoding="utf-8"))
show_all = sys.argv[2] == "1"
for item in state.get("containers", []):
    running = item.get("running", False)
    if not show_all and not running:
        continue
    ports = item.get("ports", "") if running else ""
    status = "Up 1 hour" if running else "Exited (0) 1 hour ago"
    print("%s\t%s\t%s\t%s" % (item.get("id", item["name"]), item["name"], status, ports))
PY
  exit 0
fi
if [ "$cmd" = "inspect" ]; then
  name=""
  for arg in "$@"; do
    case "$arg" in
      --format|--format=*) ;;
      -*) ;;
      *) name="$arg" ;;
    esac
  done
  python3 - "$STATE" "$name" <<'PY'
import json, sys
state = json.load(open(sys.argv[1], encoding="utf-8"))
name = sys.argv[2]
for item in state.get("containers", []):
    if item["name"] == name or item.get("id") == name:
        print(json.dumps(item.get("inspect", {})))
        raise SystemExit(0)
print("Error: No such object: %s" % name, file=sys.stderr)
raise SystemExit(1)
PY
  exit $?
fi
if [ "$cmd" = "exec" ]; then
  while [ $# -gt 0 ]; do
    case "$1" in
      -i|-t|-it|-ti) shift ;;
      -e)
        shift
        if [ $# -gt 0 ]; then
          shift
        fi
        ;;
      *) break ;;
    esac
  done
  container="$1"
  shift
  if [ "$1" = "mysql" ]; then
    shift
  fi
  FAKE_MYSQL_CONTAINER="$container" exec "__MYSQL__" "$@"
fi
printf 'unsupported docker command: %s\n' "$cmd" >&2
exit 1
"""
    write_stub(
        bin_dir / "docker",
        body.replace("__LOG__", str(log_path))
        .replace("__STATE__", str(state_path))
        .replace("__MYSQL__", str(bin_dir / "mysql")),
    )


def mysql_stub(bin_dir, log_path, db_path):
    body = r"""
LOG="__LOG__"
DBS="__DBS__"
printf 'MYSQL' >> "$LOG"
for arg in "$@"; do
  printf ' %s' "$arg" >> "$LOG"
done
printf '\n' >> "$LOG"
if [ "${MYSQL_PWD-}" = "super-secret-mysql-pass" ]; then
  printf 'MYSQL_PWD_MATCH\n' >> "$LOG"
fi
sql=""
db=""
port=""
prev=""
for arg in "$@"; do
  if [ "$prev" = "-e" ] || [ "$prev" = "--execute" ]; then
    sql="$arg"
  fi
  if [ "$prev" = "-D" ] || [ "$prev" = "--database" ]; then
    db="$arg"
  fi
  if [ "$prev" = "-P" ] || [ "$prev" = "--port" ]; then
    port="$arg"
  fi
  case "$arg" in
    --database=*) db="${arg#--database=}" ;;
  esac
  prev="$arg"
done
from_exec=0
if [ -n "$sql" ]; then
  from_exec=1
fi
if [ -z "$sql" ] && [ ! -t 0 ]; then
  sql=$(cat)
  printf 'STDIN %s\n' "$sql" >> "$LOG"
fi
python3 - "$DBS" "$sql" "$db" "$LOG" "$port" "$from_exec" <<'PY'
import os, socket, sys
dbs_path, sql, db, log_path, port, from_exec = sys.argv[1:7]
sql = sql or ""
existing = []
if os.path.exists(dbs_path):
    existing = [line.strip() for line in open(dbs_path, encoding="utf-8") if line.strip()]
upper = sql.upper()
if from_exec == "1" and "SELECT 1" in upper and port:
    sock = socket.socket()
    sock.settimeout(0.3)
    try:
        sock.connect(("127.0.0.1", int(port)))
    except OSError:
        raise SystemExit(1)
    finally:
        sock.close()
    print("1")
    raise SystemExit(0)
if "SHOW DATABASES" in upper or "INFORMATION_SCHEMA.SCHEMATA" in upper:
    name = None
    if "LIKE" in upper:
        start = sql.upper().rfind("LIKE")
        rest = sql[start + 4 :].strip().strip(";").strip().strip("'").strip('"')
        name = rest.replace("\\_", "_").replace("\\%", "%")
    elif "=" in sql:
        name = sql.split("=")[-1].strip().strip(";").strip().strip("'").strip('"')
    if name is None:
        for item in existing:
            print(item)
    elif name in existing:
        print(name)
    raise SystemExit(0)
if "CREATE DATABASE" in upper:
    token = sql.replace("`", " ").replace(";", " ")
    parts = token.split()
    created = None
    for index, part in enumerate(parts):
        if part.upper() == "DATABASE" and index + 1 < len(parts):
            created = parts[index + 1]
            break
    if created:
        if created not in existing:
            existing.append(created)
            open(dbs_path, "w", encoding="utf-8").write("\n".join(existing) + "\n")
        open(log_path, "a", encoding="utf-8").write("CREATED %s\n" % created)
    raise SystemExit(0)
if db:
    open(log_path, "a", encoding="utf-8").write("IMPORT %s\n" % db)
    marker = ""
    for line in sql.splitlines():
        if line.startswith("-- FILE:"):
            marker = line.split(":", 1)[1].strip()
            break
    if marker:
        open(log_path, "a", encoding="utf-8").write("FILE %s\n" % marker)
    raise SystemExit(0)
if "SELECT 1" in upper or sql.strip() == "":
    print("1")
    raise SystemExit(0)
raise SystemExit(0)
PY
"""
    write_stub(
        bin_dir / "mysql",
        body.replace("__LOG__", str(log_path)).replace("__DBS__", str(db_path)),
    )


def write_compose_dir(directory, host_port, password, container="fan-mysql", env_password=None):
    write(
        directory / "docker-compose.yml",
        "\n".join(
            [
                "services:",
                "  mysql:",
                "    image: mysql:8.0",
                "    container_name: {}".format(container),
                "    ports:",
                '      - "{}:3306"'.format(host_port),
                "    environment:",
                "      MYSQL_ROOT_PASSWORD: {}".format(password),
                "",
            ]
        ),
    )
    if env_password is not None:
        write(directory / ".env", "MYSQL_ROOT_PASSWORD={}\n".format(env_password))


def container_state(name, host_port, running=True, password=SECRET, workdir=None):
    inspect = {
        "Name": "/" + name,
        "Config": {
            "Env": [
                "MYSQL_ROOT_PASSWORD={}".format(password),
                "PATH=/usr/bin",
            ],
            "Labels": {},
        },
        "HostConfig": {
            "PortBindings": {
                "3306/tcp": [{"HostIp": "0.0.0.0", "HostPort": str(host_port)}]
            }
        },
        "NetworkSettings": {
            "Ports": (
                {
                    "3306/tcp": [{"HostIp": "0.0.0.0", "HostPort": str(host_port)}]
                }
                if running
                else {}
            )
        },
        "State": {"Running": running, "Status": "running" if running else "exited"},
    }
    if workdir:
        inspect["Config"]["Labels"] = {
            "com.docker.compose.project.working_dir": str(workdir),
        }
    return {
        "id": name + "-id",
        "name": name,
        "running": running,
        "ports": "0.0.0.0:{}->3306/tcp".format(host_port) if running else "",
        "inspect": inspect,
    }


class ResolveMysqlTest(unittest.TestCase):
    def setUp(self):
        if not SCRIPT.is_file():
            self.fail("resolve_mysql.py is missing")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.bin_dir = self.root / "bin"
        self.bin_dir.mkdir()
        self.docker_log = self.root / "docker.log"
        self.mysql_log = self.root / "mysql.log"
        self.db_path = self.root / "databases.txt"
        self.state_path = self.root / "docker-state.json"
        write(self.db_path, "")
        write(self.docker_log, "")
        write(self.mysql_log, "")
        self.write_state([])
        mysql_stub(self.bin_dir, self.mysql_log, self.db_path)
        docker_stub(self.bin_dir, self.docker_log, self.state_path)
        self.path_before = os.environ.get("PATH", "")
        os.environ["PATH"] = str(self.bin_dir) + os.pathsep + self.path_before
        self.mysql_pwd_before = os.environ.pop("MYSQL_PWD", None)
        self.listeners = []

    def tearDown(self):
        for listener in self.listeners:
            listener.close()
        os.environ["PATH"] = self.path_before
        if self.mysql_pwd_before is None:
            os.environ.pop("MYSQL_PWD", None)
        else:
            os.environ["MYSQL_PWD"] = self.mysql_pwd_before
        self.temp.cleanup()

    def write_state(self, containers):
        write(self.state_path, json.dumps({"containers": containers}))

    def listen(self, port):
        listener = Listener(port)
        self.listeners.append(listener)
        return listener

    def module(self):
        return load_module()

    def run_cli(self, *args, extra_env=None):
        env = os.environ.copy()
        env["PATH"] = str(self.bin_dir) + os.pathsep + env.get("PATH", "")
        env.pop("MYSQL_PWD", None)
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )

    def sql_dir(self):
        directory = self.root / "sql"
        directory.mkdir()
        for name in IMPORT_FILES + ("fan-drop.sql",):
            write(directory / name, "-- FILE:{}\nSELECT 1;\n".format(name))
        return directory

    def test_docker_dir_only_parses_that_directory(self):
        docker_port = free_port()
        other_port = free_port()
        docker_dir = self.root / "mysql-dir"
        docker_dir.mkdir()
        write_compose_dir(docker_dir, docker_port, "compose-pass", env_password=SECRET)
        other_dir = self.root / "other-mysql"
        other_dir.mkdir()
        write_compose_dir(other_dir, other_port, "other-pass", container="other-mysql")
        self.write_state(
            [
                container_state("fan-mysql", docker_port, workdir=docker_dir),
                container_state("other-mysql", other_port, workdir=other_dir),
            ]
        )
        result = self.module().discover_mysql(str(docker_dir))
        self.assertEqual(result["source"], "docker-dir")
        self.assertFalse(result["need_choice"])
        names = [item.get("container") for item in result["candidates"]]
        self.assertEqual(names, ["fan-mysql"])
        self.assertEqual(result["candidates"][0]["port"], docker_port)
        dumped = json.dumps(result)
        self.assertNotIn(SECRET, dumped)
        self.assertNotIn("compose-pass", dumped)
        self.assertNotIn("other-mysql", dumped)
        self.assertEqual(result["candidates"][0]["password_source"], "env")

    def test_discovered_container_prefers_inspect_password(self):
        docker_port = free_port()
        host_port = free_port()
        docker_dir = self.root / "mysql-dir"
        docker_dir.mkdir()
        write_compose_dir(docker_dir, docker_port, "compose-pass", env_password="env-secret")
        self.write_state(
            [
                container_state(
                    "fan-mysql",
                    docker_port,
                    password="inspect-secret",
                    workdir=docker_dir,
                )
            ]
        )
        result = self.module().discover_mysql(None, host_port=host_port)
        self.assertEqual(result["source"], "docker")
        self.assertEqual(result["candidates"][0]["password_source"], "inspect")
        dumped = json.dumps(result)
        self.assertNotIn("inspect-secret", dumped)
        self.assertNotIn("env-secret", dumped)
        self.assertNotIn("compose-pass", dumped)

    def test_discovered_container_falls_back_to_compose_env_password(self):
        docker_port = free_port()
        host_port = free_port()
        docker_dir = self.root / "mysql-dir"
        docker_dir.mkdir()
        write_compose_dir(docker_dir, docker_port, "compose-pass", env_password="env-secret")
        state = container_state(
            "fan-mysql",
            docker_port,
            password="inspect-secret",
            workdir=docker_dir,
        )
        state["inspect"]["Config"]["Env"] = ["PATH=/usr/bin"]
        self.write_state([state])
        result = self.module().discover_mysql(None, host_port=host_port)
        self.assertEqual(result["candidates"][0]["password_source"], "env")
        dumped = json.dumps(result)
        self.assertNotIn("env-secret", dumped)

    def test_docker_published_port_is_not_host_mysql(self):
        docker_port = free_port()
        self.listen(docker_port)
        self.write_state([container_state("fan-mysql", docker_port)])
        result = self.module().discover_mysql(None, host_port=docker_port)
        self.assertEqual(result["source"], "docker")
        self.assertFalse(result["need_choice"])
        sources = [item.get("source") for item in result["candidates"]]
        self.assertEqual(sources, ["docker"])
        self.assertEqual(result["candidates"][0]["port"], docker_port)
        self.assertNotIn("host", sources)

    def test_docker_and_host_require_choice(self):
        docker_port = free_port()
        host_port = free_port()
        self.listen(docker_port)
        self.listen(host_port)
        self.write_state([container_state("fan-mysql", docker_port)])
        result = self.module().discover_mysql(None, host_port=host_port)
        self.assertTrue(result["need_choice"])
        sources = sorted(item.get("source") for item in result["candidates"])
        self.assertEqual(sources, ["docker", "host"])
        self.assertNotEqual(result.get("selected"), result["candidates"][0])
        self.assertIsNone(result.get("selected"))

    def test_multiple_docker_mysql_require_choice(self):
        port_a = free_port()
        port_b = free_port()
        host_port = free_port()
        self.write_state(
            [
                container_state("mysql-a", port_a),
                container_state("mysql-b", port_b),
            ]
        )
        result = self.module().discover_mysql(None, host_port=host_port)
        self.assertTrue(result["need_choice"])
        names = sorted(item.get("container") for item in result["candidates"])
        self.assertEqual(names, ["mysql-a", "mysql-b"])
        self.assertIsNone(result.get("selected"))

    def test_existing_init_database_does_not_import(self):
        host_port = free_port()
        write(self.db_path, "fan_haoyi_init\n")
        sql_dir = self.sql_dir()
        module = self.module()
        with self.assertRaises(Exception):
            module.create_and_import(
                "fan_haoyi_init",
                sql_dir=str(sql_dir),
                source="host",
                host="127.0.0.1",
                port=host_port,
                username="root",
                password=SECRET,
            )
        log = self.mysql_log.read_text(encoding="utf-8")
        self.assertNotIn("CREATED fan_haoyi_init", log)
        self.assertNotIn("FILE fan-module-system.sql", log)
        self.assertNotIn("FILE fan-module-infra.sql", log)
        self.assertNotIn("FILE fan-quartz.sql", log)
        self.assertNotIn(SECRET, log)

    def test_illegal_database_name_fails(self):
        sql_dir = self.sql_dir()
        module = self.module()
        with self.assertRaises(Exception):
            module.create_and_import(
                "fan-haoyi",
                sql_dir=str(sql_dir),
                source="host",
                host="127.0.0.1",
                port=free_port(),
                username="root",
                password=SECRET,
            )
        log = self.mysql_log.read_text(encoding="utf-8")
        self.assertEqual(log, "")
        with self.assertRaises(Exception):
            module.database_exists(
                "fan-haoyi",
                source="host",
                host="127.0.0.1",
                port=free_port(),
                username="root",
                password=SECRET,
            )

    def test_import_order_skips_drop_sql(self):
        host_port = free_port()
        sql_dir = self.sql_dir()
        self.module().create_and_import(
            "fan_haoyi",
            sql_dir=str(sql_dir),
            source="host",
            host="127.0.0.1",
            port=host_port,
            username="root",
            password="",
        )
        log = self.mysql_log.read_text(encoding="utf-8")
        files = [
            line.split(" ", 1)[1]
            for line in log.splitlines()
            if line.startswith("FILE ")
        ]
        self.assertEqual(list(IMPORT_FILES), files)
        self.assertNotIn("fan-drop.sql", log)
        self.assertIn("CREATED fan_haoyi", log)

    def test_cli_prints_one_json_line_without_password(self):
        docker_port = free_port()
        docker_dir = self.root / "mysql-dir"
        docker_dir.mkdir()
        write_compose_dir(docker_dir, docker_port, "compose-pass", env_password=SECRET)
        self.write_state([container_state("fan-mysql", docker_port, workdir=docker_dir)])
        proc = self.run_cli("--docker-dir", str(docker_dir), "--database-name", "fan_haoyi")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        lines = [line for line in proc.stdout.splitlines() if line.strip()]
        self.assertEqual(len(lines), 1)
        payload = json.loads(lines[0])
        self.assertEqual(payload["source"], "docker-dir")
        self.assertIn("candidates", payload)
        self.assertIn("need_choice", payload)
        self.assertNotIn(SECRET, proc.stdout)
        self.assertNotIn(SECRET, proc.stderr)
        self.assertNotIn("compose-pass", proc.stdout)
        self.assertNotIn("compose-pass", proc.stderr)

    def test_cli_illegal_name_and_existing_db_exit_nonzero(self):
        host_port = free_port()
        sql_dir = self.sql_dir()
        write(self.db_path, "fan_haoyi_init\n")
        illegal = self.run_cli(
            "--database-name",
            "fan-haoyi",
            "--host-port",
            str(host_port),
            "--sql-dir",
            str(sql_dir),
            extra_env={"MYSQL_PWD": SECRET},
        )
        self.assertNotEqual(illegal.returncode, 0)
        self.assertNotIn(SECRET, illegal.stdout)
        self.assertNotIn(SECRET, illegal.stderr)
        existing = self.run_cli(
            "--database-name",
            "fan_haoyi_init",
            "--host-port",
            str(host_port),
            "--sql-dir",
            str(sql_dir),
            extra_env={"MYSQL_PWD": SECRET},
        )
        self.assertNotEqual(existing.returncode, 0)
        log = self.mysql_log.read_text(encoding="utf-8")
        self.assertNotIn("FILE fan-module-system.sql", log)
        self.assertNotIn(SECRET, existing.stdout)
        self.assertNotIn(SECRET, existing.stderr)

    def test_cli_refuses_import_before_choice(self):
        port_a = free_port()
        port_b = free_port()
        host_port = free_port()
        sql_dir = self.sql_dir()
        self.write_state(
            [
                container_state("mysql-a", port_a),
                container_state("mysql-b", port_b),
            ]
        )
        proc = self.run_cli(
            "--database-name",
            "fan_haoyi",
            "--host-port",
            str(host_port),
            "--sql-dir",
            str(sql_dir),
            extra_env={"MYSQL_PWD": SECRET},
        )
        self.assertNotEqual(proc.returncode, 0)
        log = self.mysql_log.read_text(encoding="utf-8")
        self.assertNotIn("CREATED fan_haoyi", log)
        self.assertNotIn("FILE fan-module-system.sql", log)
        self.assertNotIn(SECRET, proc.stdout)
        self.assertNotIn(SECRET, proc.stderr)

    def test_stopped_docker_mysql_listed_when_nothing_running(self):
        docker_port = free_port()
        host_port = free_port()
        self.write_state([container_state("fan-mysql", docker_port, running=False)])
        result = self.module().discover_mysql(None, host_port=host_port)
        self.assertTrue(result["need_choice"])
        self.assertEqual(result["candidates"][0]["container"], "fan-mysql")
        self.assertEqual(result["candidates"][0]["port"], docker_port)
        self.assertFalse(result["candidates"][0]["running"])
        self.assertIsNone(result.get("selected"))
        docker_log = self.docker_log.read_text(encoding="utf-8")
        self.assertIn("inspect", docker_log)

    def test_database_exists_uses_docker_exec_and_host_client(self):
        docker_port = free_port()
        host_port = free_port()
        write(self.db_path, "fan_haoyi\n")
        module = self.module()
        self.assertTrue(
            module.database_exists(
                "fan_haoyi",
                source="docker",
                container="fan-mysql",
                password=SECRET,
            )
        )
        docker_log = self.docker_log.read_text(encoding="utf-8")
        self.assertIn("exec", docker_log)
        self.assertTrue(
            module.database_exists(
                "fan_haoyi",
                source="host",
                host="127.0.0.1",
                port=host_port,
                username="root",
                password="",
            )
        )
        self.assertFalse(
            module.database_exists(
                "missing_db",
                source="docker-dir",
                container="fan-mysql",
                port=docker_port,
                password=SECRET,
            )
        )

    def test_unresolved_compose_password_is_missing(self):
        cases = (
            ("${MYSQL_ROOT_PASSWORD}", "brace"),
            ("$MYSQL_ROOT_PASSWORD", "bare"),
        )
        for password, label in cases:
            with self.subTest(password=password):
                docker_port = free_port()
                docker_dir = self.root / ("mysql-" + label)
                docker_dir.mkdir()
                write_compose_dir(docker_dir, docker_port, password)
                result = self.module().discover_mysql(str(docker_dir))
                candidate = result["candidates"][0]
                self.assertFalse(candidate["has_password"])
                self.assertEqual(candidate["password_source"], "missing")
                self.assertFalse(candidate["password_empty"])
                dumped = json.dumps(result)
                self.assertNotIn(password, dumped)

    def test_compose_default_password_form_is_not_literal_placeholder(self):
        docker_port = free_port()
        docker_dir = self.root / "mysql-default"
        docker_dir.mkdir()
        placeholder = "${MYSQL_ROOT_PASSWORD:-fallback-secret}"
        write_compose_dir(docker_dir, docker_port, placeholder)
        parsed = self.module()._parse_docker_dir(str(docker_dir))
        self.assertIsNone(parsed["password"])
        self.assertFalse(parsed["has_password"])
        self.assertEqual(parsed["password_source"], "missing")
        result = self.module().discover_mysql(str(docker_dir))
        candidate = result["candidates"][0]
        self.assertFalse(candidate["has_password"])
        self.assertEqual(candidate["password_source"], "missing")
        dumped = json.dumps(result)
        self.assertNotIn(placeholder, dumped)
        self.assertNotIn("fallback-secret", dumped)

    def test_compose_password_interpolates_from_env_file(self):
        docker_port = free_port()
        docker_dir = self.root / "mysql-dir"
        docker_dir.mkdir()
        write_compose_dir(
            docker_dir,
            docker_port,
            "${MYSQL_ROOT_PASSWORD}",
            env_password=SECRET,
        )
        parsed = self.module()._parse_docker_dir(str(docker_dir))
        self.assertEqual(parsed["password"], SECRET)
        self.assertTrue(parsed["has_password"])
        self.assertEqual(parsed["password_source"], "env")
        result = self.module().discover_mysql(str(docker_dir))
        self.assertTrue(result["candidates"][0]["has_password"])
        self.assertNotIn(SECRET, json.dumps(result))

    def test_cli_reads_password_from_mysql_pwd_or_file(self):
        host_port = free_port()
        self.listen(host_port)
        write(self.db_path, "fan_haoyi\n")
        password_file = self.root / "mysql.pwd"
        write(password_file, SECRET + "\n")
        via_env = self.run_cli(
            "--database-name",
            "fan_haoyi",
            "--host-port",
            str(host_port),
            extra_env={"MYSQL_PWD": SECRET},
        )
        self.assertEqual(via_env.returncode, 0, via_env.stdout + via_env.stderr)
        env_payload = json.loads(via_env.stdout.splitlines()[0])
        self.assertTrue(env_payload["database_exists"])
        self.assertNotIn(SECRET, via_env.stdout)
        self.assertNotIn(SECRET, via_env.stderr)
        env_log = self.mysql_log.read_text(encoding="utf-8")
        self.assertIn("MYSQL_PWD_MATCH", env_log)
        self.assertNotIn(SECRET, env_log)
        write(self.mysql_log, "")
        via_file = self.run_cli(
            "--database-name",
            "fan_haoyi",
            "--host-port",
            str(host_port),
            "--password-file",
            str(password_file),
        )
        self.assertEqual(via_file.returncode, 0, via_file.stdout + via_file.stderr)
        payload = json.loads(via_file.stdout.splitlines()[0])
        self.assertTrue(payload["database_exists"])
        self.assertNotIn(SECRET, via_file.stdout)
        self.assertNotIn(SECRET, via_file.stderr)
        file_log = self.mysql_log.read_text(encoding="utf-8")
        self.assertIn("MYSQL_PWD_MATCH", file_log)
        self.assertNotIn(SECRET, file_log)

    def test_cli_pins_host_after_docker_and_host_choice(self):
        docker_port = free_port()
        host_port = free_port()
        self.listen(docker_port)
        self.listen(host_port)
        self.write_state([container_state("fan-mysql", docker_port)])
        before = self.run_cli("--host-port", str(host_port), "--database-name", "fan_haoyi")
        self.assertEqual(before.returncode, 0, before.stdout + before.stderr)
        before_payload = json.loads(before.stdout.splitlines()[0])
        self.assertTrue(before_payload["need_choice"])
        self.assertNotIn("database_exists", before_payload)
        pinned = self.run_cli(
            "--source",
            "host",
            "--host-port",
            str(host_port),
            "--database-name",
            "fan_haoyi",
        )
        self.assertEqual(pinned.returncode, 0, pinned.stdout + pinned.stderr)
        payload = json.loads(pinned.stdout.splitlines()[0])
        self.assertFalse(payload["need_choice"])
        self.assertEqual(payload["selected"]["source"], "host")
        self.assertEqual(payload["selected"]["port"], host_port)
        self.assertIn("database_exists", payload)

    def test_cli_pins_directoryless_docker_after_choice(self):
        port_a = free_port()
        port_b = free_port()
        host_port = free_port()
        self.write_state(
            [
                container_state("mysql-a", port_a, password=SECRET),
                container_state("mysql-b", port_b, password=SECRET),
            ]
        )
        before = self.run_cli("--host-port", str(host_port), "--database-name", "fan_haoyi")
        self.assertEqual(before.returncode, 0, before.stdout + before.stderr)
        self.assertTrue(json.loads(before.stdout.splitlines()[0])["need_choice"])
        pinned = self.run_cli(
            "--source",
            "docker",
            "--container",
            "mysql-a",
            "--database-name",
            "fan_haoyi",
            extra_env={"MYSQL_PWD": SECRET},
        )
        self.assertEqual(pinned.returncode, 0, pinned.stdout + pinned.stderr)
        payload = json.loads(pinned.stdout.splitlines()[0])
        self.assertFalse(payload["need_choice"])
        self.assertEqual(payload["selected"]["source"], "docker")
        self.assertEqual(payload["selected"]["container"], "mysql-a")
        self.assertIn("database_exists", payload)
        self.assertNotIn(SECRET, pinned.stdout)
        self.assertNotIn(SECRET, pinned.stderr)

    def test_cli_imports_after_host_pin(self):
        docker_port = free_port()
        host_port = free_port()
        sql_dir = self.sql_dir()
        self.listen(docker_port)
        self.listen(host_port)
        self.write_state([container_state("fan-mysql", docker_port)])
        proc = self.run_cli(
            "--source",
            "host",
            "--host-port",
            str(host_port),
            "--database-name",
            "fan_haoyi",
            "--sql-dir",
            str(sql_dir),
            extra_env={"MYSQL_PWD": ""},
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        log = self.mysql_log.read_text(encoding="utf-8")
        self.assertIn("CREATED fan_haoyi", log)
        files = [
            line.split(" ", 1)[1]
            for line in log.splitlines()
            if line.startswith("FILE ")
        ]
        self.assertEqual(list(IMPORT_FILES), files)

    def test_cli_imports_after_directoryless_docker_pin(self):
        port_a = free_port()
        port_b = free_port()
        sql_dir = self.sql_dir()
        self.write_state(
            [
                container_state("mysql-a", port_a, password=SECRET),
                container_state("mysql-b", port_b, password=SECRET),
            ]
        )
        proc = self.run_cli(
            "--source",
            "docker",
            "--container",
            "mysql-a",
            "--database-name",
            "fan_haoyi",
            "--sql-dir",
            str(sql_dir),
            extra_env={"MYSQL_PWD": SECRET},
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        docker_log = self.docker_log.read_text(encoding="utf-8")
        self.assertIn("exec", docker_log)
        self.assertIn("mysql-a", docker_log)
        log = self.mysql_log.read_text(encoding="utf-8")
        self.assertIn("CREATED fan_haoyi", log)
        files = [
            line.split(" ", 1)[1]
            for line in log.splitlines()
            if line.startswith("FILE ")
        ]
        self.assertEqual(list(IMPORT_FILES), files)
        self.assertNotIn(SECRET, proc.stdout)
        self.assertNotIn(SECRET, proc.stderr)

    def test_cli_password_flag_still_redacts(self):
        host_port = free_port()
        sql_dir = self.sql_dir()
        proc = self.run_cli(
            "--database-name",
            "fan-haoyi",
            "--host-port",
            str(host_port),
            "--sql-dir",
            str(sql_dir),
            "--password",
            SECRET,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn(SECRET, proc.stdout)
        self.assertNotIn(SECRET, proc.stderr)


if __name__ == "__main__":
    unittest.main()
