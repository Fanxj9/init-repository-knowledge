#!/usr/bin/env python3
"""Optional project navigation; project-local guidance remains authoritative."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Optional

from knowledge_catalog import ID, timestamp, label_matches
from memory_io import configure_stdio, is_reparse_point, memory_lock, read_json, safe_path, write_json


def registry_root() -> Path:
    return Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))) / "repository-memory"


def validate_registry(payload: dict) -> None:
    if payload.get("schema_version") != 1 or not isinstance(payload.get("projects"), list):
        raise ValueError("Invalid local project registry; repair it before recall or write.")
    seen = set()
    for row in payload["projects"]:
        if not isinstance(row, dict) or set(row) != {"id", "name", "aliases", "root", "entrypoint", "code_roots", "updated_at"}:
            raise ValueError("Invalid project registry fields.")
        if not isinstance(row["id"], str) or not ID.fullmatch(row["id"]) or row["id"] in seen:
            raise ValueError("Invalid or duplicate project identity.")
        seen.add(row["id"])
        if not isinstance(row["name"], str) or not row["name"].strip() or not isinstance(row["aliases"], list) or any(not isinstance(alias, str) or not alias.strip() for alias in row["aliases"]):
            raise ValueError("Project needs a name and valid aliases.")
        if not isinstance(row["code_roots"], list) or any(not isinstance(value, str) or not Path(value).is_absolute() for value in [row["root"], *row["code_roots"]]):
            raise ValueError("Project roots must be absolute local paths.")
        safe_path(Path(row["root"]), row["entrypoint"])


def local_context(cwd: Path) -> Optional[Path]:
    """Find local guidance without crossing a nested Git boundary or reading a registry."""
    cwd = cwd.resolve()
    for directory in [cwd, *cwd.parents]:
        for name in ("AGENTS.override.md", "AGENTS.md"):
            if (directory / name).is_file():
                return directory / name
        if (directory / ".git").exists():
            return directory
    return None


def recall(payload: dict, task: str, cwd: Path, project_id: Optional[str] = None) -> list[dict]:
    """Use local scope first; only an explicit project ID can override it."""
    if project_id is not None:
        return [row for row in payload["projects"] if row["id"] == project_id]
    cwd = cwd.resolve()
    if local_context(cwd) is not None:
        return []  # The caller uses local guidance directly, without global navigation.
    current = [row for row in payload["projects"] if cwd.is_relative_to(Path(row["root"]).resolve())]
    if current:
        depth = max(len(Path(row["root"]).resolve().parts) for row in current)
        return [row for row in current if len(Path(row["root"]).resolve().parts) == depth]
    if any(cwd.is_relative_to(Path(value).resolve()) for row in payload["projects"] for value in row["code_roots"]):
        return []  # Legacy source locations do not identify a business project.
    return [row for row in payload["projects"] if any(label_matches(alias, task) for alias in [row["id"], row["name"], *row["aliases"]])]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry-dir", default=str(registry_root()), help="Local-only registry, outside project Git repositories.")
    commands = parser.add_subparsers(dest="command", required=True)
    register = commands.add_parser("register")
    register.add_argument("--id", required=True)
    register.add_argument("--name", required=True)
    register.add_argument("--root", required=True)
    register.add_argument("--entrypoint", default="docs/README.md")
    register.add_argument("--alias", action="append", default=[])
    register.add_argument("--code-root", action="append", default=[], help="Legacy metadata only; maintain source paths in the project itself. Never selects a project.")
    register.add_argument("--replace", action="store_true", help="Use only for an authorized correction of an existing registration.")
    discover = commands.add_parser("recall")
    discover.add_argument("--task", default="")
    discover.add_argument("--cwd", default=".")
    discover.add_argument("--project", help="Exact project ID for a user-requested target/switch, not a name merely mentioned in task text.")
    args = parser.parse_args()
    if args.command == "recall" and args.project is None:
        context = local_context(Path(args.cwd))
        if context is not None:
            print(f"Current project context: {context}")
            print("Read this project's guidance and knowledge entrypoint. The optional global registry was not read; keep source, service and account facts in the project.")
            return 0
    directory = Path(args.registry_dir).absolute()
    if any(is_reparse_point(item) for item in [directory, *directory.parents]):
        raise ValueError("Registry directory must not traverse a symlink or reparse point.")
    path = safe_path(directory, "projects.json")
    if args.command == "recall":
        if not path.exists():
            print("No optional project navigation is registered. Use the user-specified project or current project guidance; registration is not required for project-local memory.")
            return 1
        payload = read_json(path)
        validate_registry(payload)
        matches = recall(payload, args.task, Path(args.cwd).resolve(), args.project)
        for row in matches:
            entrypoint = safe_path(Path(row["root"]), row["entrypoint"])
            print(f"{row['id']} ({row['name']}): {entrypoint}")
            if not entrypoint.is_file():
                print("Remembered location is unavailable; do not claim the project disappeared or reconstruct it elsewhere.")
                return 1
        if len(matches) != 1:
            print("No unique project context. Resolve the task/project ambiguity before using accounts or modifying code.")
            return 1
        print("Navigation only: read the project's own entrypoint for authoritative source paths and scoped service/account references. Recheck mutable state before use.")
        return 0
    directory.mkdir(parents=True, exist_ok=True)
    with memory_lock(directory):
        payload = read_json(path) if path.exists() else {"schema_version": 1, "projects": []}
        validate_registry(payload)
        root = Path(args.root).resolve()
        if not safe_path(root, args.entrypoint).is_file():
            raise ValueError("Project entrypoint must exist before registration.")
        roots = sorted({str(Path(item).resolve()) for item in args.code_root})
        if any(not Path(item).is_dir() for item in roots):
            raise ValueError("A code root is unavailable; resolve it before remembering the location.")
        row = {"id": args.id, "name": args.name, "aliases": sorted(set(args.alias)), "root": str(root), "entrypoint": args.entrypoint, "code_roots": roots, "updated_at": timestamp()}
        previous = next((item for item in payload["projects"] if item["id"] == args.id), None)
        if previous:
            if all(previous[key] == row[key] for key in row if key != "updated_at"):
                print("Project context unchanged; no write.")
                return 0
            if not args.replace:
                raise ValueError("Project is already remembered. Use --replace only for a confirmed correction; do not silently redirect it.")
            payload["projects"].remove(previous)
        payload["projects"].append(row)
        validate_registry(payload)
        write_json(path, payload, directory)
    print(f"Remembered project {args.id} in the local registry. This registration does not grant service access.")
    return 0


if __name__ == "__main__":
    configure_stdio()
    try:
        raise SystemExit(main())
    except ValueError as exc:
        raise SystemExit(str(exc))
    except OSError:
        raise SystemExit("Local project memory file is unavailable; inspect local permissions.")
