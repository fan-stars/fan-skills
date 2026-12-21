import importlib.util
import tempfile
import unittest
from pathlib import Path

import yaml

FIXTURE = (
    Path(__file__).resolve().parents[6]
    / "_demo-dir"
    / "fan-boot-mini-demo-dir"
    / ".fan-skills"
    / "f-boot"
    / "project.yaml"
)
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check-project.py"


def load_checker():
    spec = importlib.util.spec_from_file_location("check_project", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReferenceDirectoryTest(unittest.TestCase):
    def test_existing_reference_directory_must_be_declared_readonly(self):
        data = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))
        data.get("repositories", {}).pop("reference", None)
        text = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
        checker = load_checker()
        with tempfile.TemporaryDirectory() as raw:
            workspace = Path(raw)
            (workspace / "reference").mkdir()
            result = checker.check_text(text, workspace)
        self.assertFalse(result["ok"])
        self.assertTrue(any(item["error_code"] == "REFERENCE_INVALID" for item in result["errors"]))
