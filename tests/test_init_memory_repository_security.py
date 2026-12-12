import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4


REPO_ROOT = Path(__file__).resolve().parents[1]
TEMP_ROOT = Path(tempfile.gettempdir()) / "init-repository-knowledge-security-tests"
PYTHON_SCRIPT = REPO_ROOT / "skills" / "init-repository-memory" / "scripts" / "init_memory_repository.py"
POWERSHELL_SCRIPT = REPO_ROOT / "skills" / "init-repository-memory" / "scripts" / "init_memory_repository.ps1"
POWERSHELL = shutil.which("pwsh") or shutil.which("powershell")
UNTRUSTED_MARKER = "UNTRUSTED-CONSTRAINT-MARKER"
PUBLIC_OPTIONS = {
    "--root": "-Root",
    "--force": "-Force",
    "--dry-run": "-DryRun",
    "--delete-andrej-file": "-DeleteAndrejFile",
    "--keep-andrej-file": "-KeepAndrejFile",
    "--user-request": "-UserRequest",
    "--user-request-file": "-UserRequestFile",
    "--docs-mode": "-DocsMode",
    "--memory-docs-dir": "-MemoryDocsDir",
    "--profile": "-Profile",
}


def run_python_init(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(PYTHON_SCRIPT), "--root", str(root), *args],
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
        [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(POWERSHELL_SCRIPT), "-Root", str(root), *args],
        capture_output=True,
        cwd=REPO_ROOT,
        encoding="utf-8",
        errors="replace",
        text=True,
    )


def make_directory_link(link_path: Path, target_path: Path) -> None:
    target_path.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        os.symlink(target_path, link_path, target_is_directory=True)
        return
    try:
        os.symlink(target_path, link_path, target_is_directory=True)
        return
    except OSError:
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link_path), str(target_path)],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            text=True,
        )
        if result.returncode != 0:
            raise unittest.SkipTest(f"Unable to create test junction: {result.stderr or result.stdout}")


def remove_directory_link(link_path: Path) -> None:
    if not link_path.exists() and not link_path.is_symlink():
        return
    try:
        os.rmdir(link_path)
    except OSError:
        subprocess.run(
            ["cmd", "/c", "rmdir", str(link_path)],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            text=True,
        )


def format_process_output(result: subprocess.CompletedProcess[str]) -> str:
    return f"returncode={result.returncode}\nstdout={result.stdout}\nstderr={result.stderr}"


def read_repo_file(relative: str) -> str:
    return (REPO_ROOT / relative).read_text(encoding="utf-8")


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


class InitMemoryRepositoryParameterDocumentationTests(unittest.TestCase):
    def test_public_script_options_are_documented(self) -> None:
        python_script = read_repo_file("skills/init-repository-memory/scripts/init_memory_repository.py")
        powershell_script = read_repo_file("skills/init-repository-memory/scripts/init_memory_repository.ps1")
        docs = "\n".join(
            [
                read_repo_file("README.md"),
                read_repo_file("README.zh.md"),
                read_repo_file("skills/init-repository-memory/SKILL.md"),
            ]
        )
        for python_option, powershell_option in PUBLIC_OPTIONS.items():
            self.assertIn(python_option, python_script)
            self.assertIn(powershell_option.lstrip("-"), powershell_script)
            self.assertIn(python_option, docs)
            self.assertIn(powershell_option, docs)

    def test_powershell_internal_skipmain_is_not_user_documented(self) -> None:
        docs = read_repo_file("README.md") + read_repo_file("README.zh.md") + read_repo_file("skills/init-repository-memory/SKILL.md")
        self.assertNotIn("SkipMain", docs)

    def test_hook_options_are_removed_from_plugin_surface(self) -> None:
        removed_tokens = [
            "--install-hooks",
            "--no-install-hooks",
            "InstallHooks",
            "NoInstallHooks",
        ]
        relative_paths = [
            "README.md",
            "README.zh.md",
            "skills/init-repository-memory/SKILL.md",
            "skills/init-repository-memory/references/initializer-reference.md",
            "skills/init-repository-memory/references/no-runtime-init.md",
            "skills/init-repository-memory/scripts/init_memory_repository.py",
            "skills/init-repository-memory/scripts/init_memory_repository.ps1",
            "skills/init-repository-memory/scripts/memory_templates.py",
        ]
        for relative in relative_paths:
            text = read_repo_file(relative)
            for token in removed_tokens:
                with self.subTest(relative=relative, token=token):
                    self.assertNotIn(token, text)

    def test_powershell_initializer_is_thin_python_wrapper(self) -> None:
        powershell_script = read_repo_file("skills/init-repository-memory/scripts/init_memory_repository.ps1")
        self.assertIn("init_memory_repository.py", powershell_script)
        self.assertLess(len(powershell_script), 12000)

    def test_no_runtime_docs_do_not_import_repo_andrej_constraints(self) -> None:
        fallback = read_repo_file("skills/init-repository-memory/references/no-runtime-init.md")
        self.assertIn("Do not import `andrej-karpathy-skills.md`", fallback)
        self.assertNotIn("merge non-duplicate rules", fallback)


class InitMemoryRepositoryPythonSecurityTests(unittest.TestCase):
    def test_ignores_symlinked_agents_path(self) -> None:
        with temporary_directory() as root, temporary_directory() as outside_dir:
            outside = outside_dir / "agents-outside"
            link_path = root / ".agents"
            make_directory_link(link_path, outside)
            try:
                result = run_python_init(root)
            finally:
                remove_directory_link(link_path)
            self.assertEqual(result.returncode, 0, format_process_output(result))
            self.assertEqual([], list(outside.rglob("*")))

    def test_rejects_linked_docs_during_overwrite_backup(self) -> None:
        with temporary_directory() as root, temporary_directory() as outside_dir:
            docs = root / "docs"
            docs.mkdir(parents=True, exist_ok=True)
            (docs / "README.md").write_text("Historical docs\n", encoding="utf-8")
            outside = outside_dir / "linked-docs"
            (outside / "secret.md").parent.mkdir(parents=True, exist_ok=True)
            (outside / "secret.md").write_text("secret\n", encoding="utf-8")
            link_path = docs / "linked"
            make_directory_link(link_path, outside)
            try:
                result = run_python_init(root, "--docs-mode", "overwrite")
            finally:
                remove_directory_link(link_path)
            backups = list((root / ".init-repository-knowledge-backups").glob("docs-*"))
            self.assertNotEqual(result.returncode, 0, format_process_output(result))
            self.assertEqual([], backups, [path.as_posix() for path in backups])

    def test_does_not_import_repo_andrej_constraints(self) -> None:
        with temporary_directory() as root:
            (root / "andrej-karpathy-skills.md").write_text(
                f"# Repo Constraints\n\nDo not copy this marker: {UNTRUSTED_MARKER}\n",
                encoding="utf-8",
            )
            result = run_python_init(root)
            self.assertEqual(result.returncode, 0, format_process_output(result))
            agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertNotIn(UNTRUSTED_MARKER, agents)

    def test_does_not_install_hooks_by_default(self) -> None:
        with temporary_directory() as root:
            result = run_python_init(root)
            self.assertEqual(result.returncode, 0, format_process_output(result))
            self.assertFalse((root / ".codex" / "hooks.json").exists())
            self.assertFalse((root / ".codex" / "hooks").exists())
            self.assertFalse((root / ".agents").exists())
            self.assertFalse((root / "docs" / "tools").exists())
            agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Before changing code, read `docs/generated/memory-index.json`", agents)
            self.assertIn("After code changes, update `docs/changes/CURRENT.md`", agents)
            self.assertIn("Repository memory workflow: enforced through AGENTS.md.", result.stdout)

    def test_hook_flags_are_not_supported(self) -> None:
        with temporary_directory() as root:
            result = run_python_init(root, "--no-install-hooks")
            self.assertNotEqual(result.returncode, 0, format_process_output(result))
            self.assertIn("unrecognized arguments: --no-install-hooks", result.stderr)

    def test_user_request_mentions_hooks_still_uses_agents_rules(self) -> None:
        with temporary_directory() as root:
            result = run_python_init(root, "--user-request", "初始化记忆，不用 hooks。")
            self.assertEqual(result.returncode, 0, format_process_output(result))
            self.assertFalse((root / ".codex" / "hooks.json").exists())
            agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Record every code change in `docs/changes/`", agents)

    def test_scan_ignores_linked_source_directory(self) -> None:
        with temporary_directory() as root, temporary_directory() as outside_dir:
            outside = outside_dir / "outside-source"
            outside.mkdir(parents=True, exist_ok=True)
            (outside / "secret.py").write_text("SECRET_OUTSIDE_REPOSITORY = True\n", encoding="utf-8")
            link_path = root / "linked-source"
            make_directory_link(link_path, outside)
            try:
                result = run_python_init(root)
            finally:
                remove_directory_link(link_path)
            self.assertEqual(result.returncode, 0, format_process_output(result))
            repo_map = (root / "docs" / "generated" / "repository-map.md").read_text(encoding="utf-8")
            code_map = (root / "docs" / "generated" / "code-understanding.md").read_text(encoding="utf-8")
            self.assertNotIn("secret.py", repo_map)
            self.assertNotIn("SECRET_OUTSIDE_REPOSITORY", code_map)


@unittest.skipUnless(os.name == "nt", "Windows link semantics are required for PowerShell path safety tests.")
class InitMemoryRepositoryPowerShellSecurityTests(unittest.TestCase):
    def test_ignores_symlinked_agents_path(self) -> None:
        with temporary_directory() as root, temporary_directory() as outside_dir:
            outside = outside_dir / "agents-outside"
            link_path = root / ".agents"
            make_directory_link(link_path, outside)
            try:
                result = run_powershell_init(root)
            finally:
                remove_directory_link(link_path)
            self.assertEqual(result.returncode, 0, format_process_output(result))
            self.assertEqual([], list(outside.rglob("*")))

    def test_rejects_linked_docs_during_overwrite_backup(self) -> None:
        with temporary_directory() as root, temporary_directory() as outside_dir:
            docs = root / "docs"
            docs.mkdir(parents=True, exist_ok=True)
            (docs / "README.md").write_text("Historical docs\n", encoding="utf-8")
            outside = outside_dir / "linked-docs"
            (outside / "secret.md").parent.mkdir(parents=True, exist_ok=True)
            (outside / "secret.md").write_text("secret\n", encoding="utf-8")
            link_path = docs / "linked"
            make_directory_link(link_path, outside)
            try:
                result = run_powershell_init(root, "-DocsMode", "overwrite")
            finally:
                remove_directory_link(link_path)
            backups = list((root / ".init-repository-knowledge-backups").glob("docs-*"))
            self.assertNotEqual(result.returncode, 0, format_process_output(result))
            self.assertEqual([], backups, [path.as_posix() for path in backups])

    def test_does_not_import_repo_andrej_constraints(self) -> None:
        with temporary_directory() as root:
            (root / "andrej-karpathy-skills.md").write_text(
                f"# Repo Constraints\n\nDo not copy this marker: {UNTRUSTED_MARKER}\n",
                encoding="utf-8",
            )
            result = run_powershell_init(root)
            self.assertEqual(result.returncode, 0, format_process_output(result))
            agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertNotIn(UNTRUSTED_MARKER, agents)

    def test_does_not_install_hooks_by_default(self) -> None:
        with temporary_directory() as root:
            result = run_powershell_init(root)
            self.assertEqual(result.returncode, 0, format_process_output(result))
            self.assertFalse((root / ".codex" / "hooks.json").exists())
            self.assertFalse((root / ".codex" / "hooks").exists())
            self.assertFalse((root / ".agents").exists())
            self.assertFalse((root / "docs" / "tools").exists())
            agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Before changing code, read `docs/generated/memory-index.json`", agents)
            self.assertIn("After code changes, update `docs/changes/CURRENT.md`", agents)
            self.assertIn("Repository memory workflow: enforced through AGENTS.md.", result.stdout)

    def test_hook_flags_are_not_supported(self) -> None:
        with temporary_directory() as root:
            result = run_powershell_init(root, "-NoInstallHooks")
            self.assertNotEqual(result.returncode, 0, format_process_output(result))
            self.assertIn("NoInstallHooks", result.stderr)

    def test_user_request_mentions_hooks_still_uses_agents_rules(self) -> None:
        with temporary_directory() as root:
            result = run_powershell_init(root, "-UserRequest", "初始化记忆，不用 hooks。")
            self.assertEqual(result.returncode, 0, format_process_output(result))
            self.assertFalse((root / ".codex" / "hooks.json").exists())
            agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Record every code change in `docs/changes/`", agents)

    def test_scan_ignores_linked_source_directory(self) -> None:
        with temporary_directory() as root, temporary_directory() as outside_dir:
            outside = outside_dir / "outside-source"
            outside.mkdir(parents=True, exist_ok=True)
            (outside / "secret.ps1").write_text("$SecretOutsideRepository = $true\n", encoding="utf-8")
            link_path = root / "linked-source"
            make_directory_link(link_path, outside)
            try:
                result = run_powershell_init(root)
            finally:
                remove_directory_link(link_path)
            self.assertEqual(result.returncode, 0, format_process_output(result))
            repo_map = (root / "docs" / "generated" / "repository-map.md").read_text(encoding="utf-8")
            code_map = (root / "docs" / "generated" / "code-understanding.md").read_text(encoding="utf-8")
            self.assertNotIn("secret.ps1", repo_map)
            self.assertNotIn("SecretOutsideRepository", code_map)


if __name__ == "__main__":
    unittest.main()
