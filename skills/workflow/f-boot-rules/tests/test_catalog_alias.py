import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_catalog_release.py"


def load_module():
    spec = importlib.util.spec_from_file_location("check_catalog_release", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def skill_text(name, requires):
    lines = ["---", f"name: {name}"]
    if requires:
        lines.append("requires:")
        lines.extend(f"  - {item}" for item in requires)
    lines.extend(["---", f"# {name}", ""])
    return "\n".join(lines)


def write_library(library: Path, canonical: dict) -> None:
    catalog = {"categories": {}, "skills": {}}
    for name, expected in canonical.items():
        text = skill_text(name, expected["requires"])
        source = library / ".agents" / "skills" / name / "SKILL.md"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(text, encoding="utf-8")
        catalog["skills"][name] = {"categories": list(expected["categories"])}
        for category in expected["categories"]:
            catalog["categories"].setdefault(category, {"title": category})
            derived = library / "skills" / category / name / "SKILL.md"
            derived.parent.mkdir(parents=True, exist_ok=True)
            derived.write_text(text, encoding="utf-8")
    (library / "skills-catalog.json").write_text(json.dumps(catalog), encoding="utf-8")


class CatalogAliasTest(unittest.TestCase):
    def test_alias_gate(self):
        module = load_module()
        self.assertEqual(len(module.CANONICAL), 11)
        self.assertEqual(
            module.CANONICAL["f-boot-frontend-init"],
            {"categories": ("fan", "workflow"), "requires": ("f-boot-core",)},
        )
        with tempfile.TemporaryDirectory() as directory:
            library = Path(directory)
            write_library(library, module.CANONICAL)
            sources = list((library / ".agents" / "skills").glob("*/SKILL.md"))
            self.assertEqual(len(sources), 11)
            roster = library / "roster.json"
            roster.write_text('{"skills": {}}\n', encoding="utf-8")
            projects = {}
            verified = module.check_release(
                library,
                roster,
                [{"alias": "beta", "state": "verified"}],
                projects,
                alias="beta",
            )
            self.assertEqual(verified["verificationScope"]["machineAliases"], ["beta"])
            self.assertTrue(verified["ok"])
            other = module.check_release(
                library,
                roster,
                [
                    {"alias": "beta", "state": "blocked"},
                    {"alias": "other", "state": "verified"},
                ],
                projects,
                alias="beta",
            )
            self.assertNotEqual(other["stages"]["beta"]["state"], "verified")
            self.assertTrue(other["ok"])
            machines = library / "machines.yaml"
            projects_path = library / "projects.yaml"
            machines.write_text(
                "- alias: beta\n  state: blocked\n- alias: other\n  state: verified\n",
                encoding="utf-8",
            )
            projects_path.write_text("{}\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                code = module.main(
                    [
                        "--library",
                        str(library),
                        "--roster",
                        str(roster),
                        "--machines",
                        str(machines),
                        "--projects",
                        str(projects_path),
                        "--alias",
                        "beta",
                    ]
                )
            self.assertEqual(code, 0)

    def test_help_has_alias(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("--alias", source)
        self.assertIn("当前机器", source)
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--alias", proc.stdout)
        module = load_module()
        with self.assertRaises(SystemExit) as raised:
            module.main(
                ["--library", "x", "--roster", "y", "--machines", "z", "--projects", "p"]
            )
        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
