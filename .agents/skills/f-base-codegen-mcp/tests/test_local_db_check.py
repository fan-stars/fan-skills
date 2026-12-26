"""本地库只读核对。查询函数全部替换，不连接数据库。"""

import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import apply_bundle
from scripts.local_db_check import Expectation, check_local_db, print_local_db_check
from tests import bundle_samples as samples
from tests.test_cli_end_to_end import CliCase

MODULE_SQL = (
    "CREATE TABLE `demo_order` (`id` bigint);\n"
    "INSERT INTO `system_dict_type` (`id`, `name`, `type`) VALUES (4001, '状态', 'demo_status');\n"
    "INSERT INTO `system_dict_data` (`id`, `sort`, `label`, `value`, `dict_type`) "
    "VALUES (4001, 1, '开启', '0', 'demo_status');\n"
    "INSERT INTO `system_menu` (`id`) VALUES (4001, '演示', '', 1, 0, 0, '/demo');\n")


class FakeDb:
    """按查询涉及的表返回预设结果，并记录收到的 SQL。"""

    def __init__(self, **results) -> None:
        self.results = {
            "TABLES": "demo_order\nsystem_dict_type\nsystem_dict_data\nsystem_menu",
            "system_dict_type": "demo_status",
            "system_dict_data": "demo_status\t0\ndemo_status\t1",
            "system_menu": "4001\t/demo\n4002\torder\n4003",
        }
        self.results.update(results)
        self.statements = []

    def __call__(self, sql: str):
        self.statements.append(sql)
        if "information_schema.TABLES" in sql:
            return self.results["TABLES"]
        return next(value for key, value in self.results.items() if f"FROM `{key}`" in sql)


class TestLocalDbCheck(unittest.TestCase):

    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.sql_dir = Path(tmp.name)
        self.module_sql = self.sql_dir / "fan-module-demo.sql"
        self.module_sql.write_text(MODULE_SQL, encoding="utf-8")
        self.expected = Expectation(
            module_sql=self.module_sql, tables=["demo_order"], dicts={"demo_status": ["0", "1"]},
            menus=[(4001, "演示", "/demo"), (4002, "订单", "order"), (4003, "订单查询", "")])

    def check(self, query):
        return check_local_db(self.expected, self.sql_dir, query)

    def test_all_present_passes_with_select_only(self) -> None:
        database = FakeDb()
        self.assertEqual(self.check(database), ("通过", []))
        self.assertEqual(len(database.statements), 4)
        for statement in database.statements:
            self.assertRegex(statement, r"^SELECT ")
            self.assertNotIn(";", statement)

    def test_no_connection_is_unchecked(self) -> None:
        for query in (None, lambda _sql: None):
            verdict, details = self.check(query)
            self.assertEqual(verdict, "未核对")
            self.assertTrue(details)

    def test_empty_database_lists_every_missing_table_with_sql_file(self) -> None:
        verdict, details = self.check(FakeDb(TABLES=""))
        self.assertEqual(verdict, "不可运行")
        self.assertEqual(len(details), 4)
        self.assertIn(f"缺表 demo_order → SQL: {self.module_sql}", details)

    def test_missing_dict_and_menu_rows(self) -> None:
        verdict, details = self.check(FakeDb(
            system_dict_type="", system_dict_data="demo_status\t1", system_menu="4001\t/demo"))
        self.assertEqual(verdict, "不可运行")
        text = "\n".join(details)
        self.assertIn(f"缺字典类型 demo_status → SQL: {self.module_sql}", text)
        self.assertIn("缺字典数据 demo_status: '0'", text)
        self.assertNotIn("'1'", text)
        self.assertIn("缺菜单 4002 订单 → SQL: 本地 SQL 未收录", text)

    def test_menu_id_taken_by_another_menu(self) -> None:
        verdict, details = self.check(FakeDb(system_menu="4001\t/demo\n4002\tother\n4003"))
        self.assertEqual(verdict, "不可运行")
        self.assertIn("菜单编号 4002 已被占用", details[0])

    def test_unknown_dict_values_need_at_least_one_row(self) -> None:
        self.expected.dicts = {"demo_status": []}
        self.assertEqual(self.check(FakeDb())[0], "通过")
        self.assertIn("一行都没有", self.check(FakeDb(system_dict_data=""))[1][0])

    def test_partial_query_failure(self) -> None:
        verdict, details = self.check(FakeDb(system_menu=None))
        self.assertEqual(verdict, "未核对")
        self.assertIn("菜单", details[0])
        verdict, details = self.check(FakeDb(system_menu=None, system_dict_type=""))
        self.assertEqual(verdict, "不可运行")
        self.assertIn("未核对 菜单", details[-1])

    def test_values_are_escaped_and_identifiers_validated(self) -> None:
        self.expected.dicts = {"a' OR 1=1 -- \\": ["0"]}
        database = FakeDb()
        self.check(database)
        self.assertIn("'a'' OR 1=1 -- \\\\'", database.statements[1])
        self.expected.tables = ["demo`; DROP TABLE x"]
        with self.assertRaisesRegex(ValueError, "非法的表名"):
            self.check(database)

    def test_output_states_boundary(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            print_local_db_check("生成前", self.expected, self.sql_dir, None)
        self.assertIn("本地库核对（生成前）: 未核对", output.getvalue())
        self.assertIn("MCP 数据源建表不等于本地库可用", output.getvalue())
        self.assertNotIn("通过", output.getvalue())


class TestCliLocalDbCheck(CliCase):

    def test_dry_run_reports_both_stages_without_leaking_password(self) -> None:
        self.bundle(samples.single_table(), dicts=[{"dictType": "demo_status"}])
        commands = []

        def run(command, **_kwargs):
            commands.append(command)
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

        with mock.patch.dict("os.environ", {"MYSQL_PWD": "s3cret-value"}), \
                mock.patch.object(apply_bundle.subprocess, "run", side_effect=run), \
                mock.patch.object(apply_bundle, "format_unpacked_frontend"):
            code, output = self.run_cli("--dry-run", "--db-name", "local_dev")
        self.assertEqual(code, 0, output)
        self.assertIn("本地库核对（生成前）: 不可运行", output)
        self.assertIn("本地库核对（生成后）: 不可运行", output)
        self.assertIn("缺表 demo_order", output)
        self.assertNotIn("s3cret-value", output)
        self.assertTrue(commands)
        for command in commands:
            self.assertRegex(command[command.index("-e") + 1], r"^SELECT ")

    def test_failed_connection_is_not_reported_as_passed(self) -> None:
        self.bundle(samples.single_table())
        error = subprocess.CalledProcessError(1, ["mysql"], stderr="Access denied")
        with mock.patch.object(apply_bundle.subprocess, "run", side_effect=error), \
                mock.patch.object(apply_bundle, "format_unpacked_frontend"):
            code, output = self.run_cli("--dry-run", "--db-name", "local_dev")
        self.assertEqual(code, 0, output)
        self.assertEqual(output.count(": 未核对"), 2)
        self.assertNotIn(": 通过", output)

    def test_expectation_reads_decision_and_local_sql(self) -> None:
        self.write("boot/sql/fan-module-demo.sql", MODULE_SQL + (
            "INSERT INTO `system_menu` (`id`) VALUES (4002, '订单', '', 2, 0, 4001, 'order');\n"
            "INSERT INTO `system_menu` (`id`) VALUES (4003, '订单查询', 'q', 3, 1, 4002, '');\n"))
        decision = self.write(".tmp/dict.json", json.dumps({
            "columns": [{"dictType": "demo_status", "action": "bind"},
                        {"dictType": "ignored", "action": "none"}],
            "creates": [{"dictType": "demo_kind", "values": [{"value": 1, "label": "甲"}]}]}))
        workdir = self.write(".tmp/unpacked/menu.plan.json",
                             json.dumps(samples.MENU_PLAN, ensure_ascii=False)).parent
        expected = apply_bundle.collect_expectation(
            apply_bundle.load_project_config(self.root),
            {"moduleName": "demo", "tableName": "demo_order"}, workdir,
            [self.root / ".tmp/schema.sql"], None, decision)
        self.assertEqual(expected.tables, ["demo_order"])
        self.assertEqual(expected.dicts, {"demo_status": ["0"], "demo_kind": ["1"]})
        self.assertEqual(expected.menus, [
            (4001, "演示", "/demo"), (4002, "订单", "order"), (4003, "订单查询", "")])
        self.assertEqual(expected.unnumbered_menus, [])


if __name__ == "__main__":
    unittest.main()
