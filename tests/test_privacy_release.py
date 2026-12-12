"""Privacy regressions use generated fixtures only, never host/project data."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/init-repository-memory/scripts"
sys.path[:0] = [str(SCRIPTS), str(ROOT / "tools")]
from knowledge_catalog import empty_catalog, validate_catalog
from memory_io import reject_credential_text
from prepare_public_release import audit, export_plugin


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE)


def commit(root):
    git(root, "add", ".")
    git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "Synthetic release")


def plugin_fixture(root):
    root.mkdir()
    git(root, "init", "-q")
    manifest = root / ".codex-plugin/plugin.json"
    manifest.parent.mkdir()
    manifest.write_text(json.dumps({"name": "init-repository-knowledge", "version": "0.0.0", "skills": "./skills/"}), encoding="utf-8")
    skill = root / "skills/init-repository-memory/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("# Synthetic skill\n", encoding="utf-8")
    (root / "README.md").write_text("Synthetic public documentation.\n", encoding="utf-8")
    (root / ".gitignore").write_text(".idea/\n.agents/\n__pycache__/\n.repository-memory-local/\n", encoding="utf-8")
    commit(root)


class MemoryPrivacyTests(unittest.TestCase):
    def test_common_credentials_rejected_without_echoing(self):
        marker = "SYNTHETIC_CREDENTIAL_VALUE"
        values = [json.dumps({"password": "SYNTHETIC_CREDENTIAL_VALUE"}), "DB_PASSWORD=" + marker,
                  "密码：" + marker, "postgresql://fixture:" + marker + "@db.example.invalid/app",
                  "ghp_" + "A" * 36, "Authorization: Basic " + "A" * 24,
                  '"client_secret": "' + marker + '"']
        for value in values:
            with self.subTest(case=values.index(value)):
                with self.assertRaises(ValueError) as error:
                    reject_credential_text(value)
                self.assertNotIn(marker, str(error.exception))

    def test_credential_references_remain_usable(self):
        for value in ["password=<redacted>", "password=${TEST_PASSWORD}", "password=$TEST_PASSWORD",
                      "password=env:TEST_PASSWORD", '"api_key": "vault:project/test"', "password=***"]:
            reject_credential_text(value)

    def test_script_bodies_not_copied_or_executed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            marker = "SYNTHETIC_SCRIPT_BODY"
            (root / "package.json").write_text(json.dumps({"name": "fixture", "scripts": {"test": "runner --password=" + marker}}), encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "init_memory_repository.py"), "--root", str(root)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(0, result.returncode, result.stderr)
            docs = "\n".join(p.read_text(encoding="utf-8") for p in (root / "docs").rglob("*") if p.is_file())
            self.assertNotIn(marker, docs)
            self.assertIn("npm run test", docs)
            self.assertIn("definition: `package.json`", docs)

    def test_json_guidance_fails_before_creating_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            original = root / "docs/README.md"
            original.write_text("Keep historical documentation.", encoding="utf-8")
            request = json.dumps({"password": "SYNTHETIC_REQUEST_VALUE"})
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "init_memory_repository.py"), "--root", str(root), "--docs-mode", "overwrite", "--user-request", request], capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(0, result.returncode)
            self.assertNotIn("SYNTHETIC_REQUEST_VALUE", result.stdout + result.stderr)
            self.assertFalse((root / ".init-repository-knowledge-backups").exists())
            self.assertFalse((root / "AGENTS.md").exists())
            self.assertEqual("Keep historical documentation.", original.read_text(encoding="utf-8"))

    def test_generated_route_guard_runs_before_knowledge_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text('@app.get("/api?access_token=SYNTHETIC_ROUTE_VALUE")\ndef api(): pass\n', encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "init_memory_repository.py"), "--root", str(root)], capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(0, result.returncode)
            self.assertNotIn("SYNTHETIC_ROUTE_VALUE", result.stdout + result.stderr)
            self.assertFalse((root / "AGENTS.md").exists())
            self.assertFalse((root / "docs").exists())

    def test_catalog_rejects_literal_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload = empty_catalog()
            payload["claims"].append({"statement": '"password": "SYNTHETIC_CATALOG_VALUE"'})
            errors = validate_catalog(Path(tmp), "docs", payload)
            self.assertTrue(errors)
            self.assertIn("Credential-shaped catalog content", errors[0])
            self.assertNotIn("SYNTHETIC_CATALOG_VALUE", "\n".join(errors))

    def test_overwrite_backup_is_ignored_without_optional_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            git(root, "init", "-q")
            (root / "docs").mkdir()
            (root / "docs/README.md").write_text("Historical document.\n", encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "init_memory_repository.py"), "--root", str(root), "--docs-mode", "overwrite"], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(0, result.returncode, result.stderr)
            backup = next((root / ".init-repository-knowledge-backups").rglob("README.md"))
            self.assertTrue(git(root, "check-ignore", "--", backup.relative_to(root).as_posix()))
            self.assertEqual("Historical document.\n", backup.read_text(encoding="utf-8"))


class ReleasePrivacyTests(unittest.TestCase):
    def test_clean_export_uses_commit_and_excludes_local_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "repo"
            plugin_fixture(root)
            for name in [".idea/workspace.xml", ".agents/local.md", "__pycache__/local.pyc", ".repository-memory-local/bindings.json"]:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("SYNTHETIC_LOCAL_ONLY", encoding="utf-8")
            entry = root / "skills/init-repository-memory/SKILL.md"
            entry.write_text("Uncommitted content must not be exported.", encoding="utf-8")
            report, files = audit(root, "HEAD", True, [])
            self.assertEqual([], report["findings"])
            target = base / "release"
            export_plugin(root, target, files, report)
            inventory = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()}
            self.assertEqual({".codex-plugin/plugin.json", "skills/init-repository-memory/SKILL.md", "PUBLIC-RELEASE.json"}, inventory)
            receipt = json.loads((target / "PUBLIC-RELEASE.json").read_text(encoding="utf-8"))
            for name, sha in receipt["files"].items():
                self.assertEqual(sha, hashlib.sha256((target / name).read_bytes()).hexdigest())
            self.assertEqual("# Synthetic skill\n", (target / "skills/init-repository-memory/SKILL.md").read_text(encoding="utf-8"))
            with self.assertRaises(ValueError):
                export_plugin(root, target, files, report)

    def test_removing_secret_from_head_does_not_clean_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            plugin_fixture(root)
            doc = root / "README.md"
            token = "ghp_" + "A" * 36
            doc.write_text(token, encoding="utf-8")
            commit(root)
            doc.write_text("Clean current document.", encoding="utf-8")
            commit(root)
            current, _ = audit(root, "HEAD", False, [])
            self.assertEqual([], current["findings"])
            history, files = audit(root, "HEAD", True, [])
            self.assertTrue(any(row["category"] == "provider-token" and row["scope"] == "history" for row in history["findings"]))
            self.assertNotIn(token, json.dumps(history))
            target = Path(tmp) / "release"
            with self.assertRaises(ValueError):
                export_plugin(root, target, files, history)
            self.assertFalse(target.exists())

    def test_tracked_private_directory_is_not_protected_by_ignore(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            plugin_fixture(root)
            local = root / ".repository-memory-local/bindings.json"
            local.parent.mkdir()
            local.write_text("{}", encoding="utf-8")
            git(root, "add", "-f", ".repository-memory-local/bindings.json")
            commit(root)
            report, _ = audit(root, "HEAD", False, [])
            self.assertTrue(any(row["category"] == "private-file" for row in report["findings"]))

    def test_committed_link_is_not_exported_as_a_regular_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            plugin_fixture(root)
            blob = subprocess.check_output(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=b"../../outside.md").decode().strip()
            git(root, "update-index", "--add", "--cacheinfo", "120000," + blob + ",skills/init-repository-memory/link.md")
            git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "Synthetic link")
            report, files = audit(root, "HEAD", False, [])
            self.assertTrue(any(row["category"] == "linked-or-submodule-file" for row in report["findings"]))
            with self.assertRaises(ValueError):
                export_plugin(root, Path(tmp) / "release", files, report)

    def test_custom_terms_commit_metadata_and_binary_require_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            plugin_fixture(root)
            (root / "README.md").write_text("SYNTHETIC_PRIVATE_ORGANIZATION", encoding="utf-8")
            (root / "image.png").write_bytes(b"\x89PNG\xff\x00")
            git(root, "add", ".")
            private_email = "fixture@" + "corp.invalid"
            git(root, "-c", "user.name=Fixture", "-c", "user.email=" + private_email, "commit", "-qm", "Synthetic metadata")
            report, _ = audit(root, "HEAD", False, ["SYNTHETIC_PRIVATE_ORGANIZATION"])
            categories = {row["category"] for row in report["findings"]}
            self.assertTrue({"private-term", "email-review", "binary-needs-review"} <= categories)
            self.assertNotIn("SYNTHETIC_PRIVATE_ORGANIZATION", json.dumps(report))
            self.assertNotIn(private_email, json.dumps(report))


if __name__ == "__main__":
    unittest.main()
