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


class ReferenceDirectoryTest(unittest.TestCase):
    def test_existing_reference_directory_must_be_declared_readonly(self):
        original = FIXTURE.read_bytes()
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            project_file = root / "project.yaml"
            project_file.write_bytes(original)
            data = yaml.safe_load(project_file.read_text(encoding="utf-8"))
            data.get("repositories", {}).pop("reference", None)
            project_file.write_text(
                yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
                encoding="utf-8",
            )
            workspace = root / "workspace"
            (workspace / "reference").mkdir(parents=True)
            result = checker.check_text(project_file.read_text(encoding="utf-8"), str(workspace))
        self.assertEqual(FIXTURE.read_bytes(), original)
        self.assertFalse(result["ok"])
        self.assertTrue(any(item["error_code"] == "REFERENCE_INVALID" for item in result["errors"]))
