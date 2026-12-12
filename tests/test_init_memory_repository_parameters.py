import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4


REPO_ROOT = Path(__file__).resolve().parents[1]
TEMP_ROOT = Path(tempfile.gettempdir()) / "init-repository-knowledge-parameter-tests"
PYTHON_SCRIPT = REPO_ROOT / "skills" / "init-repository-memory" / "scripts" / "init_memory_repository.py"
POWERSHELL_SCRIPT = REPO_ROOT / "skills" / "init-repository-memory" / "scripts" / "init_memory_repository.ps1"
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


def run_python(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(PYTHON_SCRIPT), "--root", str(root), *args],
        capture_output=True,
        cwd=REPO_ROOT,
        encoding="utf-8",
        errors="replace",
        text=True,
    )


def run_powershell(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    if POWERSHELL is None:
        raise unittest.SkipTest("PowerShell is not available in this environment.")
    return subprocess.run(
        [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(POWERSHELL_SCRIPT), "-Root", str(root), *args],
        capture_output=True,
        cwd=REPO_ROOT,
        encoding="utf-8",
        errors="replace",
        text=True,
    )


def process_output(result: subprocess.CompletedProcess[str]) -> str:
    return f"returncode={result.returncode}\nstdout={result.stdout}\nstderr={result.stderr}"


class InitMemoryRepositoryParameterBehaviorTests(unittest.TestCase):
    def test_dry_run_previews_without_writing(self) -> None:
        cases = [(run_python, ("--dry-run",)), (run_powershell, ("-DryRun",))]
        for runner, args in cases:
            with self.subTest(runner=runner.__name__), temporary_directory() as root:
                result = runner(root, *args)
                self.assertEqual(result.returncode, 0, process_output(result))
                self.assertIn("Dry run: yes", result.stdout)
                self.assertFalse((root / "AGENTS.md").exists())

    def test_user_request_file_is_captured(self) -> None:
        cases = [(run_python, ("--user-request-file", "memory-goal.md")), (run_powershell, ("-UserRequestFile", "memory-goal.md"))]
        for runner, args in cases:
            with self.subTest(runner=runner.__name__), temporary_directory() as root:
                (root / "memory-goal.md").write_text("Preserve payment behavior.\n", encoding="utf-8")
                result = runner(root, *args)
                self.assertEqual(result.returncode, 0, process_output(result))
                initial_request = (root / "docs" / "product-specs" / "initial-request.md").read_text(encoding="utf-8")
                self.assertIn("Preserve payment behavior.", initial_request)

    def test_default_memory_docs_dir_stays_inside_docs_for_historical_docs(self) -> None:
        cases = [(run_python, ()), (run_powershell, ())]
        for runner, args in cases:
            with self.subTest(runner=runner.__name__), temporary_directory() as root:
                (root / "docs").mkdir()
                (root / "docs" / "README.md").write_text("Historical docs\n", encoding="utf-8")
                result = runner(root, *args)
                self.assertEqual(result.returncode, 0, process_output(result))
                self.assertEqual("Historical docs\n", (root / "docs" / "README.md").read_text(encoding="utf-8"))
                self.assertTrue((root / "docs" / "repository-memory" / "README.md").exists())
                self.assertFalse((root / "docs" / "repository-memory" / "tools").exists())
                self.assertFalse((root / "repository-memory").exists())

    def test_custom_memory_docs_dir_for_historical_docs(self) -> None:
        cases = [(run_python, ("--memory-docs-dir", "custom-memory")), (run_powershell, ("-MemoryDocsDir", "custom-memory"))]
        for runner, args in cases:
            with self.subTest(runner=runner.__name__), temporary_directory() as root:
                (root / "docs").mkdir()
                (root / "docs" / "README.md").write_text("Historical docs\n", encoding="utf-8")
                result = runner(root, *args)
                self.assertEqual(result.returncode, 0, process_output(result))
                self.assertTrue((root / "custom-memory" / "README.md").exists())
                self.assertEqual("Historical docs\n", (root / "docs" / "README.md").read_text(encoding="utf-8"))

    def test_delete_andrej_file_only_when_requested(self) -> None:
        cases = [(run_python, ("--delete-andrej-file",)), (run_powershell, ("-DeleteAndrejFile",))]
        for runner, args in cases:
            with self.subTest(runner=runner.__name__), temporary_directory() as root:
                andrej = root / "andrej-karpathy-skills.md"
                andrej.write_text("local notes\n", encoding="utf-8")
                result = runner(root, *args)
                self.assertEqual(result.returncode, 0, process_output(result))
                self.assertFalse(andrej.exists())

    def test_minimal_profile_omits_extended_reference_docs(self) -> None:
        cases = [(run_python, ("--profile", "minimal")), (run_powershell, ("-Profile", "minimal"))]
        for runner, args in cases:
            with self.subTest(runner=runner.__name__), temporary_directory() as root:
                result = runner(root, *args)
                self.assertEqual(result.returncode, 0, process_output(result))
                self.assertTrue((root / "docs" / "README.md").exists())
                self.assertTrue((root / "docs" / "product-specs" / "PRD.md").exists())
                self.assertFalse((root / "docs" / "references" / "design-system-reference-llms.txt").exists())
                self.assertFalse((root / "docs" / "FRONTEND.md").exists())


if __name__ == "__main__":
    unittest.main()
