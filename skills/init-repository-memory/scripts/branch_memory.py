"""Git branch helpers for repository memory workflows."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path


UNVERSIONED_BRANCH = "unversioned"


def git_output(root: Path, *args: str) -> str:
    if not shutil.which("git"):
        return ""
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def is_git_repository(root: Path) -> bool:
    return git_output(root, "rev-parse", "--is-inside-work-tree").lower() == "true"


def current_branch(root: Path) -> str:
    branch = git_output(root, "rev-parse", "--abbrev-ref", "HEAD")
    if not branch:
        return UNVERSIONED_BRANCH
    if branch == "HEAD":
        short = git_output(root, "rev-parse", "--short", "HEAD")
        return f"detached-{short}" if short else UNVERSIONED_BRANCH
    return branch


def known_branches(root: Path) -> list[str]:
    output = git_output(root, "branch", "--format=%(refname:short)")
    branches = [line.strip() for line in output.splitlines() if line.strip()]
    current = current_branch(root)
    if current not in branches:
        branches.append(current)
    return sorted(set(branches))


def branch_slug(branch: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", branch.strip()).strip("-").lower()
    return slug or UNVERSIONED_BRANCH


def branch_doc_relative(docs_dir: str, branch: str) -> str:
    return f"{docs_dir}/branches/{branch_slug(branch)}.md"


def branch_change_relative(docs_dir: str, branch: str) -> str:
    return f"{docs_dir}/changes/by-branch/{branch_slug(branch)}.md"
