import io
import json
import os
import re
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import apply_bundle, sql_rules
from scripts.apply_bundle import (
    FileConflict,
    apply_error_codes,
    apply_sql,
    check_frontend_index_owners,
    copy_sources,
    create_enum_file,
    ensure_dict_constant,
    ensure_frontend_dict_key,
    ensure_parent_menu,
    frontend_owner_class,
    insert_table_ddl,
    map_backend_path,
    map_frontend_path,
    maybe_apply_dict_decision,
    merge_error_code_entries,
    merge_error_codes,
    module_sql_path,
    next_menu_id,
    ensure_module_scaffold,
    validate_manifest_module,
    parse_dict_values,
    next_dict_ids,
    render_dict_sql,
    find_dict_type,
    upgrade_ddl,
    rewrite_menu_plan,
    apply_column_align,
    find_menu_id,
)
from scripts.project_config import ConfigError, ProjectConfig, load_project_config


def make_config() -> ProjectConfig:
    return ProjectConfig(
        base_package="cn.fanstars",
        boot_root=Path("/repo/fan-base"),
        vben_root=Path("/repo/fan-base-vben"),
        frontend_path_prefix="fan-base-vben/",
        frontend_app_root="apps/web-antd/src",
        backend_path_prefix="fan-module-",
        sql_dir=Path("/repo/fan-base/sql/mysql"),
        sql_module_prefix="fan-module-",
        menu_table="system_menu",
        parent_menu_path="/system",
        sql_prelude=["drop.sql", "module-system.sql"],
        frontend_dict_flavor="vue3",
    )


class TestApplyBundle(unittest.TestCase):

    def test_front_type_40_maps_configured_app_root(self) -> None:
        target = map_frontend_path(
            "fan-base-vben/src/views/system/demo/index.vue", 40, make_config())
        self.assertEqual(
            target,
            Path("/repo/fan-base-vben/apps/web-antd/src/views/system/demo/index.vue"),
        )

    def test_front_type_absent_or_40_skips_zip_frontend_but_writes_backend(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.front_type = 20
            config.frontend_dict_flavor = "vue3"
            config.boot_root = root / "boot"
            config.vben_root = root / "ui"
            config.backend_path_prefix = ""
            config.frontend_path_prefix = "yudao-ui-admin-vben/"
            config.frontend_app_root = "src"
            workdir = root / "bundle"
            java = workdir / "yudao-module-demo/Demo.java"
            vue = workdir / "yudao-ui-admin-vben/src/views/demo/index.vue"
            java.parent.mkdir(parents=True)
            vue.parent.mkdir(parents=True)
            java.write_text("class Demo {}", encoding="utf-8")
            vue.write_text("<template></template>\n", encoding="utf-8")
            manifest = {
                "className": "Demo",
                "files": [
                    {"kind": "backend", "path": "yudao-module-demo/Demo.java"},
                    {"kind": "frontend", "path": "yudao-ui-admin-vben/src/views/demo/index.vue"},
                ],
            }
            backend_target = config.boot_root / "yudao-module-demo/Demo.java"
            copied = copy_sources(manifest, workdir, config, dry_run=False, workspace=root)
            self.assertIn(backend_target, [target for _source, target in copied])
            self.assertTrue(backend_target.is_file())
            self.assertFalse(any(config.vben_root.rglob("index.vue")))
            manifest["frontType"] = 40
            copied = copy_sources(manifest, workdir, config, dry_run=False, workspace=root)
            self.assertIn(backend_target, [target for _source, target in copied])
            self.assertFalse(any(config.vben_root.rglob("index.vue")))
            manifest["frontType"] = "20"
            copied = copy_sources(manifest, workdir, config, dry_run=False, workspace=root)
            self.assertIn(backend_target, [target for _source, target in copied])
            self.assertFalse(any(config.vben_root.rglob("index.vue")))
            manifest["frontType"] = 20
            copy_sources(manifest, workdir, config, dry_run=False, workspace=root)
            self.assertTrue(any(config.vben_root.rglob("index.vue")))

    def test_check_frontend_index_owners_skips_non_vue3_frontend(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.vben_root = root / "fan-base-vben"
            logical = "fan-base-vben/src/views/demo/smoke/index.vue"
            target = map_frontend_path(logical, 20, config)
            target.parent.mkdir(parents=True)
            target.write_text("defineOptions({ name: 'SmokeOrder' })\n", encoding="utf-8")
            workdir = root / "bundle"
            source = workdir / logical
            source.parent.mkdir(parents=True)
            source.write_text(
                "defineOptions({ name: 'SmokeSingle' })\n", encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                for front_type in (None, 40, "20"):
                    manifest = {
                        "className": "SmokeSingle",
                        "files": [{"kind": "frontend", "path": logical}],
                    }
                    if front_type is not None:
                        manifest["frontType"] = front_type
                    check_frontend_index_owners(manifest, workdir, config)
            self.assertEqual(
                output.getvalue().count("skip non-vue3 frontend"), 3)

    def test_backend_path_keeps_module_under_boot_root(self) -> None:
        target = map_backend_path(
            "fan-module-system/src/main/java/Demo.java", make_config())
        self.assertEqual(
            target,
            Path("/repo/fan-base/fan-module-system/src/main/java/Demo.java"),
        )

    def test_sql_path_uses_configured_prefix(self) -> None:
        self.assertEqual(
            module_sql_path(make_config(), "system"),
            Path("/repo/fan-base/sql/mysql/fan-module-system.sql"),
        )

    def test_next_menu_id_uses_max(self) -> None:
        sql = "INSERT INTO `system_menu` (`id`) VALUES (152, 'x');"
        self.assertEqual(next_menu_id(sql), 153)

    def test_apply_sql_creates_missing_module_sql(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            workdir = root / "bundle"
            workdir.mkdir()
            ddl = root / "demo.sql"
            ddl.write_text("CREATE TABLE `demo_ex_single` (id bigint);", encoding="utf-8")
            manifest = {"moduleName": "system", "businessName": "exsingle",
                        "tableName": "demo_ex_single"}
            apply_sql(config, manifest, workdir, [ddl], False)
            module_sql = config.sql_dir / "fan-module-system.sql"
            self.assertTrue(module_sql.exists())
            self.assertIn("demo_ex_single", module_sql.read_text(encoding="utf-8"))

    def test_manifest_module_demo_is_valid(self) -> None:
        validate_manifest_module({"moduleName": "demo"})

    def test_insert_table_ddl_keeps_alphabetical_order(self) -> None:
        sql = (
            "-- Table structure for system_login_log\n"
            "CREATE TABLE `system_login_log` (id bigint);\n"
            "-- Table structure for system_menu\n"
            "CREATE TABLE `system_menu` (id bigint);\n"
        )
        updated = insert_table_ddl(
            sql,
            "system_mcp_flow_demo",
            "-- Table structure for system_mcp_flow_demo\nCREATE TABLE `system_mcp_flow_demo` (id bigint);",
        )
        self.assertLess(
            updated.index("system_mcp_flow_demo"),
            updated.index("-- Table structure for system_menu"),
        )

    def test_ensure_parent_creates_root_menu(self) -> None:
        sql = "SET FOREIGN_KEY_CHECKS = 0;\nSET FOREIGN_KEY_CHECKS = 1;"
        updated, parent_id, _created = ensure_parent_menu(
            sql, {"name": "系统管理", "path": "/system", "icon": "ep:menu"})
        self.assertIn("'系统管理'", updated)
        self.assertIn("'/system'", updated)
        self.assertEqual(parent_id, 1)

    def test_ensure_parent_uses_segment(self) -> None:
        rules = (
            "<!-- sql-id-segments:start -->\n```json\n"
            '{"nextModuleBase": 50, "modules": {"system": 1},\n'
            ' "autoIncrement": {"default": 10001, "shared": {}}}\n'
            "```\n<!-- sql-id-segments:end -->\n"
        )
        with TemporaryDirectory() as tmp:
            rules_path = Path(tmp) / "README.md"
            rules_path.write_text(rules, encoding="utf-8")
            config = make_config()
            config.sql_rules_path = rules_path
            sql = ("-- ----------------------------\n-- Records of system_menu\n"
                   "-- ----------------------------\nBEGIN;\n"
                   "INSERT INTO `system_menu` (`id`, `name`) VALUES (1, 'a');\n"
                   "INSERT INTO `system_menu` (`id`, `name`) VALUES (2, 'b');\n"
                   "INSERT INTO `system_menu` (`id`, `name`) VALUES (3, 'c');\n"
                   "COMMIT;\n")
            parent = {"path": "/pay", "name": "支付", "icon": "ep:money"}
            updated, parent_id, _created = ensure_parent_menu(sql, parent, config, "system")
            self.assertEqual(parent_id, 4)
            self.assertIn("VALUES (4,", updated)
            extended = (sql + "INSERT INTO `system_menu` (`id`, `name`) "
                        "VALUES (13480, 'legacy');\n")
            updated, parent_id, _created = ensure_parent_menu(extended, parent, config, "system")
            self.assertEqual(parent_id, 4)
            self.assertIn("VALUES (4,", updated)

    def test_ensure_parent_merges_db_max_inside_segment(self) -> None:
        rules = (
            "<!-- sql-id-segments:start -->\n```json\n"
            '{"nextModuleBase": 200, "modules": {"demo": 50},\n'
            ' "autoIncrement": {"default": 10001, "shared": {}}}\n'
            "```\n<!-- sql-id-segments:end -->\n"
        )
        with TemporaryDirectory() as tmp:
            rules_path = Path(tmp) / "README.md"
            rules_path.write_text(rules, encoding="utf-8")
            config = make_config()
            config.sql_rules_path = rules_path
            sql = "INSERT INTO `system_menu` (`id`, `name`) VALUES (50, 'a');\n"
            parent = {"path": "/demo", "name": "示例", "icon": "ep:menu"}
            _updated, parent_id, _created = ensure_parent_menu(
                sql, parent, config, "demo", db_max=80)
            self.assertEqual(parent_id, 81)
            _updated, parent_id, _created = ensure_parent_menu(
                sql, parent, config, "demo", db_max=None)
            self.assertEqual(parent_id, 51)

    def test_parse_dict_values(self) -> None:
        sql = (
            "INSERT INTO `system_dict_data` (`id`, `sort`, `label`, `value`, `dict_type`) VALUES "
            "(90, 1, '开启', '0', 'mcp_flow_status');\n"
            "INSERT INTO `system_dict_data` (`id`, `sort`, `label`, `value`, `dict_type`) VALUES "
            "(91, 2, '关闭', '1', 'mcp_flow_status');"
        )
        self.assertEqual(parse_dict_values(sql, "mcp_flow_status"), [("0", "开启"), ("1", "关闭")])

    def test_create_enum_file_uses_base_package(self) -> None:
        with TemporaryDirectory() as tmp:
            path = create_enum_file(
                Path(tmp), "cn.fanstars", "system", "mcp_flow_status",
                [("0", "开启"), ("1", "关闭")], constants=["ENABLE", "DISABLE"])
            text = path.read_text(encoding="utf-8")
            self.assertIn("package cn.fanstars.module.system.enums.mcp;", text)
            self.assertIn("enum McpFlowStatusEnum", text)
            self.assertIn("ENABLE(0, \"开启\")", text)

    def test_module_pom_has_model_version(self):
        text = apply_bundle._module_pom(
            "cn.iocoder.boot", "yudao", "yudao-module-member",
            ["yudao-spring-boot-starter-mybatis"])
        self.assertIn('<?xml version="1.0" encoding="UTF-8"?>', text)
        self.assertIn("<modelVersion>4.0.0</modelVersion>", text)

    def test_error_code_import_added_once(self):
        source = ("package cn.iocoder.yudao.module.member.enums;\n\n"
                  "public interface ErrorCodeConstants {\n}\n")
        merged = apply_bundle.merge_error_code_entries(
            source, [{"name": "MEMBER_NOT_EXISTS", "message": "不存在"}], 1_004_000_000)
        merged = apply_bundle.ensure_error_code_import(merged, "cn.iocoder.yudao")
        self.assertEqual(
            merged.count("import cn.iocoder.yudao.framework.common.exception.ErrorCode;"), 1)

    def test_constant_name_not_disable_for_one(self):
        with TemporaryDirectory() as tmp:
            path = apply_bundle.create_enum_file(
                Path(tmp), "cn.iocoder.yudao", "member", "member_sex_custom",
                [("1", "男"), ("2", "女")], constants=["MALE", "FEMALE"])
            text = path.read_text(encoding="utf-8")
            self.assertIn("MALE(1, \"男\")", text)
            self.assertNotIn("DISABLE", text)

    def test_dict_ids_are_separate(self):
        ids_type = [4001]
        ids_data = [4001, 4002]
        self.assertEqual(sql_rules.next_id_in_segment(ids_type, 4001, 5001), 4002)
        self.assertEqual(sql_rules.next_id_in_segment(ids_data, 4001, 5001), 4003)

    def test_next_dict_ids_and_render_dict_sql(self) -> None:
        sql = (
            "INSERT INTO `system_dict_type` (`id`, `name`, `type`, `status`, `remark`, "
            "`creator`, `create_time`, `updater`, `update_time`, `deleted`, `deleted_time`) "
            "VALUES (4001, '已有', 'member_old', 0, '', '1', CURRENT_TIMESTAMP, '1', "
            "CURRENT_TIMESTAMP, b'0', NULL);\n"
            "INSERT INTO `system_dict_data` (`id`, `sort`, `label`, `value`, `dict_type`, "
            "`status`, `color_type`, `css_class`, `remark`, `creator`, `create_time`, "
            "`updater`, `update_time`, `deleted`) VALUES (4001, 1, 'A', '0', 'member_old', "
            "0, 'default', '', '', '1', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0');\n"
            "INSERT INTO `system_dict_data` (`id`, `sort`, `label`, `value`, `dict_type`, "
            "`status`, `color_type`, `css_class`, `remark`, `creator`, `create_time`, "
            "`updater`, `update_time`, `deleted`) VALUES (4002, 2, 'B', '1', 'member_old', "
            "0, 'default', '', '', '1', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0');\n"
        )
        type_id, data_id = next_dict_ids(sql, 4001, 5001)
        self.assertEqual(type_id, 4002)
        self.assertEqual(data_id, 4003)
        lines = render_dict_sql([{
            "dictType": "member_verification_status",
            "name": "认证状态",
            "values": [
                {"value": "0", "label": "未认证", "constant": "UNVERIFIED"},
                {"value": "1", "label": "已认证", "constant": "VERIFIED"},
            ],
        }], sql, 4001, 5001)
        self.assertEqual(len(lines), 3)
        self.assertIn("VALUES (4002,", lines[0])
        self.assertIn("'member_verification_status'", lines[0])
        self.assertIn("VALUES (4003,", lines[1])
        self.assertIn("'未认证'", lines[1])
        self.assertIn("VALUES (4004,", lines[2])
        self.assertTrue(find_dict_type(sql, "member_old"))
        self.assertFalse(find_dict_type(sql, "member_verification_status"))

    def test_apply_sql_dict_decision_dual_write(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            rules = root / "README.md"
            rules.write_text(
                "<!-- sql-id-segments:start -->\n```json\n"
                '{"modules":{"member":4001},"nextModuleBase":5001,'
                '"autoIncrement":{"default":10001,"shared":{"system_menu":100001}}}\n'
                "```\n<!-- sql-id-segments:end -->\n"
                "| member | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n",
                encoding="utf-8")
            config = make_config()
            config.sql_prelude = ["drop.sql", "module-system.sql"]
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_rules_path = rules
            config.sql_dir.mkdir()
            workdir = root / "bundle"
            workdir.mkdir()
            decision = root / "dict-decision.json"
            decision.write_text(
                '{"creates":[{"dictType":"member_verification_status","name":"认证状态",'
                '"values":[{"value":"0","label":"未认证","constant":"UNVERIFIED"},'
                '{"value":"1","label":"已认证","constant":"VERIFIED"}]}]}',
                encoding="utf-8")
            ddl = root / "member.sql"
            ddl.write_text(
                "CREATE TABLE `member_user` (`id` bigint NOT NULL AUTO_INCREMENT);",
                encoding="utf-8")
            upgrade = apply_sql(
                config, {"moduleName": "member", "businessName": "user"},
                workdir, [ddl], False, dict_decision=decision)
            self.assertIsNotNone(upgrade)
            upgrade_text = upgrade.read_text(encoding="utf-8")
            base = (config.sql_dir / "fan-module-member.sql").read_text(encoding="utf-8")
            self.assertIn("member_verification_status", upgrade_text)
            self.assertIn("member_verification_status", base)
            self.assertIn("INSERT INTO `system_dict_type`", upgrade_text)
            self.assertIn("INSERT INTO `system_dict_data`", upgrade_text)
            self.assertNotIn("DROP", upgrade_text)
            # idempotent: second pass skips existing type
            upgrade2 = apply_sql(
                config, {"moduleName": "member", "businessName": "user"},
                workdir, [ddl], False, dict_decision=decision)
            self.assertIsNone(upgrade2)

    def test_dict_sections_precede_menu_and_upgrade_wraps_each_table(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            rules = root / "README.md"
            rules.write_text(
                "<!-- sql-id-segments:start -->\n```json\n"
                '{"modules":{"demo":4001},"nextModuleBase":5001,'
                '"autoIncrement":{"default":10001,"shared":{"system_menu":100001}}}\n'
                "```\n<!-- sql-id-segments:end -->\n"
                "| demo | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n",
                encoding="utf-8")
            config = make_config()
            config.frontend_dict_flavor = "vue3"
            config.sql_rules_path = rules
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            config.vben_root = root / "ui"
            (config.vben_root / "src/utils").mkdir(parents=True)
            (config.vben_root / "src/utils/dict.ts").write_text(
                "export enum DICT_TYPE {\n  COMMON_STATUS = 'common_status'\n}\n",
                encoding="utf-8")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "menu.plan.json").write_text(
                '{"parent":{"name":"演示中心","path":"/demo","icon":"ep:menu"},'
                '"menu":{"name":"SQL探针","path":"sql-probe","component":"demo/sql/index",'
                '"componentName":"SqlProbe","type":2,"sort":0,"icon":"ep:document"},'
                '"buttons":[]}',
                encoding="utf-8")
            decision = root / "dict-decision.json"
            decision.write_text(
                '{"columns":[],"creates":[{"dictType":"demo_status","name":"演示状态",'
                '"values":[{"value":"0","label":"开启","constant":"ENABLE"}]}]}',
                encoding="utf-8")
            ddl = root / "demo.sql"
            ddl.write_text("CREATE TABLE `demo_sql_probe` (`id` bigint NOT NULL AUTO_INCREMENT);",
                           encoding="utf-8")
            upgrade = apply_sql(
                config, {"moduleName": "demo", "businessName": "sql", "className": "SqlProbe"},
                workdir, [ddl], False, dict_decision=decision)
            base = (config.sql_dir / "fan-module-demo.sql").read_text(encoding="utf-8")
            up = upgrade.read_text(encoding="utf-8")
        self.assertLess(base.find("Records of system_dict_type"), base.find("Records of system_dict_data"))
        self.assertLess(base.find("Records of system_dict_data"), base.find("Records of system_menu"))
        self.assertLess(up.find("CREATE TABLE"), up.find("BEGIN;"))
        self.assertEqual(up.count("BEGIN;"), 3)
        self.assertEqual(up.count("COMMIT;"), 3)
        self.assertLess(up.find("system_dict_type"), up.find("system_dict_data"))
        self.assertLess(up.find("INSERT INTO `system_dict_data`"), up.find("INSERT INTO `system_menu`"))

    def test_insert_table_ddl_adds_semicolon(self) -> None:
        sql = "-- Table structure for system_menu\nCREATE TABLE `system_menu` (id bigint);\n"
        updated = insert_table_ddl(sql, "system_demo", "CREATE TABLE `system_demo` (id bigint)")
        self.assertIn("CREATE TABLE `system_demo` (id bigint);", updated)

    def test_ensure_auto_increment_replaces_and_adds(self) -> None:
        from scripts.apply_bundle import ensure_auto_increment
        replaced = ensure_auto_increment(
            "CREATE TABLE `t` (`id` bigint NOT NULL AUTO_INCREMENT) ENGINE = InnoDB AUTO_INCREMENT = 7;")
        self.assertIn("AUTO_INCREMENT = 10001", replaced)
        added = ensure_auto_increment(
            "CREATE TABLE `t` (`id` bigint NOT NULL AUTO_INCREMENT) ENGINE = InnoDB;")
        self.assertIn("ENGINE = InnoDB AUTO_INCREMENT = 10001", added)

    def test_insert_table_ddl_has_no_records_comment(self) -> None:
        sql = "-- Table structure for a\nCREATE TABLE `a` (`id` bigint);\n"
        updated = insert_table_ddl(sql, "b", "CREATE TABLE `b` (`id` bigint NOT NULL AUTO_INCREMENT);")
        self.assertNotIn("-- Records of b", updated)
        self.assertIn("AUTO_INCREMENT = 10001", updated)

    def test_insert_menu_rows_keeps_order_and_creates_block(self) -> None:
        from scripts.apply_bundle import insert_menu_rows
        sql = ("-- ----------------------------\n-- Records of system_menu\n"
               "-- ----------------------------\nBEGIN;\n"
               "INSERT INTO `system_menu` (`id`, `name`) VALUES (1, 'a');\nCOMMIT;\n")
        row = "INSERT INTO `system_menu` (`id`, `name`) VALUES (2, 'b');"
        updated = insert_menu_rows(sql, [row], "system_menu")
        self.assertLess(updated.index("VALUES (1,"), updated.index("VALUES (2,"))
        created = insert_menu_rows("SET FOREIGN_KEY_CHECKS = 0;\n\n-- 恢复外键检查\nSET FOREIGN_KEY_CHECKS = 1;\n",
                                   [row], "system_menu")
        self.assertIn("-- Records of system_menu", created)
        self.assertIn("BEGIN;", created)

    def test_new_module_sql_uses_section_layout(self) -> None:
        from scripts.apply_bundle import new_module_sql
        text = new_module_sql("pay", ["drop.sql", "module-system.sql"])
        self.assertIn("SET NAMES utf8mb4;", text)
        self.assertIn("-- 关闭外键检查", text)
        self.assertIn("-- 恢复外键检查", text)
        self.assertIn("SET FOREIGN_KEY_CHECKS = 1;", text)

    def test_append_drop_tables_is_commented(self) -> None:
        from scripts.apply_bundle import append_drop_tables
        with TemporaryDirectory() as tmp:
            sql_dir = Path(tmp)
            (sql_dir / "fan-drop.sql").write_text(
                "-- 恢复外键检查\nSET FOREIGN_KEY_CHECKS = 1;\n", encoding="utf-8")
            append_drop_tables(sql_dir, "pay", ["pay_order"])
            text = (sql_dir / "fan-drop.sql").read_text(encoding="utf-8")
            self.assertIn("-- pay 模块", text)
            self.assertIn("-- DROP TABLE IF EXISTS `pay_order`;", text)
            self.assertNotIn("\nDROP TABLE", text)

    def test_next_menu_start_ignores_out_of_segment(self) -> None:
        from scripts.apply_bundle import next_menu_start
        self.assertEqual(next_menu_start(4, 13493, 1, 50), 4)
        self.assertEqual(next_menu_start(4, 60, 1, 50), 4)
        self.assertEqual(next_menu_start(4, 10, 1, 50), 11)

    def test_insert_table_ddl_strips_drop_and_comment(self) -> None:
        sql = "-- Table structure for a\nCREATE TABLE `a` (`id` bigint);\n"
        ddl = "-- copied\nDROP TABLE IF EXISTS `b`;\nCREATE TABLE `b` (`id` bigint NOT NULL AUTO_INCREMENT);"
        updated = insert_table_ddl(sql, "b", ddl)
        self.assertNotIn("DROP TABLE", updated)
        self.assertEqual(updated.count("-- Table structure for b"), 1)
        with self.assertRaises(ValueError):
            insert_table_ddl(updated, "b", ddl)

    def test_insert_menu_rows_multiline(self) -> None:
        from scripts.apply_bundle import insert_menu_rows
        sql = ("-- ----------------------------\n-- Records of system_menu\n"
               "-- ----------------------------\nBEGIN;\n"
               "INSERT INTO `system_menu` (`id`, `name`)\nVALUES (1, 'a');\nCOMMIT;\n")
        row = "INSERT INTO `system_menu` (`id`, `name`) VALUES (2, 'b');"
        updated = insert_menu_rows(sql, [row])
        self.assertEqual(updated.count("-- Records of system_menu"), 1)
        self.assertLess(updated.index("VALUES (1,"), updated.index("VALUES (2,"))

    def test_append_drop_tables_existing_group(self) -> None:
        from scripts.apply_bundle import append_drop_tables
        with TemporaryDirectory() as tmp:
            sql_dir = Path(tmp)
            (sql_dir / "fan-drop.sql").write_text(
                "-- ----------------------------\n-- pay 模块\n-- ----------------------------\n"
                "-- DROP TABLE IF EXISTS `pay_old`;\n\n-- 恢复外键检查\nSET FOREIGN_KEY_CHECKS = 1;\n",
                encoding="utf-8")
            append_drop_tables(sql_dir, "pay", ["pay_new"])
            text = (sql_dir / "fan-drop.sql").read_text(encoding="utf-8")
            self.assertIn("-- DROP TABLE IF EXISTS `pay_new`;", text)
            self.assertEqual(text.count("-- pay 模块"), 1)

    def test_upgrade_ddl_removes_drop_and_all_create(self) -> None:
        ddl = ("DROP TABLE IF EXISTS `a`;\nCREATE TABLE `a` (id bigint);\n"
               "DROP TABLE IF EXISTS `b`;\nCREATE TABLE `b` (id bigint);")
        upgraded = upgrade_ddl(ddl)
        self.assertNotIn("DROP TABLE", upgraded)
        self.assertEqual(upgraded.count("CREATE TABLE IF NOT EXISTS"), 2)

    def test_next_menu_id_handles_multiline_insert(self) -> None:
        sql = ("INSERT INTO `system_menu` (`id`, `name`)\nVALUES (152, 'x');\n")
        self.assertEqual(next_menu_id(sql), 153)

    def test_ensure_dict_constant_creates_missing_file(self) -> None:
        with TemporaryDirectory() as tmp:
            config = make_config()
            config.boot_root = Path(tmp)
            ensure_dict_constant(config, "system", "mcp_flow_status")
            path = (Path(tmp) / "fan-module-system/src/main/java/cn/fanstars/module/system/enums"
                    / "DictTypeConstants.java")
            self.assertIn("MCP_FLOW_STATUS", path.read_text(encoding="utf-8"))

    def test_apply_sql_supports_master_and_sub_ddl(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            module_sql = config.sql_dir / "fan-module-system.sql"
            module_sql.write_text("SET FOREIGN_KEY_CHECKS = 0;\nSET FOREIGN_KEY_CHECKS = 1;",
                                  encoding="utf-8")
            workdir = root / "bundle"
            workdir.mkdir()
            master = root / "master.sql"
            master.write_text("DROP TABLE IF EXISTS `system_cg_master`;\n"
                              "CREATE TABLE `system_cg_master` (id bigint);", encoding="utf-8")
            sub = root / "sub.sql"
            sub.write_text("CREATE TABLE `system_cg_sub` (id bigint);", encoding="utf-8")
            manifest = {"moduleName": "system", "businessName": "cgmaster",
                        "tableName": "system_cg_master"}

            upgrade = apply_sql(config, manifest, workdir, [master, sub], False)

            self.assertIsNotNone(upgrade)
            base = module_sql.read_text(encoding="utf-8")
            self.assertIn("system_cg_master", base)
            self.assertIn("system_cg_sub", base)
            text = upgrade.read_text(encoding="utf-8")
            self.assertNotIn("DROP TABLE", text)
            self.assertEqual(text.count("CREATE TABLE IF NOT EXISTS"), 2)

    def test_no_baseline_keeps_align_and_adds_field(self):
        current = "field: 'name',\n      align: 'left',\n    },\nexport function extra() { return 1 }\n"
        new = "field: 'name',\n      align: 'center',\n    },\nfield: 'mobile',\n      align: 'left',\n    },\n"
        merged = apply_bundle.merge_generated(None, current, new)
        self.assertIn("align: 'left'", merged)
        self.assertIn("field: 'mobile'", merged)
        self.assertIn("function extra()", merged)

    def test_both_sides_changed_raises(self):
        baseline = "align: 'center'"
        current = "align: 'left'"
        new = "align: 'right'"
        with self.assertRaises(apply_bundle.FileConflict):
            apply_bundle.merge_generated(baseline, current, new)

    def test_copy_sources_skips_when_both_sides_changed(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            workdir = root / "bundle"
            config = make_config()
            config.boot_root = root / "repo"
            logical = "fan-module-system/src/main/java/Demo.java"
            source = workdir / logical
            source.parent.mkdir(parents=True)
            source.write_text("align: 'right'", encoding="utf-8")
            target = config.boot_root / logical
            target.parent.mkdir(parents=True)
            target.write_text("align: 'left'", encoding="utf-8")
            base = root / ".tmp/f-base-codegen-base" / logical
            base.parent.mkdir(parents=True)
            base.write_text("align: 'center'", encoding="utf-8")
            manifest = {"frontType": 40, "files": [{"kind": "backend", "path": logical}]}
            copied = copy_sources(
                manifest, workdir, config, dry_run=False, workspace=root)
            self.assertEqual(copied, [])
            self.assertEqual(target.read_text(encoding="utf-8"), "align: 'left'")

    def test_frontend_owner_class_from_vue_and_api(self) -> None:
        self.assertEqual(
            frontend_owner_class("defineOptions({ name: 'SmokeOrder' })\n"),
            "SmokeOrder")
        self.assertEqual(
            frontend_owner_class("export const SmokeSingleApi = {\n"),
            "SmokeSingle")
        self.assertIsNone(frontend_owner_class("const x = 1\n"))

    def test_check_frontend_index_owners_blocks_other_class(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.vben_root = root / "fan-base-vben"
            logical = "fan-base-vben/src/views/demo/smoke/index.vue"
            target = map_frontend_path(logical, 20, config)
            target.parent.mkdir(parents=True)
            target.write_text("defineOptions({ name: 'SmokeOrder' })\n", encoding="utf-8")
            workdir = root / "bundle"
            source = workdir / logical
            source.parent.mkdir(parents=True)
            source.write_text(
                "defineOptions({ name: 'SmokeSingle' })\n", encoding="utf-8")
            manifest = {
                "moduleName": "demo",
                "className": "SmokeSingle",
                "frontType": 20,
                "files": [{"kind": "frontend", "path": logical}],
            }
            with self.assertRaises(FileConflict):
                check_frontend_index_owners(manifest, workdir, config)

    def test_check_frontend_index_owners_same_class_ok(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.vben_root = root / "fan-base-vben"
            logical = "fan-base-vben/src/api/demo/smoke/index.ts"
            target = map_frontend_path(logical, 20, config)
            target.parent.mkdir(parents=True)
            target.write_text("export const SmokeSingleApi = {\n", encoding="utf-8")
            workdir = root / "bundle"
            source = workdir / logical
            source.parent.mkdir(parents=True)
            source.write_text("export const SmokeSingleApi = {\n", encoding="utf-8")
            manifest = {
                "moduleName": "demo",
                "className": "SmokeSingle",
                "frontType": 20,
                "files": [{"kind": "frontend", "path": logical}],
            }
            check_frontend_index_owners(manifest, workdir, config)

    def test_copy_sources_aborts_on_frontend_index_class_conflict(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "repo"
            config.vben_root = root / "fan-base-vben"
            logical = "fan-base-vben/src/views/demo/smoke/index.vue"
            target = map_frontend_path(logical, 20, config)
            target.parent.mkdir(parents=True)
            target.write_text("defineOptions({ name: 'SmokeOrder' })\n", encoding="utf-8")
            workdir = root / "bundle"
            source = workdir / logical
            source.parent.mkdir(parents=True)
            source.write_text(
                "defineOptions({ name: 'SmokeSingle' })\n", encoding="utf-8")
            manifest = {
                "moduleName": "demo",
                "className": "SmokeSingle",
                "frontType": 20,
                "files": [{"kind": "frontend", "path": logical}],
            }
            with self.assertRaises(FileConflict):
                copy_sources(manifest, workdir, config, dry_run=False, workspace=root)
            self.assertEqual(
                target.read_text(encoding="utf-8"),
                "defineOptions({ name: 'SmokeOrder' })\n")

    def test_copy_sources_force_allows_frontend_index_class_conflict(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "repo"
            config.vben_root = root / "fan-base-vben"
            logical = "fan-base-vben/src/views/demo/smoke/index.vue"
            target = map_frontend_path(logical, 20, config)
            target.parent.mkdir(parents=True)
            target.write_text("defineOptions({ name: 'SmokeOrder' })\n", encoding="utf-8")
            workdir = root / "bundle"
            source = workdir / logical
            source.parent.mkdir(parents=True)
            new_text = "defineOptions({ name: 'SmokeSingle' })\n"
            source.write_text(new_text, encoding="utf-8")
            manifest = {
                "moduleName": "demo",
                "className": "SmokeSingle",
                "frontType": 20,
                "files": [{"kind": "frontend", "path": logical}],
            }
            copied = copy_sources(
                manifest, workdir, config, dry_run=False, force=True, workspace=root)
            self.assertEqual(len(copied), 1)
            self.assertEqual(target.read_text(encoding="utf-8"), new_text)

    def test_apply_error_codes_reads_json_bundle(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "repo"
            self.write_range(
                config.boot_root,
                "// 模块 system 错误码区间 [1-002-000-000 ~ 1-003-000-000)\n")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "error-codes.json").write_text(
                '[{"name": "NEW_CODE", "message": "新增"}]', encoding="utf-8")
            target = (config.boot_root / "fan-module-system/src/main/java/cn/fanstars/module/system/enums"
                      / "ErrorCodeConstants.java")
            target.parent.mkdir(parents=True)
            target.write_text(
                "public class ErrorCodeConstants {\n"
                "    ErrorCode OLD = new ErrorCode(1_002_030_000, \"旧\");\n}\n",
                encoding="utf-8")
            apply_error_codes(config.boot_root, {"moduleName": "system", "files": []},
                              workdir, config, dry_run=False)
            text = target.read_text(encoding="utf-8")
            self.assertIn("NEW_CODE", text)
            self.assertIn("1_002_030_001", text)

    def test_merge_error_code_entries_from_json(self) -> None:
        source = "    ErrorCode OLD = new ErrorCode(1_002_030_000, \"旧\");\n}"
        merged = merge_error_code_entries(source, [{"name": "NEW", "message": "新增"}],
                                          1_002_030_001)
        self.assertIn("NEW", merged)
        self.assertIn("1_002_030_001", merged)

    def test_merge_error_codes_skips_duplicate_and_appends_new(self) -> None:
        source = (
            "    ErrorCode DEMO_EXISTS = new ErrorCode(1_002_030_000, \"已存在\");\n"
            "    // 其他常量\n}"
        )
        manual = (
            "    ErrorCode DEMO_EXISTS = new ErrorCode(TODO 补充编号, \"已存在\");\n"
            "    ErrorCode DEMO_NEW = new ErrorCode(TODO 补充编号, \"新增\");\n"
        )
        updated = merge_error_codes(source, manual, 1_002_030_000)
        self.assertEqual(updated.count("DEMO_EXISTS"), 1)
        self.assertIn("DEMO_NEW", updated)
        self.assertIn("1_002_030_001", updated)

    def test_upgrade_ddl_sets_auto_increment(self) -> None:
        text = upgrade_ddl(
            "DROP TABLE IF EXISTS `t`;\n"
            "CREATE TABLE `t` (`id` bigint NOT NULL AUTO_INCREMENT) AUTO_INCREMENT = 7;")
        self.assertNotIn("DROP TABLE", text)
        self.assertIn("CREATE TABLE IF NOT EXISTS", text)
        self.assertIn("AUTO_INCREMENT = 10001", text)

    def test_insert_table_ddl_keeps_section_borders(self) -> None:
        sql = (
            "-- ----------------------------\n"
            "-- Table structure for a\n"
            "-- ----------------------------\n"
            "CREATE TABLE `a` (`id` bigint);\n\n"
            "-- ----------------------------\n"
            "-- Records of a\n"
            "-- ----------------------------\n"
            "BEGIN;\nINSERT INTO `a` (`id`) VALUES (1);\nCOMMIT;\n\n"
            "-- 恢复外键检查\nSET FOREIGN_KEY_CHECKS = 1;\n"
        )
        after_records = insert_table_ddl(
            sql, "b", "CREATE TABLE `b` (`id` bigint NOT NULL AUTO_INCREMENT);")
        before_marker = insert_table_ddl(
            sql, "0", "CREATE TABLE `0` (`id` bigint NOT NULL AUTO_INCREMENT);")
        for updated in (after_records, before_marker):
            self.assertNotIn("-- ----------------------------\n-- ----------------------------", updated)
            self.assertEqual(updated.count("-- ----------------------------"), 6)
            self.assertEqual(updated.count("-- Table structure for a"), 1)
            self.assertEqual(updated.count("-- Records of a"), 1)

    def test_append_drop_tables_existing_group_keeps_order(self) -> None:
        from scripts.apply_bundle import append_drop_tables
        with TemporaryDirectory() as tmp:
            sql_dir = Path(tmp)
            (sql_dir / "fan-drop.sql").write_text(
                "-- ----------------------------\n-- pay 模块\n-- ----------------------------\n"
                "-- DROP TABLE IF EXISTS `pay_zzz`;\n\n-- 恢复外键检查\nSET FOREIGN_KEY_CHECKS = 1;\n",
                encoding="utf-8")
            append_drop_tables(sql_dir, "pay", ["pay_aaa"])
            text = (sql_dir / "fan-drop.sql").read_text(encoding="utf-8")
            self.assertEqual(text.count("-- DROP TABLE IF EXISTS"), 2)
            self.assertLess(text.index("pay_zzz"), text.index("pay_aaa"))

    def test_new_module_sql_uses_configured_prelude(self) -> None:
        from scripts.apply_bundle import new_module_sql
        text = new_module_sql("pay", ["drop.sql", "module-system.sql", "module-infra.sql"])
        self.assertIn("drop.sql → module-system.sql → module-infra.sql → 本文件", text)

    def test_new_module_sql_rejects_empty_prelude(self) -> None:
        from scripts.apply_bundle import new_module_sql
        from scripts.project_config import ConfigError
        with self.assertRaises(ConfigError):
            new_module_sql("pay", [])

    def test_upgrade_includes_new_parent_without_blank_lines(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.sql_prelude = ["drop.sql", "module-system.sql"]
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "menu.plan.json").write_text(
                '{"parent":{"name":"demo","path":"/demo","icon":"ep:menu"},'
                '"menu":{"name":"卡片管理","path":"card","component":"demo/card/index",'
                '"componentName":"Card","type":2,"sort":0,"icon":"ep:document"},'
                '"buttons":[{"name":"卡片查询","permission":"demo:card:query","type":3,"sort":1}]}',
                encoding="utf-8")
            ddl = root / "demo.sql"
            ddl.write_text("CREATE TABLE `demo_phone_card` (id bigint);", encoding="utf-8")
            upgrade = apply_sql(config, {"moduleName": "demo", "businessName": "phone"},
                                workdir, [ddl], False)
            text = upgrade.read_text(encoding="utf-8")
            self.assertIn("'/demo'", text)
            self.assertIn("'卡片管理'", text)
            self.assertNotRegex(text, r"INSERT INTO `system_menu`[^;]*;\n\nINSERT INTO `system_menu`")
            base = (config.sql_dir / "fan-module-demo.sql").read_text(encoding="utf-8")
            self.assertIn("'/demo'", base)

    def test_upgrade_parent_id_follows_aggregated_menu_ids(self) -> None:
        import re
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.sql_rules_path = None
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            (config.sql_dir / "fan-module-system.sql").write_text(
                "INSERT INTO `system_menu` (`id`, `name`) VALUES (1, '系统管理');\n"
                "INSERT INTO `system_menu` (`id`, `name`) VALUES (3005, '已有菜单');\n",
                encoding="utf-8")
            (config.sql_dir / "fan-module-infra.sql").write_text(
                "SET NAMES utf8mb4;\n", encoding="utf-8")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "menu.plan.json").write_text(
                '{"parent":{"name":"demo","path":"/demo","icon":"ep:menu"},'
                '"menu":{"name":"卡片管理","path":"card","component":"demo/card/index",'
                '"componentName":"Card","type":2,"sort":0,"icon":"ep:document"},'
                '"buttons":[{"name":"卡片查询","permission":"demo:card:query","type":3,"sort":1}]}',
                encoding="utf-8")
            ddl = root / "demo.sql"
            ddl.write_text("CREATE TABLE `demo_phone_card` (id bigint);", encoding="utf-8")
            upgrade = apply_sql(config, {"moduleName": "demo", "businessName": "phone"},
                                workdir, [ddl], False)
            text = upgrade.read_text(encoding="utf-8")
            rows = re.findall(
                r"INSERT INTO `system_menu` .*?VALUES \((\d+), '([^']*)', '([^']*)', "
                r"(\d+), (\d+), (\d+), '([^']*)'",
                text, re.S)
            parent_id = int(next(row[0] for row in rows if row[6] == "/demo"))
            self.assertGreater(parent_id, 3005)
            self.assertNotEqual(parent_id, 1)
            child_ids = [int(row[0]) for row in rows if int(row[0]) != parent_id]
            self.assertTrue(child_ids)
            for child_id in child_ids:
                self.assertGreater(child_id, parent_id)
                self.assertNotEqual(child_id, 1)

    def test_insert_before_closing_line_uses_parent_indent(self) -> None:
        root = "    <modules>\n        <module>yudao-module-mcp</module>\n    </modules>\n"
        server = "    <dependencies>\n        <dependency>\n            <groupId>g</groupId>\n            <artifactId>yudao-module-mcp</artifactId>\n        </dependency>\n    </dependencies>\n"
        bom = "    <dependencyManagement>\n        <dependencies>\n            <dependency>\n                <groupId>g</groupId>\n                <artifactId>yudao-module-mcp</artifactId>\n                <version>${revision}</version>\n            </dependency>\n        </dependencies>\n    </dependencyManagement>\n"
        module_line = "<module>yudao-module-shop</module>"
        dep = apply_bundle._dependency_xml("g", "yudao-module-shop")
        dep_ver = apply_bundle._dependency_xml("g", "yudao-module-shop", "${revision}")
        root_out = apply_bundle.insert_before_closing_line(root, "</modules>", module_line)
        server_out = apply_bundle.insert_before_closing_line(server, "</dependencies>", dep)
        bom_out = apply_bundle.insert_before_closing_line(
            bom, "</dependencies>", dep_ver, before_marker="</dependencyManagement>")
        self.assertIn("\n        <module>yudao-module-shop</module>\n", root_out)
        self.assertIn("\n        <dependency>\n            <groupId>g</groupId>\n", server_out)
        self.assertIn("\n            <dependency>\n                <groupId>g</groupId>\n", bom_out)
        self.assertIn("                <version>${revision}</version>\n", bom_out)
        again = apply_bundle.insert_before_closing_line(root_out, "</modules>", module_line)
        self.assertEqual(root_out, again)
        import xml.etree.ElementTree as ET
        ET.fromstring(root_out)
        ET.fromstring(server_out)
        ET.fromstring(bom_out)

    def scaffold_config(self) -> dict:
        return {
            "rootPom": "pom.xml",
            "serverPom": "server/pom.xml",
            "bomPom": "bom/pom.xml",
            "groupId": "com.example",
            "parentArtifactId": "example-parent",
            "openApiMethod": "com.example.swagger.ExampleOpenApi.buildGroupedOpenApi",
            "starters": ["example-starter-mybatis", "example-starter-security"],
            "tenantStarter": "example-starter-tenant",
            "excelStarter": "example-starter-excel",
        }

    def test_scaffold_writes_bom_and_openapi_without_server_version(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root
            config.base_package = "com.example"
            config.module_scaffold = self.scaffold_config()
            (root / "pom.xml").write_text(
                "<project>\n    <modules>\n    </modules>\n</project>\n", encoding="utf-8")
            server = root / "server/pom.xml"
            server.parent.mkdir(parents=True)
            server.write_text(
                "<project>\n    <dependencies>\n    </dependencies>\n</project>\n", encoding="utf-8")
            bom = root / "bom/pom.xml"
            bom.parent.mkdir(parents=True)
            bom.write_text(
                "<project>\n    <dependencyManagement>\n        <dependencies>\n"
                "        </dependencies>\n    </dependencyManagement>\n</project>\n",
                encoding="utf-8")
            ensure_module_scaffold(config, "demo", False, tenant=True, export=False)
            module_pom = (root / "fan-module-demo/pom.xml").read_text(encoding="utf-8")
            self.assertIn("example-starter-mybatis", module_pom)
            self.assertIn("example-starter-tenant", module_pom)
            self.assertNotIn("example-starter-excel", module_pom)
            self.assertNotIn("<version>", module_pom.split("<dependencies>")[1])
            server_text = server.read_text(encoding="utf-8")
            self.assertIn("<artifactId>fan-module-demo</artifactId>", server_text)
            self.assertNotIn("<version>", server_text)
            bom_text = bom.read_text(encoding="utf-8")
            self.assertIn("<artifactId>fan-module-demo</artifactId>", bom_text)
            self.assertIn("<version>${revision}</version>", bom_text)
            web = (root / "fan-module-demo/src/main/java/com/example/module/demo"
                   / "framework/web/config/DemoWebConfiguration.java")
            source = web.read_text(encoding="utf-8")
            self.assertIn('ExampleOpenApi.buildGroupedOpenApi("demo")', source)
            second = ensure_module_scaffold(config, "demo", False, tenant=True, export=True)
            self.assertFalse(second)
            self.assertNotIn("example-starter-excel",
                             (root / "fan-module-demo/pom.xml").read_text(encoding="utf-8"))

    def test_scaffold_stops_when_a_required_key_is_missing(self) -> None:
        from scripts.project_config import ConfigError
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root
            config.module_scaffold = {"rootPom": "pom.xml"}
            with self.assertRaises(ConfigError) as caught:
                ensure_module_scaffold(config, "demo", False)
            self.assertIn("serverPom", str(caught.exception))

    def write_range(self, boot: Path, body: str) -> None:
        path = boot / "range/ServiceErrorCodeRange.java"
        path.parent.mkdir(parents=True)
        path.write_text(body, encoding="utf-8")

    def test_apply_error_codes_numbers_empty_constants_from_range(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "repo"
            self.write_range(
                config.boot_root,
                "// 模块 demo 错误码区间 [1-009-000-000 ~ 1-010-000-000)\n")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "error-codes.json").write_text(
                '[{"name": "CARD_NOT_EXISTS", "message": "不存在"}]', encoding="utf-8")
            target = (config.boot_root / "fan-module-demo/src/main/java/cn/fanstars/module/demo/enums"
                      / "ErrorCodeConstants.java")
            target.parent.mkdir(parents=True)
            target.write_text("public interface ErrorCodeConstants {\n}\n", encoding="utf-8")
            apply_error_codes(config.boot_root, {"moduleName": "demo", "files": []},
                              workdir, config, dry_run=False)
            text = target.read_text(encoding="utf-8")
            self.assertIn("CARD_NOT_EXISTS", text)
            self.assertIn("1_009_000_000", text)
            self.assertNotIn("1_002_030_000", text)

    def test_apply_error_codes_creates_missing_file(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "repo"
            self.write_range(
                config.boot_root,
                "// 模块 demo 错误码区间 [1-009-000-000 ~ 1-010-000-000)\n")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "error-codes.json").write_text(
                '[{"name": "CARD_NOT_EXISTS", "message": "不存在"}]', encoding="utf-8")
            apply_error_codes(config.boot_root, {"moduleName": "demo", "files": []},
                              workdir, config, dry_run=False)
            target = (config.boot_root / "fan-module-demo/src/main/java/cn/fanstars/module/demo/enums"
                      / "ErrorCodeConstants.java")
            text = target.read_text(encoding="utf-8")
            self.assertIn("package cn.fanstars.module.demo.enums;", text)
            self.assertIn("1_009_000_000", text)

    def test_apply_error_codes_keeps_empty_file_when_unregistered(self) -> None:
        from scripts.project_config import ConfigError
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "repo"
            self.write_range(
                config.boot_root,
                "// 模块 other 错误码区间 [1-009-000-000 ~ 1-010-000-000)\n")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "error-codes.json").write_text(
                '[{"name": "CARD_NOT_EXISTS", "message": "不存在"}]', encoding="utf-8")
            target = (config.boot_root / "fan-module-demo/src/main/java/cn/fanstars/module/demo/enums"
                      / "ErrorCodeConstants.java")
            target.parent.mkdir(parents=True)
            original = "public interface ErrorCodeConstants {\n}\n"
            target.write_text(original, encoding="utf-8")
            with self.assertRaises(ConfigError):
                apply_error_codes(config.boot_root, {"moduleName": "demo", "files": []},
                                  workdir, config, dry_run=False)
            self.assertEqual(original, target.read_text(encoding="utf-8"))

    def test_apply_error_codes_prefers_json_and_reports_duplicate(self) -> None:
        from io import StringIO
        from contextlib import redirect_stdout
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "repo"
            self.write_range(
                config.boot_root,
                "// 模块 demo 错误码区间 [1-009-000-000 ~ 1-010-000-000)\n")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "error-codes.json").write_text(
                '[{"name": "CARD_NOT_EXISTS", "message": "不存在"}]', encoding="utf-8")
            manual = workdir / "ErrorCodeConstants_手动操作.java"
            manual.write_text(
                'ErrorCode ONLY_MANUAL = new ErrorCode(TODO 补充编号, "只在手工");\n',
                encoding="utf-8")
            target = (config.boot_root / "fan-module-demo/src/main/java/cn/fanstars/module/demo/enums"
                      / "ErrorCodeConstants.java")
            target.parent.mkdir(parents=True)
            target.write_text(
                "public interface ErrorCodeConstants {\n"
                "    ErrorCode CARD_NOT_EXISTS = new ErrorCode(1_009_000_000, \"不存在\");\n}\n",
                encoding="utf-8")
            manifest = {"moduleName": "demo", "files": [
                {"kind": "manual", "path": "ErrorCodeConstants_手动操作.java"}]}
            buffer = StringIO()
            with redirect_stdout(buffer):
                apply_error_codes(config.boot_root, manifest, workdir, config, dry_run=False)
            text = target.read_text(encoding="utf-8")
            self.assertNotIn("ONLY_MANUAL", text)
            self.assertEqual(manual.read_text(encoding="utf-8"),
                             'ErrorCode ONLY_MANUAL = new ErrorCode(TODO 补充编号, "只在手工");\n')
            self.assertIn("CARD_NOT_EXISTS", buffer.getvalue())

    def test_apply_error_codes_does_not_create_file_when_unregistered(self) -> None:
        from scripts.project_config import ConfigError
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "repo"
            self.write_range(
                config.boot_root,
                "// 模块 other 错误码区间 [1-009-000-000 ~ 1-010-000-000)\n")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "error-codes.json").write_text(
                '[{"name": "CARD_NOT_EXISTS", "message": "不存在"}]', encoding="utf-8")
            target = (config.boot_root / "fan-module-demo/src/main/java/cn/fanstars/module/demo/enums"
                      / "ErrorCodeConstants.java")
            with self.assertRaises(ConfigError):
                apply_error_codes(config.boot_root, {"moduleName": "demo", "files": []},
                                  workdir, config, dry_run=False)
            self.assertFalse(target.exists())

    def test_scaffold_fills_directory_that_only_has_flattened_pom(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root
            config.base_package = "com.example"
            config.module_scaffold = self.scaffold_config()
            module = root / "fan-module-demo"
            module.mkdir()
            (module / ".flattened-pom.xml").write_text("<flat/>", encoding="utf-8")
            (root / "pom.xml").write_text(
                "<project>\n    <modules>\n    </modules>\n</project>\n", encoding="utf-8")
            server = root / "server/pom.xml"
            server.parent.mkdir(parents=True)
            server.write_text(
                "<project>\n    <dependencies>\n    </dependencies>\n</project>\n", encoding="utf-8")
            bom = root / "bom/pom.xml"
            bom.parent.mkdir(parents=True)
            bom.write_text(
                "<project>\n    <dependencyManagement>\n        <dependencies>\n"
                "        </dependencies>\n    </dependencyManagement>\n</project>\n",
                encoding="utf-8")
            created = ensure_module_scaffold(config, "demo", False, tenant=False, export=False)
            self.assertTrue(created)
            self.assertTrue((module / "pom.xml").is_file())
            self.assertEqual((module / ".flattened-pom.xml").read_text(encoding="utf-8"), "<flat/>")
            self.assertIn("<artifactId>fan-module-demo</artifactId>", server.read_text(encoding="utf-8"))
            self.assertNotIn("example-starter-excel", (module / "pom.xml").read_text(encoding="utf-8"))

    def test_scaffold_does_not_overwrite_existing_pom(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root
            config.base_package = "com.example"
            config.module_scaffold = self.scaffold_config()
            module = root / "fan-module-demo"
            module.mkdir()
            (module / "pom.xml").write_text("<kept/>", encoding="utf-8")
            (root / "pom.xml").write_text(
                "<project>\n    <modules>\n    </modules>\n</project>\n", encoding="utf-8")
            second = ensure_module_scaffold(config, "demo", False, tenant=False, export=True)
            self.assertFalse(second)
            self.assertEqual((module / "pom.xml").read_text(encoding="utf-8"), "<kept/>")

    def test_scaffold_stops_before_write_when_export_starter_missing(self) -> None:
        from scripts.project_config import ConfigError
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root
            config.base_package = "com.example"
            scaffold = self.scaffold_config()
            del scaffold["excelStarter"]
            config.module_scaffold = scaffold
            (root / "pom.xml").write_text(
                "<project>\n    <modules>\n    </modules>\n</project>\n", encoding="utf-8")
            server = root / "server/pom.xml"
            server.parent.mkdir(parents=True)
            server.write_text(
                "<project>\n    <dependencies>\n    </dependencies>\n</project>\n", encoding="utf-8")
            bom = root / "bom/pom.xml"
            bom.parent.mkdir(parents=True)
            bom.write_text(
                "<project>\n    <dependencyManagement>\n        <dependencies>\n"
                "        </dependencies>\n    </dependencyManagement>\n</project>\n",
                encoding="utf-8")
            with self.assertRaises(ConfigError) as caught:
                ensure_module_scaffold(config, "demo", False, tenant=False, export=True)
            self.assertIn("excelStarter", str(caught.exception))
            self.assertFalse((root / "fan-module-demo/pom.xml").exists())

    def test_scaffold_keeps_existing_sources_and_registration(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root
            config.base_package = "com.example"
            config.module_scaffold = self.scaffold_config()
            module = root / "fan-module-demo"
            enums = module / "src/main/java/com/example/module/demo/enums"
            enums.mkdir(parents=True)
            constants = enums / "ErrorCodeConstants.java"
            constants.write_text("public interface ErrorCodeConstants {\n}\n", encoding="utf-8")
            web = (module / "src/main/java/com/example/module/demo/framework/web/config"
                   / "DemoWebConfiguration.java")
            web.parent.mkdir(parents=True)
            web.write_text("class Kept {}\n", encoding="utf-8")
            (root / "pom.xml").write_text(
                "<project>\n    <modules>\n        <module>fan-module-demo</module>\n"
                "    </modules>\n</project>\n", encoding="utf-8")
            server = root / "server/pom.xml"
            server.parent.mkdir(parents=True)
            server.write_text(
                "<project>\n    <dependencies>\n        <dependency>\n"
                "            <groupId>com.example</groupId>\n"
                "            <artifactId>fan-module-demo</artifactId>\n"
                "        </dependency>\n    </dependencies>\n</project>\n", encoding="utf-8")
            bom = root / "bom/pom.xml"
            bom.parent.mkdir(parents=True)
            bom.write_text(
                "<project>\n    <dependencyManagement>\n        <dependencies>\n"
                "            <dependency>\n                <groupId>com.example</groupId>\n"
                "                <artifactId>fan-module-demo</artifactId>\n"
                "                <version>${revision}</version>\n"
                "            </dependency>\n        </dependencies>\n"
                "    </dependencyManagement>\n</project>\n", encoding="utf-8")
            created = ensure_module_scaffold(config, "demo", False, tenant=False, export=False)
            self.assertTrue(created)
            self.assertEqual(constants.read_text(encoding="utf-8"),
                             "public interface ErrorCodeConstants {\n}\n")
            self.assertEqual(web.read_text(encoding="utf-8"), "class Kept {}\n")
            self.assertEqual(server.read_text(encoding="utf-8").count("fan-module-demo"), 1)
            self.assertIn("<artifactId>fan-module-demo</artifactId>", bom.read_text(encoding="utf-8"))
            self.assertEqual(bom.read_text(encoding="utf-8").count("fan-module-demo"), 1)

    def _menu_plan(self):
        return {
            "parent": {"name": "member", "path": "/member", "icon": "ep:menu"},
            "menu": {
                "name": "会员用户管理",
                "path": "user",
                "icon": "ep:document",
                "component": "member/member/index",
                "componentName": "MemberUser",
                "permission": "",
                "type": 2,
                "sort": 0,
            },
            "buttons": [
                {"name": "查询", "permission": "member:user:query", "type": 3, "sort": 1},
                {"name": "创建", "permission": "member:user:create", "type": 3, "sort": 2},
            ],
        }

    def test_rewrite_menu_plan_sets_chinese_names(self):
        plan = self._menu_plan()
        rewrite_menu_plan(plan, {
            "parentExists": False,
            "parentName": "会员",
            "parentIcon": "ep:user",
            "menuName": "会员用户",
            "menuIcon": "ep:avatar",
        })
        self.assertEqual(plan["parent"]["name"], "会员")
        self.assertEqual(plan["parent"]["icon"], "ep:user")
        self.assertEqual(plan["parent"]["path"], "/member")
        self.assertEqual(plan["menu"]["name"], "会员用户")
        self.assertEqual(plan["menu"]["icon"], "ep:avatar")
        self.assertEqual(plan["menu"]["component"], "member/member/index")
        self.assertEqual(plan["menu"]["componentName"], "MemberUser")
        self.assertEqual(plan["buttons"][0]["name"], "查询")
        self.assertEqual(plan["buttons"][1]["name"], "创建")
        self.assertEqual(plan["buttons"][0]["permission"], "member:user:query")

    def test_rewrite_menu_plan_keeps_existing_parent(self):
        plan = self._menu_plan()
        rewrite_menu_plan(plan, {
            "parentExists": True,
            "existingParentName": "系统管理",
            "existingParentPath": "/system",
            "existingParentIcon": "ep:tools",
            "parentName": "会员",
            "parentIcon": "ep:user",
            "menuName": "会员用户",
            "menuIcon": "ep:avatar",
        })
        self.assertEqual(plan["parent"]["name"], "系统管理")
        self.assertEqual(plan["parent"]["path"], "/system")
        self.assertEqual(plan["parent"]["icon"], "ep:tools")
        self.assertEqual(plan["menu"]["name"], "会员用户")

    def test_rewrite_menu_plan_rejects_admin_suffix_and_unknown_icon(self):
        plan = self._menu_plan()
        with self.assertRaises(ValueError):
            rewrite_menu_plan(plan, {
                "parentExists": False,
                "parentName": "会员",
                "parentIcon": "ep:user",
                "menuName": "会员用户管理",
                "menuIcon": "ep:avatar",
            })
        with self.assertRaises(ValueError):
            rewrite_menu_plan(plan, {
                "parentExists": False,
                "parentName": "会员",
                "parentIcon": "ep:not-real",
                "menuName": "会员用户",
                "menuIcon": "ep:avatar",
            })

    def test_apply_column_align_uses_width_category(self):
        source = """
export function useGridColumns() {
  return [
    {
      field: 'id',
      title: '编号',
      minWidth: '80',
    },
    {
      field: 'nickname',
      title: '昵称',
      minWidth: '120',
    },
    {
      title: '操作',
      width: 200,
      fixed: 'right',
      slots: { default: 'actions' },
    },
  ];
}
"""
        updated = apply_column_align(source, {"id": "编号", "nickname": "短名称"})
        self.assertIn("field: 'id'", updated)
        self.assertRegex(updated, r"field: 'id',[\s\S]*headerAlign: 'center'")
        self.assertRegex(updated, r"field: 'id',[\s\S]*align: 'center'")
        self.assertRegex(updated, r"field: 'nickname',[\s\S]*headerAlign: 'center'")
        self.assertRegex(updated, r"field: 'nickname',[\s\S]*align: 'left'")
        self.assertIn("title: '操作'", updated)
        self.assertNotRegex(updated, r"title: '操作'[\s\S]*align:")
        self.assertNotRegex(updated, r"title: '操作'[\s\S]*headerAlign:")

    def test_vue3_column_align_uses_category(self) -> None:
        source = """
<el-table-column type="selection" width="55" />
<el-table-column label="名称" align="center" prop="name" width="120px" />
<el-table-column label="状态" align="center" prop="status">
  <template #default="scope"></template>
</el-table-column>
<el-table-column label="操作" align="center" />
"""
        text = apply_bundle.apply_vue3_column_align(source, {
            "name": "短名称",
            "status": "状态",
        })
        self.assertIn('prop="name" header-align="center" align="left"', text)
        self.assertIn('prop="status" header-align="center" align="center"', text)
        self.assertIn('type="selection" width="55"', text)
        self.assertIn('label="操作" align="center"', text)
        self.assertNotIn('prop="name" align="center"', text)

    def test_apply_column_align_sources_routes_vue3_and_vben(self) -> None:
        vue3 = (
            '<el-table-column label="名称" prop="name" width="120px" />\n'
            '<el-table-column label="操作" align="center" />\n'
        )
        data_ts = """export function useGridColumns() {
  return [
    {
      field: 'name',
      title: '名称',
      minWidth: '120',
    },
  ];
}
// <el-table-column prop="name" />
"""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for logical, text in (
                ("src/views/demo/index.vue", vue3),
                ("src/views/demo/data.ts", data_ts),
                ("src/views/demo/form.vue", vue3),
            ):
                target = root / logical
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
            manifest = {"files": [
                {"kind": "frontend", "path": "src/views/demo/index.vue"},
                {"kind": "frontend", "path": "src/views/demo/data.ts"},
                {"kind": "frontend", "path": "src/views/demo/form.vue"},
            ]}
            apply_bundle.apply_column_align_sources(root, manifest, {"name": "短名称"})
            updated_vue3 = (root / "src/views/demo/index.vue").read_text(encoding="utf-8")
            updated_ts = (root / "src/views/demo/data.ts").read_text(encoding="utf-8")
            untouched = (root / "src/views/demo/form.vue").read_text(encoding="utf-8")
        self.assertIn('prop="name" header-align="center" align="left"', updated_vue3)
        self.assertIn('label="操作" align="center"', updated_vue3)
        self.assertIn("headerAlign: 'center'", updated_ts)
        self.assertNotIn("header-align", updated_ts)
        self.assertEqual(untouched, vue3)

    def test_find_menu_id_relative_path_requires_name(self):
        sql = (
            "INSERT INTO `system_menu` (`id`, `name`, `permission`, `type`, `sort`, `parent_id`, "
            "`path`, `icon`, `component`, `component_name`, `status`, `visible`, `keep_alive`, "
            "`always_show`, `creator`, `create_time`, `updater`, `update_time`, `deleted`) VALUES "
            "(2, '用户管理', 'system:user:list', 2, 1, 1, 'user', 'ep:avatar', "
            "'system/user/index', 'SystemUser', 0, b'1', b'1', b'1', 'admin', "
            "CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0');\n"
            "INSERT INTO `system_menu` (`id`, `name`, `permission`, `type`, `sort`, `parent_id`, "
            "`path`, `icon`, `component`, `component_name`, `status`, `visible`, `keep_alive`, "
            "`always_show`, `creator`, `create_time`, `updater`, `update_time`, `deleted`) VALUES "
            "(5002, '会员用户', '', 2, 0, 5001, 'user', 'ep:avatar', "
            "'member/member/index', 'MemberUser', 0, b'1', b'1', b'1', 'admin', "
            "CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0');\n"
        )
        self.assertIsNone(find_menu_id(sql, "user", "会员用户管理"))
        self.assertEqual(find_menu_id(sql, "user", "会员用户"), 5002)
        self.assertEqual(find_menu_id(sql, "user", "用户管理"), 2)

    def test_find_menu_id_absolute_path_ignores_name(self):
        sql = (
            "INSERT INTO `system_menu` (`id`, `name`, `permission`, `type`, `sort`, `parent_id`, "
            "`path`, `icon`, `component`, `component_name`, `status`, `visible`, `keep_alive`, "
            "`always_show`, `creator`, `create_time`, `updater`, `update_time`, `deleted`) VALUES "
            "(5001, '会员', '', 1, 10, 0, '/member', 'ep:user', NULL, NULL, 0, "
            "b'1', b'1', b'1', 'admin', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0');\n"
        )
        self.assertEqual(find_menu_id(sql, "/member", "任意名"), 5001)

    def test_bind_dict_replaces_todo_with_constant_and_link(self) -> None:
        """绑定结论把 {@link TODO} 和 DictFormat 待办换成对照表类名与 DictTypeConstants。"""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            java = (root / "fan-module-demo/src/main/java/cn/fanstars/module/demo"
                    "/dal/dataobject/demo/DemoDO.java")
            java.parent.mkdir(parents=True)
            java.write_text(
                "package cn.fanstars.module.demo.dal.dataobject.demo;\n\n"
                "/** 枚举 {@link TODO common_status 对应的类} */\n"
                "public class DemoDO {\n"
                '    @DictFormat("common_status") // TODO 代码优化：建议设置到对应的 DictTypeConstants 枚举类中\n'
                "    private Integer status;\n"
                "}\n",
                encoding="utf-8",
            )
            config = make_config()
            config.boot_root = root
            config.base_package = "cn.fanstars"
            config.enums = {
                "common_status": "{basePackage}.framework.common.enums.CommonStatusEnum",
            }
            decision = {
                "columns": [{"column": "status", "action": "bind", "dictType": "common_status"}],
                "creates": [],
            }
            apply_bundle.apply_dict_decision(
                config, module="demo", decision=decision,
                replace_root=root, manifest_files=[{
                    "kind": "backend",
                    "path": str(java.relative_to(root)),
                }],
            )
            text = java.read_text(encoding="utf-8")
            self.assertIn(
                "{@link cn.fanstars.framework.common.enums.CommonStatusEnum}", text)
            self.assertIn("@DictFormat(DictTypeConstants.COMMON_STATUS)", text)
            self.assertNotIn("TODO 代码优化", text)
            self.assertIn(
                "import cn.fanstars.module.demo.enums.DictTypeConstants;", text)
            constants = (root / "fan-module-demo/src/main/java/cn/fanstars/module/demo"
                         "/enums/DictTypeConstants.java").read_text(encoding="utf-8")
            self.assertIn('String COMMON_STATUS = "common_status"', constants)

    def test_create_dict_writes_enum_and_frontend_key(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root
            config.vben_root = root / "fan-base-vben"
            config.base_package = "cn.fanstars"
            fe = config.vben_root / "src/utils/dict.ts"
            fe.parent.mkdir(parents=True)
            fe.write_text(
                "export enum DICT_TYPE {\n"
                "  MEMBER_POINT_BIZ_TYPE = 'member_point_biz_type',\n"
                "}\n",
                encoding="utf-8",
            )
            java = (root / "fan-module-demo/src/main/java/cn/fanstars/module/demo"
                    "/controller/admin/demo/vo/DemoRespVO.java")
            java.parent.mkdir(parents=True)
            java.write_text(
                "package cn.fanstars.module.demo.controller.admin.demo.vo;\n\n"
                "/** 枚举 {@link TODO demo_flag 对应的类} */\n"
                "public class DemoRespVO {\n"
                '    @DictFormat("demo_flag") // TODO 代码优化：建议设置到对应的 DictTypeConstants 枚举类中\n'
                "    private Integer flag;\n"
                "}\n",
                encoding="utf-8",
            )
            decision = {
                "columns": [{"column": "flag", "action": "create", "dictType": "demo_flag"}],
                "creates": [{
                    "dictType": "demo_flag",
                    "name": "演示标记",
                    "values": [
                        {"value": "0", "label": "开启", "constant": "ENABLE"},
                        {"value": "1", "label": "关闭", "constant": "DISABLE"},
                    ],
                }],
            }
            apply_bundle.apply_dict_decision(
                config, module="demo", decision=decision,
                replace_root=root, manifest_files=[{
                    "kind": "backend",
                    "path": str(java.relative_to(root)),
                }],
            )
            enum = next((root / "fan-module-demo").rglob("DemoFlagEnum.java"))
            text = enum.read_text(encoding="utf-8")
            self.assertIn("implements ArrayValuable<Integer>", text)
            self.assertIn('ENABLE(0, "开启")', text)
            self.assertIn('DISABLE(1, "关闭")', text)
            self.assertIn(
                "import cn.fanstars.framework.common.core.ArrayValuable;", text)
            java_text = java.read_text(encoding="utf-8")
            self.assertIn("@DictFormat(DictTypeConstants.DEMO_FLAG)", java_text)
            self.assertNotIn("TODO", java_text)
            fe_text = fe.read_text(encoding="utf-8")
            self.assertIn("  DEMO_FLAG = 'demo_flag' // 演示标记\n", fe_text)
            self.assertNotIn("// 生成", fe_text)

    def test_dict_prefix_rejects_other_modules(self) -> None:
        from scripts.project_config import ConfigError
        config = make_config()
        config.enums = {
            "common_status": "{basePackage}.framework.common.enums.CommonStatusEnum",
            "infra_boolean_string": "",
            "system_user_sex": "{basePackage}.module.system.enums.common.SexEnum",
        }
        with self.assertRaises(ConfigError) as infra_caught:
            apply_bundle._validate_dict_decision(config, {
                "columns": [{"column": "open", "action": "bind", "dictType": "infra_boolean_string"}],
                "creates": [],
            }, module="demo")
        self.assertIn("infra_boolean_string", str(infra_caught.exception))
        with self.assertRaises(ConfigError):
            apply_bundle._validate_dict_decision(config, {
                "columns": [{"column": "sex", "action": "bind", "dictType": "system_user_sex"}],
                "creates": [],
            }, module="demo")
        with self.assertRaises(ConfigError):
            apply_bundle._validate_dict_decision(config, {
                "columns": [{"column": "flag", "action": "create", "dictType": "common_flag"}],
                "creates": [{
                    "dictType": "common_flag",
                    "name": "公共标记",
                    "values": [{"value": "0", "label": "开", "constant": "ON"}],
                }],
            }, module="demo")
        columns, creates = apply_bundle._validate_dict_decision(config, {
            "columns": [
                {"column": "status", "action": "bind", "dictType": "common_status"},
                {"column": "flag", "action": "create", "dictType": "demo_flag"},
            ],
            "creates": [{
                "dictType": "demo_flag",
                "name": "演示标记",
                "values": [{"value": "0", "label": "开", "constant": "ON"}],
            }],
        }, module="demo")
        self.assertEqual("common_status", columns[0]["dictType"])
        self.assertIn("demo_flag", creates)

    def test_whitelist_bind_skips_foreign_link(self) -> None:
        config = make_config()
        config.dict_bind_whitelist = {"system_user_sex": {"referenceOnly": True}}
        config.enums = {
            "system_user_sex": "{basePackage}.module.system.enums.common.SexEnum",
        }
        apply_bundle._validate_dict_decision(config, {
            "columns": [{"column": "sex", "action": "bind", "dictType": "system_user_sex"}],
            "creates": [],
        }, module="demo")
        text = "/** 枚举 {@link TODO system_user_sex 对应的类} */\n@DictFormat(\"system_user_sex\") // TODO 代码优化：建议设置到对应的 DictTypeConstants 枚举类中\n"
        updated = apply_bundle._replace_dict_todos(
            text, "system_user_sex", "", "SYSTEM_USER_SEX", reference_only=True)
        self.assertIn("DictTypeConstants.SYSTEM_USER_SEX", updated)
        self.assertNotIn("{@link", updated)
        self.assertIn("@DictFormat(DictTypeConstants.SYSTEM_USER_SEX)", updated)

    def test_whitelist_bind_without_enum_mapping_succeeds(self) -> None:
        config = make_config()
        assert "terminal" not in config.enums
        config.dict_bind_whitelist = {"terminal": {"referenceOnly": True}}
        columns, _ = apply_bundle._validate_dict_decision(config, {
            "columns": [{"column": "register_terminal", "action": "bind", "dictType": "terminal"}],
            "creates": [],
        }, module="demo")
        self.assertEqual("terminal", columns[0]["dictType"])

    def test_whitelist_does_not_allow_create(self) -> None:
        from scripts.project_config import ConfigError
        config = make_config()
        config.dict_bind_whitelist = {"system_user_sex": {"referenceOnly": True}}
        with self.assertRaises(ConfigError) as caught:
            apply_bundle._validate_dict_decision(config, {
                "columns": [{"column": "sex", "action": "create",
                             "dictType": "system_user_sex"}],
                "creates": [{
                    "dictType": "system_user_sex",
                    "name": "用户性别",
                    "values": [{"value": "0", "label": "男", "constant": "MALE"}],
                }],
            }, module="demo")
        self.assertIn("system_user_sex", str(caught.exception))

    def test_without_whitelist_system_user_sex_still_rejected(self) -> None:
        from scripts.project_config import ConfigError
        with self.assertRaises(ConfigError):
            apply_bundle._validate_dict_decision(make_config(), {
                "columns": [{"column": "sex", "action": "bind", "dictType": "system_user_sex"}],
                "creates": [],
            }, module="demo")

    def test_whitelist_bind_writes_only_local_constant(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            java = (root / "fan-module-demo/src/main/java/cn/fanstars/module/demo"
                    "/dal/dataobject/demo/DemoDO.java")
            java.parent.mkdir(parents=True)
            java.write_text(
                "package cn.fanstars.module.demo.dal.dataobject.demo;\n\n"
                "/** 枚举 {@link TODO system_user_sex 对应的类} */\n"
                "public class DemoDO {\n"
                '    @DictFormat("system_user_sex") // TODO 代码优化：建议设置到对应的 DictTypeConstants 枚举类中\n'
                "    private Integer sex;\n"
                "}\n",
                encoding="utf-8",
            )
            config = make_config()
            config.boot_root = root
            config.base_package = "cn.fanstars"
            config.dict_bind_whitelist = {"system_user_sex": {"referenceOnly": True}}
            config.enums = {
                "system_user_sex": "{basePackage}.module.system.enums.common.SexEnum",
            }
            apply_bundle.apply_dict_decision(
                config, module="demo",
                decision={
                    "columns": [{"column": "sex", "action": "bind",
                                 "dictType": "system_user_sex"}],
                    "creates": [],
                },
                replace_root=root,
                manifest_files=[{
                    "kind": "backend",
                    "path": str(java.relative_to(root)),
                }],
            )
            text = java.read_text(encoding="utf-8")
            self.assertNotIn("SexEnum", text)
            self.assertNotIn("{@link", text)
            self.assertIn("@DictFormat(DictTypeConstants.SYSTEM_USER_SEX)", text)
            self.assertIn(
                "import cn.fanstars.module.demo.enums.DictTypeConstants;", text)

    def test_bind_without_enum_mapping_stops(self) -> None:
        from scripts.project_config import ConfigError
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            java = (root / "fan-module-demo/src/main/java/cn/fanstars/module/demo"
                    "/dal/dataobject/demo/DemoDO.java")
            java.parent.mkdir(parents=True)
            original = (
                "package cn.fanstars.module.demo.dal.dataobject.demo;\n\n"
                "/** 枚举 {@link TODO unknown_type 对应的类} */\n"
                "public class DemoDO {}\n"
            )
            java.write_text(original, encoding="utf-8")
            config = make_config()
            config.boot_root = root
            config.enums = {}
            decision = {
                "columns": [{"column": "x", "action": "bind", "dictType": "unknown_type"}],
                "creates": [],
            }
            with self.assertRaises(ConfigError) as caught:
                apply_bundle.apply_dict_decision(
                    config, module="demo", decision=decision,
                    replace_root=root, manifest_files=[{
                        "kind": "backend",
                        "path": str(java.relative_to(root)),
                    }],
                )
            self.assertIn("unknown_type", str(caught.exception))
            self.assertEqual(original, java.read_text(encoding="utf-8"))

    def test_preflight_failure_writes_nothing(self) -> None:
        """第二列缺对照表时，第一列也不落盘。"""
        from scripts.project_config import ConfigError
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            java = (root / "fan-module-demo/src/main/java/cn/fanstars/module/demo"
                    "/dal/dataobject/demo/DemoDO.java")
            java.parent.mkdir(parents=True)
            original = (
                "package cn.fanstars.module.demo.dal.dataobject.demo;\n\n"
                "/** 枚举 {@link TODO common_status 对应的类} */\n"
                "/** 枚举 {@link TODO unknown_type 对应的类} */\n"
                "public class DemoDO {\n"
                '    @DictFormat("common_status") // TODO 代码优化：建议设置到对应的 DictTypeConstants 枚举类中\n'
                "    private Integer status;\n"
                "}\n"
            )
            java.write_text(original, encoding="utf-8")
            config = make_config()
            config.boot_root = root
            config.enums = {
                "common_status": "{basePackage}.framework.common.enums.CommonStatusEnum",
            }
            decision = {
                "columns": [
                    {"column": "status", "action": "bind", "dictType": "common_status"},
                    {"column": "flag", "action": "bind", "dictType": "unknown_type"},
                ],
                "creates": [],
            }
            with self.assertRaises(ConfigError) as caught:
                apply_bundle.apply_dict_decision(
                    config, module="demo", decision=decision,
                    replace_root=root, manifest_files=[{
                        "kind": "backend",
                        "path": str(java.relative_to(root)),
                    }],
                )
            self.assertIn("unknown_type", str(caught.exception))
            self.assertEqual(original, java.read_text(encoding="utf-8"))
            constants = (root / "fan-module-demo/src/main/java/cn/fanstars/module/demo"
                         "/enums/DictTypeConstants.java")
            self.assertFalse(constants.exists())
            self.assertEqual([], list((root / "fan-module-demo").rglob("*Enum.java")))

    def test_create_missing_fields_raises_config_error(self) -> None:
        from scripts.project_config import ConfigError
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root
            config.vben_root = root / "fan-base-vben"
            decision = {
                "columns": [{"column": "flag", "action": "create", "dictType": "demo_flag"}],
                "creates": [{
                    "dictType": "demo_flag",
                    "name": "演示标记",
                    "values": [
                        {"value": "0", "label": "开启"},
                        {"value": "1", "label": "关闭", "constant": "DISABLE"},
                    ],
                }],
            }
            with self.assertRaises(ConfigError) as caught:
                apply_bundle.apply_dict_decision(
                    config, module="demo", decision=decision,
                    replace_root=root, manifest_files=[],
                )
            self.assertIn("constant", str(caught.exception))
            self.assertNotIsInstance(caught.exception, KeyError)
            self.assertEqual([], list(root.rglob("*Enum.java")))
            self.assertEqual([], list(root.rglob("DictTypeConstants.java")))

    def test_without_dict_decision_skips_zip_guess(self) -> None:
        """未传 --dict-decision 时不按 ZIP dicts 猜写 DictFormat / 枚举。"""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            java_rel = ("fan-module-demo/src/main/java/cn/fanstars/module/demo"
                        "/controller/admin/demo/vo/DemoRespVO.java")
            java = root / java_rel
            java.parent.mkdir(parents=True)
            original = (
                "package cn.fanstars.module.demo.controller.admin.demo.vo;\n\n"
                "/** 枚举 {@link TODO demo_flag 对应的类} */\n"
                "public class DemoRespVO {\n"
                '    @DictFormat("demo_flag") // TODO 代码优化：建议设置到对应的 DictTypeConstants 枚举类中\n'
                "    private Integer flag;\n"
                "}\n"
            )
            java.write_text(original, encoding="utf-8")
            config = make_config()
            config.boot_root = root
            config.vben_root = root / "fan-base-vben"
            config.enums = {
                "common_status": "{basePackage}.framework.common.enums.CommonStatusEnum",
            }
            manifest = {
                "moduleName": "demo",
                "files": [{"kind": "backend", "path": java_rel}],
                "dicts": [{
                    "dictType": "demo_flag",
                    "values": [
                        {"value": "0", "label": "开启", "constant": "ENABLE"},
                        {"value": "1", "label": "关闭", "constant": "DISABLE"},
                    ],
                }],
            }
            apply_bundle.maybe_apply_dict_decision(
                config, manifest, root, dict_decision=None)
            self.assertEqual(original, java.read_text(encoding="utf-8"))
            self.assertIn('@DictFormat("demo_flag") // TODO', java.read_text(encoding="utf-8"))
            self.assertEqual([], list(root.rglob("*Enum.java")))
            self.assertEqual([], list(root.rglob("DictTypeConstants.java")))

    def test_refresh_readme_cursors_uses_segment_max(self) -> None:
        readme = "| shop | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n"
        sql = (
            "INSERT INTO `system_menu` (`id`, `name`) VALUES (4003, 'a');\n"
            "INSERT INTO `system_dict_type` (`id`, `name`, `type`) VALUES (4001, 'n', 'shop_flag');\n"
            "INSERT INTO `system_dict_data` (`id`, `sort`, `label`, `value`, `dict_type`) "
            "VALUES (4002, 1, '开', '0', 'shop_flag');\n"
            "INSERT INTO `infra_job` (`id`, `name`) VALUES (4001, 'job');\n"
        )
        updated = apply_bundle.refresh_readme_cursors(readme, sql, "shop")
        self.assertIn("| shop | [4001, 5001) | 4004 | 4002 | 4003 | 4002 |", updated)

    def test_refresh_readme_cursors_reads_job_from_sibling_sql(self) -> None:
        """infra_job 在别的模块 SQL 里时，job「下一个」不得回退成段起点。"""
        readme = "| shop | [4001, 5001) | 4004 | 4002 | 4003 | 4002 |\n"
        module_sql = (
            "INSERT INTO `system_menu` (`id`, `name`) VALUES (4003, 'a');\n"
            "INSERT INTO `system_dict_type` (`id`, `name`, `type`) VALUES (4001, 'n', 'shop_flag');\n"
            "INSERT INTO `system_dict_data` (`id`, `sort`, `label`, `value`, `dict_type`) "
            "VALUES (4002, 1, '开', '0', 'shop_flag');\n"
        )
        sibling = "INSERT INTO `infra_job` (`id`, `name`) VALUES (4001, 'job');\n"
        updated = apply_bundle.refresh_readme_cursors(
            readme, sibling + "\n" + module_sql, "shop")
        self.assertIn("| shop | [4001, 5001) | 4004 | 4002 | 4003 | 4002 |", updated)
        only_module = apply_bundle.refresh_readme_cursors(readme, module_sql, "shop")
        self.assertIn("| shop | [4001, 5001) | 4004 | 4002 | 4003 | 4001 |", only_module)

    def test_preflight_stops_before_copy_when_module_missing(self) -> None:
        from scripts.project_config import ConfigError
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.boot_root = root / "boot"
            config.sql_dir = root / "sql"
            config.sql_rules_path = root / "README.md"
            config.sql_rules_path.write_text(
                "<!-- sql-id-segments:start -->\n" + ("`" * 3) + "json\n"
                + '{"nextModuleBase": 4001, "modules": {"mcp": 3001}, '
                + '"autoIncrement": {"default": 10001, "shared": {}}}\n'
                + ("`" * 3) + "\n"
                + "<!-- sql-id-segments:end -->\n",
                encoding="utf-8")
            java = root / "ServiceErrorCodeRange.java"
            java.write_text("// 模块 mcp 错误码区间 [1-003-000-000 ~ 1-004-000-000)\n", encoding="utf-8")
            target = config.boot_root / "yudao-module-shop" / "pom.xml"
            with self.assertRaises(ConfigError) as caught:
                apply_bundle.preflight(config, {"moduleName": "shop"}, java)
            self.assertIn("register_module.py", str(caught.exception))
            self.assertFalse(target.exists())

    def _registered_preflight_setup(self, root: Path):
        boot = root / "boot"
        boot.mkdir()
        config = make_config()
        config.boot_root = boot
        config.sql_dir = root / "sql"
        config.sql_dir.mkdir()
        config.sql_rules_path = root / "README.md"
        config.sql_rules_path.write_text(
            "<!-- sql-id-segments:start -->\n```json\n"
            '{"nextModuleBase": 5001, "modules": {"shop": 4001}, '
            '"autoIncrement": {"default": 10001, "shared": {}}}\n'
            "```\n<!-- sql-id-segments:end -->\n"
            "| shop | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n",
            encoding="utf-8")
        java = boot / "ServiceErrorCodeRange.java"
        java.write_text(
            "// 模块 shop 错误码区间 [1-004-000-000 ~ 1-005-000-000)\n",
            encoding="utf-8")
        module_pom = boot / "fan-module-shop" / "pom.xml"
        module_pom.parent.mkdir(parents=True)
        module_pom.write_text("<project/>\n", encoding="utf-8")
        return config, java

    def test_preflight_rejects_unwritable_sql_dir(self) -> None:
        import os
        from scripts.project_config import ConfigError
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config, java = self._registered_preflight_setup(root)
            sql_dir = config.sql_dir
            os.chmod(sql_dir, 0o555)
            try:
                with self.assertRaises(ConfigError) as caught:
                    apply_bundle.preflight(config, {"moduleName": "shop"}, java)
                message = str(caught.exception)
                self.assertTrue(
                    "不可写" in message or "sql" in message.lower(),
                    msg=message,
                )
            finally:
                os.chmod(sql_dir, 0o755)

    def test_dict_create_requires_chinese_name(self) -> None:
        from scripts.project_config import ConfigError
        config = make_config()
        with self.assertRaises(ConfigError):
            apply_bundle._validate_dict_decision(config, {
                "columns": [],
                "creates": [{"dictType": "demo_status", "values": [
                    {"value": "0", "label": "开启", "constant": "ENABLE"}]}],
            }, "demo")
        with self.assertRaises(ConfigError):
            apply_bundle._validate_dict_decision(config, {
                "columns": [],
                "creates": [{"dictType": "demo_status", "name": "demo_status", "values": [
                    {"value": "0", "label": "开启", "constant": "ENABLE"}]}],
            }, "demo")
        columns, creates = apply_bundle._validate_dict_decision(config, {
            "columns": [],
            "creates": [{"dictType": "demo_status", "name": "演示状态", "values": [
                {"value": "0", "label": "开启", "constant": "ENABLE"}]}],
        }, "demo")
        self.assertEqual(creates["demo_status"]["name"], "演示状态")
        line = render_dict_sql(
            [{"dictType": "demo_status", "name": "演示状态", "values": [
                {"value": "0", "label": "开启", "constant": "ENABLE"}]}],
            "", 4001, 5001)[0]
        self.assertIn("'演示状态', 'demo_status'", line)

    def test_dict_create_allows_empty_value(self) -> None:
        config = make_config()
        columns, creates = apply_bundle._validate_dict_decision(config, {
            "columns": [{"column": "kind", "action": "create", "dictType": "demo_kind"}],
            "creates": [{
                "dictType": "demo_kind",
                "name": "演示种类",
                "values": [
                    {"value": "", "label": "空", "constant": "EMPTY"},
                    {"value": "1", "label": "甲", "constant": "ONE"},
                ],
            }],
        }, module="demo")
        self.assertEqual("", creates["demo_kind"]["values"][0]["value"])
        self.assertEqual("kind", columns[0]["column"])

    def test_dict_create_still_rejects_blank_label(self) -> None:
        from scripts.project_config import ConfigError
        with self.assertRaises(ConfigError):
            apply_bundle._validate_dict_decision(make_config(), {
                "columns": [{"column": "kind", "action": "create", "dictType": "demo_kind"}],
                "creates": [{
                    "dictType": "demo_kind",
                    "name": "演示种类",
                    "values": [{"value": "", "label": "", "constant": "EMPTY"}],
                }],
            }, module="demo")

    def test_empty_dict_value_renders_string_enum(self) -> None:
        with TemporaryDirectory() as directory:
            boot = Path(directory)
            path = create_enum_file(
                boot, "cn.fanstars", "demo", "demo_kind",
                [("", "空"), ("1", "甲")], "fan-module-demo",
                constants=["EMPTY", "ONE"])
            text = path.read_text(encoding="utf-8")
            self.assertIn('EMPTY("", "空")', text)
            self.assertNotIn("ArrayValuable", text)

    def test_format_unpacked_frontend_rewrites_copy_only(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            vben = root / "ui"
            (vben / "node_modules").mkdir(parents=True)
            workdir = root / "unzip"
            target = workdir / "src/views/demo/index.vue"
            target.parent.mkdir(parents=True)
            target.write_text("<template><div/></template>\n", encoding="utf-8")
            script = root / "fmt.sh"
            script.write_text("#!/bin/sh\nprintf '\\n' >> \"$1\"\n", encoding="utf-8")
            script.chmod(0o755)
            config = make_config()
            config.vben_root = vben
            config.frontend_format_command = str(script)
            manifest = {"files": [{"kind": "frontend", "path": "src/views/demo/index.vue"}]}
            apply_bundle.format_unpacked_frontend(config, workdir, manifest)
            self.assertTrue(target.read_text(encoding="utf-8").endswith("\n\n"))

    def test_format_unpacked_frontend_skips_missing_deps_and_failure(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            vben = root / "ui"
            (vben / "node_modules").mkdir(parents=True)
            workdir = root / "unzip"
            target = workdir / "src/views/demo/index.vue"
            target.parent.mkdir(parents=True)
            target.write_text("<template><div/></template>\n", encoding="utf-8")
            script = root / "fmt.sh"
            script.write_text("#!/bin/sh\nprintf '\\n' >> \"$1\"\n", encoding="utf-8")
            script.chmod(0o755)
            config = make_config()
            config.vben_root = vben
            config.frontend_format_command = str(script)
            manifest = {"files": [{"kind": "frontend", "path": "src/views/demo/index.vue"}]}
            apply_bundle.format_unpacked_frontend(config, workdir, manifest)
            formatted = target.read_text(encoding="utf-8")
            self.assertTrue(formatted.endswith("\n\n"))
            (vben / "node_modules").rmdir()
            output = io.StringIO()
            with redirect_stdout(output):
                apply_bundle.format_unpacked_frontend(config, workdir, manifest)
            self.assertEqual(formatted, target.read_text(encoding="utf-8"))
            self.assertIn("node_modules missing", output.getvalue())
            (vben / "node_modules").mkdir()
            failing = root / "fail.sh"
            failing.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            failing.chmod(0o755)
            config.frontend_format_command = str(failing)
            output = io.StringIO()
            with redirect_stdout(output):
                apply_bundle.format_unpacked_frontend(config, workdir, manifest)
            self.assertEqual(formatted, target.read_text(encoding="utf-8"))
            self.assertIn("command failed", output.getvalue())
            self.assertIn("exit 1", output.getvalue())

    def test_format_unpacked_frontend_appends_prettier_config(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            vben = root / "ui"
            (vben / "node_modules").mkdir(parents=True)
            config_file = vben / "prettier.config.js"
            config_file.write_text("module.exports = { printWidth: 100 }\n", encoding="utf-8")
            workdir = root / "unzip"
            target = workdir / "src/views/demo/index.vue"
            target.parent.mkdir(parents=True)
            target.write_text("<template><div/></template>\n", encoding="utf-8")
            record = root / "args.txt"
            script = root / "fmt.sh"
            script.write_text(
                f'#!/bin/sh\nprintf \'%s\\n\' "$@" > "{record}"\n', encoding="utf-8")
            script.chmod(0o755)
            config = make_config()
            config.vben_root = vben
            config.frontend_format_command = str(script)
            config.frontend_prettier_config = "prettier.config.js"
            manifest = {"files": [{"kind": "frontend", "path": "src/views/demo/index.vue"}]}
            apply_bundle.format_unpacked_frontend(config, workdir, manifest)
            lines = record.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[:2], ["--config", str(config_file.resolve())])

    def test_format_unpacked_frontend_skips_missing_prettier_config(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            vben = root / "ui"
            (vben / "node_modules").mkdir(parents=True)
            workdir = root / "unzip"
            target = workdir / "src/views/demo/index.vue"
            target.parent.mkdir(parents=True)
            target.write_text("<template><div/></template>\n", encoding="utf-8")
            record = root / "args.txt"
            script = root / "fmt.sh"
            script.write_text(
                f'#!/bin/sh\nprintf \'%s\\n\' "$@" > "{record}"\n', encoding="utf-8")
            script.chmod(0o755)
            config = make_config()
            config.vben_root = vben
            config.frontend_format_command = str(script)
            config.frontend_prettier_config = "prettier.config.js"
            manifest = {"files": [{"kind": "frontend", "path": "src/views/demo/index.vue"}]}
            output = io.StringIO()
            with redirect_stdout(output):
                apply_bundle.format_unpacked_frontend(config, workdir, manifest)
            lines = record.read_text(encoding="utf-8").splitlines()
            self.assertNotIn("--config", lines)
            self.assertIn("not found", output.getvalue())

    def test_format_unpacked_frontend_does_not_duplicate_config_flag(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            vben = root / "ui"
            (vben / "node_modules").mkdir(parents=True)
            (vben / "prettier.config.js").write_text("module.exports = {}\n", encoding="utf-8")
            workdir = root / "unzip"
            target = workdir / "src/views/demo/index.vue"
            target.parent.mkdir(parents=True)
            target.write_text("<template><div/></template>\n", encoding="utf-8")
            record = root / "args.txt"
            script = root / "fmt.sh"
            script.write_text(
                f'#!/bin/sh\nprintf \'%s\\n\' "$@" > "{record}"\n', encoding="utf-8")
            script.chmod(0o755)
            config = make_config()
            config.vben_root = vben
            config.frontend_format_command = f"{script} --config /already.js"
            config.frontend_prettier_config = "prettier.config.js"
            manifest = {"files": [{"kind": "frontend", "path": "src/views/demo/index.vue"}]}
            apply_bundle.format_unpacked_frontend(config, workdir, manifest)
            lines = record.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines.count("--config"), 1)
            self.assertIn("/already.js", lines)

    def test_format_unpacked_frontend_passes_absolute_paths(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            vben = root / "ui"
            (vben / "node_modules").mkdir(parents=True)
            workdir = root / "unzip"
            target = workdir / "src/views/demo/index.vue"
            target.parent.mkdir(parents=True)
            target.write_text("<template><div/></template>\n", encoding="utf-8")
            record = root / "args.txt"
            script = root / "fmt.sh"
            script.write_text(
                f'#!/bin/sh\nprintf \'%s\\n\' "$@" > "{record}"\n', encoding="utf-8")
            script.chmod(0o755)
            config = make_config()
            config.vben_root = vben
            config.frontend_format_command = str(script)
            manifest = {"files": [{"kind": "frontend", "path": "src/views/demo/index.vue"}]}
            relative = Path(os.path.relpath(workdir, Path.cwd()))
            apply_bundle.format_unpacked_frontend(config, relative, manifest)
            lines = record.read_text(encoding="utf-8").splitlines()
            self.assertTrue(lines)
            self.assertTrue(all(Path(line).is_absolute() for line in lines))
            self.assertIn(str(target.resolve()), lines)

    def test_format_then_copy_sources_baseline_is_formatted(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            vben = root / "ui"
            (vben / "node_modules").mkdir(parents=True)
            workdir = root / "unzip"
            logical = "fan-base-vben/src/views/demo/index.vue"
            unpacked = workdir / logical
            unpacked.parent.mkdir(parents=True)
            unpacked.write_text("<template><div/></template>\n", encoding="utf-8")
            script = root / "fmt.sh"
            script.write_text("#!/bin/sh\nprintf '\\n' >> \"$1\"\n", encoding="utf-8")
            script.chmod(0o755)
            config = make_config()
            config.vben_root = vben
            config.frontend_format_command = str(script)
            manifest = {"frontType": 20,
                        "files": [{"kind": "frontend", "path": logical}]}
            workspace = root / "ws"
            workspace.mkdir()
            apply_bundle.format_unpacked_frontend(config, workdir, manifest)
            copied = copy_sources(manifest, workdir, config, dry_run=False,
                                  state={}, workspace=workspace)
            formatted = unpacked.read_text(encoding="utf-8")
            self.assertTrue(formatted.endswith("\n\n"))
            target = copied[0][1]
            self.assertEqual(target, vben / "apps/web-antd/src/views/demo/index.vue")
            self.assertTrue(target.read_text(encoding="utf-8").endswith("\n\n"))
            baseline = workspace / ".tmp/f-base-codegen-base" / logical
            self.assertTrue(baseline.read_text(encoding="utf-8").endswith("\n\n"))
            self.assertEqual(formatted, baseline.read_text(encoding="utf-8"))

    def test_new_parent_sort_is_segment_base_over_100_and_creator_is_user_id(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            rules = root / "README.md"
            rules.write_text(
                "<!-- sql-id-segments:start -->\n```json\n"
                '{"modules":{"demo":4001},"nextModuleBase":5001,'
                '"autoIncrement":{"default":10001,"shared":{"system_menu":100001}}}\n'
                "```\n<!-- sql-id-segments:end -->\n"
                "| demo | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n",
                encoding="utf-8")
            config = make_config()
            config.sql_rules_path = rules
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "menu.plan.json").write_text(
                '{"parent":{"name":"演示中心","path":"/demo","icon":"ep:menu"},'
                '"menu":{"name":"SQL探针","path":"sql-probe","component":"demo/sql/index",'
                '"componentName":"SqlProbe","type":2,"sort":0,"icon":"ep:document"},'
                '"buttons":[{"name":"SQL探针查询","permission":"demo:sql-probe:query","type":3,"sort":1}]}',
                encoding="utf-8")
            ddl = root / "demo.sql"
            ddl.write_text("CREATE TABLE `demo_sql_probe` (`id` bigint NOT NULL AUTO_INCREMENT);",
                           encoding="utf-8")
            upgrade = apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                                workdir, [ddl], False)
            text = upgrade.read_text(encoding="utf-8")
        self.assertIn("(4001, '演示中心', '', 1, 40, 0,", text)
        self.assertNotIn("'admin'", text)
        self.assertEqual(text.count(", '1', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP"), 3)

    def test_parent_sort_stays_10_without_sql_rules(self) -> None:
        sql = ""
        parent = {"name": "演示中心", "path": "/demo", "icon": "ep:menu"}
        config = make_config()
        config.sql_rules_path = None
        _updated, _parent_id, row = ensure_parent_menu(sql, parent, config, module="demo")
        self.assertIn(", 1, 10, 0, '/demo'", row)
        self.assertIn("'1', CURRENT_TIMESTAMP, '1'", row)

    def test_apply_sql_dry_run_rejects_missing_dict_name(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            rules = root / "README.md"
            rules.write_text(
                "<!-- sql-id-segments:start -->\n```json\n"
                '{"modules":{"demo":4001},"nextModuleBase":5001,'
                '"autoIncrement":{"default":10001,"shared":{"system_menu":100001}}}\n'
                "```\n<!-- sql-id-segments:end -->\n"
                "| demo | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n",
                encoding="utf-8")
            config = make_config()
            config.sql_rules_path = rules
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            workdir = root / "bundle"
            workdir.mkdir()
            decision = root / "dict-decision.json"
            decision.write_text(
                '{"columns":[],"creates":[{"dictType":"demo_status","values":'
                '[{"value":"0","label":"开启","constant":"ENABLE"}]}]}',
                encoding="utf-8")
            ddl = root / "demo.sql"
            ddl.write_text("CREATE TABLE `demo_sql_probe` (`id` bigint NOT NULL AUTO_INCREMENT);",
                           encoding="utf-8")
            with self.assertRaises(ConfigError) as caught:
                apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                          workdir, [ddl], True, dict_decision=decision)
            self.assertIn("name 必须是 2–8 个汉字", str(caught.exception))

    def test_rewrite_menu_plan_keeps_template_button_names(self) -> None:
        plan = {
            "parent": {"name": "demo", "path": "/demo", "icon": "ep:menu"},
            "menu": {"name": "会员管理", "path": "member", "icon": "ep:document",
                     "component": "demo/member/index", "componentName": "Member"},
            "buttons": [{"name": "会员查询", "permission": "demo:member:query", "sort": 1}],
        }
        decision = {
            "menuName": "会员用户", "menuIcon": "ep:user", "parentExists": False,
            "parentName": "演示中心", "parentIcon": "ep:menu",
        }
        rewrite_menu_plan(plan, decision)
        self.assertEqual(plan["menu"]["name"], "会员用户")
        self.assertEqual(plan["buttons"][0]["name"], "会员查询")

    def test_same_path_skips_menu_and_buttons_different_path_stops(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            rules = root / "README.md"
            rules.write_text(
                "<!-- sql-id-segments:start -->\n```json\n"
                '{"modules":{"demo":4001},"nextModuleBase":5001,'
                '"autoIncrement":{"default":10001,"shared":{"system_menu":100001}}}\n'
                "```\n<!-- sql-id-segments:end -->\n"
                "| demo | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n",
                encoding="utf-8")
            config = make_config()
            config.sql_rules_path = rules
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            existing = (
                "INSERT INTO `system_menu` (`id`, `name`, `permission`, `type`, `sort`, `parent_id`, "
                "`path`, `icon`, `component`, `component_name`, `status`, `visible`, `keep_alive`, "
                "`always_show`, `creator`, `create_time`, `updater`, `update_time`, `deleted`) VALUES "
                "(4001, '演示中心', '', 1, 40, 0, '/demo', 'ep:menu', NULL, NULL, 0, "
                "b'1', b'1', b'1', '1', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0');\n"
                "INSERT INTO `system_menu` (`id`, `name`, `permission`, `type`, `sort`, `parent_id`, "
                "`path`, `icon`, `component`, `component_name`, `status`, `visible`, `keep_alive`, "
                "`always_show`, `creator`, `create_time`, `updater`, `update_time`, `deleted`) VALUES "
                "(4002, 'SQL探针', '', 2, 0, 4001, 'sql-probe', 'ep:document', 'demo/sql/index', "
                "'SqlProbe', 0, b'1', b'1', b'1', '1', CURRENT_TIMESTAMP, '1', CURRENT_TIMESTAMP, b'0');\n"
            )
            (config.sql_dir / "fan-module-demo.sql").write_text(existing, encoding="utf-8")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "menu.plan.json").write_text(
                '{"parent":{"name":"演示中心","path":"/demo","icon":"ep:menu"},'
                '"menu":{"name":"SQL探针","path":"sql-probe","component":"demo/sql/index",'
                '"componentName":"SqlProbe","type":2,"sort":0,"icon":"ep:document"},'
                '"buttons":[{"name":"SQL探针查询","permission":"demo:sql-probe:query","type":3,"sort":1}]}',
                encoding="utf-8")
            ddl = root / "t.sql"
            ddl.write_text("CREATE TABLE `demo_sql_probe` (`id` bigint NOT NULL AUTO_INCREMENT);",
                           encoding="utf-8")
            upgrade = apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                                workdir, [ddl], False)
            up = upgrade.read_text(encoding="utf-8")
            self.assertNotIn("SQL探针查询", up)
            self.assertIn("CREATE TABLE", up)
            (config.sql_dir / "fan-module-other.sql").write_text(
                existing + "INSERT INTO `system_menu` (`id`, `name`, `permission`, `type`, `sort`, "
                "`parent_id`, `path`) VALUES (4008, 'SQL探针', '', 2, 0, 4001, 'other');\n",
                encoding="utf-8")
            with self.assertRaises(ConfigError):
                apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                          workdir, [ddl], False)

    def test_db_only_parent_keeps_menu_idempotent(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            rules = root / "README.md"
            rules.write_text(
                "<!-- sql-id-segments:start -->\n```json\n"
                '{"modules":{"demo":4001},"nextModuleBase":5001,'
                '"autoIncrement":{"default":10001,"shared":{"system_menu":100001}}}\n'
                "```\n<!-- sql-id-segments:end -->\n"
                "| demo | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n",
                encoding="utf-8")
            config = make_config()
            config.sql_rules_path = rules
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "menu.plan.json").write_text(
                '{"parent":{"name":"演示中心","path":"/demo","icon":"ep:menu"},'
                '"menu":{"name":"SQL探针","path":"sql-probe","component":"demo/sql/index",'
                '"componentName":"SqlProbe","type":2,"sort":0,"icon":"ep:document"},'
                '"buttons":[{"name":"SQL探针查询","permission":"demo:sql-probe:query","type":3,"sort":1}]}',
                encoding="utf-8")
            ddl = root / "t.sql"
            ddl.write_text("CREATE TABLE `demo_sql_probe` (`id` bigint NOT NULL AUTO_INCREMENT);",
                           encoding="utf-8")
            with mock.patch.object(apply_bundle, "query_menu_id", return_value=4001), \
                    mock.patch.object(apply_bundle, "query_menu_max_in_segment",
                                      return_value=None), \
                    mock.patch.object(apply_bundle, "query_menu_max", return_value=None):
                first = apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                                  workdir, [ddl], False, db_name="demo")
                self.assertIsNotNone(first)
                baseline = (config.sql_dir / "fan-module-demo.sql").read_text(encoding="utf-8")
                second = apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                                   workdir, [ddl], False, db_name="demo")
                after = (config.sql_dir / "fan-module-demo.sql").read_text(encoding="utf-8")
            self.assertIsNone(second)
            self.assertEqual(after, baseline)
            self.assertEqual(after.count("'SQL探针查询'"), 1)
            self.assertEqual(len(list((config.sql_dir / "upgrade").glob("*.sql"))), 1)

    def test_db_parent_then_local_parent_keeps_menu_idempotent(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            rules = root / "README.md"
            rules.write_text(
                "<!-- sql-id-segments:start -->\n```json\n"
                '{"modules":{"demo":4001},"nextModuleBase":5001,'
                '"autoIncrement":{"default":10001,"shared":{"system_menu":100001}}}\n'
                "```\n<!-- sql-id-segments:end -->\n"
                "| demo | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n",
                encoding="utf-8")
            config = make_config()
            config.sql_rules_path = rules
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "menu.plan.json").write_text(
                '{"parent":{"name":"演示中心","path":"/demo","icon":"ep:menu"},'
                '"menu":{"name":"SQL探针","path":"sql-probe","component":"demo/sql/index",'
                '"componentName":"SqlProbe","type":2,"sort":0,"icon":"ep:document"},'
                '"buttons":[{"name":"SQL探针查询","permission":"demo:sql-probe:query","type":3,"sort":1}]}',
                encoding="utf-8")
            ddl = root / "t.sql"
            ddl.write_text("CREATE TABLE `demo_sql_probe` (`id` bigint NOT NULL AUTO_INCREMENT);",
                           encoding="utf-8")
            with mock.patch.object(apply_bundle, "query_menu_id", return_value=900), \
                    mock.patch.object(apply_bundle, "query_menu_max_in_segment",
                                      return_value=None):
                first = apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                                  workdir, [ddl], False, db_name="demo")
            self.assertIsNotNone(first)
            baseline = (config.sql_dir / "fan-module-demo.sql").read_text(encoding="utf-8")
            second = apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                               workdir, [ddl], False)
            after = (config.sql_dir / "fan-module-demo.sql").read_text(encoding="utf-8")
            self.assertIsNone(second)
            self.assertEqual(after, baseline)
            self.assertEqual(after.count("'SQL探针查询'"), 1)
            self.assertEqual(len(list((config.sql_dir / "upgrade").glob("*.sql"))), 1)

    @unittest.skipUnless(os.environ.get("MCP_WS"), "set MCP_WS to the MCP workspace root")
    def test_mcp_sources_use_vue3_menu_and_front_type(self) -> None:
        """MCP 源码用不带「管理」的本页菜单名与默认 front-type 20。

        运行：MCP_WS=<MCP 工作区根> python3 -m unittest tests.test_apply_bundle.TestApplyBundle.test_mcp_sources_use_vue3_menu_and_front_type
        """
        root = Path(os.environ["MCP_WS"])
        builder = (root / "yudao-boot-mini/yudao-module-infra/src/main/java/cn/iocoder/yudao/"
                   "module/infra/service/codegen/inner/CodegenMenuPlanBuilder.java").read_text(encoding="utf-8")
        yaml = (root / "yudao-boot-mini/yudao-server/src/main/resources/application.yaml").read_text(encoding="utf-8")
        self.assertIn("menu.setName(comment);", builder)
        self.assertNotIn("menu.setName(comment +", builder)
        self.assertNotIn('comment + "管理"', builder)
        self.assertIn("button.setName(comment + names.get(i));", builder)
        self.assertIn("front-type: 20 # 前端模版的类型", yaml)
        self.assertNotIn("front-type: 40", yaml)

    def _rules_with_demo_segment(self, root: Path) -> Path:
        rules = root / "README.md"
        rules.write_text(
            "<!-- sql-id-segments:start -->\n```json\n"
            '{"modules":{"demo":4001},"nextModuleBase":5001,'
            '"autoIncrement":{"default":10001,"shared":{"system_menu":100001}}}\n'
            "```\n<!-- sql-id-segments:end -->\n"
            "| demo | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n",
            encoding="utf-8")
        return rules

    def test_dry_run_rejects_missing_name_for_existing_dict_type(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.sql_rules_path = self._rules_with_demo_segment(root)
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            module_sql = config.sql_dir / "fan-module-demo.sql"
            module_sql.write_text(
                "-- ----------------------------\n"
                "-- Records of system_dict_type\n"
                "-- ----------------------------\n"
                "BEGIN;\n"
                "INSERT INTO `system_dict_type` (`id`, `name`, `type`, `status`) VALUES "
                "(4001, '演示状态', 'demo_status', 0);\n"
                "COMMIT;\n",
                encoding="utf-8")
            workdir = root / "bundle"
            workdir.mkdir()
            decision = root / "dict-decision.json"
            decision.write_text(
                '{"columns":[],"creates":[{"dictType":"demo_status","values":'
                '[{"value":"0","label":"开启","constant":"ENABLE"}]}]}',
                encoding="utf-8")
            with self.assertRaises(ConfigError) as caught:
                apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                          workdir, [], True, dict_decision=decision)
            self.assertEqual(module_sql.read_text(encoding="utf-8").count("demo_status"), 1)
        self.assertIn("name 必须是 2–8 个汉字", str(caught.exception))

    def test_existing_parent_menu_is_reused_without_update(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.sql_rules_path = self._rules_with_demo_segment(root)
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            module_sql = config.sql_dir / "fan-module-demo.sql"
            module_sql.write_text(
                "-- ----------------------------\n"
                "-- Records of system_menu\n"
                "-- ----------------------------\n"
                "BEGIN;\n"
                "INSERT INTO `system_menu` (`id`, `name`, `permission`, `type`, `sort`, "
                "`parent_id`, `path`, `icon`) VALUES "
                "(4001, '演示中心', '', 1, 40, 0, '/demo', 'ep:menu');\n"
                "COMMIT;\n",
                encoding="utf-8")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "menu.plan.json").write_text(
                '{"parent":{"name":"演示中心","path":"/demo","icon":"ep:menu"},'
                '"menu":{"name":"SQL探针","path":"sql-probe","component":"demo/sql/index",'
                '"componentName":"SqlProbe","type":2,"sort":0,"icon":"ep:document"},'
                '"buttons":[]}',
                encoding="utf-8")
            upgrade = apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                                workdir, [], False)
            assert upgrade is not None
            up = upgrade.read_text(encoding="utf-8")
            base = module_sql.read_text(encoding="utf-8")
        self.assertEqual(base.count("'演示中心'"), 1)
        self.assertNotIn("UPDATE", base)
        self.assertNotIn("UPDATE", up)
        self.assertIn("(4002, 'SQL探针', '', 2, 0, 4001, 'sql-probe'", up)

    def test_late_dict_decision_still_precedes_menu_section(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = make_config()
            config.sql_rules_path = self._rules_with_demo_segment(root)
            config.boot_root = root / "repo"
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            module_sql = config.sql_dir / "fan-module-demo.sql"
            module_sql.write_text(
                "-- ----------------------------\n"
                "-- Records of system_menu\n"
                "-- ----------------------------\n"
                "BEGIN;\n"
                "INSERT INTO `system_menu` (`id`, `name`, `permission`, `type`, `sort`, "
                "`parent_id`, `path`, `icon`) VALUES "
                "(4001, '演示中心', '', 1, 40, 0, '/demo', 'ep:menu');\n"
                "COMMIT;\n",
                encoding="utf-8")
            workdir = root / "bundle"
            workdir.mkdir()
            (workdir / "menu.plan.json").write_text(
                '{"parent":{"name":"演示中心","path":"/demo","icon":"ep:menu"},'
                '"menu":{"name":"SQL探针","path":"sql-probe","component":"demo/sql/index",'
                '"componentName":"SqlProbe","type":2,"sort":0,"icon":"ep:document"},'
                '"buttons":[]}',
                encoding="utf-8")
            decision = root / "dict-decision.json"
            decision.write_text(
                '{"columns":[],"creates":[{"dictType":"demo_status","name":"演示状态",'
                '"values":[{"value":"0","label":"开启","constant":"ENABLE"}]}]}',
                encoding="utf-8")
            apply_sql(config, {"moduleName": "demo", "businessName": "sql"},
                      workdir, [], False, dict_decision=decision)
            base = module_sql.read_text(encoding="utf-8")
        self.assertLess(base.find("Records of system_dict_type"),
                        base.find("Records of system_dict_data"))
        self.assertLess(base.find("Records of system_dict_data"),
                        base.find("Records of system_menu"))
        self.assertIn("'demo_status'", base)

    def test_front_type_40_with_vue3_still_updates_dict_ts(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ui = root / "ui"
            (ui / "src/utils").mkdir(parents=True)
            dict_ts = ui / "src/utils/dict.ts"
            dict_ts.write_text(
                "export enum DICT_TYPE {\n  COMMON_STATUS = 'common_status'\n}\n",
                encoding="utf-8")
            config = make_config()
            config.frontend_dict_flavor = "vue3"
            config.boot_root = root / "repo"
            config.vben_root = ui
            config.sql_dir = root / "sql"
            config.sql_dir.mkdir()
            workdir = root / "unpacked"
            workdir.mkdir()
            decision = root / "dict-decision.json"
            decision.write_text(
                '{"columns":[{"column":"status","action":"create","dictType":"demo_status"}],'
                '"creates":[{"dictType":"demo_status","name":"演示状态",'
                '"values":[{"value":"0","label":"开启","constant":"ENABLE"}]}]}',
                encoding="utf-8")
            maybe_apply_dict_decision(
                config, {"frontType": 40, "moduleName": "demo", "files": []},
                workdir, decision)
            text = dict_ts.read_text(encoding="utf-8")
            enums = list((root / "repo").rglob("DemoStatusEnum.java"))
        self.assertIn("DEMO_STATUS = 'demo_status' // 演示状态", text)
        self.assertEqual(len(enums), 1)
        self.assertEqual([], list(config.sql_dir.rglob("*.sql")))
        self.assertEqual([], list(workdir.rglob("*.vue")))


if __name__ == "__main__":
    unittest.main()


class FrontendDictKeyVue3Test(unittest.TestCase):
    """vue3 形态的 DICT_TYPE 枚举写入。"""

    def _config(self, root: Path) -> ProjectConfig:
        config = make_config()
        config.vben_root = root / "yudao-ui-admin-vue3"
        config.frontend_dict_flavor = "vue3"
        config.frontend_dict_file = ""
        return config

    def _write(self, root: Path, body: str) -> Path:
        path = root / "yudao-ui-admin-vue3/src/utils/dict.ts"
        path.parent.mkdir(parents=True)
        path.write_text("export enum DICT_TYPE {\n" + body + "\n}\n", encoding="utf-8")
        return path

    def test_member_without_trailing_comma_gets_one(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, "  LAST = 'last'")
            ensure_frontend_dict_key(root / "yudao-ui-admin-vue3", "member",
                                     "member_status", self._config(root),
                                     comment="会员状态")
            text = path.read_text(encoding="utf-8")
            self.assertIn("  LAST = 'last',\n", text)
            self.assertIn("  MEMBER_STATUS = 'member_status' // 会员状态\n", text)
            self.assertNotIn("  MEMBER_STATUS = 'member_status',\n", text)

    def test_inline_comment_keeps_position(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, "  LAST = 'last' // 旧注释")
            ensure_frontend_dict_key(root / "yudao-ui-admin-vue3", "member",
                                     "member_status", self._config(root),
                                     comment="会员状态")
            text = path.read_text(encoding="utf-8")
            self.assertIn("  LAST = 'last', // 旧注释\n", text)

    def test_trailing_comment_line_is_not_touched(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, "  LAST = 'last'\n  // TODO more")
            ensure_frontend_dict_key(root / "yudao-ui-admin-vue3", "member",
                                     "member_status", self._config(root),
                                     comment="会员状态")
            text = path.read_text(encoding="utf-8")
            self.assertIn("  LAST = 'last',\n", text)
            self.assertIn("  // TODO more\n", text)
            self.assertNotIn("// TODO more,", text)

    def test_duplicate_key_is_skipped(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, "  MEMBER_STATUS = 'member_status',")
            before = path.read_text(encoding="utf-8")
            ensure_frontend_dict_key(root / "yudao-ui-admin-vue3", "member",
                                     "member_status", self._config(root),
                                     comment="会员状态")
            self.assertEqual(before, path.read_text(encoding="utf-8"))

    def test_blank_enum_body_appends_member(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, "")
            ensure_frontend_dict_key(root / "yudao-ui-admin-vue3", "member",
                                     "member_status", self._config(root),
                                     comment="会员状态")
            self.assertIn("  MEMBER_STATUS = 'member_status' // 会员状态",
                          path.read_text(encoding="utf-8"))
            self.assertNotIn("member_status',", path.read_text(encoding="utf-8"))

    def test_missing_enum_raises_config_error(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "yudao-ui-admin-vue3/src/utils/dict.ts"
            path.parent.mkdir(parents=True)
            path.write_text("export const OTHER = {};\n", encoding="utf-8")
            with self.assertRaises(ConfigError):
                ensure_frontend_dict_key(root / "yudao-ui-admin-vue3", "member",
                                         "member_status", self._config(root),
                                         comment="会员状态")

    def test_unrecognized_last_member_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, '  LAST = "last"')
            with self.assertRaises(ConfigError):
                ensure_frontend_dict_key(root / "yudao-ui-admin-vue3", "member",
                                         "member_status", self._config(root),
                                         comment="会员状态")
            self.assertIn('  LAST = "last"', path.read_text(encoding="utf-8"))

    def test_second_key_is_the_only_member_without_comma(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, "  LAST = 'last'")
            config = self._config(root)
            vue3 = root / "yudao-ui-admin-vue3"
            ensure_frontend_dict_key(vue3, "member", "member_status", config,
                                     comment="会员状态")
            ensure_frontend_dict_key(vue3, "member", "member_kind", config,
                                     comment="会员类型")
            text = path.read_text(encoding="utf-8")
            self.assertIn("  MEMBER_STATUS = 'member_status', // 会员状态\n", text)
            self.assertIn("  MEMBER_KIND = 'member_kind' // 会员类型\n", text)
            members = [line.strip() for line in text.splitlines() if "= '" in line]
            self.assertEqual(
                [line for line in members if "," not in line],
                ["MEMBER_KIND = 'member_kind' // 会员类型"])
            again = text
            ensure_frontend_dict_key(vue3, "member", "member_kind", config,
                                     comment="会员类型")
            self.assertEqual(again, path.read_text(encoding="utf-8"))

    def test_vue3_dict_comment_uses_chinese_name_without_trailing_comma(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            dict_file = root / "src/utils/dict.ts"
            dict_file.parent.mkdir(parents=True)
            dict_file.write_text(
                "export enum DICT_TYPE {\n  COMMON_STATUS = 'common_status'\n}\n",
                encoding="utf-8")
            config = make_config()
            config.frontend_dict_flavor = "vue3"
            config.frontend_dict_file = "src/utils/dict.ts"
            config.vben_root = root
            apply_bundle.ensure_frontend_dict_key(
                root, "demo", "demo_status", config, comment="演示状态")
            text = dict_file.read_text(encoding="utf-8")
        self.assertIn("  DEMO_STATUS = 'demo_status' // 演示状态\n", text)
        self.assertNotIn("// 生成", text)
        self.assertNotIn("DEMO_STATUS = 'demo_status',", text)

    def test_missing_dict_flavor_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / ".fan-skills/f-base-codegen-mcp").mkdir(parents=True)
            (workspace / ".fan-skills/f-base-codegen-mcp/config.json").write_text(
                json.dumps({
                    "basePackage": "cn.fanstars",
                    "bootRoot": "boot",
                    "vbenRoot": "vben",
                    "frontendPathPrefix": "vben/",
                    "backendPathPrefix": "module-",
                    "sqlDir": "sql",
                    "sqlModulePrefix": "module-",
                }),
                encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_project_config(workspace)

    def test_non_vue3_flavor_stops_without_touching_vben_file(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            vben_dict = root / "packages/constants/src/dict-enum.ts"
            vben_dict.parent.mkdir(parents=True)
            original = "const DICT_TYPE = {\n} as const;\nexport { DICT_TYPE };\n"
            vben_dict.write_text(original, encoding="utf-8")
            config = make_config()
            config.frontend_dict_flavor = "vben"
            config.frontend_dict_file = ""
            config.vben_root = root
            with self.assertRaisesRegex(ConfigError, "flavor 必须是 vue3"):
                ensure_frontend_dict_key(root, "demo", "demo_status", config,
                                         comment="演示状态")
            self.assertEqual(original, vben_dict.read_text(encoding="utf-8"))

    def test_missing_config_stops_without_creating_vben_file(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(ConfigError, "缺少项目配置"):
                ensure_frontend_dict_key(root, "demo", "demo_status", None,
                                         comment="演示状态")
            self.assertEqual([], list(root.rglob("dict-enum.ts")))
