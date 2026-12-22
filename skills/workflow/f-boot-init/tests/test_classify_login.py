import dataclasses
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "classify_login.py"
SKILL = ROOT / "SKILL.md"
AUTH_MSG = "登录失败，账号密码不正确"
SELECT_LIST = "c.f.m.s.dal.mysql.user.AdminUserMapper.selectList"
SELECT_BY_ID = "c.f.m.s.dal.mysql.user.AdminUserMapper.selectById"
CONFIG_LIST = "c.f.m.i.dal.mysql.config.ConfigMapper.selectList"


def sql_block(total=1, mapper=SELECT_LIST, thread="http-nio-48080-exec-8"):
    return (
        "2026-12-21 21:31:07.567 [{}] DEBUG {}:135 - "
        "==>  Preparing: SELECT id, username FROM system_users "
        "WHERE deleted = 0 AND (username = ?)\n"
        "2026-12-21 21:31:07.568 [{}] DEBUG {}:135 - "
        "==> Parameters: admin(String)\n"
        "2026-12-21 21:31:07.575 [{}] DEBUG {}:135 - "
        "<==      Total: {}\n"
    ).format(thread, mapper, thread, mapper, thread, mapper, total)


def load_module():
    name = "classify_login_under_test"
    spec = importlib.util.spec_from_file_location(name, SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class ClassifierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module()

    def classify(self, http_status, code, msg, log_text):
        return self.module.classify_login_failure(http_status, code, msg, log_text)

    def test_dataclass_contract(self):
        self.assertTrue(dataclasses.is_dataclass(self.module.LoginClassification))
        fields = [field.name for field in dataclasses.fields(self.module.LoginClassification)]
        self.assertEqual(fields, ["category", "evidence"])
        result = self.module.LoginClassification("unclassified", "reason")
        self.assertEqual(result.category, "unclassified")
        self.assertEqual(result.evidence, "reason")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            result.category = "infra_failure"

    def test_classification_table(self):
        error_stack = (
            "2026-12-21 21:31:07.575 [http-nio-48080-exec-8] DEBUG "
            "c.f.m.s.impl.AuthServiceImpl:123 - login failed: BadCredentialsException\n"
            "2026-12-21 21:31:07.575 [http-nio-48080-exec-8] WARN  "
            "c.f.m.s.impl.AuthServiceImpl:125 - 登录失败，账号密码不正确\n"
        )
        cases = (
            (
                "with_user_row",
                200,
                1002000000,
                AUTH_MSG,
                sql_block(1),
                "authentication_rejected_with_user_row",
            ),
            (
                "with_user_row string code",
                200,
                "1002000000",
                AUTH_MSG,
                sql_block(1),
                "authentication_rejected_with_user_row",
            ),
            (
                "zero rows",
                200,
                1002000000,
                AUTH_MSG,
                sql_block(0),
                "authentication_rejected",
            ),
            (
                "two rows",
                200,
                1002000000,
                AUTH_MSG,
                sql_block(2),
                "authentication_rejected",
            ),
            (
                "no sql log",
                200,
                1002000000,
                AUTH_MSG,
                error_stack,
                "authentication_rejected",
            ),
            (
                "other mapper selectList total one",
                200,
                1002000000,
                AUTH_MSG,
                sql_block(1, mapper=CONFIG_LIST),
                "authentication_rejected",
            ),
            (
                "selectById total one",
                200,
                1002000000,
                AUTH_MSG,
                sql_block(1, mapper=SELECT_BY_ID),
                "authentication_rejected",
            ),
            (
                "incomplete selectList block",
                200,
                1002000000,
                AUTH_MSG,
                "2026-12-21 21:31:07.567 [http-nio-48080-exec-8] DEBUG "
                "{}:135 - ==>  Preparing: SELECT id FROM system_users\n"
                "2026-12-21 21:31:07.568 [http-nio-48080-exec-8] DEBUG "
                "{}:135 - ==> Parameters: admin(String)\n".format(SELECT_LIST, SELECT_LIST),
                "authentication_rejected",
            ),
            (
                "captcha code",
                200,
                1002003000,
                "验证码不正确",
                sql_block(1),
                "unclassified",
            ),
            (
                "disabled account code",
                200,
                1002004000,
                "账号已被禁用",
                error_stack,
                "unclassified",
            ),
            (
                "http 500",
                500,
                1002000000,
                AUTH_MSG,
                error_stack,
                "unclassified",
            ),
            (
                "non numeric code",
                200,
                "abc",
                AUTH_MSG,
                sql_block(1),
                "unclassified",
            ),
            (
                "none code",
                200,
                None,
                AUTH_MSG,
                sql_block(1),
                "unclassified",
            ),
            (
                "none log",
                200,
                1002000000,
                AUTH_MSG,
                None,
                "unclassified",
            ),
            (
                "empty log",
                200,
                1002000000,
                AUTH_MSG,
                "",
                "unclassified",
            ),
            (
                "whitespace log",
                200,
                1002000000,
                AUTH_MSG,
                " \n\t\r\n",
                "unclassified",
            ),
        )
        for name, status, code, msg, log_text, expected in cases:
            with self.subTest(case=name):
                result = self.classify(status, code, msg, log_text)
                self.assertEqual(result.category, expected)
                self.assertTrue(result.evidence)
                if expected == "authentication_rejected_with_user_row":
                    self.assertIn("AdminUserMapper.selectList", result.evidence)
                    self.assertIn("Total: 1", result.evidence)

    def test_infra_markers_take_priority(self):
        cases = (
            (
                "unknown database",
                200,
                1002000000,
                "java.sql.SQLSyntaxErrorException: Unknown database 'fan_idc'",
            ),
            (
                "communications link failure",
                200,
                1002000000,
                "com.mysql.cj.jdbc.exceptions.CommunicationsException: "
                "Communications link failure",
            ),
            (
                "jdbc connection unavailable",
                200,
                1002000000,
                "org.springframework.jdbc.CannotGetJdbcConnectionException: "
                "Could not get JDBC Connection",
            ),
            (
                "jdbc connection phrase only",
                200,
                1002000000,
                "Could not get JDBC Connection; nested exception is SQLException",
            ),
            (
                "pool initialization",
                500,
                1002000000,
                "com.zaxxer.hikari.pool.HikariPool - Exception during pool initialization",
            ),
            (
                "connection refused",
                200,
                "abc",
                "java.net.ConnectException: Connection refused (Connection refused)",
            ),
            (
                "redis failure",
                200,
                1002000000,
                "org.springframework.data.redis.RedisConnectionFailureException: "
                "Unable to connect to Redis",
            ),
            (
                "redis exception variant",
                500,
                1002000000,
                "io.lettuce.core.RedisConnectionException: Redis connection failure",
            ),
            (
                "chinese connection failure",
                200,
                1002000000,
                "数据库连接失败",
            ),
            (
                "infra even with total one block",
                200,
                1002000000,
                sql_block(1) + "Unknown database 'fan_idc'\n",
            ),
        )
        for name, status, code, text in cases:
            with self.subTest(case=name):
                result = self.classify(status, code, AUTH_MSG, text)
                self.assertEqual(result.category, "infra_failure")
                self.assertTrue(result.evidence)

        result = self.classify(
            200, 1002000000, AUTH_MSG, "Unknown database 'fan_idc'\n"
        )
        self.assertIn("Unknown database", result.evidence)

    def test_unclassified_evidence_reports_only_response_facts(self):
        result = self.classify(500, "oops", "系统异常", None)
        self.assertEqual(result.category, "unclassified")
        for text in ("500", "oops", "系统异常"):
            self.assertIn(text, result.evidence)
        for forbidden in ("用户存在", "用户不存在", "已有用户", "没有用户"):
            self.assertNotIn(forbidden, result.evidence)

    def test_redis_connection_failure_is_not_labeled_database(self):
        text = (
            "org.redisson.client.RedisConnectionException: "
            "java.net.ConnectException: Connection refused\n"
        )
        result = self.classify(200, 1002000000, AUTH_MSG, text)
        self.assertEqual(result.category, "infra_failure")
        self.assertIn("Redis", result.evidence)
        self.assertNotIn("database", result.evidence.lower())

        result = self.classify(
            200,
            1002000000,
            AUTH_MSG,
            "java.net.ConnectException: Connection refused\n",
        )
        self.assertEqual(result.category, "infra_failure")
        self.assertNotIn("database", result.evidence.lower())

    def test_ansi_codes_are_stripped_before_matching_and_evidence(self):
        colored_block = (
            "2026-12-21 21:31:07.567 \x1b[36m[http-nio-48080-exec-8]\x1b[0m DEBUG "
            "\x1b[32m{}:135\x1b[0m - \x1b[32m==>\x1b[0m  Preparing: "
            "SELECT id FROM system_users\n"
            "2026-12-21 21:31:07.568 \x1b[36m[http-nio-48080-exec-8]\x1b[0m DEBUG "
            "\x1b[32m{}:135\x1b[0m - \x1b[32m==>\x1b[0m Parameters: admin(String)\n"
            "2026-12-21 21:31:07.575 \x1b[36m[http-nio-48080-exec-8]\x1b[0m DEBUG "
            "\x1b[32m{}:135\x1b[0m - \x1b[32m<==\x1b[0m      Total: "
            "\x1b[1;31m1\x1b[0m\n"
        ).format(SELECT_LIST, SELECT_LIST, SELECT_LIST)
        result = self.classify(200, 1002000000, AUTH_MSG, colored_block)
        self.assertEqual(result.category, "authentication_rejected_with_user_row")
        self.assertNotIn("\x1b", result.evidence)

        colored_redis = (
            "\x1b[31morg.redisson.client.RedisConnectionException\x1b[0m: "
            "\x1b[31mConnection refused\x1b[0m\n"
        )
        result = self.classify(200, 1002000000, AUTH_MSG, colored_redis)
        self.assertEqual(result.category, "infra_failure")
        self.assertIn("Redis", result.evidence)
        self.assertNotIn("\x1b", result.evidence)
        self.assertNotIn("[31m", result.evidence)

    def test_with_user_row_requires_matching_select_list_block(self):
        interleaved = (
            "2026-12-21 21:31:07.567 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - ==>  Preparing: SELECT id FROM system_users\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.568 [http-nio-48080-exec-9] DEBUG "
            "{}:135 - ==>  Preparing: SELECT id FROM system_users\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.569 [http-nio-48080-exec-9] DEBUG "
            "{}:135 - <==      Total: 1\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.570 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - <==      Total: 0\n".format(SELECT_LIST)
        )
        result = self.classify(200, 1002000000, AUTH_MSG, interleaved)
        self.assertEqual(result.category, "authentication_rejected_with_user_row")

        completed_before_other_total = (
            "2026-12-21 21:31:07.567 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - ==>  Preparing: SELECT id FROM system_users\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.568 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - ==> Parameters: admin(String)\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.569 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - <==      Total: 0\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.570 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - ==>  Preparing: SELECT id FROM system_user_role\n".format(
                "c.f.m.s.d.m.permission.UserRoleMapper.selectList"
            )
            + "2026-12-21 21:31:07.571 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - <==      Total: 1\n".format(
                "c.f.m.s.d.m.permission.UserRoleMapper.selectList"
            )
        )
        result = self.classify(
            200, 1002000000, AUTH_MSG, completed_before_other_total
        )
        self.assertEqual(result.category, "authentication_rejected")

    def test_select_list_total_requires_preparing_in_same_slice_thread(self):
        total_only = (
            "2026-12-21 21:31:07.575 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - <==      Total: 1\n".format(SELECT_LIST)
        )
        result = self.classify(200, 1002000000, AUTH_MSG, total_only)
        self.assertEqual(result.category, "authentication_rejected")

        parameters_total_text = (
            "2026-12-21 21:31:07.567 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - ==>  Preparing: SELECT id FROM system_users\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.568 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - ==> Parameters: Total: 1(String)\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.569 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - ==> Parameters: <==      Total: 1(String)\n".format(SELECT_LIST)
        )
        result = self.classify(200, 1002000000, AUTH_MSG, parameters_total_text)
        self.assertEqual(result.category, "authentication_rejected")

        different_thread_total = (
            "2026-12-21 21:31:07.567 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - ==>  Preparing: SELECT id FROM system_users\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.569 [http-nio-48080-exec-9] DEBUG "
            "{}:135 - <==      Total: 1\n".format(SELECT_LIST)
        )
        result = self.classify(
            200, 1002000000, AUTH_MSG, different_thread_total
        )
        self.assertEqual(result.category, "authentication_rejected")

    def test_read_log_since_slices_bytes_and_old_total_does_not_count(self):
        old = sql_block(1)
        new = (
            "2026-12-21 21:31:07.700 [http-nio-48080-exec-8] DEBUG "
            "c.f.m.s.impl.AuthServiceImpl:123 - login failed: "
            "BadCredentialsException\n"
        )
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "fan-server.log"
            path.write_text(old + new, encoding="utf-8")
            offset = len(old.encode("utf-8"))
            before = path.read_bytes()
            sliced = self.module.read_log_since(path, offset)
            self.assertEqual(sliced, new)
            result = self.classify(200, 1002000000, AUTH_MSG, sliced)
            self.assertEqual(result.category, "authentication_rejected")
            self.assertEqual(path.read_bytes(), before)

    def test_total_only_slice_after_offset_does_not_count_as_user_row(self):
        preparing = (
            "2026-12-21 21:31:07.567 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - ==>  Preparing: SELECT id FROM system_users\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.568 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - ==> Parameters: admin(String)\n".format(SELECT_LIST)
        )
        trailing_total = (
            "2026-12-21 21:31:07.575 [http-nio-48080-exec-8] DEBUG "
            "{}:135 - <==      Total: 1\n".format(SELECT_LIST)
            + "2026-12-21 21:31:07.700 [http-nio-48080-exec-8] DEBUG "
            "AuthServiceImpl:123 - BadCredentialsException\n"
        )
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "fan-server.log"
            path.write_text(preparing + trailing_total, encoding="utf-8")
            offset = len(preparing.encode("utf-8"))
            sliced = self.module.read_log_since(path, offset)
            self.assertEqual(sliced, trailing_total)
            result = self.classify(200, 1002000000, AUTH_MSG, sliced)
            self.assertEqual(result.category, "authentication_rejected")

    def test_read_log_since_excludes_old_infra_marker(self):
        old = "java.sql.SQLSyntaxErrorException: Unknown database 'fan_idc'\n"
        new = "2026-12-21 21:31:07.700 DEBUG BadCredentialsException\n"
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "fan-server.log"
            path.write_text(old + new, encoding="utf-8")
            offset = len(old.encode("utf-8"))
            sliced = self.module.read_log_since(path, offset)
            self.assertEqual(sliced, new)
            result = self.classify(200, 1002000000, AUTH_MSG, sliced)
            self.assertEqual(result.category, "authentication_rejected")

    def test_read_log_since_returns_none_for_missing_directory_and_mocked_error(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            self.assertIsNone(self.module.read_log_since(root / "missing.log", 0))
            self.assertIsNone(self.module.read_log_since(root, 0))
            path = root / "fan.log"
            path.write_text("line\n", encoding="utf-8")
            with mock.patch.object(Path, "open", side_effect=PermissionError("denied")):
                self.assertIsNone(self.module.read_log_since(path, 0))

    def test_read_log_since_rejects_negative_offset_and_rotation(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "fan-server.log"
            path.write_text("旧日志 Total: 1\n", encoding="utf-8")
            self.assertIsNone(self.module.read_log_since(path, -1))
            path.write_text("更长的旧日志 Total: 1 extra\n", encoding="utf-8")
            offset = path.stat().st_size
            self.assertEqual(self.module.read_log_since(path, offset), "")
            self.assertIsNone(self.module.read_log_since(path, offset + 1))
            path.write_text("rotated\n", encoding="utf-8")
            self.assertIsNone(self.module.read_log_since(path, offset))

    def test_read_log_since_documents_size_rotation_limitation(self):
        doc = self.module.read_log_since.__doc__ or ""
        self.assertIn("size < offset", doc)
        self.assertIn("无法识别", doc)

    def test_read_log_since_respects_utf8_byte_offsets(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "fan-server.log"
            old = "旧日志：登录失败\n"
            new = "新增日志：其它错误\n"
            path.write_text(old + new, encoding="utf-8")
            offset = len(old.encode("utf-8"))
            self.assertEqual(self.module.read_log_since(path, offset), new)

    def test_read_log_since_unreadable_permissions(self):
        if os.geteuid() == 0:
            self.skipTest("root bypasses file permissions")
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "fan-server.log"
            path.write_text("new log\n", encoding="utf-8")
            path.chmod(0o000)
            try:
                self.assertIsNone(self.module.read_log_since(path, 0))
            finally:
                path.chmod(0o600)


class ClassifierCliTest(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_cli_reports_success_for_http_200_code_zero(self):
        proc = self.run_cli("--http-status", "200", "--code", "0")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, "success\n")

    def test_cli_outputs_category_and_leaves_log_untouched(self):
        old = sql_block(1)
        new = sql_block(1)
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "fan-server.log"
            path.write_text(old + new, encoding="utf-8")
            offset = len(old.encode("utf-8"))
            before = path.read_bytes()
            proc = self.run_cli(
                "--http-status",
                "200",
                "--code",
                "1002000000",
                "--msg",
                AUTH_MSG,
                "--log-file",
                str(path),
                "--offset",
                str(offset),
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(
                proc.stdout, "authentication_rejected_with_user_row\n"
            )
            self.assertEqual(path.read_bytes(), before)

    def test_cli_reads_only_slice_after_offset(self):
        old = sql_block(1)
        new = (
            "2026-12-21 21:31:07.700 [http-nio-48080-exec-8] DEBUG "
            "c.f.m.s.impl.AuthServiceImpl:123 - BadCredentialsException\n"
        )
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "fan-server.log"
            path.write_text(old + new, encoding="utf-8")
            offset = len(old.encode("utf-8"))
            proc = self.run_cli(
                "--http-status",
                "200",
                "--code",
                "1002000000",
                "--msg",
                AUTH_MSG,
                "--log-file",
                str(path),
                "--offset",
                str(offset),
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout, "authentication_rejected\n")

    def test_cli_reports_unclassified_for_missing_rotated_or_invalid(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            proc = self.run_cli(
                "--http-status",
                "200",
                "--code",
                "1002000000",
                "--msg",
                AUTH_MSG,
                "--log-file",
                str(root / "missing.log"),
                "--offset",
                "10",
            )
            self.assertEqual(proc.stdout, "unclassified\n")

            path = root / "fan.log"
            path.write_text("short\n", encoding="utf-8")
            proc = self.run_cli(
                "--http-status",
                "200",
                "--code",
                "1002000000",
                "--msg",
                AUTH_MSG,
                "--log-file",
                str(path),
                "--offset",
                "100",
            )
            self.assertEqual(proc.stdout, "unclassified\n")

            proc = self.run_cli(
                "--http-status",
                "200",
                "--code",
                "not-a-code",
                "--msg",
                AUTH_MSG,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout, "unclassified\n")

    def test_cli_reports_infra_failure(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "fan.log"
            path.write_text(
                "java.sql.SQLSyntaxErrorException: Unknown database 'fan_idc'\n",
                encoding="utf-8",
            )
            before = path.read_bytes()
            proc = self.run_cli(
                "--http-status",
                "500",
                "--code",
                "1002000000",
                "--msg",
                "系统异常",
                "--log-file",
                str(path),
                "--offset",
                "0",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout, "infra_failure\n")
            self.assertEqual(path.read_bytes(), before)


class SkillStage7DocsTest(unittest.TestCase):
    def test_skill_documents_login_classification_contract(self):
        skill = SKILL.read_text(encoding="utf-8")
        for text in (
            "classify_login.py",
            "请求前记录",
            "字节偏移",
            "只读",
            "新增切片",
            "infra_failure",
            "authentication_rejected_with_user_row",
            "authentication_rejected",
            "unclassified",
            "Unknown database",
            "stop-all",
            "AdminUserMapper.selectList",
            "Total: 1",
            "fan-dev",
            "HTTP 200",
            "1002000000",
            "SetupServiceImpl",
            "fan.setup",
            "admin123",
            "不自动重置口令",
            "授权处理管理员账号/口令",
            "改用全新数据库重验",
            "未建库",
            "未改表结构",
            "未重置口令",
            "区分应用登录审计日志",
            "不混淆应用登录审计日志",
            "未分类只报 HTTP/code/msg，不断言用户存在或不存在",
            "日志被截断/轮转、文件不可读或没有新切片",
            "可读且非空（仅空白不算）",
            "空或仅空白",
            "size < offset",
            "仅凭 offset 无法识别大小未缩小的轮转或替换",
            "命令行只打印类别",
            "证据摘要取自分类器返回的 `evidence`",
            "成功不跑分类器",
            "不写 `unclassified`",
            "success",
        ):
            self.assertIn(text, skill, text)

    def test_only_auth_rejection_categories_attach_admin_guidance(self):
        skill = SKILL.read_text(encoding="utf-8")
        self.assertIn("只有上述两个认证拒绝类别", skill)
        self.assertIn("infra_failure` 与 `unclassified` 不附", skill)
        self.assertIn("--http-status", skill)
        self.assertIn("--offset", skill)
        self.assertNotIn("输出的类别与证据摘要", skill)
        self.assertNotIn("/Users/stars/", skill)


if __name__ == "__main__":
    unittest.main()
