"""Project-local context must not be redirected by optional global navigation."""

import copy
import json
import subprocess
import sys
import unittest
from test_memory_workflow_scripts import temporary_directory, INIT_SCRIPT

sys.path.insert(0, str(INIT_SCRIPT.parent))
from project_registry import recall

REGISTRY = INIT_SCRIPT.parent / "project_registry.py"


def project(root, identity, code_roots=()):
    root.mkdir(parents=True, exist_ok=True)
    (root / "README.md").write_text("# Synthetic project\n", encoding="utf-8")
    return {"id": identity, "name": identity, "aliases": [], "root": str(root),
            "entrypoint": "README.md", "code_roots": list(map(str, code_roots)),
            "updated_at": "2026-01-01T00:00:00+00:00"}


def run_registry(directory, *args):
    return subprocess.run([sys.executable, "-B", str(REGISTRY), "--registry-dir",
                           str(directory), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")


class ProjectScopeTests(unittest.TestCase):
    def test_current_knowledge_root_wins_over_names_in_task(self):
        with temporary_directory() as root:
            first = project(root / "first", "first")
            second = project(root / "second", "second")
            payload = {"schema_version": 1, "projects": [first, second]}
            self.assertEqual([first], recall(payload, "compare second behavior", root / "first/src"))

    def test_nearest_knowledge_root_and_duplicate_identity_remain_distinct(self):
        with temporary_directory() as root:
            outer = project(root / "outer", "outer")
            inner = project(root / "outer/inner", "inner")
            payload = {"schema_version": 1, "projects": [outer, inner]}
            self.assertEqual([inner], recall(payload, "outer", root / "outer/inner/docs"))
            duplicate = {**inner, "id": "duplicate", "name": "duplicate"}
            payload["projects"].append(duplicate)
            self.assertEqual([inner, duplicate], recall(payload, "", root / "outer/inner"))

    def test_shared_code_is_not_a_business_project_selector(self):
        with temporary_directory() as root:
            shared = root / "shared-code"
            shared.mkdir()
            first = project(root / "first", "first", [shared])
            second = project(root / "second", "second", [shared])
            payload = {"schema_version": 1, "projects": [first, second]}
            for task in ("", "first", "second"):
                self.assertEqual([], recall(payload, task, shared))

    def test_unregistered_local_guidance_prevents_name_routing(self):
        with temporary_directory() as root:
            current = root / "current"
            current.mkdir()
            (current / "AGENTS.md").write_text("Use this project's docs.\n", encoding="utf-8")
            other = project(root / "other", "other")
            payload = {"schema_version": 1, "projects": [other]}
            self.assertEqual([], recall(payload, "other", current / "src"))

    def test_local_startup_does_not_read_missing_or_invalid_registry(self):
        with temporary_directory() as root:
            current = root / "current"
            current.mkdir()
            (current / "AGENTS.md").write_text("Use this project's docs.\n", encoding="utf-8")
            registry = root / "registry"
            result = run_registry(registry, "recall", "--cwd", current, "--task", "other")
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn(str(current / "AGENTS.md"), result.stdout)
            self.assertFalse(registry.exists())
            registry.mkdir()
            path = registry / "projects.json"
            path.write_text("not valid JSON", encoding="utf-8")
            before = path.read_bytes()
            result = run_registry(registry, "recall", "--cwd", current, "--task", "other")
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual(before, path.read_bytes())

    def test_git_boundary_does_not_borrow_parent_guidance_or_select_other_project(self):
        with temporary_directory() as root:
            (root / "AGENTS.md").write_text("Parent project\n", encoding="utf-8")
            current = root / "child"
            current.mkdir()
            (current / ".git").write_text("gitdir: synthetic-worktree\n", encoding="utf-8")
            registry = root / "registry"
            registry.mkdir()
            other = project(root / "other", "other")
            (registry / "projects.json").write_text(json.dumps({"schema_version": 1, "projects": [other]}), encoding="utf-8")
            result = run_registry(registry, "recall", "--cwd", current, "--task", "other")
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn(str(current), result.stdout)
            self.assertNotIn(str(root / "AGENTS.md"), result.stdout)
            self.assertNotIn(str(root / "other/README.md"), result.stdout)

    def test_explicit_project_selection_is_separate_from_text_mentions(self):
        with temporary_directory() as root:
            first = project(root / "first", "first")
            (root / "first/AGENTS.md").write_text("Current project\n", encoding="utf-8")
            second = project(root / "second", "second")
            registry = root / "registry"
            registry.mkdir()
            path = registry / "projects.json"
            path.write_text(json.dumps({"schema_version": 1, "projects": [first, second]}), encoding="utf-8")
            before = path.read_bytes()
            result = run_registry(registry, "recall", "--cwd", root / "first", "--project", "second")
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn(str(root / "second/README.md"), result.stdout)
            self.assertEqual(before, path.read_bytes())
            missing = run_registry(registry, "recall", "--cwd", root / "first", "--project", "missing")
            self.assertNotEqual(0, missing.returncode)
            self.assertNotIn(str(root / "first/README.md"), missing.stdout)

    def test_navigation_only_update_preserves_other_registrations(self):
        with temporary_directory() as root:
            first = project(root / "first", "first", [root])
            other = project(root / "other", "other", [root])
            registry = root / "registry"
            registry.mkdir()
            path = registry / "projects.json"
            path.write_text(json.dumps({"schema_version": 1, "projects": [first, other]}), encoding="utf-8")
            previous = copy.deepcopy(other)
            args = ("register", "--id", "first", "--name", "first", "--root", root / "first", "--entrypoint", "README.md", "--replace")
            result = run_registry(registry, *args)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            rows = {row["id"]: row for row in json.loads(path.read_text(encoding="utf-8"))["projects"]}
            self.assertEqual(previous, rows["other"])
            self.assertEqual([], rows["first"]["code_roots"])
            stamp = path.stat().st_mtime_ns
            self.assertEqual(0, run_registry(registry, *args).returncode)
            self.assertEqual(stamp, path.stat().st_mtime_ns)


if __name__ == "__main__":
    unittest.main()
