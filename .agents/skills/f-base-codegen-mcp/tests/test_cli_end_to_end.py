"""在临时目录里跑完整命令行：服务端前缀、关闭导出、扫描排除、基线幂等。不连接数据库。"""

import io
import json
import os
import sys
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import apply_bundle
from tests import bundle_samples as samples

RANGE_LINE = "// 模块 demo 错误码区间 [1-004-000-000 ~ 1-005-000-000)\n"
DDL = ("CREATE TABLE `demo_order` (\n  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',\n"
       "  PRIMARY KEY (`id`)\n) ENGINE = InnoDB COMMENT = '订单表';\n")


class CliCase(unittest.TestCase):

    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        # 工作区本身放在 .worktrees/ 之下，验证排除只看相对 boot 根的路径
        self.root = Path(tmp.name).resolve() / ".worktrees" / "task" / "ws"
        self.boot = self.root / "boot"
        self.ui = self.root / "ui"
        self.write("boot/common/ServiceErrorCodeRange.java", RANGE_LINE)
        self.write("boot/.worktrees/other/common/ServiceErrorCodeRange.java", RANGE_LINE)
        self.write("boot/common/target/ServiceErrorCodeRange.java", RANGE_LINE)
        self.write("boot/fan-module-demo/pom.xml", "<project/>\n")
        self.write("ui/src/utils/dict.ts", "export enum DICT_TYPE {\n}\n")
        self.write("boot/sql/fan-drop.sql", "")
        self.write("boot/sql/README.md", (
            "<!-- sql-id-segments:start -->\n```json\n"
            '{"nextModuleBase": 5001, "modules": {"demo": 4001}, '
            '"autoIncrement": {"default": 10001, "shared": {}}}\n'
            "```\n<!-- sql-id-segments:end -->\n"
            "| demo | [4001, 5001) | 4001 | 4001 | 4001 | 4001 |\n"))
        self.write(".tmp/schema.sql", DDL)
        self.config = {
            "basePackage": "cn.fanstars", "bootRoot": "boot", "vbenRoot": "ui",
            "backendPathPrefix": "fan-module-", "frontendPathPrefix": "fan-ui/",
            "frontendDictFlavor": "vue3", "sqlDir": "boot/sql",
            "sqlModulePrefix": "fan-module-", "sqlRulesPath": "boot/sql/README.md",
            "sqlPrelude": ["fan-drop.sql"],
        }
        self.write_config()

    def write(self, relative: str, text: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def write_config(self) -> None:
        self.write(".fan-skills/f-base-codegen-mcp/config.json", json.dumps(self.config))

    def bundle(self, files: dict, **manifest) -> None:
        content = {
            "moduleName": "demo", "businessName": "order", "className": "DemoOrder",
            "tableName": "demo_order", "frontType": 20, "tenantEnabled": False,
            "exportEnable": False, "dicts": [], "files": [
                {"path": path, "kind": samples.kind(path)} for path in files],
        }
        content.update(manifest)
        self.zip = self.root / ".tmp/codegen.zip"
        with zipfile.ZipFile(self.zip, "w") as archive:
            archive.writestr("manifest.json", json.dumps(content, ensure_ascii=False))
            archive.writestr("menu.plan.json", json.dumps(samples.MENU_PLAN, ensure_ascii=False))
            archive.writestr("error-codes.json", "[]")
            for path, text in files.items():
                archive.writestr(path, text)

    def run_cli(self, *extra: str) -> tuple[int, str]:
        argv = ["apply_bundle.py", "--zip", str(self.zip), "--ddl",
                str(self.root / ".tmp/schema.sql"), *extra]
        previous = os.getcwd()
        output = io.StringIO()
        os.chdir(self.root)
        try:
            with mock.patch.object(sys, "argv", argv), redirect_stdout(output):
                code = apply_bundle.main()
        finally:
            os.chdir(previous)
        return code, output.getvalue()

    def tree(self) -> dict:
        """boot 与 ui 的全部文件内容，用来断言没有写入或内容幂等。"""
        return {str(path.relative_to(self.root)): path.read_text(encoding="utf-8")
                for base in (self.boot, self.ui) for path in base.rglob("*") if path.is_file()}


class TestCliEndToEnd(CliCase):

    def test_server_prefix_is_mapped_to_project_prefix(self) -> None:
        self.bundle(samples.single_table())
        code, output = self.run_cli("--dry-run")
        self.assertEqual(code, 0, output)
        self.assertIn("prefix map: yudao-module- -> fan-module-", output)
        self.assertIn("prefix map: yudao-ui-admin-vue3/ -> fan-ui/", output)

    def test_dry_run_writes_nothing_to_repositories(self) -> None:
        self.bundle(samples.single_table())
        before = self.tree()
        code, output = self.run_cli("--dry-run")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.tree(), before)
        self.assertIn("export off:", output)
        self.assertIn("本地库核对（生成前）: 未核对", output)
        self.assertIn("本地库核对（生成后）: 未核对", output)

    def test_real_run_lands_processed_content_and_is_idempotent(self) -> None:
        self.bundle(samples.single_table())
        code, output = self.run_cli()
        self.assertEqual(code, 0, output)
        first = self.tree()
        java = "boot/fan-module-demo/src/main/java/cn/fanstars/module/demo/"
        controller = first[java + "controller/admin/order/DemoOrderController.java"]
        self.assertIn("/**\n * 订单\n */", controller)
        self.assertNotIn("export-excel", controller)
        self.assertNotIn("你说的对", first[java + "controller/admin/order/vo/DemoOrderRespVO.java"])
        self.assertIn("ui/src/views/demo/order/index.vue", first)
        self.assertFalse([path for path in first if "yudao-" in path or "ImportForm" in path
                          or "ImportExcelVO" in path or "ImportRespVO" in path])
        module_sql = first["boot/sql/fan-module-demo.sql"]
        self.assertIn("demo:order:delete", module_sql)
        self.assertNotIn("demo:order:export", module_sql)
        self.assertNotIn("demo:order:import", module_sql)
        baselines = [path.read_text(encoding="utf-8")
                     for path in (self.root / ".tmp/f-base-codegen-base").rglob("*")
                     if path.is_file()]
        self.assertIn(controller, baselines)
        self.assertFalse([text for text in baselines if "export-excel" in text])
        code, output = self.run_cli()
        self.assertEqual(code, 0, output)
        self.assertEqual(self.tree(), first)

    def test_unknown_shape_returns_4_and_writes_nothing(self) -> None:
        files = samples.single_table()
        path = next(name for name in files if name.endswith("Controller.java"))
        files[path] = files[path].replace("return success(true);\n    }\n\n    @GetMapping(\"/get\")",
                                          "audit();\n        return success(true);\n    }\n\n"
                                          "    @GetMapping(\"/get\")")
        self.bundle(files)
        before = self.tree()
        code, output = self.run_cli()
        self.assertEqual(code, 4, output)
        self.assertRegex(output, r"DemoOrderController\.java:\d+: ")
        self.assertEqual(self.tree(), before)

    def test_unknown_prefix_returns_2(self) -> None:
        self.bundle({"other-demo/A.java": "class A {}\n"})
        code, output = self.run_cli("--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("other-demo/A.java", output)
        self.assertIn("backendPathPrefix", output)

    def test_remaining_duplicates_are_all_listed_until_excluded(self) -> None:
        self.write("boot/backup/ServiceErrorCodeRange.java", RANGE_LINE)
        self.bundle(samples.single_table())
        code, output = self.run_cli("--dry-run")
        self.assertEqual(code, 2)
        self.assertIn(str(self.boot / "backup/ServiceErrorCodeRange.java"), output)
        self.assertIn(str(self.boot / "common/ServiceErrorCodeRange.java"), output)
        self.assertNotIn("/boot/.worktrees/", output)
        self.config["scanExcludeDirs"] = ["backup"]
        self.write_config()
        code, output = self.run_cli("--dry-run")
        self.assertEqual(code, 0, output)


if __name__ == "__main__":
    unittest.main()
