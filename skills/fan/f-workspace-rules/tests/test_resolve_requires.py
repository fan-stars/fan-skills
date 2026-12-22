import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SOURCE_SKILLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))

from resolve_requires import resolve_entry  # noqa: E402

CLOSURE_SKILLS = (
    "f-boot-init",
    "f-boot-core",
    "f-boot-rules",
    "f-boot-spec",
    "f-workspace-git",
    "f-workspace-rules",
    "f-project-runtime-manager",
)


def catalog_on_parents(root):
    current = Path(root).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "skills-catalog.json").is_file():
            return candidate / "skills-catalog.json"
    return None


class ResolveRequiresTest(unittest.TestCase):
    def copy_closure(self, dest, names=CLOSURE_SKILLS):
        dest = Path(dest)
        for name in names:
            skill_dir = dest / name
            skill_dir.mkdir(parents=True)
            shutil.copy(SOURCE_SKILLS / name / "SKILL.md", skill_dir / "SKILL.md")
        return dest

    def test_runtime_manager_is_known_without_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            temp_root = self.copy_closure(tmp)
            self.assertIsNone(
                catalog_on_parents(temp_root),
                "临时技能根及其父目录不能有 skills-catalog.json，否则会假通过",
            )
            self.assertFalse((temp_root / "skills-catalog.json").exists())
            result = resolve_entry("f-boot-init", temp_root)
            problem_names = [item.get("name") for item in result["problems"]]
            self.assertTrue(result["ok"], result)
            self.assertNotIn("f-project-runtime-manager", problem_names)
            self.assertIn("f-project-runtime-manager", result["resolved_skills"])

    def test_name_without_skill_md_stays_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            temp_root = self.copy_closure(tmp)
            self.assertIsNone(catalog_on_parents(temp_root))
            missing = temp_root / "f-boot-init" / "SKILL.md"
            text = missing.read_text(encoding="utf-8")
            missing.write_text(
                text.replace(
                    "  - f-project-runtime-manager\n",
                    "  - f-project-runtime-manager\n  - f-does-not-exist\n",
                ),
                encoding="utf-8",
            )
            result = resolve_entry("f-boot-init", temp_root)
            self.assertFalse(result["ok"], result)
            self.assertIn(
                {"name": "f-does-not-exist", "reason": "unknown"},
                result["problems"],
            )


if __name__ == "__main__":
    unittest.main()
