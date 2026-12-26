"""解压包样本：fixtures/rendered 下的文件由服务端 Velocity 模板渲染后裁剪，不是真实下载的 ZIP。"""

from pathlib import Path

RENDERED = Path(__file__).resolve().parent / "fixtures" / "rendered"
JAVA_ROOT = "yudao-module-demo/src/main/java/cn/fanstars/module/demo/"
UI_ROOT = "yudao-ui-admin-vue3/src/"

MENU_PLAN = {
    "parent": {"name": "演示", "path": "/demo", "icon": "ep:menu"},
    "menu": {"name": "订单", "path": "order", "component": "demo/order/index",
             "componentName": "DemoOrder", "type": 2, "sort": 0, "icon": "ep:document"},
    "buttons": [
        {"name": f"订单{text}", "permission": f"demo:order:{action}", "type": 3, "sort": sort}
        for sort, (text, action) in enumerate((
            ("查询", "query"), ("创建", "create"), ("更新", "update"), ("删除", "delete"),
            ("导出", "export"), ("导入", "import")), start=1)],
}


def read(name: str) -> str:
    return (RENDERED / name).read_text(encoding="utf-8")


def kind(path: str) -> str:
    """与服务端 CodegenBundleService 的归类一致。"""
    if "_手动操作" in path:
        return "manual"
    if path.endswith(".sql"):
        return "sql"
    return "frontend" if path.startswith("yudao-ui-") else "backend"


def single_table() -> dict:
    """单表 CRUD：逻辑路径 → 内容，路径用服务端写死的前缀。"""
    vo = JAVA_ROOT + "controller/admin/order/vo/"
    package = "package cn.fanstars.module.demo.controller.admin.order.vo;\n\n"
    return {
        JAVA_ROOT + "controller/admin/order/DemoOrderController.java":
            read("DemoOrderController.java"),
        vo + "DemoOrderRespVO.java": read("DemoOrderRespVO.java"),
        vo + "DemoOrderImportExcelVO.java": package + "public class DemoOrderImportExcelVO {\n}\n",
        vo + "DemoOrderImportRespVO.java": package + "public class DemoOrderImportRespVO {\n}\n",
        JAVA_ROOT + "service/order/DemoOrderService.java": read("DemoOrderService.java"),
        JAVA_ROOT + "service/order/DemoOrderServiceImpl.java": read("DemoOrderServiceImpl.java"),
        UI_ROOT + "api/demo/order/index.ts": read("index.ts"),
        UI_ROOT + "views/demo/order/index.vue": read("index.vue"),
        UI_ROOT + "views/demo/order/OrderForm.vue": "<template>\n  <Dialog />\n</template>\n",
        UI_ROOT + "views/demo/order/OrderImportForm.vue": read("OrderImportForm.vue"),
    }
