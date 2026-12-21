"""frontends 可缺省；resolve 合成管理端且不写回 project.yaml。"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import yaml

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "project.yaml"
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check-project.py"


def load_checker():
    spec = importlib.util.spec_from_file_location("check_project", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECKER = load_checker()


def user(ident, path, **extra):
    item = {"id": ident, "role": "user", "framework": "vue3", "path": path}
    item.update(extra)
    return item


def with_frontends(items):
    original = FIXTURE.read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "project.yaml"
        target.write_bytes(original)
        data = yaml.safe_load(target.read_text(encoding="utf-8"))
        data["frontends"] = items
        target.write_text(
            yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        text = target.read_text(encoding="utf-8")
    if FIXTURE.read_bytes() != original:
        raise AssertionError("夹具被写回")
    return text


class FrontendsContractTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name).resolve()
        sql_readme = self.workspace / "backend" / "sql" / "mysql" / "README.md"
        sql_readme.parent.mkdir(parents=True)
        sql_readme.write_text("# sql\n", encoding="utf-8")
        catalog = self.workspace / "yudao-ui-admin-vue3" / "pnpm-workspace.yaml"
        catalog.parent.mkdir(parents=True)
        catalog.write_text("packages: []\n", encoding="utf-8")

    def test_absent_frontends_ok(self):
        data = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))
        data.pop("frontends", None)
        text = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
        result = CHECKER.check_text(text, str(self.workspace))
        self.assertTrue(result["ok"], result.get("errors"))

    def test_user_frontend_ok(self):
        text = with_frontends([user("shop", "shop-vue3")])
        result = CHECKER.check_text(text, str(self.workspace))
        self.assertTrue(result["ok"], result.get("errors"))
        resolved = CHECKER.resolve_text(text, "read-facts", str(self.workspace), str(self.workspace))
        self.assertTrue(resolved["ok"], resolved.get("errors"))
        shop = next(item for item in resolved["facts"]["frontends"] if item["id"] == "shop")
        self.assertEqual(shop["skill"], "f-boot-vue3")

    def test_app_and_app_mobile_ok(self):
        text = with_frontends([user("app", "app"), user("app-mobile", "app-mobile")])
        result = CHECKER.check_text(text, str(self.workspace))
        self.assertTrue(result["ok"], result.get("errors"))

    def test_nested_admin_rejected(self):
        text = with_frontends([user("extra", "yudao-ui-admin-vue3/extra")])
        result = CHECKER.check_text(text, str(self.workspace))
        self.assertFalse(result["ok"])
        self.assertIn(
            {"error_code": "PATH_OUTSIDE_ROOT", "field": "frontends[0].path"},
            [{"error_code": item["error_code"], "field": item["field"]} for item in result["errors"]],
        )

    def test_dotdot_paths_normalized(self):
        disguised = with_frontends([user("extra", "missing/../yudao-ui-admin-vue3")])
        sibling = with_frontends([user("shop", "yudao-ui-admin-vue3/../shop")])
        rejected = CHECKER.check_text(disguised, str(self.workspace))
        accepted = CHECKER.check_text(sibling, str(self.workspace))
        self.assertFalse(rejected["ok"])
        self.assertIn(
            {"error_code": "PATH_OUTSIDE_ROOT", "field": "frontends[0].path"},
            [{"error_code": item["error_code"], "field": item["field"]} for item in rejected["errors"]],
        )
        self.assertTrue(accepted["ok"], accepted.get("errors"))

    def test_role_and_skill_rejected(self):
        role_text = with_frontends([user("shop", "shop-vue3", role="admin")])
        skill_text = with_frontends([user("shop", "shop-vue3", skill="f-boot-other")])
        role = CHECKER.check_text(role_text, str(self.workspace))
        skill = CHECKER.check_text(skill_text, str(self.workspace))
        self.assertFalse(role["ok"])
        self.assertFalse(skill["ok"])
        self.assertIn(
            {"error_code": "TYPE_INVALID", "field": "frontends[0].role"},
            [{"error_code": item["error_code"], "field": item["field"]} for item in role["errors"]],
        )
        self.assertIn(
            {"error_code": "TYPE_INVALID", "field": "frontends[0].skill"},
            [{"error_code": item["error_code"], "field": item["field"]} for item in skill["errors"]],
        )

    def test_resolve_admin_not_written(self):
        before = FIXTURE.read_bytes()
        text = before.decode("utf-8")
        for operation in ("read-facts", "format", "rules-sync"):
            result = CHECKER.resolve_text(text, operation, str(self.workspace), str(self.workspace))
            self.assertTrue(result["ok"], result.get("errors"))
            first = result["facts"]["frontends"][0]
            self.assertEqual(first["id"], "admin")
            self.assertEqual(first["role"], "admin")
            self.assertEqual(first["skill"], "f-boot-vue3")
        self.assertEqual(FIXTURE.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
