#!/usr/bin/env python3
"""Validate generated repository memory quality gates."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from memory_io import configure_stdio, detect_docs_dir, safe_path

from knowledge_catalog import load_catalog, validate_catalog, check_sources
from memory_schema import SCHEMA_VERSION
from memory_scanner import GENERATED_MARKER, read_text


REQUIRED_UNDERSTANDING_SECTIONS = [
    "## Project Purpose",
    "## Evidence Read",
    "## Key Entrypoints",
    "## Commands",
    "## Source Boundaries",
    "## Risk and Unknowns",
    "## Agent Review Rule",
]

PLACEHOLDER_PHRASES = [
    "Add design-system reference text",
    "Summarize product design",
    "Capture user goals",
    "Track quality by domain",
    "Record failure modes",
    "Record trust boundaries",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Target repository root.")
    parser.add_argument("--docs-dir", default="", help="Memory docs directory. Auto-detected when omitted.")
    parser.add_argument("--check-sources", action="store_true", help="Also verify current source snapshots; missing local bindings fail.")
    return parser.parse_args()


def required_files(docs_dir: str) -> list[str]:
    return [
        "AGENTS.md",
        f"{docs_dir}/README.md",
        f"{docs_dir}/ARCHITECTURE.md",
        f"{docs_dir}/generated/repository-understanding.md",
        f"{docs_dir}/generated/understanding-tasks.md",
        f"{docs_dir}/generated/understanding-tasks.json",
        f"{docs_dir}/generated/code-understanding.md",
        f"{docs_dir}/generated/memory-index.json",
        f"{docs_dir}/branches/INDEX.md",
        f"{docs_dir}/changes/INDEX.md",
        f"{docs_dir}/changes/by-branch/README.md",
        f"{docs_dir}/product-specs/PRD.md",
        f"{docs_dir}/product-specs/initial-request.md",
    ]


def validate(root: Path, docs_dir: str) -> list[str]:
    errors: list[str] = []
    for relative in required_files(docs_dir):
        if not (root / relative).exists():
            errors.append(f"Missing required memory file: {relative}")
    errors.extend(validate_understanding(root / docs_dir / "generated" / "repository-understanding.md"))
    errors.extend(validate_understanding_tasks(root, root / docs_dir / "generated" / "understanding-tasks.json"))
    errors.extend(validate_memory_index(root, root / docs_dir / "generated" / "memory-index.json"))
    errors.extend(validate_branch_memory(root / docs_dir / "branches"))
    errors.extend(validate_placeholder_density(root, docs_dir))
    try:
        catalog = load_catalog(root, docs_dir)
        if catalog is not None:
            errors.extend(validate_catalog(root, docs_dir, catalog))
    except (OSError, ValueError):
        errors.append("Knowledge catalog is invalid or unreadable.")
    return errors


def validate_understanding(path: Path) -> list[str]:
    text = read_text(path, None)
    if not text:
        return [f"Missing repository understanding content: {path.as_posix()}"]
    errors = [f"Repository understanding missing section: {section}" for section in REQUIRED_UNDERSTANDING_SECTIONS if section not in text]
    evidence = section_body(text, "## Evidence Read")
    if "`" not in evidence:
        errors.append("Repository understanding evidence has no file references.")
    return errors


def section_body(text: str, heading: str) -> str:
    if heading not in text:
        return ""
    body = text.split(heading, 1)[1]
    marker = "\n## "
    if marker in body:
        body = body.split(marker, 1)[0]
    return body


def validate_understanding_tasks(root: Path, path: Path) -> list[str]:
    try:
        payload = json.loads(read_text(path, None))
    except json.JSONDecodeError:
        return [f"Invalid understanding tasks JSON: {path.as_posix()}"]
    tasks = payload.get("tasks", [])
    if not tasks:
        return ["Understanding tasks JSON has no tasks."]
    errors = []
    if payload.get("schema_version") != SCHEMA_VERSION:
        errors.append("Understanding tasks JSON has an unsupported schema_version.")
    for task in tasks:
        for key in ["id", "category", "path", "reason", "agent_action"]:
            if key not in task or not str(task.get(key, "")).strip():
                errors.append(f"Understanding task missing `{key}`: {task.get('id', '[unknown]')}")
        relative = str(task.get("path", "")).strip()
        if relative and not repo_relative_path_exists(root, relative):
            errors.append(f"Understanding task path does not exist: {relative}")
    return errors


def validate_memory_index(root: Path, path: Path) -> list[str]:
    try:
        payload = json.loads(read_text(path, None))
    except json.JSONDecodeError:
        return [f"Invalid memory index JSON: {path.as_posix()}"]
    errors = []
    if payload.get("schema_version") != SCHEMA_VERSION:
        errors.append("Memory index has an unsupported schema_version.")
    records = payload.get("records", [])
    if not records:
        errors.append("Memory index has no file records.")
    for record in records:
        for key in ["path", "area", "roles", "memory_docs", "read_priority", "confidence", "reason"]:
            if key not in record:
                errors.append(f"Memory index record missing `{key}`: {record.get('path', '[unknown]')}")
        relative = str(record.get("path", "")).strip()
        if relative and not repo_relative_path_exists(root, relative):
            errors.append(f"Memory index path does not exist: {relative}")
    for area in payload.get("areas", []):
        for relative in area.get("paths", []):
            if str(relative).strip() and not repo_relative_path_exists(root, str(relative)):
                errors.append(f"Memory index path does not exist: {relative}")
    return errors


def repo_relative_path_exists(root: Path, relative: str) -> bool:
    try:
        return safe_path(root, relative).exists()
    except (ValueError, SystemExit):
        return False


def validate_branch_memory(path: Path) -> list[str]:
    if not path.exists():
        return [f"Missing branch memory directory: {path.as_posix()}"]
    profiles = [item for item in path.glob("*.md") if item.name != "INDEX.md"]
    if not profiles:
        return [f"Branch memory has no branch profiles: {path.as_posix()}"]
    return []


def validate_placeholder_density(root: Path, docs_dir: str) -> list[str]:
    errors = []
    checked_paths = [
        root / docs_dir / "generated" / "repository-understanding.md",
        root / docs_dir / "ARCHITECTURE.md",
        root / docs_dir / "product-specs" / "index.md",
    ]
    for path in checked_paths:
        text = read_text(path, None)
        for phrase in PLACEHOLDER_PHRASES:
            if phrase in text:
                errors.append(f"Placeholder phrase remains in {path.as_posix()}: {phrase}")
    return errors


def main() -> int:
    args = parse_args()
    root = Path(args.root).resolve()
    docs_dir = detect_docs_dir(root, args.docs_dir)
    errors = validate(root, docs_dir)
    if not errors and args.check_sources:
        catalog = load_catalog(root, docs_dir)
        if catalog is None:
            errors.append("Knowledge catalog absent; source freshness was not configured.")
        else:
            errors.extend(check_sources(root, docs_dir, catalog))
    if errors:
        print("Repository memory validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Repository memory validation passed for `{docs_dir}` (structure; semantic correctness is not certified).")
    if not args.check_sources:
        print("Source freshness was not checked; use --check-sources when provenance is configured.")
    return 0


if __name__ == "__main__":
    configure_stdio()
    raise SystemExit(main())
