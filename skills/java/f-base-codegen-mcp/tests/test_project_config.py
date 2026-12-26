import json
import sys
import tempfile
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.project_config import (
    ConfigError,
    ProjectConfig,
    enum_reference,
    load_project_config,
)


class TestProjectConfig(unittest.TestCase):

    def test_missing_config_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ConfigError):
                load_project_config(Path(tmp))

    def test_scan_exclude_dirs_only_append(self) -> None:
        with TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            path = workspace / ".fan-skills/f-base-codegen-mcp/config.json"
            path.parent.mkdir(parents=True)
            raw = {
                "basePackage": "cn.fanstars", "bootRoot": "boot", "vbenRoot": "ui",
                "frontendPathPrefix": "ui/", "backendPathPrefix": "module-", "sqlDir": "sql",
                "sqlModulePrefix": "module-", "frontendDictFlavor": "vue3",
            }
            default = (".worktrees", "target", "node_modules")
            for value, expected in ((None, default), ([], default),
                                    (["backup", "target"], (*default, "backup"))):
                raw["scanExcludeDirs"] = value
                path.write_text(json.dumps(raw), encoding="utf-8")
                self.assertEqual(load_project_config(workspace).scan_exclude_dirs, expected)
            for value in ("backup", ["a/b"], ["a\\b"], [""], [1]):
                raw["scanExcludeDirs"] = value
                path.write_text(json.dumps(raw), encoding="utf-8")
                with self.subTest(value=value), self.assertRaisesRegex(
                        ConfigError, "scanExcludeDirs"):
                    load_project_config(workspace)

    def test_legacy_config_path_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            legacy = workspace / "scripts" / "config"
            legacy.mkdir(parents=True)
            (legacy / "f-base-codegen-mcp.json").write_text(
                json.dumps({
                    "basePackage": "cn.fanstars",
                    "bootRoot": "boot",
                    "vbenRoot": "vben",
                    "frontendPathPrefix": "vben/",
                    "backendPathPrefix": "module-",
                    "sqlDir": "sql",
                    "sqlModulePrefix": "module-",
                    "frontendDictFlavor": "vue3",
                }),
                encoding="utf-8",
            )
            with self.assertRaises(ConfigError):
                load_project_config(workspace)

    def test_base_package_falls_back_to_application_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            config_dir = workspace / ".fan-skills" / "f-base-codegen-mcp"
            config_dir.mkdir(parents=True)
            (config_dir / "config.json").write_text(
                json.dumps({
                    "bootRoot": "fan-base",
                    "vbenRoot": "fan-base-vben",
                    "frontendPathPrefix": "fan-base-vben/",
                    "frontendAppRoot": "apps/web-antd/src",
                    "backendPathPrefix": "fan-module-",
                    "sqlDir": "fan-base/sql/mysql",
                    "sqlModulePrefix": "fan-module-",
                    "frontendDictFlavor": "vue3",
                }),
                encoding="utf-8",
            )
            app = workspace / "fan-base" / "fan-server" / "src/main/resources"
            app.mkdir(parents=True)
            (app / "application.yaml").write_text(
                "yudao:\n  info:\n    base-package: cn.fanstars\n",
                encoding="utf-8",
            )

            config = load_project_config(workspace)

            self.assertEqual(config.base_package, "cn.fanstars")
            self.assertEqual(config.boot_root, workspace / "fan-base")
            self.assertEqual(config.frontend_path_prefix, "fan-base-vben/")

    def test_enum_placeholder_uses_base_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            config_dir = workspace / ".fan-skills" / "f-base-codegen-mcp"
            config_dir.mkdir(parents=True)
            (config_dir / "config.json").write_text(
                json.dumps({
                    "basePackage": "cn.fanstars",
                    "bootRoot": "fan-base",
                    "vbenRoot": "fan-base-vben",
                    "frontendPathPrefix": "fan-base-vben/",
                    "backendPathPrefix": "fan-module-",
                    "sqlDir": "fan-base/sql/mysql",
                    "sqlModulePrefix": "fan-module-",
                    "frontendDictFlavor": "vue3",
                    "enums": {
                        "common_status": "{basePackage}.framework.common.enums.CommonStatusEnum"
                    },
                }),
                encoding="utf-8",
            )
            config = load_project_config(workspace)
            self.assertEqual(
                enum_reference(config, "common_status"),
                "cn.fanstars.framework.common.enums.CommonStatusEnum",
            )
            self.assertIsNone(enum_reference(config, "unknown_dict"))

    def test_sql_rules_path_is_loaded(self) -> None:
        with TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / ".fan-skills/f-base-codegen-mcp").mkdir(parents=True)
            (workspace / ".fan-skills/f-base-codegen-mcp/config.json").write_text(
                json.dumps({
                    "basePackage": "cn.iocoder.yudao",
                    "bootRoot": "boot",
                    "vbenRoot": "vben",
                    "frontendPathPrefix": "vben/",
                    "backendPathPrefix": "module-",
                    "sqlDir": "sql",
                    "sqlModulePrefix": "module-",
                    "frontendDictFlavor": "vue3",
                    "sqlRulesPath": "sql/README.md",
                }),
                encoding="utf-8",
            )
            config = load_project_config(workspace)
            self.assertEqual(config.sql_rules_path, workspace / "sql/README.md")

    def test_sql_rules_path_defaults_to_none(self) -> None:
        with TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / ".fan-skills/f-base-codegen-mcp").mkdir(parents=True)
            (workspace / ".fan-skills/f-base-codegen-mcp/config.json").write_text(
                json.dumps({
                    "basePackage": "cn.iocoder.yudao",
                    "bootRoot": "boot",
                    "vbenRoot": "vben",
                    "frontendPathPrefix": "vben/",
                    "backendPathPrefix": "module-",
                    "sqlDir": "sql",
                    "sqlModulePrefix": "module-",
                    "frontendDictFlavor": "vue3",
                }),
                encoding="utf-8",
            )
            config = load_project_config(workspace)
            self.assertIsNone(config.sql_rules_path)

    def test_dict_bind_whitelist_and_format_command_loaded(self) -> None:
        with TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / ".fan-skills/f-base-codegen-mcp").mkdir(parents=True)
            (workspace / ".fan-skills/f-base-codegen-mcp/config.json").write_text(
                json.dumps({
                    "basePackage": "cn.iocoder.yudao",
                    "bootRoot": "boot",
                    "vbenRoot": "vben",
                    "frontendPathPrefix": "vben/",
                    "backendPathPrefix": "module-",
                    "sqlDir": "sql",
                    "sqlModulePrefix": "module-",
                    "frontendDictFlavor": "vue3",
                    "dictBindWhitelist": {
                        "system_user_sex": {"referenceOnly": True},
                    },
                    "frontendFormatCommand": "pnpm prettier --write",
                }),
                encoding="utf-8",
            )
            config = load_project_config(workspace)
            self.assertEqual(
                config.dict_bind_whitelist,
                {"system_user_sex": {"referenceOnly": True}},
            )
            self.assertEqual(config.frontend_format_command, "pnpm prettier --write")

    def test_invalid_dict_bind_whitelist_rejected(self) -> None:
        for whitelist in (
                {"system_user_sex": {}},
                {"system_user_sex": {"referenceOnly": False}},
                ["system_user_sex"], [], ""):
            with self.subTest(whitelist=whitelist):
                with TemporaryDirectory() as tmp:
                    workspace = Path(tmp)
                    (workspace / ".fan-skills/f-base-codegen-mcp").mkdir(parents=True)
                    (workspace / ".fan-skills/f-base-codegen-mcp/config.json").write_text(
                        json.dumps({
                            "basePackage": "cn.iocoder.yudao",
                            "bootRoot": "boot",
                            "vbenRoot": "vben",
                            "frontendPathPrefix": "vben/",
                            "backendPathPrefix": "module-",
                            "sqlDir": "sql",
                            "sqlModulePrefix": "module-",
                            "frontendDictFlavor": "vue3",
                            "dictBindWhitelist": whitelist,
                        }),
                        encoding="utf-8",
                    )
                    with self.assertRaises(ConfigError):
                        load_project_config(workspace)


if __name__ == "__main__":
    unittest.main()


class TestFrontendDictFlavor(unittest.TestCase):

    def _workspace(self, tmp: str, extra: dict) -> Path:
        workspace = Path(tmp)
        config_dir = workspace / ".fan-skills" / "f-base-codegen-mcp"
        config_dir.mkdir(parents=True)
        raw = {
            "basePackage": "cn.fanstars",
            "bootRoot": "fan-base",
            "vbenRoot": "fan-base-vben",
            "frontendPathPrefix": "fan-base-vben/",
            "backendPathPrefix": "fan-module-",
            "sqlDir": "fan-base/sql/mysql",
            "sqlModulePrefix": "fan-module-",
        }
        raw.update(extra)
        (config_dir / "config.json").write_text(
            json.dumps(raw), encoding="utf-8")
        return workspace

    def test_missing_flavor_rejected(self) -> None:
        for front_type in (20, 40):
            with self.subTest(frontType=front_type):
                with tempfile.TemporaryDirectory() as tmp:
                    workspace = self._workspace(tmp, {"frontType": front_type})
                    with self.assertRaisesRegex(
                            ConfigError, "缺失，必须配置为 vue3"):
                        load_project_config(workspace)

    def test_invalid_flavor_rejected(self) -> None:
        for flavor in ("vben", "vue"):
            with self.subTest(flavor=flavor):
                with tempfile.TemporaryDirectory() as tmp:
                    workspace = self._workspace(tmp, {"frontType": 20,
                                                      "frontendDictFlavor": flavor})
                    with self.assertRaisesRegex(
                            ConfigError, "必须是 vue3，当前为"):
                        load_project_config(workspace)

    def test_vue3_flavor_loaded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = self._workspace(
                tmp, {"frontType": 20, "frontendDictFlavor": "vue3"})
            self.assertEqual(
                load_project_config(workspace).frontend_dict_flavor, "vue3")

    def test_vue3_defaults_when_omitted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = self._workspace(tmp, {"frontendDictFlavor": "vue3"})
            config = load_project_config(workspace)
            self.assertEqual(config.front_type, 20)
            self.assertEqual(config.frontend_app_root, "src")
        direct = ProjectConfig(
            base_package="cn.fanstars",
            boot_root=Path("fan-base"),
            vben_root=Path("fan-base-vben"),
            frontend_path_prefix="fan-base-vben/",
            frontend_app_root="src",
            backend_path_prefix="fan-module-",
            sql_dir=Path("fan-base/sql/mysql"),
            sql_module_prefix="fan-module-",
            menu_table="system_menu",
            parent_menu_path="",
        )
        self.assertEqual(direct.frontend_dict_flavor, "vue3")
