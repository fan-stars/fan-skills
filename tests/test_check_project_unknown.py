"""check-project.py 对未知字段的行为测试。

未知字段只靠字段表判断，不再读退役名单；输入文件保持字节不变。
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / ".agents/skills/f-boot-core/scripts/check-project.py"


class CheckProjectUnknownTest(unittest.TestCase):
    def test_unknown_field(self):
        text = "schemaVersion: 2\nnotAField: 1\n"
        with tempfile.TemporaryDirectory() as workspace:
            target = Path(workspace) / "project.yaml"
            target.write_text(text, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--file", str(target), "--workspace", workspace],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(target.read_bytes(), text.encode("utf-8"))
        payload = json.loads(result.stderr)
        self.assertIn("UNKNOWN_FIELD", [item["error_code"] for item in payload["errors"]])


if __name__ == "__main__":
    unittest.main()
