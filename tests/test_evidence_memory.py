"""Synthetic regressions for provenance, durable recall and publication boundaries."""

import copy
import json
import subprocess
import sys
import unittest
from datetime import date, datetime
from pathlib import Path

from test_memory_workflow_scripts import temporary_directory, write_sample_project, run_script, INIT_SCRIPT, RECORD_SCRIPT
from test_init_memory_repository_security import make_directory_link, remove_directory_link

SCRIPTS = INIT_SCRIPT.parent
sys.path.insert(0, str(SCRIPTS))

from knowledge_catalog import (affected_subjects, capture_snapshot, check_sources, empty_catalog,
                               git_snapshot, query_knowledge, timestamp, validate_catalog)
from memory_io import memory_lock, read_json, safe_path, write_json
from memory_scanner import iter_files
from project_registry import recall, validate_registry
from recall_account import select_account
from record_repository_change import changed_paths, record_path, check_change_records

MANAGE = SCRIPTS / "manage_knowledge.py"
REGISTRY = SCRIPTS / "project_registry.py"


def commit_fixture(root):
    for args in [("init",), ("add", "."), ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "fixture")]:
        subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def catalog_fixture(root):
    (root / "spec.txt").write_text("Temperature uses Celsius.\n", encoding="utf-8")
    (root / "scene.md").write_text("# Ingestion\nSpecification and implementation are separate.\n", encoding="utf-8")
    payload = empty_catalog()
    source = {"id": "spec-v1", "kind": "file", "role": "spec", "scope": "current", "environment": "all", "location": {"path": "spec.txt"}, "snapshot": {}, "captured_at": timestamp()}
    source["snapshot"] = capture_snapshot(root, source, "docs")
    payload["sources"] = [source]
    payload["scenarios"] = [{"id": "ingestion", "name": "设备采集", "domain": "telemetry", "summary": "Data collection", "doc": "scene.md", "aliases": ["温度采集"], "services": [], "depends_on": [], "owner": "unassigned"}]
    payload["claims"] = [{"id": "temperature-unit", "subject": "ingestion", "statement": "Temperature is specified in Celsius.", "kind": "design", "environment": "all", "status": "verified", "data_kind": "not-applicable", "evidence": [{"source": "spec-v1", "locator": "line 1: temperature"}], "checked_at": date.today().isoformat(), "review_after": None, "supersedes": []}]
    return payload


def account_fixture():
    account = {"service": "api", "environment": "staging", "purposes": ["smoke-test"], "username": "example-reader", "permissions": "read-only", "credential_ref": "manual:fixture-reference", "status": "user-confirmed", "last_verified": None, "expires_on": None}
    return {"accounts": {"qa-reader": account}}


class EvidenceMemoryTests(unittest.TestCase):
    def test_drift_fails_without_mutating_catalog_and_reports_reverse_dependents(self):
        with temporary_directory() as root:
            payload = catalog_fixture(root)
            self.assertEqual([], validate_catalog(root, "docs", payload))
            self.assertEqual([], check_sources(root, "docs", payload))
            before = copy.deepcopy(payload)
            (root / "spec.txt").write_text("Temperature uses Kelvin.\n", encoding="utf-8")
            self.assertIn("source drift", " ".join(check_sources(root, "docs", payload)))
            self.assertEqual(before, payload)
            self.assertEqual(["ingestion"], affected_subjects(payload, {"spec-v1"}))

    def test_capture_is_idempotent_and_cannot_repin_existing_id(self):
        with temporary_directory() as root:
            (root / "spec.txt").write_text("v1", encoding="utf-8")
            args = ("capture", "--id", "spec-v1", "--kind", "file", "--role", "spec", "--environment", "all", "--path", "spec.txt")
            first = run_script(MANAGE, root, *args)
            self.assertEqual(0, first.returncode, first.stdout + first.stderr)
            path = root / "docs/knowledge/catalog.json"
            before, stamp = path.read_bytes(), path.stat().st_mtime_ns
            second = run_script(MANAGE, root, *args)
            self.assertEqual(0, second.returncode, second.stdout + second.stderr)
            self.assertEqual(stamp, path.stat().st_mtime_ns)
            (root / "spec.txt").write_text("v2", encoding="utf-8")
            third = run_script(MANAGE, root, *args)
            self.assertNotEqual(0, third.returncode)
            self.assertEqual(before, path.read_bytes())

    def test_git_snapshot_distinguishes_uncommitted_content_and_detached_head(self):
        with temporary_directory() as root:
            (root / "api.py").write_text("version = 1\n", encoding="utf-8")
            commit_fixture(root)
            first = git_snapshot(root)
            self.assertFalse(first["dirty"])
            (root / "api.py").write_text("version = 2\n", encoding="utf-8")
            second = git_snapshot(root)
            (root / "api.py").write_text("version = 3\n", encoding="utf-8")
            third = git_snapshot(root)
            self.assertEqual(first["commit"], third["commit"])
            self.assertNotEqual(second["worktree_sha256"], third["worktree_sha256"])
            subprocess.run(["git", "-C", str(root), "checkout", "--detach", "HEAD"], check=True, capture_output=True)
            self.assertEqual("detached", git_snapshot(root)["branch"])

    def test_runtime_claim_and_deployment_cannot_be_proven_by_source_checkout(self):
        with temporary_directory() as root:
            payload = catalog_fixture(root)
            payload["claims"][0].update(kind="runtime", environment="production")
            payload["services"] = [{"id": "api", "name": "API", "code_sources": [], "connections": [{"environment": "production", "binding": "prod", "deployment": {"status": "observed", "artifact": "example:1", "evidence": ["spec-v1"], "observed_at": timestamp()}}]}]
            errors = " ".join(validate_catalog(root, "docs", payload))
            self.assertIn("runtime claim lacks", errors)
            self.assertIn("observed deployment needs", errors)

    def test_not_deployed_requires_runtime_evidence_in_the_target_environment(self):
        with temporary_directory() as root:
            payload = catalog_fixture(root)
            deployment = {"status": "unknown", "artifact": None, "evidence": [], "observed_at": None}
            connection = {"environment": "production", "binding": "prod", "deployment": deployment}
            payload["services"] = [{"id": "api", "name": "API", "code_sources": [], "connections": [connection]}]
            payload["scenarios"][0]["services"] = ["api"]
            path = root / "docs/knowledge/catalog.json"
            for key, role, environment in [
                ("checkout", "code", "production"),
                ("stage-check", "runtime", "staging"),
                ("prod-check", "runtime", "production"),
            ]:
                filename = f"{key}.txt"
                (root / filename).write_text(f"{role} record for {environment}", encoding="utf-8")
                source = dict(payload["sources"][0], id=key, role=role, environment=environment, location={"path": filename})
                source["snapshot"] = capture_snapshot(root, source, "docs")
                payload["sources"].append(source)

            for status, evidence, accepted in [
                ("unknown", [], True),
                ("not-deployed", [], False),
                ("not-deployed", ["checkout"], False),
                ("not-deployed", ["stage-check"], False),
                ("not-deployed", ["checkout", "prod-check"], True),
            ]:
                with self.subTest(status=status, evidence=evidence):
                    deployment.update(status=status, evidence=evidence)
                    write_json(path, payload, root)
                    before = path.read_bytes()
                    rows, errors = query_knowledge(root, "docs", "ingestion")
                    self.assertEqual(before, path.read_bytes())
                    if accepted:
                        self.assertEqual([], errors)
                        self.assertIn(f"production deployment={status}", "\n".join(rows))
                    else:
                        self.assertIn("not-deployed", " ".join(errors))
                        self.assertIn("unknown", " ".join(errors))
                        self.assertFalse(rows)

    def test_real_simulated_unknown_claims_and_conflicts_are_not_promoted(self):
        with temporary_directory() as root:
            payload = catalog_fixture(root)
            for state in ["unknown", "inferred", "conflicted"]:
                payload["claims"][0].update(status=state, evidence=[], checked_at=None, data_kind="simulated")
                self.assertEqual([], validate_catalog(root, "docs", payload))
                self.assertEqual(state, payload["claims"][0]["status"])
            payload["claims"][0]["status"] = "verified"
            self.assertTrue(validate_catalog(root, "docs", payload))

    def test_duplicate_ids_dangling_links_and_expired_reviews_fail(self):
        with temporary_directory() as root:
            payload = catalog_fixture(root)
            payload["claims"][0]["review_after"] = "2000-01-01"
            self.assertIn("overdue", " ".join(validate_catalog(root, "docs", payload)))
            payload["scenarios"][0]["depends_on"] = ["missing"]
            self.assertIn("dangling", " ".join(validate_catalog(root, "docs", payload)))
            payload["sources"].append(copy.deepcopy(payload["sources"][0]))
            self.assertIn("duplicate", " ".join(validate_catalog(root, "docs", payload)))

    def test_chinese_query_returns_sources_and_stops_on_drift(self):
        with temporary_directory() as root:
            payload = catalog_fixture(root)
            write_json(root / "docs/knowledge/catalog.json", payload, root)
            rows, errors = query_knowledge(root, "docs", "修改温度采集接口")
            self.assertEqual([], errors)
            self.assertIn("scene.md", " ".join(rows))
            self.assertIn("spec-v1", " ".join(rows))
            (root / "spec.txt").write_text("changed", encoding="utf-8")
            self.assertTrue(query_knowledge(root, "docs", "设备采集")[1])

    def test_dependency_cycles_terminate_in_reverse_impact_scan(self):
        with temporary_directory() as root:
            payload = catalog_fixture(root)
            second = copy.deepcopy(payload["scenarios"][0])
            second.update(id="display", depends_on=["ingestion"])
            payload["scenarios"][0]["depends_on"] = ["display"]
            payload["scenarios"].append(second)
            self.assertEqual(["display", "ingestion"], affected_subjects(payload, {"spec-v1"}))

    def test_private_local_paths_and_ignored_files_never_enter_scanner(self):
        with temporary_directory() as root:
            write_sample_project(root)
            commit_fixture(root)
            (root / ".gitignore").write_text("private-notes/\n", encoding="utf-8")
            for name in [".repository-memory-local/bindings.json", ".obsidian/plugins/example/data.json", "private-notes/accounts.md", ".env.local"]:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("PRIVATE_FIXTURE_MARKER", encoding="utf-8")
            names = [str(path.relative_to(root)).replace("\\", "/") for path in iter_files(root)]
            self.assertIn("src/server.ts", names)
            self.assertFalse(any("bindings" in item or "private-notes" in item or ".obsidian" in item or ".env" in item for item in names))

    def test_private_tracked_files_are_not_made_safe_by_ignore(self):
        with temporary_directory() as root:
            local = root / ".repository-memory-local/bindings.json"
            local.parent.mkdir()
            local.write_text("{}", encoding="utf-8")
            commit_fixture(root)
            result = run_script(MANAGE, root, "init")
            self.assertNotEqual(0, result.returncode)
            self.assertIn("already tracked", result.stdout)
            self.assertFalse((root / "docs/knowledge/catalog.json").exists())

    def test_duplicate_json_keys_and_unsafe_paths_are_rejected(self):
        with temporary_directory() as root:
            path = root / "bad.json"
            path.write_text('{"id":1,"id":2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                read_json(path)
            for relative in ["../outside", "/tmp/outside", "C:/outside", "docs/../outside", "docs/file:stream"]:
                with self.assertRaises((ValueError, SystemExit)):
                    safe_path(root, relative)

    def test_literal_credential_guidance_is_rejected_before_writing(self):
        with temporary_directory() as root:
            result = run_script(INIT_SCRIPT, root, "--user-request", "Use password=SYNTHETIC_CREDENTIAL_MARKER for testing")
            self.assertNotEqual(0, result.returncode)
            self.assertFalse((root / "AGENTS.md").exists())
            self.assertNotIn("SYNTHETIC_CREDENTIAL_MARKER", result.stdout + result.stderr)

    def test_missing_explicit_request_file_is_not_silently_ignored(self):
        with temporary_directory() as root:
            result = run_script(INIT_SCRIPT, root, "--user-request-file", "missing-guidance.txt")
            self.assertNotEqual(0, result.returncode)
            self.assertFalse((root / "AGENTS.md").exists())

    def test_record_preflights_junction_before_writing_ledger(self):
        with temporary_directory() as root:
            write_sample_project(root)
            commit_fixture(root)
            self.assertEqual(0, run_script(INIT_SCRIPT, root).returncode)
            outside = root / "outside"
            link = root / "docs/changes/by-area/src.md"
            make_directory_link(link, outside)
            try:
                result = run_script(RECORD_SCRIPT, root, "--area", "src", "--summary", "unsafe-output")
                self.assertNotEqual(0, result.returncode)
                self.assertEqual([], list((root / "docs/changes").glob("20*/**/*.md")))
                self.assertEqual([], list(outside.iterdir()))
            finally:
                remove_directory_link(link)

    def test_record_names_do_not_collide_at_the_same_instant(self):
        with temporary_directory() as root:
            moment = datetime.now()
            self.assertNotEqual(record_path(root, "docs", moment, "相同摘要"), record_path(root, "docs", moment, "相同摘要"))

    def test_non_git_ledger_accepts_explicit_files_without_claiming_git_verification(self):
        with temporary_directory() as root:
            write_sample_project(root)
            result = run_script(RECORD_SCRIPT, root, "--summary", "Document source", "--path", "src/server.ts")
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            content = (root / "docs/changes/CURRENT.md").read_text(encoding="utf-8")
            self.assertIn("src/server.ts", content)
            self.assertIn('"status": "unversioned"', content)

    def test_readme_change_does_not_prove_code_change_coverage(self):
        with temporary_directory() as root:
            (root / "docs/changes").mkdir(parents=True)
            (root / "docs/changes/README.md").write_text("Updated the ledger instructions", encoding="utf-8")
            passed, _ = check_change_records(["src/api.py", "docs/changes/README.md"], "docs", root)
            self.assertFalse(passed)

    def test_changed_unicode_paths_are_exact_not_git_quoted(self):
        with temporary_directory() as root:
            write_sample_project(root)
            commit_fixture(root)
            (root / "温度 采集.py").write_text("a = 1\n", encoding="utf-8")
            self.assertIn("温度 采集.py", changed_paths(root))

    def test_lock_failure_does_not_remove_other_writer_lock(self):
        with temporary_directory() as root:
            with memory_lock(root):
                with self.assertRaises(ValueError):
                    with memory_lock(root):
                        self.fail("second writer acquired the lock")
                self.assertTrue((root / ".repository-memory.lock").exists())
            self.assertFalse((root / ".repository-memory.lock").exists())

    def test_initializer_preserves_optional_catalog_even_with_force(self):
        with temporary_directory() as root:
            write_sample_project(root)
            self.assertEqual(0, run_script(INIT_SCRIPT, root).returncode)
            payload = catalog_fixture(root)
            path = root / "docs/knowledge/catalog.json"
            write_json(path, payload, root)
            before = path.read_bytes()
            self.assertEqual(0, run_script(INIT_SCRIPT, root, "--force").returncode)
            self.assertEqual(before, path.read_bytes())

    def test_fresh_process_recalls_once_registered_context(self):
        with temporary_directory() as root:
            (root / "README.md").write_text("# Synthetic knowledge\n", encoding="utf-8")
            command = [sys.executable, "-B", str(REGISTRY), "--registry-dir", str(root / "registry")]
            registered = subprocess.run([*command, "register", "--id", "example", "--name", "示例项目", "--alias", "温控台", "--root", str(root), "--entrypoint", "README.md"], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(0, registered.returncode, registered.stderr)
            remembered = subprocess.run([*command, "recall", "--task", "检查温控台接口", "--cwd", str(root.parent)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(0, remembered.returncode, remembered.stderr)
            self.assertIn(str(root / "README.md"), remembered.stdout)

    def test_ambiguous_projects_and_account_environments_are_not_guessed(self):
        with temporary_directory() as root:
            item = {"id": "first", "name": "first", "aliases": ["shared"], "root": str(root), "entrypoint": "README.md", "code_roots": [], "updated_at": timestamp()}
            other = {**item, "id": "second", "name": "second"}
            payload = {"schema_version": 1, "projects": [item, other]}
            validate_registry(payload)
            self.assertEqual(2, len(recall(payload, "shared", root.parent)))
            self.assertEqual([], recall(payload, "firstly", root.parent))
        bindings = account_fixture()
        self.assertEqual("qa-reader", select_account(bindings, "api", "staging", "smoke-test")["id"])
        with self.assertRaises(ValueError):
            select_account(bindings, "api", "production", "smoke-test")
        bindings["accounts"]["another"] = copy.deepcopy(bindings["accounts"]["qa-reader"])
        with self.assertRaises(ValueError):
            select_account(bindings, "api", "staging", "smoke-test")

    def test_recall_account_cli_emits_one_json_object_on_success(self):
        with temporary_directory() as root:
            bindings = account_fixture()
            local_dir = root / ".repository-memory-local"
            local_dir.mkdir()
            (local_dir / "bindings.json").write_text(json.dumps(bindings), encoding="utf-8")
            script = SCRIPTS / "recall_account.py"
            recalled = run_script(script, root, "--service", "api", "--environment", "staging",
                                  "--purpose", "smoke-test")
            self.assertEqual(0, recalled.returncode, recalled.stderr)
            self.assertEqual({"id": "qa-reader", **bindings["accounts"]["qa-reader"]}, json.loads(recalled.stdout))
            self.assertIn("no authentication was attempted", recalled.stderr)

            missing = run_script(script, root, "--service", "api", "--environment", "production",
                                 "--purpose", "smoke-test")
            self.assertNotEqual(0, missing.returncode)
            self.assertEqual("", missing.stdout)
            self.assertIn("No unique usable account", missing.stderr)

    def test_account_expiry_and_password_fields_cannot_be_reused(self):
        bindings = account_fixture()
        bindings["accounts"]["qa-reader"]["expires_on"] = "2000-01-01"
        with self.assertRaises(ValueError):
            select_account(bindings, "api", "staging", "smoke-test")
        bindings = account_fixture()
        bindings["accounts"]["qa-reader"]["password"] = "SYNTHETIC_NOT_A_CREDENTIAL"
        with self.assertRaises(ValueError):
            select_account(bindings, "api", "staging", "smoke-test")


if __name__ == "__main__":
    unittest.main()
