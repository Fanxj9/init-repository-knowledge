import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4


REPO_ROOT = Path(__file__).resolve().parents[1]
TEMP_ROOT = Path(tempfile.gettempdir()) / "init-repository-knowledge-workflow-tests"
INIT_SCRIPT = REPO_ROOT / "skills" / "init-repository-memory" / "scripts" / "init_memory_repository.py"
PS_INIT_SCRIPT = REPO_ROOT / "skills" / "init-repository-memory" / "scripts" / "init_memory_repository.ps1"
QUERY_SCRIPT = REPO_ROOT / "skills" / "init-repository-memory" / "scripts" / "query_repository_memory.py"
RECORD_SCRIPT = REPO_ROOT / "skills" / "init-repository-memory" / "scripts" / "record_repository_change.py"
VALIDATE_SCRIPT = REPO_ROOT / "skills" / "init-repository-memory" / "scripts" / "validate_repository_memory.py"
GIT = shutil.which("git")
POWERSHELL = shutil.which("pwsh") or shutil.which("powershell")


@contextmanager
def temporary_directory() -> Path:
    TEMP_ROOT.mkdir(parents=True, exist_ok=True)
    path = TEMP_ROOT / f"case-{uuid4().hex}"
    path.mkdir(parents=True, exist_ok=False)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)
        try:
            TEMP_ROOT.rmdir()
        except OSError:
            pass


def run_script(script: Path, root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(script), "--root", str(root), *args],
        capture_output=True,
        cwd=REPO_ROOT,
        encoding="utf-8",
        errors="replace",
        text=True,
    )


def run_powershell_init(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    if POWERSHELL is None:
        raise unittest.SkipTest("PowerShell is not available in this environment.")
    return subprocess.run(
        [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(PS_INIT_SCRIPT), "-Root", str(root), *args],
        capture_output=True,
        cwd=REPO_ROOT,
        encoding="utf-8",
        errors="replace",
        text=True,
    )


def process_output(result: subprocess.CompletedProcess[str]) -> str:
    return f"returncode={result.returncode}\nstdout={result.stdout}\nstderr={result.stderr}"


def write_sample_project(root: Path) -> None:
    (root / "src").mkdir()
    (root / "tests").mkdir()
    (root / "package.json").write_text(
        '{"name":"memory-workflow-case","scripts":{"test":"node --test"}}\n',
        encoding="utf-8",
    )
    (root / "src" / "server.ts").write_text(
        "import express from 'express';\n"
        "export function buildApp() {\n"
        "  const app = express();\n"
        "  app.get('/health', (_req, res) => res.json({ ok: true }));\n"
        "  return app;\n"
        "}\n",
        encoding="utf-8",
    )
    (root / "tests" / "server.test.ts").write_text("import { buildApp } from '../src/server';\n", encoding="utf-8")


def write_source_materials_project(root: Path) -> None:
    write_sample_project(root)
    (root / "README.md").write_text("# Image2PerlerBeads\n\nPure frontend craft app.\n", encoding="utf-8")
    (root / "prdv1.md").write_text("# PRD v1\n\nHistorical product requirements.\n", encoding="utf-8")
    (root / "prdv2.md").write_text("# PRD v2\n\nCurrent product requirements.\n", encoding="utf-8")
    (root / "设计规范.bak.md").write_text("# Design v1\n\nHistorical indigo design.\n", encoding="utf-8")
    (root / "设计规范.md").write_text("# Design v2\n\nCurrent graphite design.\n", encoding="utf-8")


class RepositoryMemoryWorkflowTests(unittest.TestCase):
    def test_python_script_runner_disables_bytecode_writes(self) -> None:
        with temporary_directory() as root:
            cache_dir = REPO_ROOT / "skills" / "init-repository-memory" / "scripts" / "__pycache__"
            before = {path.name for path in cache_dir.glob("*")} if cache_dir.exists() else set()
            result = run_script(INIT_SCRIPT, root)
            after = {path.name for path in cache_dir.glob("*")} if cache_dir.exists() else set()

            self.assertEqual(result.returncode, 0, process_output(result))
            self.assertEqual(before, after)

    def test_initializer_writes_memory_index(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)

            result = run_script(INIT_SCRIPT, root)

            self.assertEqual(result.returncode, 0, process_output(result))
            index_path = root / "docs" / "generated" / "memory-index.json"
            understanding_path = root / "docs" / "generated" / "repository-understanding.md"
            self.assertTrue(index_path.exists())
            self.assertTrue(understanding_path.exists())
            self.assertFalse((root / ".agents").exists())
            self.assertFalse((root / "docs" / "tools").exists())
            payload = json.loads(index_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["generated_by"], "init-repository-knowledge")
            self.assertEqual(1, payload["schema_version"])
            server = next(record for record in payload["records"] if record["path"] == "src/server.ts")
            self.assertEqual(server["area"], "src")
            self.assertIn("api", server["roles"])
            self.assertEqual(10, server["read_priority"])
            self.assertEqual("high", server["confidence"])
            self.assertIn("API", server["reason"])
            self.assertIn("docs/generated/code-understanding.md", server["memory_docs"])
            understanding = understanding_path.read_text(encoding="utf-8")
            self.assertIn("## Project Purpose", understanding)
            self.assertIn("## Evidence Read", understanding)

    def test_initializer_writes_understanding_tasks(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)
            (root / "README.md").write_text("# Memory Workflow Case\n\nPreserve health API behavior.\n", encoding="utf-8")

            result = run_script(INIT_SCRIPT, root)

            self.assertEqual(result.returncode, 0, process_output(result))
            tasks_path = root / "docs" / "generated" / "understanding-tasks.json"
            tasks_doc = root / "docs" / "generated" / "understanding-tasks.md"
            self.assertTrue(tasks_path.exists())
            self.assertTrue(tasks_doc.exists())
            payload = json.loads(tasks_path.read_text(encoding="utf-8"))
            self.assertEqual("init-repository-knowledge", payload["generated_by"])
            self.assertEqual(1, payload["schema_version"])
            tasks = payload["tasks"]
            self.assertTrue(tasks)
            for task in tasks:
                self.assertIn("id", task)
                self.assertIn("category", task)
                self.assertIn("path", task)
                self.assertIn("reason", task)
                self.assertIn("agent_action", task)
            paths = {task["path"] for task in tasks}
            self.assertIn("README.md", paths)
            self.assertIn("package.json", paths)
            self.assertIn("src/server.ts", paths)
            self.assertIn("tests/server.test.ts", paths)
            rendered = tasks_doc.read_text(encoding="utf-8")
            self.assertIn("## Required Reading Tasks", rendered)
            self.assertIn("README.md", rendered)
            self.assertIn("src/server.ts", rendered)

    def test_initializer_moves_requested_source_materials_before_indexing(self) -> None:
        with temporary_directory() as root:
            write_source_materials_project(root)
            request = "阅读当前项目，初始化记忆仓库，其中prdv1.md和prdv2.md为对应的prd，设计规范.bak.md和设计规范.md为对应的设计风格，将他们维护进记忆仓库中，不必在外面保留"

            result = run_script(INIT_SCRIPT, root, "--user-request", request)

            self.assertEqual(result.returncode, 0, process_output(result))
            expected_paths = {
                "docs/source-materials/prd/prdv1.md",
                "docs/source-materials/prd/prdv2.md",
                "docs/source-materials/design/设计规范.bak.md",
                "docs/source-materials/design/设计规范.md",
            }
            for relative in expected_paths:
                self.assertTrue((root / relative).exists(), relative)
            for old_name in ["prdv1.md", "prdv2.md", "设计规范.bak.md", "设计规范.md"]:
                self.assertFalse((root / old_name).exists(), old_name)

            index_payload = json.loads((root / "docs" / "generated" / "memory-index.json").read_text(encoding="utf-8"))
            indexed_paths = {record["path"] for record in index_payload["records"]}
            task_payload = json.loads((root / "docs" / "generated" / "understanding-tasks.json").read_text(encoding="utf-8"))
            task_paths = {task["path"] for task in task_payload["tasks"]}
            self.assertTrue(expected_paths.issubset(indexed_paths))
            self.assertTrue(expected_paths.issubset(task_paths))
            self.assertFalse({"prdv1.md", "prdv2.md", "设计规范.bak.md", "设计规范.md"} & indexed_paths)
            self.assertFalse({"prdv1.md", "prdv2.md", "设计规范.bak.md", "设计规范.md"} & task_paths)

            query = run_script(
                QUERY_SCRIPT,
                root,
                "--task",
                "调整设计规范",
                "--path",
                "docs/source-materials/design/设计规范.md",
            )
            self.assertEqual(query.returncode, 0, process_output(query))
            self.assertIn("docs/source-materials/design/设计规范.md", query.stdout)
            self.assertIn("docs/DESIGN.md", query.stdout)

    def test_initializer_archives_initial_change_record(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)

            result = run_script(INIT_SCRIPT, root)

            self.assertEqual(result.returncode, 0, process_output(result))
            index = (root / "docs" / "changes" / "INDEX.md").read_text(encoding="utf-8")
            init_rows = [line for line in index.splitlines() if "Initialized memory repository" in line]
            self.assertEqual(1, len(init_rows), index)
            self.assertNotIn("docs/changes/CURRENT.md", init_rows[0])
            match = re.search(r"`([^`]+)`", init_rows[0])
            self.assertIsNotNone(match, init_rows[0])
            self.assertTrue((root / match.group(1)).exists(), match.group(1))

    def test_initializer_keeps_existing_agents_constraints_from_being_duplicated(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)
            (root / "AGENTS.md").write_text(
                "# AGENTS.md\n\n"
                "## 项目定位\n\n"
                "- 项目目标：保留已有项目规则。\n\n"
                "## 1. 编码前先思考\n\n"
                "- 明确假设和边界。\n\n"
                "## 2. 简单优先\n\n"
                "- 使用最小实现。\n\n"
                "## 3. 外科手术式改动\n\n"
                "- 只修改必须改的地方。\n\n"
                "## 4. 以目标驱动执行\n\n"
                "- 先定义验收方式。\n\n"
                "<!-- init-repository-knowledge:start -->\n"
                "## Repository Memory Rules\n\n"
                "- Old generated block.\n"
                "<!-- init-repository-knowledge:end -->\n",
                encoding="utf-8",
            )

            result = run_script(INIT_SCRIPT, root)

            self.assertEqual(result.returncode, 0, process_output(result))
            agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(1, agents.count("<!-- init-repository-knowledge:start -->"))
            self.assertEqual(1, agents.count("<!-- init-repository-knowledge:end -->"))
            self.assertIn("## Repository Memory Rules", agents)
            self.assertIn("## 1. 编码前先思考", agents)
            self.assertNotIn("## Code Change Constraints", agents)
            self.assertNotIn("### Think Before Coding", agents)

    def test_initializer_writes_prd_and_unversioned_branch_memory_from_user_request(self) -> None:
        with temporary_directory() as root:
            result = run_script(
                INIT_SCRIPT,
                root,
                "--user-request",
                "Build a team task planning SaaS with roles, milestones, and audit history.",
            )

            self.assertEqual(result.returncode, 0, process_output(result))
            prd = (root / "docs" / "product-specs" / "PRD.md").read_text(encoding="utf-8")
            branch_index = (root / "docs" / "branches" / "INDEX.md").read_text(encoding="utf-8")
            branch_doc = (root / "docs" / "branches" / "unversioned.md").read_text(encoding="utf-8")
            architecture = (root / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
            self.assertIn("Build a team task planning SaaS", prd)
            self.assertIn("## MVP Scope", prd)
            self.assertIn("## Agent Write-Back Format", prd)
            self.assertIn("## Agent Expansion Rule", prd)
            self.assertIn("## Agent Write-Back Format", architecture)
            self.assertIn("unversioned", branch_index)
            self.assertIn("Schema version: `1`", branch_index)
            self.assertIn("No Git branch was detected", branch_doc)
            self.assertIn("## Agent Write-Back Format", branch_doc)

    def test_initializer_defers_language_understanding_to_agent_pass(self) -> None:
        with temporary_directory() as root:
            request = "我想做一个面向独立开发者的收入分析工具，需要自动生成PRD和技术架构。"
            result = run_script(INIT_SCRIPT, root, "--user-request", request)

            self.assertEqual(result.returncode, 0, process_output(result))
            prd = (root / "docs" / "product-specs" / "PRD.md").read_text(encoding="utf-8")
            branch_index = (root / "docs" / "branches" / "INDEX.md").read_text(encoding="utf-8")
            self.assertIn(request, prd)
            self.assertIn("Agent Refinement Required", prd)
            self.assertIn("Agent Branch Analysis Required", branch_index)
            self.assertNotIn("feature/requested-work", branch_index)
            self.assertNotIn("Suggested feature branch", branch_index)

    def test_powershell_initializer_writes_memory_index(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)

            result = run_powershell_init(root)

            self.assertEqual(result.returncode, 0, process_output(result))
            index_path = root / "docs" / "generated" / "memory-index.json"
            self.assertTrue(index_path.exists())
            self.assertTrue((root / "docs" / "generated" / "repository-understanding.md").exists())
            self.assertFalse((root / ".agents").exists())
            self.assertFalse((root / "docs" / "tools").exists())
            payload = json.loads(index_path.read_text(encoding="utf-8"))
            server = next(record for record in payload["records"] if record["path"] == "src/server.ts")
            self.assertEqual(server["area"], "src")
            self.assertIn("api", server["roles"])
            self.assertEqual(10, server["read_priority"])
            self.assertEqual("high", server["confidence"])

    def test_powershell_initializer_writes_understanding_tasks(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)
            (root / "README.md").write_text("# Memory Workflow Case\n\nPreserve health API behavior.\n", encoding="utf-8")

            result = run_powershell_init(root)

            self.assertEqual(result.returncode, 0, process_output(result))
            tasks_path = root / "docs" / "generated" / "understanding-tasks.json"
            tasks_doc = root / "docs" / "generated" / "understanding-tasks.md"
            self.assertTrue(tasks_path.exists())
            self.assertTrue(tasks_doc.exists())
            payload = json.loads(tasks_path.read_text(encoding="utf-8"))
            paths = {task["path"] for task in payload["tasks"]}
            self.assertIn("README.md", paths)
            self.assertIn("package.json", paths)
            self.assertIn("src/server.ts", paths)
            self.assertIn("tests/server.test.ts", paths)

    def test_powershell_language_compatibility_signals_cover_more_ecosystems(self) -> None:
        with temporary_directory() as root:
            (root / "src").mkdir()
            (root / "Sources" / "App").mkdir(parents=True)
            (root / "lib" / "my_app_web").mkdir(parents=True)
            (root / "routes").mkdir()
            (root / "config").mkdir()
            (root / "src" / "lib.rs").write_text("pub fn calculate_total() -> i32 { 1 }\n", encoding="utf-8")
            (root / "Sources" / "App" / "main.swift").write_text("public func startServer() {}\n", encoding="utf-8")
            (root / "lib" / "main.dart").write_text("void main() { runApp(App()); }\n", encoding="utf-8")
            (root / "lib" / "my_app_web" / "router.ex").write_text(
                'scope "/", MyAppWeb do\n  get "/health", HealthController, :show\nend\n',
                encoding="utf-8",
            )
            (root / "routes" / "web.php").write_text("Route::get('/health', function () {});\n", encoding="utf-8")
            (root / "config" / "routes.rb").write_text('get "/health", to: "health#show"\n', encoding="utf-8")

            result = run_powershell_init(root)

            self.assertEqual(result.returncode, 0, process_output(result))
            code_map = (root / "docs" / "generated" / "code-understanding.md").read_text(encoding="utf-8")
            self.assertIn("Rust function `calculate_total`", code_map)
            self.assertIn("Swift function `startServer`", code_map)
            self.assertIn("Dart function `main`", code_map)
            self.assertIn("Phoenix route `GET /health`", code_map)
            self.assertIn("Laravel route `GET /health`", code_map)
            self.assertIn("Rails route `GET /health`", code_map)

    def test_powershell_command_detection_covers_more_ecosystems(self) -> None:
        with temporary_directory() as root:
            (root / "Package.swift").write_text("// swift-tools-version: 5.9\n", encoding="utf-8")
            (root / "mix.exs").write_text("defmodule Demo.MixProject do\nend\n", encoding="utf-8")
            (root / "pubspec.yaml").write_text("name: demo\n\ndependencies:\n  flutter:\n    sdk: flutter\n", encoding="utf-8")
            (root / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.20)\n", encoding="utf-8")

            result = run_powershell_init(root)

            self.assertEqual(result.returncode, 0, process_output(result))
            architecture = (root / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
            self.assertIn("swift test", architecture)
            self.assertIn("mix test", architecture)
            self.assertIn("flutter test", architecture)
            self.assertIn("cmake -S . -B build", architecture)

    def test_query_returns_related_memory_for_target_path(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)
            init = run_script(INIT_SCRIPT, root)
            self.assertEqual(init.returncode, 0, process_output(init))

            result = run_script(
                QUERY_SCRIPT,
                root,
                "--task",
                "change the health API route",
                "--path",
                "src/server.ts",
            )

            self.assertEqual(result.returncode, 0, process_output(result))
            self.assertIn("src/server.ts", result.stdout)
            self.assertIn("docs/generated/memory-index.json", result.stdout)
            self.assertIn("docs/generated/code-understanding.md", result.stdout)
            self.assertIn("docs/changes/INDEX.md", result.stdout)
            self.assertIn("priority=10", result.stdout)
            self.assertIn("confidence=high", result.stdout)

    @unittest.skipIf(GIT is None, "git is not available")
    def test_record_and_query_include_current_git_branch_memory(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)
            subprocess.run([GIT, "init"], cwd=root, check=True, capture_output=True, text=True)
            init = run_script(
                INIT_SCRIPT,
                root,
                "--user-request",
                "Build branch-specific task planning workflows.",
            )
            self.assertEqual(init.returncode, 0, process_output(init))
            subprocess.run([GIT, "add", "."], cwd=root, check=True, capture_output=True, text=True)
            subprocess.run(
                [GIT, "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "init"],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run([GIT, "checkout", "-b", "feature/ledger"], cwd=root, check=True, capture_output=True, text=True)
            (root / "src" / "server.ts").write_text("export const branchSpecific = true;\n", encoding="utf-8")

            record = run_script(
                RECORD_SCRIPT,
                root,
                "--summary",
                "Update branch workflow behavior",
                "--verification",
                "inspection",
            )
            self.assertEqual(record.returncode, 0, process_output(record))
            branch_doc = (root / "docs" / "branches" / "feature-ledger.md").read_text(encoding="utf-8")
            by_branch = (root / "docs" / "changes" / "by-branch" / "feature-ledger.md").read_text(encoding="utf-8")
            current = (root / "docs" / "changes" / "CURRENT.md").read_text(encoding="utf-8")
            self.assertIn("feature/ledger", branch_doc)
            self.assertIn("Update branch workflow behavior", branch_doc)
            self.assertIn("Update branch workflow behavior", by_branch)
            self.assertIn("## Branch", current)
            self.assertIn("feature/ledger", current)

            query = run_script(
                QUERY_SCRIPT,
                root,
                "--task",
                "change the branch workflow",
                "--path",
                "src/server.ts",
            )
            self.assertEqual(query.returncode, 0, process_output(query))
            self.assertIn("Current branch: `feature/ledger`", query.stdout)
            self.assertIn("docs/branches/feature-ledger.md", query.stdout)
            self.assertIn("Update branch workflow behavior", query.stdout)
            read_order = query.stdout.split("## Read Order", 1)[1]
            self.assertLess(read_order.index("docs/branches/feature-ledger.md"), read_order.index("docs/changes/INDEX.md"))
            self.assertLess(read_order.index("docs/changes/INDEX.md"), read_order.index("docs/changes/by-area/src.md"))

    def test_validation_script_checks_understanding_quality(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)
            init = run_script(INIT_SCRIPT, root)
            self.assertEqual(init.returncode, 0, process_output(init))

            result = run_script(
                VALIDATE_SCRIPT,
                root,
            )

            self.assertEqual(result.returncode, 0, process_output(result))
            self.assertIn("Repository memory validation passed", result.stdout)

    def test_validation_rejects_understanding_without_file_evidence(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)
            init = run_script(INIT_SCRIPT, root)
            self.assertEqual(init.returncode, 0, process_output(init))
            understanding = root / "docs" / "generated" / "repository-understanding.md"
            understanding.write_text(
                "# Repository Understanding\n\n"
                "Generated by init-repository-knowledge.\n\n"
                "## Project Purpose\n\n- Project purpose was summarized.\n\n"
                "## Evidence Read\n\n- Evidence was read.\n\n"
                "## Key Entrypoints\n\n- Entry was read.\n\n"
                "## Commands\n\n- Command was read.\n\n"
                "## Source Boundaries\n\n- Boundary was read.\n\n"
                "## Risk and Unknowns\n\n- None.\n\n"
                "## Agent Review Rule\n\nReplace generated guesses with facts.\n",
                encoding="utf-8",
            )

            result = run_script(VALIDATE_SCRIPT, root)

            self.assertNotEqual(result.returncode, 0, process_output(result))
            self.assertIn("Repository understanding evidence has no file references", result.stdout)

    def test_validation_rejects_missing_index_and_task_paths(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)
            init = run_script(INIT_SCRIPT, root)
            self.assertEqual(init.returncode, 0, process_output(init))
            index_path = root / "docs" / "generated" / "memory-index.json"
            index_payload = json.loads(index_path.read_text(encoding="utf-8"))
            index_payload["records"][0]["path"] = "missing-source.md"
            index_path.write_text(json.dumps(index_payload, indent=2), encoding="utf-8")
            tasks_path = root / "docs" / "generated" / "understanding-tasks.json"
            task_payload = json.loads(tasks_path.read_text(encoding="utf-8"))
            task_payload["tasks"][0]["path"] = "missing-task.md"
            tasks_path.write_text(json.dumps(task_payload, indent=2), encoding="utf-8")

            result = run_script(VALIDATE_SCRIPT, root)

            self.assertNotEqual(result.returncode, 0, process_output(result))
            self.assertIn("Memory index path does not exist: missing-source.md", result.stdout)
            self.assertIn("Understanding task path does not exist: missing-task.md", result.stdout)

    @unittest.skipIf(GIT is None, "git is not available")
    def test_record_change_does_not_duplicate_existing_branch_profile_row(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)
            subprocess.run([GIT, "init"], cwd=root, check=True, capture_output=True, text=True)
            init = run_script(INIT_SCRIPT, root)
            self.assertEqual(init.returncode, 0, process_output(init))
            subprocess.run([GIT, "add", "."], cwd=root, check=True, capture_output=True, text=True)
            subprocess.run(
                [GIT, "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "init"],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            )
            branch = subprocess.run(
                [GIT, "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=root,
                check=True,
                capture_output=True,
                encoding="utf-8",
                text=True,
            ).stdout.strip()
            (root / "src" / "server.ts").write_text("export const sameBranch = true;\n", encoding="utf-8")

            record = run_script(
                RECORD_SCRIPT,
                root,
                "--summary",
                "Update same branch behavior",
                "--verification",
                "inspection",
            )

            self.assertEqual(record.returncode, 0, process_output(record))
            branch_index = (root / "docs" / "branches" / "INDEX.md").read_text(encoding="utf-8")
            rows = [line for line in branch_index.splitlines() if line.startswith(f"| {branch} |")]
            self.assertEqual(1, len(rows), branch_index)

    def test_language_compatibility_signals_cover_more_ecosystems(self) -> None:
        with temporary_directory() as root:
            (root / "src").mkdir()
            (root / "Sources" / "App").mkdir(parents=True)
            (root / "lib" / "my_app_web").mkdir(parents=True)
            (root / "routes").mkdir()
            (root / "config").mkdir()
            (root / "src" / "lib.rs").write_text("pub fn calculate_total() -> i32 { 1 }\n", encoding="utf-8")
            (root / "Sources" / "App" / "main.swift").write_text("public func startServer() {}\n", encoding="utf-8")
            (root / "lib" / "main.dart").write_text("void main() { runApp(App()); }\n", encoding="utf-8")
            (root / "lib" / "my_app_web" / "router.ex").write_text(
                'scope "/", MyAppWeb do\n  get "/health", HealthController, :show\nend\n',
                encoding="utf-8",
            )
            (root / "routes" / "web.php").write_text("Route::get('/health', function () {});\n", encoding="utf-8")
            (root / "config" / "routes.rb").write_text('get "/health", to: "health#show"\n', encoding="utf-8")

            result = run_script(INIT_SCRIPT, root)

            self.assertEqual(result.returncode, 0, process_output(result))
            code_map = (root / "docs" / "generated" / "code-understanding.md").read_text(encoding="utf-8")
            self.assertIn("Rust function `calculate_total`", code_map)
            self.assertIn("Swift function `startServer`", code_map)
            self.assertIn("Dart function `main`", code_map)
            self.assertIn("Phoenix route `GET /health`", code_map)
            self.assertIn("Laravel route `GET /health`", code_map)
            self.assertIn("Rails route `GET /health`", code_map)

    def test_command_detection_covers_more_ecosystems(self) -> None:
        with temporary_directory() as root:
            (root / "Package.swift").write_text("// swift-tools-version: 5.9\n", encoding="utf-8")
            (root / "mix.exs").write_text("defmodule Demo.MixProject do\nend\n", encoding="utf-8")
            (root / "pubspec.yaml").write_text("name: demo\n\ndependencies:\n  flutter:\n    sdk: flutter\n", encoding="utf-8")
            (root / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.20)\n", encoding="utf-8")

            result = run_script(INIT_SCRIPT, root)

            self.assertEqual(result.returncode, 0, process_output(result))
            architecture = (root / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
            self.assertIn("swift test", architecture)
            self.assertIn("mix test", architecture)
            self.assertIn("flutter test", architecture)
            self.assertIn("cmake -S . -B build", architecture)

    def test_python_scripts_parse_with_python_39_grammar(self) -> None:
        for script in (REPO_ROOT / "skills" / "init-repository-memory" / "scripts").glob("*.py"):
            with self.subTest(script=script.name):
                ast.parse(script.read_text(encoding="utf-8"), filename=str(script), feature_version=(3, 9))

    def test_python_scripts_avoid_python_310_union_syntax(self) -> None:
        for script in (REPO_ROOT / "skills" / "init-repository-memory" / "scripts").glob("*.py"):
            with self.subTest(script=script.name):
                self.assertNotIn(" | None", script.read_text(encoding="utf-8"))

    def test_initializer_uses_agents_rules_instead_of_hooks(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)

            result = run_script(INIT_SCRIPT, root)

            self.assertEqual(result.returncode, 0, process_output(result))
            self.assertFalse((root / ".codex" / "hooks.json").exists())
            self.assertFalse((root / ".codex" / "hooks").exists())
            self.assertFalse((root / ".agents").exists())
            agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("## Repository Memory Maintenance Workflow", agents)
            self.assertNotIn(".agents", agents)
            self.assertIn("Before changing code, read `docs/generated/memory-index.json`", agents)
            self.assertIn("Before changing code, check `docs/changes/INDEX.md`", agents)
            self.assertIn("Record every code change in `docs/changes/`", agents)
            self.assertIn("After code changes, update `docs/changes/CURRENT.md`", agents)
            self.assertIn("Repository memory workflow: enforced through AGENTS.md.", result.stdout)

    @unittest.skipIf(GIT is None, "git is not available")
    def test_record_script_writes_change_record_and_indexes(self) -> None:
        with temporary_directory() as root:
            write_sample_project(root)
            subprocess.run([GIT, "init"], cwd=root, check=True, capture_output=True, text=True)
            init = run_script(INIT_SCRIPT, root)
            self.assertEqual(init.returncode, 0, process_output(init))
            subprocess.run([GIT, "add", "."], cwd=root, check=True, capture_output=True, text=True)
            subprocess.run(
                [GIT, "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "init"],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            )
            (root / "src" / "server.ts").write_text(
                "export function buildApp() {\n"
                "  return { route: '/status' };\n"
                "}\n",
                encoding="utf-8",
            )

            result = run_script(
                RECORD_SCRIPT,
                root,
                "--summary",
                "Update health route behavior",
                "--verification",
                "python -B -m unittest discover -s tests",
            )

            self.assertEqual(result.returncode, 0, process_output(result))
            current = (root / "docs" / "changes" / "CURRENT.md").read_text(encoding="utf-8")
            index = (root / "docs" / "changes" / "INDEX.md").read_text(encoding="utf-8")
            by_area = (root / "docs" / "changes" / "by-area" / "src.md").read_text(encoding="utf-8")
            self.assertIn("Update health route behavior", current)
            self.assertIn("src/server.ts", current)
            self.assertIn("Update health route behavior", index)
            self.assertIn("Update health route behavior", by_area)
            records = list((root / "docs" / "changes").glob("20*/**/*.md"))
            self.assertTrue(records)


if __name__ == "__main__":
    unittest.main()
