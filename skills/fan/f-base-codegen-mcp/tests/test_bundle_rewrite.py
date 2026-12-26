"""落盘前改写：前缀映射、关闭导出、示例文案、Controller 类注释。"""

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.bundle_rewrite import (
    BundleShapeError,
    ensure_controller_javadoc,
    neutralize_examples,
    normalize_prefixes,
    polish_java,
    strip_api_ts,
    strip_export_features,
    strip_java,
    strip_vue,
)
from scripts.project_config import ConfigError
from tests import bundle_samples as samples

CONFIG = SimpleNamespace(backend_path_prefix="fan-module-", frontend_path_prefix="fan-ui/")


class BundleCase(unittest.TestCase):

    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.workdir = Path(tmp.name)

    def bundle(self, files: dict, **extra) -> dict:
        for path, text in files.items():
            target = self.workdir / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        manifest = {"className": "DemoOrder", "frontType": 20, "files": [
            {"path": path, "kind": samples.kind(path)} for path in files]}
        manifest.update(extra)
        return manifest

    def contents(self) -> dict:
        return {str(path.relative_to(self.workdir)): path.read_text(encoding="utf-8")
                for path in self.workdir.rglob("*") if path.is_file()}

    def quiet(self, function, *args) -> str:
        output = io.StringIO()
        with redirect_stdout(output):
            function(*args)
        return output.getvalue()


class TestNormalizePrefixes(BundleCase):

    def test_maps_paths_moves_files_and_prints_each_change(self) -> None:
        java = "yudao-module-demo/src/main/java/A.java"
        vue = "yudao-ui-admin-vue3/src/views/demo/index.vue"
        manifest = self.bundle({java: "class A {}", vue: "<template/>"})
        output = self.quiet(normalize_prefixes, manifest, self.workdir, CONFIG)
        self.assertEqual([item["path"] for item in manifest["files"]],
                         ["fan-module-demo/src/main/java/A.java", "fan-ui/src/views/demo/index.vue"])
        self.assertEqual(set(self.contents()), {item["path"] for item in manifest["files"]})
        self.assertIn("prefix map: yudao-module- -> fan-module-", output)
        self.assertIn("prefix map: yudao-ui-admin-vue3/ -> fan-ui/", output)
        self.assertIn(f"  {java} -> fan-module-demo/src/main/java/A.java", output)

    def test_target_prefix_is_left_alone(self) -> None:
        manifest = self.bundle({"fan-module-demo/A.java": ""})
        self.assertEqual(self.quiet(normalize_prefixes, manifest, self.workdir, CONFIG), "")

    def test_unknown_prefix_reports_actual_and_expected(self) -> None:
        for path, expected in (("other-demo/A.java", ("fan-module-", "yudao-module-")),
                               ("yudao-ui-admin-uniapp/src/a.vue",
                                ("fan-ui/", "yudao-ui-admin-vue3/"))):
            with self.subTest(path=path), self.assertRaises(ConfigError) as caught:
                normalize_prefixes(self.bundle({path: ""}), self.workdir, CONFIG)
            for text in (path, *expected):
                self.assertIn(text, str(caught.exception))

    def test_path_traversal_is_rejected(self) -> None:
        for path in ("yudao-module-demo/../../evil.java", "/etc/evil.java",
                     "yudao-module-demo\\..\\evil.java", "C:/evil.java", ""):
            manifest = {"frontType": 20, "files": [{"path": path, "kind": "backend"}]}
            with self.subTest(path=path), self.assertRaisesRegex(ConfigError, "unsafe"):
                normalize_prefixes(manifest, self.workdir, CONFIG)

    def test_mapping_collision_and_missing_file_are_rejected(self) -> None:
        manifest = self.bundle({"yudao-module-demo/A.java": "1", "fan-module-demo/A.java": "2"})
        with self.assertRaisesRegex(ConfigError, "重复"):
            normalize_prefixes(manifest, self.workdir, CONFIG)
        manifest = {"files": [{"path": "yudao-module-demo/B.java", "kind": "backend"}]}
        with self.assertRaisesRegex(ConfigError, "包内没有"):
            normalize_prefixes(manifest, self.workdir, CONFIG)

    def test_non_vue3_frontend_is_not_mapped(self) -> None:
        manifest = self.bundle({"yudao-ui-admin-vben/src/a.vue": ""}, frontType=40)
        normalize_prefixes(manifest, self.workdir, CONFIG)
        self.assertEqual(manifest["files"][0]["path"], "yudao-ui-admin-vben/src/a.vue")


class TestStripJava(unittest.TestCase):

    def strip(self, name: str) -> str:
        text, labels, left = strip_java(name, samples.read(name), "DemoOrder")
        self.assertTrue(labels)
        self.assertEqual(left, [])
        self.assertEqual(strip_java(name, text, "DemoOrder"), (text, [], []))
        return text

    def assert_gone(self, text: str, *words: str) -> None:
        for word in words:
            self.assertNotIn(word, text)

    def test_controller(self) -> None:
        text = self.strip("DemoOrderController.java")
        self.assert_gone(text, "delete-list", "export-excel", "import-template", '"/import"',
                         "ExcelUtils", "ApiAccessLog", "OperateTypeEnum", "MultipartFile",
                         "IOException", "HttpServletResponse", "PageParam", "java.util")
        for kept in ('@DeleteMapping("/delete")', "deleteOrder(@RequestParam", '@GetMapping("/page")',
                     '@GetMapping("/get")', "import cn.fanstars.framework.common.pojo.PageResult;"):
            self.assertIn(kept, text)
        self.assertEqual(text.count("{"), text.count("}"))
        self.assertNotRegex(text, r"\n\n\n")

    def test_tree_controller_keeps_list_and_its_import(self) -> None:
        text = self.strip("tree/DemoOrderController.java")
        self.assert_gone(text, "export-excel", "ExcelUtils")
        self.assertIn('@GetMapping("/list")', text)
        self.assertIn("import java.util.*;", text)

    def test_service_interface(self) -> None:
        text = self.strip("DemoOrderService.java")
        self.assert_gone(text, "ListByIds", "ImportExcelVO", "ImportRespVO")
        self.assertIn("void deleteOrder(Long id);", text)
        self.assertIn("void deleteItem(Long id);", text)

    def test_service_impl_keeps_single_delete_of_sub_tables(self) -> None:
        for name in ("DemoOrderServiceImpl.java", "erp/DemoOrderServiceImpl.java"):
            with self.subTest(name=name):
                text = self.strip(name)
                self.assert_gone(text, "ListByIds", "orderMapper.deleteByIds", "importOrderList",
                                 "AtomicInteger", "OrderIds(")
                self.assertIn("public void deleteOrder(Long id) {", text)
                self.assertIn("deleteItemByOrderId(id);", text)
                self.assertEqual(text.count("{"), text.count("}"))
        # 主表更新时按差集删除子表行，不是批量删除接口的一部分
        self.assertIn("itemMapper.deleteByIds(convertList(",
                      strip_java("A.java", samples.read("DemoOrderServiceImpl.java"), "DemoOrder")[0])

    def test_sub_mapper(self) -> None:
        text = self.strip("DemoItemMapper.java")
        self.assert_gone(text, "deleteBatch", "java.util")
        self.assertIn("deleteByOrderId(Long orderId)", text)

    def test_resp_vo_drops_excel_annotations_only(self) -> None:
        text = self.strip("DemoOrderRespVO.java")
        self.assert_gone(text, "Excel", "DictFormat", "DictConvert", "fesod")
        self.assertIn('@Schema(description = "名称"', text)
        self.assertIn("private Integer status;", text)

    def test_business_code_that_looks_like_import_export_is_untouched(self) -> None:
        text = (
            'package a;\n\nimport java.util.*;\n\n@RequestMapping("/demo/import")\n'
            "public class WhiteListController {\n\n"
            "    private String exportPath;\n\n    private Integer importStatus;\n\n"
            '    @DeleteMapping("/delete")\n'
            '    public CommonResult<Boolean> deleteWhiteList(@RequestParam("id") Long id) {\n'
            "        whiteListService.deleteWhiteList(id);\n        return success(true);\n    }\n\n}\n")
        self.assertEqual(strip_java("A.java", text, "WhiteList"), (text, [], []))
        response = "public class XImportRespVO {\n    private Long id;\n}\n"
        self.assertEqual(strip_java("A.java", response, "XImport"), (response, [], []))

    def test_changed_body_or_unknown_annotation_is_reported_with_line(self) -> None:
        source = samples.read("DemoOrderController.java")
        changed = source.replace("orderService.deleteOrderListByIds(ids);",
                                 "audit(ids);\n        orderService.deleteOrderListByIds(ids);")
        annotated = source.replace('    @DeleteMapping("/delete-list")',
                                   '    @RateLimiter\n    @DeleteMapping("/delete-list")')
        for text in (changed, annotated):
            _text, _labels, left = strip_java("C.java", text, "DemoOrder")
            self.assertTrue(any("delete-list" in item for item in left), left)
            self.assertRegex(left[0], r"^C\.java:\d+: ")


class TestStripFrontend(unittest.TestCase):

    def test_api_ts(self) -> None:
        text, _labels, left = strip_api_ts("index.ts", samples.read("index.ts"))
        self.assertEqual(left, [])
        for gone in ("delete-list", "export-excel", "import", "upload", "批量删除", "导出"):
            self.assertNotIn(gone, text.split("\n", 2)[2])
        for kept in ("deleteOrder: async", "getOrderPage: async", "deleteItem: async",
                     "// ==================== 子表（地址） ===================="):
            self.assertIn(kept, text)
        self.assertEqual(strip_api_ts("index.ts", text), (text, [], []))

    def test_index_vue(self) -> None:
        text, _labels, left = strip_vue("index.vue", samples.read("index.vue"))
        self.assertEqual(left, [])
        for gone in ("handleImport", "handleExport", "handleDeleteBatch", "checkedIds", "selection",
                     "ImportForm", "download", "isEmpty", "exportLoading", "importRef"):
            self.assertNotIn(gone, text)
        for kept in ("handleDelete(scope.row.id)", "const handleDelete = async", "<Pagination",
                     "openForm('create')", 'row-key="id"', "<OrderForm ref"):
            self.assertIn(kept, text)
        self.assertEqual(text.count("<el-button"), text.count("</el-button>"))
        self.assertEqual(strip_vue("index.vue", text), (text, [], []))

    def test_sub_table_list(self) -> None:
        text, _labels, left = strip_vue("ItemList.vue", samples.read("ItemList.vue"))
        self.assertEqual(left, [])
        self.assertNotIn("handleDeleteBatch", text)
        self.assertIn("const handleDelete = async", text)

    def test_business_names_are_untouched(self) -> None:
        vue = ('<template>\n  <el-table-column label="导入状态" prop="importStatus" />\n'
               '  <el-table-column label="导出路径" prop="exportPath" />\n</template>\n')
        self.assertEqual(strip_vue("index.vue", vue), (vue, [], []))
        api = "export interface A {\n  importStatus: number\n  exportPath: string\n}\n"
        self.assertEqual(strip_api_ts("index.ts", api), (api, [], []))

    def test_changed_shape_is_reported_with_line(self) -> None:
        vue = samples.read("index.vue").replace("await message.exportConfirm()", "await confirm()")
        self.assertTrue(any("handleExport" in item or "exportLoading" in item
                            for item in strip_vue("index.vue", vue)[2]))
        api = samples.read("index.ts").replace("/order/export-excel`, params", "/order/export-excel`, data")
        self.assertRegex(strip_api_ts("index.ts", api)[2][0], r"^index\.ts:\d+: ")


class TestStripExportFeatures(BundleCase):

    def write_plan(self) -> None:
        (self.workdir / "menu.plan.json").write_text(
            json.dumps(samples.MENU_PLAN, ensure_ascii=False), encoding="utf-8")

    def test_drops_files_buttons_and_is_idempotent(self) -> None:
        manifest = self.bundle(samples.single_table(), exportEnable=False)
        self.write_plan()
        output = self.quiet(strip_export_features, manifest, self.workdir)
        names = {Path(item["path"]).name for item in manifest["files"]}
        self.assertFalse({"DemoOrderImportExcelVO.java", "DemoOrderImportRespVO.java",
                          "OrderImportForm.vue"} & names)
        self.assertIn("OrderForm.vue", names)
        self.assertIn("OrderImportForm.vue: 不落盘", output)
        plan = json.loads((self.workdir / "menu.plan.json").read_text(encoding="utf-8"))
        self.assertEqual([button["permission"].rsplit(":", 1)[1] for button in plan["buttons"]],
                         ["query", "create", "update", "delete"])
        before = self.contents()
        self.quiet(strip_export_features, manifest, self.workdir)
        self.assertEqual(self.contents(), before)

    def test_missing_or_true_switch_changes_nothing(self) -> None:
        for extra in ({}, {"exportEnable": True}):
            with self.subTest(extra=extra):
                manifest = self.bundle(samples.single_table(), **extra)
                self.write_plan()
                before = self.contents()
                strip_export_features(manifest, self.workdir)
                self.assertEqual(self.contents(), before)
                self.assertEqual(len(manifest["files"]), len(samples.single_table()))

    def test_unknown_shape_stops_before_any_write(self) -> None:
        files = samples.single_table()
        path = next(name for name in files if name.endswith("index.vue"))
        files[path] = files[path].replace("await message.exportConfirm()", "await confirm()")
        manifest = self.bundle(files, exportEnable=False)
        before = self.contents()
        with self.assertRaisesRegex(BundleShapeError, r"index\.vue:\d+: "):
            strip_export_features(manifest, self.workdir)
        self.assertEqual(self.contents(), before)

    def test_missing_class_name_stops(self) -> None:
        with self.assertRaisesRegex(BundleShapeError, "className"):
            strip_export_features({"exportEnable": False, "files": []}, self.workdir)

    def test_plain_form_of_class_named_import_is_kept(self) -> None:
        path = samples.UI_ROOT + "views/demo/import/ImportForm.vue"
        manifest = self.bundle({path: "<template>\n  <Dialog />\n</template>\n"},
                               className="Import", exportEnable=False)
        self.quiet(strip_export_features, manifest, self.workdir)
        self.assertEqual([item["path"] for item in manifest["files"]], [path])


class TestPolishJava(BundleCase):

    def test_examples_only_change_inside_schema_and_on_exact_value(self) -> None:
        text = ('@Schema(description = "你说的对", example = "你说的对")\n'
                '@Schema(description = "名称(中文)", requiredMode = Schema.RequiredMode.REQUIRED,'
                ' example = "测试站")\n'
                '@Schema(description = "名称", example = "张三丰")\n'
                '@Parameter(name = "id", example = "你猜")\nString a = "张三";\n')
        self.assertEqual(neutralize_examples(text), (
            '@Schema(description = "你说的对", example = "示例备注")\n'
            '@Schema(description = "名称(中文)", requiredMode = Schema.RequiredMode.REQUIRED,'
            ' example = "示例名称")\n'
            '@Schema(description = "名称", example = "张三丰")\n'
            '@Parameter(name = "id", example = "你猜")\nString a = "张三";\n'))

    def test_controller_javadoc_is_added_once_from_tag(self) -> None:
        text = ensure_controller_javadoc(samples.read("DemoOrderController.java"))
        self.assertIn('/**\n * 订单\n */\n@Tag(name = "管理后台 - 订单")', text)
        self.assertEqual(ensure_controller_javadoc(text), text)

    def test_existing_javadoc_is_not_repeated(self) -> None:
        text = ('import a.B;\n\n/** 已有说明 */\n@Tag(name = "管理后台 - 订单")\n'
                "@RestController\npublic class DemoOrderController {\n}\n")
        self.assertEqual(ensure_controller_javadoc(text), text)

    def test_polish_reports_files_and_is_idempotent(self) -> None:
        manifest = self.bundle(samples.single_table())
        output = self.quiet(polish_java, manifest, self.workdir)
        self.assertRegex(output, r"neutral example: \S+DemoOrderRespVO\.java")
        self.assertRegex(output, r"controller javadoc: \S+DemoOrderController\.java")
        self.assertEqual(self.quiet(polish_java, manifest, self.workdir), "")


if __name__ == "__main__":
    unittest.main()
