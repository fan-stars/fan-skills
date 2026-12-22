import contextlib
import importlib.util
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "write_templates.py"
TEMPLATES = ROOT.parent / "f-workspace-rules" / "references"


def load_module():
    spec = importlib.util.spec_from_file_location("write_templates", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_main(module, args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main(args)
    return code, out.getvalue(), err.getvalue()


def add_workspace_marker(workspace):
    marker = workspace / ".fan-skills" / "f-boot" / "project.yaml"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("project:\n  name: demo\n", encoding="utf-8")


class WriteTemplatesTest(unittest.TestCase):
    def test_writes_missing_templates_only_and_matches_bytes(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            ws = Path(raw)
            code, _out, _err = run_main(module, ["--workspace", str(ws)])
            self.assertEqual(code, 0)
            self.assertEqual(
                (ws / "AGENTS.md").read_bytes(),
                (TEMPLATES / "AGENTS.md").read_bytes(),
            )
            self.assertEqual(
                (ws / "openspec" / "config.yaml").read_bytes(),
                (TEMPLATES / "openspec.yaml").read_bytes(),
            )

    def test_does_not_overwrite_existing_file(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            ws = Path(raw)
            (ws / "AGENTS.md").write_bytes(b"custom agents\n")
            code, _out, _err = run_main(module, ["--workspace", str(ws)])
            self.assertEqual(code, 0)
            self.assertEqual((ws / "AGENTS.md").read_bytes(), b"custom agents\n")
            self.assertEqual(
                (ws / "openspec" / "config.yaml").read_bytes(),
                (TEMPLATES / "openspec.yaml").read_bytes(),
            )

    def test_missing_templates_dir_exits_2(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            code, _out, _err = run_main(
                module,
                ["--workspace", str(root), "--templates-dir", str(root / "missing")],
            )
            self.assertEqual(code, 2)
            self.assertFalse((root / "AGENTS.md").exists())

    def test_nested_repo_resolves_to_outer_workspace(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            ancestor = Path(raw) / "ancestor"
            ancestor.mkdir()
            subprocess.check_call(["git", "init", "-q", str(ancestor)])
            ws = ancestor / "project"
            ws.mkdir()
            add_workspace_marker(ws)
            child = ws / "child"
            child.mkdir()
            subprocess.check_call(["git", "init", "-q", str(child)])
            code, _out, _err = run_main(module, ["--workspace", str(child)])
            self.assertEqual(code, 0)
            self.assertTrue((ws / "AGENTS.md").is_file())
            self.assertTrue((ws / "openspec" / "config.yaml").is_file())
            self.assertFalse((child / "AGENTS.md").exists())
            self.assertFalse((ancestor / "AGENTS.md").exists())

    def test_reference_path_resolves_to_workspace(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            ancestor = Path(raw) / "ancestor"
            ancestor.mkdir()
            subprocess.check_call(["git", "init", "-q", str(ancestor)])
            ws = ancestor / "project"
            ws.mkdir()
            add_workspace_marker(ws)
            legacy = ws / "reference" / "legacy"
            legacy.mkdir(parents=True)
            code, _out, _err = run_main(module, ["--workspace", str(legacy)])
            self.assertEqual(code, 0)
            self.assertTrue((ws / "AGENTS.md").is_file())
            self.assertTrue((ws / "openspec" / "config.yaml").is_file())
            self.assertFalse((legacy / "AGENTS.md").exists())
            self.assertFalse((ws / "reference" / "AGENTS.md").exists())

    def test_workspace_inside_ancestor_repo_resolves_from_subdir(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            ancestor = Path(raw) / "ancestor"
            ancestor.mkdir()
            subprocess.check_call(["git", "init", "-q", str(ancestor)])
            ws = ancestor / "project"
            ws.mkdir()
            add_workspace_marker(ws)
            start = ws / "sub"
            start.mkdir()
            code, _out, _err = run_main(module, ["--workspace", str(start)])
            self.assertEqual(code, 0)
            self.assertTrue((ws / "AGENTS.md").is_file())
            self.assertFalse((start / "AGENTS.md").exists())
            self.assertFalse((ancestor / "AGENTS.md").exists())

    def test_workspace_leaf_with_empty_git_dir_resolves_to_leaf(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            ancestor = Path(raw) / "ancestor"
            ancestor.mkdir()
            subprocess.check_call(["git", "init", "-q", str(ancestor)])
            ws = ancestor / "project"
            ws.mkdir()
            (ws / ".git").mkdir()
            add_workspace_marker(ws)
            code, _out, err = run_main(module, ["--workspace", str(ws)])
            self.assertEqual(code, 0, err)
            self.assertTrue((ws / "AGENTS.md").is_file())
            self.assertTrue((ws / "openspec" / "config.yaml").is_file())
            self.assertFalse((ancestor / "AGENTS.md").exists())
            self.assertFalse((ancestor / "openspec" / "config.yaml").exists())

    def test_symlinked_openspec_directory_fails_without_writing_outside(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ws = root / "ws"
            ws.mkdir()
            add_workspace_marker(ws)
            outside = root / "outside"
            outside.mkdir()
            (ws / "openspec").symlink_to(outside, target_is_directory=True)
            code, out, err = run_main(module, ["--workspace", str(ws)])
            self.assertNotEqual(code, 0)
            self.assertEqual(out, "")
            self.assertIn("openspec", err)
            self.assertIn("符号链接", err)
            self.assertTrue((ws / "openspec").is_symlink())
            self.assertFalse((ws / "AGENTS.md").exists())
            self.assertFalse((outside / "config.yaml").exists())

    def test_symlinked_workspace_path_writes_into_real_workspace(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ws = root / "ws"
            ws.mkdir()
            add_workspace_marker(ws)
            link = root / "ws-link"
            link.symlink_to(ws, target_is_directory=True)
            code, _out, err = run_main(module, ["--workspace", str(link)])
            self.assertEqual(code, 0, err)
            self.assertTrue((ws / "AGENTS.md").is_file())
            self.assertTrue((ws / "openspec" / "config.yaml").is_file())
            self.assertFalse((root / "AGENTS.md").exists())

    def test_non_regular_existing_targets_fail_without_writing(self):
        module = load_module()
        for rel in ("AGENTS.md", "openspec/config.yaml"):
            with self.subTest(rel=rel):
                with tempfile.TemporaryDirectory() as raw:
                    ws = Path(raw)
                    target = ws / rel
                    target.mkdir(parents=True)
                    code, out, err = run_main(module, ["--workspace", str(ws)])
                    self.assertNotEqual(code, 0)
                    self.assertEqual(out, "")
                    self.assertIn(rel, err)
                    self.assertIn("不是普通文件", err)
                    self.assertTrue(target.is_dir())
                    if rel != "AGENTS.md":
                        self.assertFalse((ws / "AGENTS.md").exists())

    def test_symlink_existing_target_fails_without_touching_target(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ws = root / "ws"
            ws.mkdir()
            outside = root / "outside.txt"
            outside.write_text("custom\n", encoding="utf-8")
            link = ws / "AGENTS.md"
            link.symlink_to(outside)
            code, out, err = run_main(module, ["--workspace", str(ws)])
            self.assertNotEqual(code, 0)
            self.assertEqual(out, "")
            self.assertIn("AGENTS.md", err)
            self.assertTrue(link.is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), "custom\n")
            self.assertFalse((ws / "openspec" / "config.yaml").exists())

    def test_mismatch_rolls_back_new_files_only(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            ws = Path(raw)
            (ws / "openspec").mkdir()
            (ws / "openspec" / "config.yaml").write_bytes(b"custom config\n")
            target = ws / "AGENTS.md"
            original = Path.read_bytes

            def fake_read_bytes(path):
                data = original(path)
                if path.resolve() == target.resolve():
                    return b"tampered"
                return data

            with mock.patch.object(Path, "read_bytes", fake_read_bytes):
                code, _out, _err = run_main(module, ["--workspace", str(ws)])
            self.assertNotEqual(code, 0)
            self.assertFalse(target.exists())
            self.assertEqual(
                (ws / "openspec" / "config.yaml").read_bytes(),
                b"custom config\n",
            )

    def test_mismatch_rolls_back_new_empty_openspec_directory(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as raw:
            ws = Path(raw)
            target = ws / "openspec" / "config.yaml"
            original = Path.read_bytes

            def fake_read_bytes(path):
                data = original(path)
                if path.resolve() == target.resolve():
                    return b"tampered"
                return data

            with mock.patch.object(Path, "read_bytes", fake_read_bytes):
                code, _out, _err = run_main(module, ["--workspace", str(ws)])
            self.assertNotEqual(code, 0)
            self.assertFalse((ws / "AGENTS.md").exists())
            self.assertFalse(target.exists())
            self.assertFalse((ws / "openspec").exists())


if __name__ == "__main__":
    unittest.main()
