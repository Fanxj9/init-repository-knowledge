#!/usr/bin/env python3
"""Create or check repository memory change records."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime
from contextlib import nullcontext
from uuid import uuid4
from pathlib import Path

from memory_io import configure_stdio, detect_docs_dir, safe_path, memory_lock, read_json, reject_credential_text
from knowledge_catalog import git, git_snapshot, load_catalog, validate_catalog

from branch_memory import branch_change_relative, branch_doc_relative, current_branch
from memory_index import build_memory_index, infer_area
from memory_scanner import GENERATED_MARKER, iter_files, read_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Target repository root.")
    parser.add_argument("--docs-dir", default="", help="Memory docs directory. Auto-detected when omitted.")
    parser.add_argument("--summary", default="", help="Short summary for the change record.")
    parser.add_argument("--area", default="", help="Area name for the change record.")
    parser.add_argument("--verification", default="", help="Verification command or inspection result.")
    parser.add_argument("--reason", default="")
    parser.add_argument("--before", default="Unknown; inspect the prior version before relying on this record.")
    parser.add_argument("--after", default="")
    parser.add_argument("--environment", default="local")
    parser.add_argument("--verification-status", choices=["not-run", "passed", "failed", "partial"], default="not-run")
    parser.add_argument("--evidence", action="append", default=[], help="Source ID; repeat as needed.")
    parser.add_argument("--claim", action="append", default=[], help="Claim ID; repeat as needed.")
    parser.add_argument("--scenario", action="append", default=[], help="Scenario ID; repeat as needed.")
    parser.add_argument("--path", action="append", default=[], help="Record only these changed files instead of the whole worktree.")
    parser.add_argument("--dry-run", action="store_true", help="Preview the record without writing files.")
    parser.add_argument("--check", action="store_true", help="Fail when code changed but change records did not.")
    return parser.parse_args()


def changed_paths(root: Path) -> list[str]:
    if git(root, "rev-parse", "--is-inside-work-tree", optional=True).strip() != b"true":
        return []
    paths = set()
    for args in [("diff", "--name-only", "-z"), ("diff", "--cached", "--name-only", "-z"), ("ls-files", "--others", "--exclude-standard", "-z")]:
        paths.update(item.decode("utf-8") for item in git(root, *args).split(b"\0") if item)
    return sorted(path for path in paths if path != ".repository-memory.lock" and not path.startswith(".repository-memory-local/"))


def is_memory_path(path: str, docs_dir: str) -> bool:
    return (
        path == "AGENTS.md"
        or path.startswith(f"{docs_dir}/")
        or path.startswith(".agents/")
        or path.startswith(".codex/")
        or path == ".init-repository-knowledge-state.json"
    )


def check_change_records(paths: list[str], docs_dir: str, root: Path) -> tuple[bool, str]:
    code_changed = [path for path in paths if not is_memory_path(path, docs_dir)]
    ledger_changed = [path for path in paths if path.startswith(f"{docs_dir}/changes/")]
    if code_changed and not ledger_changed:
        return False, f"Code changed without {docs_dir}/changes updates: {', '.join(code_changed)}"
    covered = set()
    for relative in ledger_changed:
        path = safe_path(root, relative)
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if "## Files Changed" not in text or "## Provenance" not in text:
            continue
        section = text.split("## Files Changed", 1)[1].split("\n## ", 1)[0]
        covered.update(line[2:].strip().strip("`") for line in section.splitlines() if line.startswith("- "))
    missing = set(code_changed) - covered
    if missing:
        return False, "Changed files have no updated provenance record: " + ", ".join(sorted(missing))
    return True, "Changed file names are covered by updated records; this does not certify verification outcomes."


def load_index(root: Path, docs_dir: str) -> dict:
    path = safe_path(root, f"{docs_dir}/generated/memory-index.json")
    return read_json(path) if path.exists() else build_memory_index(root, iter_files(root), docs_dir)


def infer_change_area(paths: list[str], docs_dir: str, explicit: str, index: dict) -> str:
    if explicit:
        return safe_slug(explicit)
    code_paths = [path for path in paths if not is_memory_path(path, docs_dir)]
    area_by_path = {record["path"]: record["area"] for record in index.get("records", [])}
    for path in code_paths:
        if path in area_by_path:
            return safe_slug(area_by_path[path])
    return safe_slug(infer_area(code_paths[0])) if code_paths else "repository-memory"


def safe_slug(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "change"


def record_path(root: Path, docs_dir: str, stamp: datetime, summary: str) -> Path:
    month = stamp.strftime("%Y-%m")
    name = f"{stamp.strftime('%Y-%m-%d-%H%M%S-%f')}-{safe_slug(summary)[:48]}-{uuid4().hex[:8]}.md"
    return root / docs_dir / "changes" / stamp.strftime("%Y") / month / name


def change_record(summary: str, area: str, branch: str, paths: list[str], verification: str, stamp: datetime) -> str:
    return f"""# {summary}

Generated by init-repository-knowledge.

## Date

- {stamp.isoformat(timespec="minutes")}

## Area

- {area}

## Branch

- {branch}

## Files Changed

{bullet(paths or ["No changed files detected."])}

## Reason

- {summary}

## Behavior Before

- Inspect the git diff for the previous behavior.

## Behavior After

- {summary}

## Verification

- {verification or "Not recorded."}
"""


def bullet(values: list[str]) -> str:
    return "\n".join(f"- `{value}`" if "/" in value or "." in value else f"- {value}" for value in values)


def update_index(path: Path, row: str) -> None:
    text = read_text(path, None)
    if not text:
        text = "# Change Index\n\nGenerated by init-repository-knowledge.\n\n| Date | Area | Summary | Record | Verification |\n| --- | --- | --- | --- | --- |\n"
    lines = text.rstrip().splitlines()
    insert_at = table_insert_index(lines)
    lines.insert(insert_at, row)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def table_insert_index(lines: list[str]) -> int:
    for index, line in enumerate(lines):
        if line.strip().startswith("| ---"):
            return index + 1
    return len(lines)


def update_area_index(path: Path, row: str, area: str) -> None:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"# {area} Change Records\n\nGenerated by init-repository-knowledge.\n\n"
            "| Date | Summary | Record | Verification |\n| --- | --- | --- | --- |\n",
            encoding="utf-8",
        )
    update_index(path, row)


def update_branch_index(path: Path, row: str, branch: str) -> None:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"# {branch} Branch Change Records\n\nGenerated by init-repository-knowledge.\n\n"
            "| Date | Area | Summary | Record | Verification |\n| --- | --- | --- | --- | --- |\n",
            encoding="utf-8",
        )
    update_index(path, row)


def update_branch_profile(root: Path, docs_dir: str, branch: str, summary: str, record: str, verification: str, stamp: datetime) -> None:
    path = root / branch_doc_relative(docs_dir, branch)
    path.parent.mkdir(parents=True, exist_ok=True)
    row = f"- {stamp.strftime('%Y-%m-%d %H:%M')}: {summary} -> `{record}` ({verification or 'not recorded'})"
    if path.exists():
        text = read_text(path, None).rstrip()
    else:
        text = branch_profile_seed(docs_dir, branch)
    if "## Recent Branch Records" in text:
        before, after = text.split("## Recent Branch Records", 1)
        body = after.strip()
        if "- No branch-specific records yet." in body:
            body = body.replace("- No branch-specific records yet.", row)
        else:
            body = row + "\n" + body
        text = before.rstrip() + "\n\n## Recent Branch Records\n\n" + body
    else:
        text = text + "\n\n## Recent Branch Records\n\n" + row
    path.write_text(text.rstrip() + "\n", encoding="utf-8")
    update_branch_memory_index(root / docs_dir / "branches" / "INDEX.md", docs_dir, branch)


def branch_profile_seed(docs_dir: str, branch: str) -> str:
    return f"""# Branch Profile: {branch}

Generated by init-repository-knowledge.

## Git State

- Git branch `{branch}` was detected while recording a change.

## Branch Intent

- Branch intent is defined by its change records.

## Branch Memory Files

- Profile: `{branch_doc_relative(docs_dir, branch)}`
- Branch records: `{branch_change_relative(docs_dir, branch)}`
- Global change index: `{docs_dir}/changes/INDEX.md`

## Recent Branch Records

- No branch-specific records yet.
"""


def update_branch_memory_index(path: Path, docs_dir: str, branch: str) -> None:
    profile = branch_doc_relative(docs_dir, branch)
    row = f"| {branch} | `{profile}` | recorded branch |"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "# Branch Memory Index\n\nGenerated by init-repository-knowledge.\n\n"
            "## Branch Profiles\n\n| Branch | Profile | Notes |\n| --- | --- | --- |\n",
            encoding="utf-8",
        )
    text = read_text(path, None)
    if branch_profile_row_exists(text, branch, profile):
        return
    lines = text.rstrip().splitlines()
    insert_at = table_insert_index(lines)
    lines.insert(insert_at, row)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def branch_profile_row_exists(text: str, branch: str, profile: str) -> bool:
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) >= 2 and cells[0] == branch and profile in cells[1]:
            return True
    return False


def write_change(root: Path, docs_dir: str, args: argparse.Namespace, paths: list[str]) -> Path:
    index = load_index(root, docs_dir)
    area = infer_change_area(paths, docs_dir, args.area, index)
    branch = current_branch(root)
    summary = args.summary.strip() or f"Update {area}"
    stamp = datetime.now().astimezone()
    target = record_path(root, docs_dir, stamp, summary)
    relative = target.relative_to(root).as_posix()
    catalog = load_catalog(root, docs_dir)
    if catalog is not None:
        errors = validate_catalog(root, docs_dir, catalog)
        if errors:
            raise ValueError("\n".join(errors))
    for group, ids in [("sources", args.evidence), ("claims", args.claim), ("scenarios", args.scenario)]:
        known = {item["id"] for item in (catalog or {}).get(group, [])}
        if any(item not in known for item in ids):
            raise ValueError(f"Unregistered {group} reference; create and validate evidence first.")
    if args.verification_status != "not-run" and not args.verification.strip():
        raise ValueError("A verification status needs the actual command/inspection result.")
    snapshot = git_snapshot(root, docs_dir) if git(root, "rev-parse", "--verify", "HEAD", optional=True) else {"status": "unversioned"}
    content = change_record(summary, area, branch, paths, args.verification, stamp)
    content = content.replace("- Inspect the git diff for the previous behavior.", "- " + args.before)
    content = content.replace("## Reason\n\n- " + summary, "## Reason\n\n- " + (args.reason or summary))
    content = content.replace("## Behavior After\n\n- " + summary, "## Behavior After\n\n- " + (args.after or summary))
    content += "\n## Provenance\n\n" + "\n".join([
        f"- Environment: {args.environment}",
        f"- Sources: {', '.join(args.evidence) or 'not recorded'}",
        f"- Claims: {', '.join(args.claim) or 'not recorded'}",
        f"- Scenarios: {', '.join(args.scenario) or 'not recorded'}",
        f"- Verification outcome: {args.verification_status}",
        "- Snapshot is local source state before this record, not deployment evidence.",
        "- File inventory: caller-declared; no Git diff available." if snapshot.get("status") == "unversioned" else "- File inventory: Git working tree changes (optionally scoped with --path).",
        "\n```json\n" + json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n```\n",
    ])
    reject_credential_text(content)
    outputs = [relative, f"{docs_dir}/changes/CURRENT.md", f"{docs_dir}/changes/INDEX.md",
               f"{docs_dir}/changes/by-area/{area}.md", branch_change_relative(docs_dir, branch),
               branch_doc_relative(docs_dir, branch), f"{docs_dir}/branches/INDEX.md"]
    for output in outputs:
        safe_path(root, output)
    branch_index = read_text(root / docs_dir / "branches/INDEX.md", None)
    for line in branch_index.splitlines():
        if branch_doc_relative(docs_dir, branch) in line and line.startswith("|") and line.split("|")[1].strip() != branch:
            raise ValueError("Branch profile filename collides with another branch; migrate the existing profile explicitly.")
    if not args.dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8") as stream:
            stream.write(content)
        current = root / docs_dir / "changes" / "CURRENT.md"
        current.write_text(content, encoding="utf-8")
        update_index(root / docs_dir / "changes" / "INDEX.md", index_row(stamp, area, summary, relative, args.verification))
        area_row = area_index_row(stamp, summary, relative, args.verification)
        update_area_index(root / docs_dir / "changes" / "by-area" / f"{area}.md", area_row, area)
        branch_row = index_row(stamp, area, summary, relative, args.verification)
        update_branch_index(root / branch_change_relative(docs_dir, branch), branch_row, branch)
        update_branch_profile(root, docs_dir, branch, summary, relative, args.verification, stamp)
    return target


def table_cell(value: str) -> str:
    return value.replace("|", "&#124;").replace("\r", " ").replace("\n", " ")


def index_row(stamp: datetime, area: str, summary: str, record: str, verification: str) -> str:
    return f"| {stamp.strftime('%Y-%m-%d %H:%M')} | {table_cell(area)} | {table_cell(summary)} | `{record}` | {table_cell(verification) or 'not recorded'} |"


def area_index_row(stamp: datetime, summary: str, record: str, verification: str) -> str:
    return f"| {stamp.strftime('%Y-%m-%d %H:%M')} | {table_cell(summary)} | `{record}` | {table_cell(verification) or 'not recorded'} |"


def main() -> int:
    args = parse_args()
    root = Path(args.root).resolve()
    docs_dir = detect_docs_dir(root, args.docs_dir)
    paths = changed_paths(root)
    if args.path:
        versioned = git(root, "rev-parse", "--is-inside-work-tree", optional=True).strip() == b"true"
        if versioned and any(path not in paths for path in args.path):
            raise ValueError("--path must name a changed file exactly.")
        if not versioned and any(not safe_path(root, path).is_file() for path in args.path):
            raise ValueError("Without Git, --path must name an existing file; changes are caller-declared, not diff-verified.")
        paths = sorted(set(args.path))
    if args.check:
        if git(root, "rev-parse", "--is-inside-work-tree", optional=True).strip() != b"true":
            raise ValueError("Change coverage cannot be checked without Git.")
        ok, message = check_change_records(paths, docs_dir, root)
        print(message)
        return 0 if ok else 1
    with nullcontext() if args.dry_run else memory_lock(root):
        target = write_change(root, docs_dir, args, paths)
    print(f"Repository memory change record: {target.as_posix()}")
    if args.dry_run:
        print("Dry run: yes")
    return 0


if __name__ == "__main__":
    configure_stdio()
    try:
        raise SystemExit(main())
    except ValueError as exc:
        raise SystemExit(str(exc))
