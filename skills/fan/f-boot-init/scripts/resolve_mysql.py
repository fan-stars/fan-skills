#!/usr/bin/env python3
"""只读查找 MySQL，并在授权后建库、按基线顺序导入。不写工作区文件，不输出口令。"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")
COMPOSE_NAMES = ("docker-compose.yml", "docker-compose.yaml", "compose.yaml")
IMPORT_FILES = (
    "fan-module-system.sql",
    "fan-module-infra.sql",
    "fan-quartz.sql",
)
CONTAINER_MYSQL_PORT = 3306
DEFAULT_HOST_PORT = 3306
DEFAULT_USER = "root"
COMMAND_TIMEOUT = 30
PORT_LINE_RE = re.compile(
    r"(?:(?P<ip>\d{1,3}(?:\.\d{1,3}){3}|\[::\]|:::)?(?P<published>\d+)->)?"
    r"(?P<target>\d+)/(?:tcp|udp)"
)
ENV_LINE_RE = re.compile(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$")
INTERPOLATE_RE = re.compile(
    r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?:(:?-)([^}]*))?\}"
    r"|\$([A-Za-z_][A-Za-z0-9_]*)"
)
UNRESOLVED_PASSWORD_RE = re.compile(r"\$\{[^}]*\}|\$[A-Za-z_][A-Za-z0-9_]*")


class ResolveError(Exception):
    pass


def _text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _redact(text, secrets):
    redacted = _text(text)
    for secret in secrets:
        if secret:
            redacted = redacted.replace(secret, "***")
    return redacted


def _run(argv, *, env=None, stdin=None, secrets=()):
    try:
        result = subprocess.run(
            argv,
            input=stdin,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            timeout=COMMAND_TIMEOUT,
            check=False,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as error:
        raise ResolveError("command not found: {}".format(argv[0])) from error
    except subprocess.TimeoutExpired as error:
        raise ResolveError("command timed out: {}".format(argv[0])) from error
    except OSError as error:
        raise ResolveError("command failed to start: {}".format(argv[0])) from error
    stdout = _redact(result.stdout, secrets)
    stderr = _redact(result.stderr, secrets)
    if result.returncode != 0:
        detail = stderr.strip() or stdout.strip() or "exit {}".format(result.returncode)
        raise ResolveError("{} failed: {}".format(argv[0], detail))
    return stdout


def _which(name):
    return shutil.which(name)


def _read_env_file(path):
    values = {}
    if not path.is_file():
        return values
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ResolveError("cannot read {}: {}".format(path.name, error)) from error
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = ENV_LINE_RE.match(line)
        if match is None:
            continue
        value = match.group(2)
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        values[match.group(1)] = value
    return values


def _interpolate(value, env_map):
    if not isinstance(value, str):
        return value

    def replace(match):
        brace_key = match.group(1)
        if brace_key is not None:
            operator = match.group(2)
            default = match.group(3)
            if brace_key in env_map:
                current = env_map[brace_key]
                if operator == ":-" and current == "":
                    return default if default is not None else ""
                return current
            if operator in (":-", "-"):
                return default if default is not None else ""
            return match.group(0)
        key = match.group(4)
        if key in env_map:
            return env_map[key]
        return match.group(0)

    return INTERPOLATE_RE.sub(replace, value)


def _unresolved_password(value):
    return isinstance(value, str) and UNRESOLVED_PASSWORD_RE.search(value) is not None


def _password_vars(value):
    names = []
    if not isinstance(value, str):
        return names
    for match in INTERPOLATE_RE.finditer(value):
        names.append(match.group(1) or match.group(4))
    return names


def _normalize_found_password(password, source, raw=None, env_map=None):
    if password is None or _unresolved_password(password):
        return None, "missing", False, False
    probe = raw if raw is not None else password
    if env_map is not None:
        for name in _password_vars(probe):
            if name not in env_map:
                return None, "missing", False, False
    return password, source, password == "", True


def _load_compose(directory):
    directory = Path(directory)
    compose_path = None
    for name in COMPOSE_NAMES:
        candidate = directory / name
        if candidate.is_file():
            compose_path = candidate
            break
    if compose_path is None:
        raise ResolveError("compose file not found in docker dir")
    if yaml is None:
        raise ResolveError("PyYAML is required to parse compose files")
    try:
        data = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ResolveError("cannot parse compose file: {}".format(error)) from error
    if not isinstance(data, dict):
        raise ResolveError("compose file root must be a mapping")
    return data


def _service_env_raw(service):
    found = {}
    environment = service.get("environment")
    if isinstance(environment, dict):
        for key, value in environment.items():
            if value is None:
                continue
            found[str(key)] = str(value)
    elif isinstance(environment, list):
        for item in environment:
            if not isinstance(item, str) or "=" not in item:
                continue
            key, value = item.split("=", 1)
            found[key] = value
    return found


def _service_env(service, env_map):
    found = {}
    for key, value in _service_env_raw(service).items():
        found[key] = _interpolate(value, env_map)
    return found


def _published_host_port(mapping, env_map):
    if isinstance(mapping, dict):
        target = mapping.get("target")
        published = mapping.get("published")
        if str(target) != str(CONTAINER_MYSQL_PORT) or published in (None, ""):
            return None
        return int(_interpolate(str(published), env_map))
    text = _interpolate(str(mapping).strip().strip('"').strip("'"), env_map)
    if "/" in text:
        text = text.split("/", 1)[0]
    parts = text.split(":")
    if len(parts) == 2 and parts[1] == str(CONTAINER_MYSQL_PORT):
        return int(parts[0])
    if len(parts) == 3 and parts[2] == str(CONTAINER_MYSQL_PORT):
        return int(parts[1])
    return None


def _parse_docker_dir(docker_dir):
    directory = Path(docker_dir)
    if not directory.is_dir():
        raise ResolveError("docker dir not found")
    env_map = _read_env_file(directory / ".env")
    compose = _load_compose(directory)
    services = compose.get("services")
    if not isinstance(services, dict) or not services:
        raise ResolveError("compose services missing")
    chosen = None
    for service_name, service in services.items():
        if not isinstance(service, dict):
            continue
        ports = service.get("ports") or []
        host_port = None
        for mapping in ports:
            host_port = _published_host_port(mapping, env_map)
            if host_port is not None:
                break
        if host_port is None:
            continue
        container = service.get("container_name") or service_name
        container = _interpolate(str(container), env_map)
        service_env = _service_env(service, env_map)
        raw_env = _service_env_raw(service)
        password = None
        password_source = "missing"
        raw_password = None
        if "MYSQL_ROOT_PASSWORD" in env_map:
            raw_password = env_map["MYSQL_ROOT_PASSWORD"]
            password = _interpolate(raw_password, env_map)
            password_source = "env"
        elif "MYSQL_ROOT_PASSWORD" in service_env:
            raw_password = raw_env.get("MYSQL_ROOT_PASSWORD")
            password = service_env["MYSQL_ROOT_PASSWORD"]
            password_source = "compose"
        password, password_source, password_empty, has_password = _normalize_found_password(
            password, password_source, raw=raw_password, env_map=env_map
        )
        chosen = {
            "source": "docker-dir",
            "container": container,
            "host": "127.0.0.1",
            "port": host_port,
            "username": DEFAULT_USER,
            "docker_dir": str(directory),
            "password": password,
            "password_source": password_source,
            "password_empty": password_empty,
            "has_password": has_password,
        }
        break
    if chosen is None:
        raise ResolveError("compose has no mapping to container port 3306")
    return chosen


def _docker_available():
    return _which("docker") is not None


def _list_containers(show_all):
    if not _docker_available():
        return []
    argv = ["docker", "ps"]
    if show_all:
        argv.append("-a")
    argv.extend(["--format", "{{.ID}}\t{{.Names}}\t{{.Status}}\t{{.Ports}}"])
    try:
        output = _run(argv)
    except ResolveError:
        return []
    containers = []
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        containers.append(
            {
                "id": parts[0],
                "name": parts[1],
                "status": parts[2],
                "ports": parts[3],
                "running": parts[2].lower().startswith("up"),
            }
        )
    return containers


def _published_ports_from_text(ports_text):
    published = []
    for chunk in (ports_text or "").split(","):
        match = PORT_LINE_RE.search(chunk.strip())
        if match is None:
            continue
        if match.group("target") != str(CONTAINER_MYSQL_PORT):
            continue
        if match.group("published"):
            published.append(int(match.group("published")))
    return published


def _inspect_container(name):
    output = _run(["docker", "inspect", name])
    try:
        data = json.loads(output)
    except ValueError as error:
        raise ResolveError("docker inspect returned invalid JSON") from error
    if isinstance(data, list):
        if not data:
            raise ResolveError("docker inspect returned empty result")
        data = data[0]
    if not isinstance(data, dict):
        raise ResolveError("docker inspect returned invalid object")
    return data


def _env_from_inspect(inspect):
    values = {}
    env_list = ((inspect.get("Config") or {}).get("Env")) or []
    for item in env_list:
        if isinstance(item, str) and "=" in item:
            key, value = item.split("=", 1)
            values[key] = value
    return values


def _compose_dir_from_inspect(inspect):
    labels = ((inspect.get("Config") or {}).get("Labels")) or {}
    workdir = labels.get("com.docker.compose.project.working_dir")
    if workdir and Path(workdir).is_dir():
        return workdir
    return None


def _published_ports_from_inspect(inspect):
    published = []
    bindings = ((inspect.get("HostConfig") or {}).get("PortBindings")) or {}
    for key, hosts in bindings.items():
        target = str(key).split("/", 1)[0]
        if target != str(CONTAINER_MYSQL_PORT) or not hosts:
            continue
        for item in hosts:
            host_port = (item or {}).get("HostPort")
            if host_port not in (None, ""):
                published.append(int(host_port))
    return published


def _password_from_container(name):
    inspect = _inspect_container(name)
    password = None
    password_source = "missing"
    workdir = _compose_dir_from_inspect(inspect)
    env_map = _env_from_inspect(inspect)
    if "MYSQL_ROOT_PASSWORD" in env_map:
        password = env_map["MYSQL_ROOT_PASSWORD"]
        password_source = "inspect"
    elif workdir:
        file_map = _read_env_file(Path(workdir) / ".env")
        if "MYSQL_ROOT_PASSWORD" in file_map:
            password = file_map["MYSQL_ROOT_PASSWORD"]
            password_source = "env"
    password, password_source, _, _ = _normalize_found_password(password, password_source)
    running = bool(((inspect.get("State") or {}).get("Running")))
    return password, password_source, workdir, running


def _public_candidate(candidate):
    public = {
        "source": candidate["source"],
        "host": candidate.get("host", "127.0.0.1"),
        "port": candidate.get("port"),
        "username": candidate.get("username", DEFAULT_USER),
        "running": candidate.get("running", True),
        "password_source": candidate.get("password_source", "missing"),
        "password_empty": bool(candidate.get("password_empty")),
        "has_password": bool(candidate.get("has_password")),
    }
    if candidate.get("container"):
        public["container"] = candidate["container"]
    if candidate.get("docker_dir"):
        public["docker_dir"] = candidate["docker_dir"]
    return public


def _port_listening(port):
    sock = socket.socket()
    sock.settimeout(0.3)
    try:
        sock.connect(("127.0.0.1", int(port)))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def _mysql_env(password):
    env = os.environ.copy()
    if password is None:
        env.pop("MYSQL_PWD", None)
    else:
        env["MYSQL_PWD"] = password
    return env


def _mysql_argv(host, port, username, extra):
    mysql = _which("mysql")
    if not mysql:
        raise ResolveError("mysql client not found")
    return [
        mysql,
        "--protocol=TCP",
        "-h",
        str(host),
        "-P",
        str(port),
        "-u",
        username,
        *extra,
    ]


def _host_mysql_connects(port, password=""):
    if not _which("mysql"):
        return False
    try:
        _run(
            _mysql_argv("127.0.0.1", port, DEFAULT_USER, ["-e", "SELECT 1"]),
            env=_mysql_env(password),
            secrets=(password,),
        )
        return True
    except ResolveError:
        return False


def _container_running(name):
    for item in _list_containers(True):
        if item["name"] == name:
            return item["running"]
    return False


def _docker_mysql_candidates(running_only):
    found = []
    published = set()
    for item in _list_containers(True):
        ports = _published_ports_from_text(item["ports"])
        if not ports:
            try:
                ports = _published_ports_from_inspect(_inspect_container(item["name"]))
            except ResolveError:
                ports = []
        if not ports:
            continue
        published.update(ports)
        if running_only and not item["running"]:
            continue
        if not running_only and item["running"]:
            continue
        password, password_source, workdir, running = (None, "missing", None, item["running"])
        try:
            password, password_source, workdir, running = _password_from_container(
                item["name"]
            )
        except ResolveError:
            running = item["running"]
        found.append(
            {
                "source": "docker",
                "container": item["name"],
                "host": "127.0.0.1",
                "port": ports[0],
                "username": DEFAULT_USER,
                "docker_dir": workdir,
                "running": running if running is not None else item["running"],
                "password": password,
                "password_source": password_source,
                "password_empty": password == "",
                "has_password": password is not None,
            }
        )
    return found, published


def _host_candidate(host_port, docker_published):
    port = int(host_port)
    if port in docker_published:
        return None
    listening = _port_listening(port)
    connects = _host_mysql_connects(port, "")
    if not listening and not connects:
        return None
    password = "" if connects else None
    return {
        "source": "host",
        "container": None,
        "host": "127.0.0.1",
        "port": port,
        "username": DEFAULT_USER,
        "docker_dir": None,
        "running": True,
        "password": password,
        "password_source": "empty" if connects else "missing",
        "password_empty": connects,
        "has_password": connects,
    }


def _decide(candidates):
    running = [item for item in candidates if item.get("running", True)]
    docker_running = [item for item in running if item["source"] in ("docker", "docker-dir")]
    host_running = [item for item in running if item["source"] == "host"]
    stopped = [item for item in candidates if not item.get("running", True)]
    if len(docker_running) > 1 or (docker_running and host_running):
        return "docker" if docker_running else "host", True, None
    if len(docker_running) == 1 and not host_running:
        selected = docker_running[0]
        return selected["source"], False, selected
    if len(host_running) == 1 and not docker_running:
        selected = host_running[0]
        return "host", False, selected
    if not running and stopped:
        return "docker", True, None
    return "none", False, None


def _pin_result(candidates, source, container, host_port):
    pin_source = source
    if container and not pin_source:
        pin_source = "docker"
    if pin_source in ("docker", "docker-dir"):
        if not container:
            raise ResolveError("container required to pin docker mysql")
        matches = [item for item in candidates if item.get("container") == container]
        if not matches:
            raise ResolveError("pinned mysql instance not found")
        selected = matches[0]
        public = _public_candidate(selected)
        return {
            "source": public["source"],
            "candidates": [public],
            "need_choice": False,
            "selected": public,
        }
    if pin_source == "host":
        port = DEFAULT_HOST_PORT if host_port in (None, "") else int(host_port)
        matches = [
            item
            for item in candidates
            if item.get("source") == "host" and int(item.get("port") or 0) == port
        ]
        if not matches:
            raise ResolveError("pinned host mysql not found")
        public = _public_candidate(matches[0])
        return {
            "source": "host",
            "candidates": [public],
            "need_choice": False,
            "selected": public,
        }
    raise ResolveError("unsupported pin source")


def discover_mysql(docker_dir, host_port=None, source=None, container=None):
    if docker_dir:
        parsed = _parse_docker_dir(docker_dir)
        parsed["running"] = _container_running(parsed["container"]) if _docker_available() else False
        public = _public_candidate(parsed)
        return {
            "source": "docker-dir",
            "candidates": [public],
            "need_choice": False,
            "selected": public,
        }
    check_port = DEFAULT_HOST_PORT if host_port in (None, "") else int(host_port)
    running, published = _docker_mysql_candidates(True)
    stopped, stopped_published = _docker_mysql_candidates(False)
    published.update(stopped_published)
    # Stopped published ports still belong to Docker and must not count as host MySQL
    # only while those mappings are active. Running mappings are the spec exclusion.
    running_published = set()
    for item in running:
        running_published.add(item["port"])
    host = _host_candidate(check_port, running_published)
    candidates = list(running)
    if host is not None:
        candidates.append(host)
    if not candidates:
        candidates = list(stopped)
    if source or container:
        return _pin_result(candidates, source, container, host_port)
    source_name, need_choice, selected = _decide(candidates)
    public_candidates = [_public_candidate(item) for item in candidates]
    public_selected = _public_candidate(selected) if selected is not None else None
    return {
        "source": source_name,
        "candidates": public_candidates,
        "need_choice": need_choice,
        "selected": public_selected,
    }


def _require_db_name(database_name):
    if not isinstance(database_name, str) or DB_NAME_RE.fullmatch(database_name) is None:
        raise ResolveError("illegal database name")
    return database_name


def _like_literal(database_name):
    return database_name.replace("\\", "\\\\").replace("_", "\\_").replace("%", "\\%")


def _query_sql(connection, sql, database=None, stdin=None):
    password = connection.get("password")
    secrets = (password,) if password else ()
    source = connection.get("source")
    if source in ("docker", "docker-dir"):
        container = connection.get("container")
        if not container:
            raise ResolveError("docker container name missing")
        if not _docker_available():
            raise ResolveError("docker not found")
        argv = ["docker", "exec", "-i", "-e", "MYSQL_PWD", container, "mysql", "-u", connection.get("username") or DEFAULT_USER]
        if database:
            argv.extend(["--database", database])
        if sql:
            argv.extend(["-e", sql])
        env = _mysql_env("" if password is None else password)
        return _run(argv, env=env, stdin=stdin, secrets=secrets)
    extra = []
    if database:
        extra.extend(["--database", database])
    if sql:
        extra.extend(["-e", sql])
    argv = _mysql_argv(
        connection.get("host") or "127.0.0.1",
        connection.get("port") or DEFAULT_HOST_PORT,
        connection.get("username") or DEFAULT_USER,
        extra,
    )
    env = _mysql_env("" if password is None else password)
    return _run(argv, env=env, stdin=stdin, secrets=secrets)


def _connection_from_kwargs(kwargs):
    connection = {
        "source": kwargs.get("source") or "host",
        "container": kwargs.get("container"),
        "host": kwargs.get("host") or "127.0.0.1",
        "port": kwargs.get("port") or DEFAULT_HOST_PORT,
        "username": kwargs.get("username") or DEFAULT_USER,
        "password": kwargs.get("password"),
        "docker_dir": kwargs.get("docker_dir"),
    }
    if connection["source"] == "docker-dir" and not connection["container"] and connection.get("docker_dir"):
        parsed = _parse_docker_dir(connection["docker_dir"])
        connection["container"] = parsed["container"]
        if connection["password"] is None:
            connection["password"] = parsed["password"]
        connection["port"] = parsed["port"]
    return connection


def database_exists(database_name, **kwargs):
    name = _require_db_name(database_name)
    connection = _connection_from_kwargs(kwargs)
    sql = "SHOW DATABASES LIKE '{}'".format(_like_literal(name))
    output = _query_sql(connection, sql)
    names = [line.strip() for line in output.splitlines() if line.strip() and line.strip() != "Database"]
    return name in names


def create_and_import(database_name, sql_dir, **kwargs):
    name = _require_db_name(database_name)
    directory = Path(sql_dir)
    if not directory.is_dir():
        raise ResolveError("sql dir not found")
    connection = _connection_from_kwargs(kwargs)
    if database_exists(name, **kwargs):
        raise ResolveError("database already exists")
    create_sql = "CREATE DATABASE `{}` CHARACTER SET utf8mb4".format(name)
    _query_sql(connection, create_sql)
    for filename in IMPORT_FILES:
        path = directory / filename
        if not path.is_file():
            raise ResolveError("missing sql file: {}".format(filename))
        try:
            content = path.read_text(encoding="utf-8")
        except OSError as error:
            raise ResolveError("cannot read sql file: {}".format(filename)) from error
        try:
            _query_sql(connection, None, database=name, stdin=content)
        except ResolveError as error:
            raise ResolveError("import failed: {}".format(filename)) from error


def _read_password_file(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as error:
        raise ResolveError("cannot read password file") from error
    if text.endswith("\n"):
        text = text[:-1]
        if text.endswith("\r"):
            text = text[:-1]
    return text


def _cli_password(args):
    if args.password is not None:
        return args.password
    if args.password_file:
        return _read_password_file(args.password_file)
    if "MYSQL_PWD" in os.environ:
        return os.environ["MYSQL_PWD"]
    return None


def _cli_connection(args, discovery):
    password = _cli_password(args)
    if args.docker_dir:
        parsed = _parse_docker_dir(args.docker_dir)
        if password is None:
            password = parsed["password"]
        return {
            "source": "docker-dir",
            "container": parsed["container"],
            "host": "127.0.0.1",
            "port": parsed["port"],
            "username": DEFAULT_USER,
            "password": password,
            "docker_dir": args.docker_dir,
        }
    selected = None if discovery is None else discovery.get("selected")
    if selected and not discovery.get("need_choice"):
        source = selected["source"]
        container = selected.get("container")
        port = selected.get("port")
        resolved_password = password
        if resolved_password is None and source in ("docker", "docker-dir") and container:
            try:
                resolved_password, _, _, _ = _password_from_container(container)
            except ResolveError:
                resolved_password = None
        if resolved_password is None and source == "host":
            resolved_password = ""
        return {
            "source": source,
            "container": container,
            "host": selected.get("host") or "127.0.0.1",
            "port": port,
            "username": selected.get("username") or DEFAULT_USER,
            "password": resolved_password,
            "docker_dir": selected.get("docker_dir"),
        }
    port = DEFAULT_HOST_PORT if args.host_port in (None, "") else int(args.host_port)
    return {
        "source": "host",
        "container": None,
        "host": "127.0.0.1",
        "port": port,
        "username": DEFAULT_USER,
        "password": "" if password is None else password,
        "docker_dir": None,
    }


def _public_discovery(result):
    payload = {
        "source": result["source"],
        "candidates": result["candidates"],
        "need_choice": result["need_choice"],
        "selected": result.get("selected"),
    }
    return payload


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docker-dir")
    parser.add_argument("--database-name")
    parser.add_argument("--host-port", type=int)
    parser.add_argument("--sql-dir")
    parser.add_argument("--password")
    parser.add_argument("--password-file")
    parser.add_argument("--source", choices=("host", "docker", "docker-dir"))
    parser.add_argument("--container")
    args = parser.parse_args(argv)
    secrets = []
    try:
        cli_password = _cli_password(args)
        if cli_password:
            secrets.append(cli_password)
        discovery = discover_mysql(
            args.docker_dir,
            host_port=args.host_port,
            source=args.source,
            container=args.container,
        )
        payload = _public_discovery(discovery)
        if args.database_name:
            _require_db_name(args.database_name)
            payload["database_name"] = args.database_name
        if args.sql_dir:
            if not args.database_name:
                raise ResolveError("database name required for import")
            if discovery.get("need_choice"):
                raise ResolveError("mysql instance not selected")
            if not discovery.get("selected") and not args.docker_dir and args.host_port is None:
                raise ResolveError("mysql instance not selected")
            connection = _cli_connection(args, discovery)
            if connection.get("password"):
                secrets.append(connection["password"])
            create_and_import(args.database_name, args.sql_dir, **connection)
            payload["created"] = True
            payload["imported"] = list(IMPORT_FILES)
        elif args.database_name and not discovery.get("need_choice") and discovery.get("selected"):
            connection = _cli_connection(args, discovery)
            if connection.get("password"):
                secrets.append(connection["password"])
            payload["database_exists"] = database_exists(args.database_name, **connection)
        print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
        return 0
    except ResolveError as error:
        message = _redact(str(error), secrets)
        print(json.dumps({"ok": False, "error": message}, ensure_ascii=False, separators=(",", ":")))
        print(message, file=sys.stderr)
        return 1
    except Exception as error:
        message = _redact("resolve_mysql failed: {}".format(error), secrets)
        print(json.dumps({"ok": False, "error": message}, ensure_ascii=False, separators=(",", ":")))
        print(message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
