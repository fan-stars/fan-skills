"""指针文件先查工作区根，再查对应子仓。"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import yaml

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check-project.py"


def load_checker():
    spec = importlib.util.spec_from_file_location("check_project", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECKER = load_checker()

MINIMAL_PROJECT = {
    "schemaVersion": 2,
    "project": {"name": "demo", "dialect": "fan"},
    "repositories": {
        "backend": {"path": "backend"},
        "frontend": {"path": "frontend"},
    },
    "java": {"basePackage": "cn.example.demo", "groupId": "cn.example"},
    "database": {"engine": "mysql", "sqlReadme": "sql/mysql/README.md"},
    "frontend": {"framework": "vue3", "catalogFile": "pnpm-workspace.yaml"},
    "git": {
        "commit": {"ancestorScope": "demo"},
        "branches": {
            "development": "master",
            "testing": "master-test",
            "feature": "feature/demo",
            "featureTest": "feature/demo-test",
            "excluded": [],
        },
        "policy": {"allow": [], "deny": []},
    },
}


def project_text():
    return yaml.safe_dump(MINIMAL_PROJECT, allow_unicode=True, sort_keys=False)


def pointer_errors(result):
    return [
        {"error_code": item["error_code"], "field": item["field"]}
        for item in result["errors"]
        if item["error_code"] == "POINTER_MISSING"
    ]


class PointerFilesTest(unittest.TestCase):
    def test_sql_readme_in_backend_passes(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            sql_readme = workspace / "backend" / "sql" / "mysql" / "README.md"
            sql_readme.parent.mkdir(parents=True)
            sql_readme.write_text("# sql\n", encoding="utf-8")
            catalog = workspace / "frontend" / "pnpm-workspace.yaml"
            catalog.parent.mkdir(parents=True)
            catalog.write_text("packages: []\n", encoding="utf-8")
            result = CHECKER.check_text(project_text(), str(workspace))
        self.assertTrue(result["ok"], result.get("errors"))
        self.assertEqual(pointer_errors(result), [])

    def test_catalog_in_frontend_passes(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            sql_readme = workspace / "backend" / "sql" / "mysql" / "README.md"
            sql_readme.parent.mkdir(parents=True)
            sql_readme.write_text("# sql\n", encoding="utf-8")
            catalog = workspace / "frontend" / "pnpm-workspace.yaml"
            catalog.parent.mkdir(parents=True)
            catalog.write_text("packages: []\n", encoding="utf-8")
            result = CHECKER.check_text(project_text(), str(workspace))
        self.assertTrue(result["ok"], result.get("errors"))
        self.assertEqual(pointer_errors(result), [])

    def test_missing_pointer_files_fail(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            (workspace / "backend").mkdir()
            (workspace / "frontend").mkdir()
            result = CHECKER.check_text(project_text(), str(workspace))
        self.assertFalse(result["ok"])
        self.assertIn(
            {"error_code": "POINTER_MISSING", "field": "database.sqlReadme"},
            pointer_errors(result),
        )
        self.assertIn(
            {"error_code": "POINTER_MISSING", "field": "frontend.catalogFile"},
            pointer_errors(result),
        )

    def test_symlink_escape_fails(self):
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            outside = Path(raw).parent / "outside-sql-readme.md"
            outside.write_text("# outside\n", encoding="utf-8")
            sql_readme = workspace / "backend" / "sql" / "mysql" / "README.md"
            sql_readme.parent.mkdir(parents=True)
            sql_readme.symlink_to(outside)
            catalog = workspace / "frontend" / "pnpm-workspace.yaml"
            catalog.parent.mkdir(parents=True)
            catalog.write_text("packages: []\n", encoding="utf-8")
            result = CHECKER.check_text(project_text(), str(workspace))
            outside.unlink()
        self.assertFalse(result["ok"])
        codes = {item["error_code"] for item in result["errors"]}
        self.assertTrue(codes & {"POINTER_MISSING", "SYMLINK_ESCAPE"})


if __name__ == "__main__":
    unittest.main()
