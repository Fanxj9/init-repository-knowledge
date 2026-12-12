#!/usr/bin/env python3
"""Initialize, capture or check evidence without contacting a live service."""

from __future__ import annotations

import argparse
from pathlib import Path

from knowledge_catalog import (
    CATALOG, ID, affected_subjects, capture_snapshot, catalog_path, check_sources,
    empty_catalog, load_catalog, prepare_private_storage, timestamp, validate_catalog,
)
from memory_io import configure_stdio, detect_docs_dir, memory_lock, write_json


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--docs-dir", default="")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Create an optional catalog and protect local bindings.")
    capture = commands.add_parser("capture", help="Add an immutable source snapshot; existing IDs are never repinned.")
    capture.add_argument("--id", required=True)
    capture.add_argument("--kind", choices=["file", "git"], required=True)
    capture.add_argument("--role", choices=["code", "spec", "runtime", "test", "observation"], required=True)
    capture.add_argument("--environment", required=True)
    location = capture.add_mutually_exclusive_group(required=True)
    location.add_argument("--path", help="Non-private repository-relative source path.")
    location.add_argument("--binding", help="ID in .repository-memory-local/bindings.json paths.")
    check = commands.add_parser("check", help="Validate structure and all current source snapshots.")
    check.add_argument("--structure-only", action="store_true")
    return parser.parse_args()


def run(args) -> int:
    root = Path(args.root).resolve()
    docs_dir = detect_docs_dir(root, args.docs_dir)
    if args.command == "check":
        payload = load_catalog(root, docs_dir)
        if payload is None:
            raise ValueError("Knowledge catalog is absent; provenance has not been configured.")
        errors = validate_catalog(root, docs_dir, payload)
        if not errors and not args.structure_only:
            errors = check_sources(root, docs_dir, payload)
            impacted = affected_subjects(payload, {error.split(":", 1)[0] for error in errors})
            if impacted:
                errors.append("Affected subjects: " + ", ".join(impacted))
        for error in errors:
            print(error)
        if not errors:
            mode = "structure only; freshness unverified" if args.structure_only else "structure and current source fingerprints; semantic review still required"
            print(f"Knowledge check passed ({mode}).")
        return 1 if errors else 0
    with memory_lock(root):
        payload = load_catalog(root, docs_dir) or empty_catalog()
        errors = validate_catalog(root, docs_dir, payload)
        if errors:
            raise ValueError("\n".join(errors))
        if args.command == "capture":
            if not ID.fullmatch(args.id) or not ID.fullmatch(args.environment):
                raise ValueError("Use stable lowercase IDs for sources and environments.")
            source = {
                "id": args.id, "kind": args.kind, "role": args.role, "scope": "current",
                "environment": args.environment,
                "location": {"path": args.path} if args.path else {"binding": args.binding},
                "snapshot": {}, "captured_at": timestamp(),
            }
            # Protect local files before a Git snapshot so these housekeeping writes do not cause immediate drift.
            prepare_private_storage(root)
            source["snapshot"] = capture_snapshot(root, source, docs_dir)
            existing = next((item for item in payload["sources"] if item["id"] == args.id), None)
            if existing:
                if all(existing[key] == source[key] for key in source if key != "captured_at"):
                    print(f"Source {args.id} unchanged; no write.")
                    return 0
                raise ValueError("Source ID already exists with different evidence. Create a new ID and review claims; repinning is not allowed.")
            payload["sources"].append(source)
            errors = validate_catalog(root, docs_dir, payload)
            if errors:
                raise ValueError("\n".join(errors))
        else:
            prepare_private_storage(root)
        write_json(catalog_path(root, docs_dir), payload, root)
    print(f"Knowledge catalog: {docs_dir}/{CATALOG}. No deployment or semantic verification was performed.")
    return 0


def main() -> int:
    try:
        return run(parse_args())
    except (OSError, ValueError) as exc:
        # File exceptions may expose the private binding value.
        print(f"Knowledge operation failed: {str(exc) if isinstance(exc, ValueError) else 'source or memory file is inaccessible; inspect local permissions.'}")
        return 1


if __name__ == "__main__":
    configure_stdio()
    raise SystemExit(main())
