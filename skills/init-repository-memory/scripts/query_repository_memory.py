#!/usr/bin/env python3
"""Query repository memory for a planned code change."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from memory_io import detect_docs_dir, safe_path

from knowledge_catalog import query_knowledge
from memory_io import read_json
from branch_memory import branch_change_relative, branch_doc_relative, current_branch
from memory_index import build_memory_index
from memory_scanner import GENERATED_MARKER, iter_files, read_text


def configure_stdio() -> None:
    for stream in [sys.stdout, sys.stderr]:
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Target repository root.")
    parser.add_argument("--docs-dir", default="", help="Memory docs directory. Auto-detected when omitted.")
    parser.add_argument("--task", default="", help="Short description of the planned change.")
    parser.add_argument("--path", action="append", default=[], help="Target file or directory. Repeat as needed.")
    parser.add_argument("--max-records", type=int, default=8, help="Maximum change records to show.")
    return parser.parse_args()


def load_index(root: Path, docs_dir: str) -> dict:
    path = root / docs_dir / "generated" / "memory-index.json"
    if not path.exists():
        return build_memory_index(root, iter_files(root), docs_dir)
    return read_json(safe_path(root, f"{docs_dir}/generated/memory-index.json"))


def select_records(index: dict, targets: list[str], task: str) -> list[dict]:
    normalized = [normalize_target(target) for target in targets if target.strip()]
    task_tokens = set(re.findall(r"[\w.-]+", task.lower()))
    selected = []
    for record in index.get("records", []):
        if matches_target(record["path"], normalized) or matches_task(record, task_tokens):
            selected.append(record)
    return selected[:30]


def normalize_target(target: str) -> str:
    return target.strip().replace("\\", "/").strip("/")


def matches_target(path: str, targets: list[str]) -> bool:
    if not targets:
        return False
    return any(path == target or path.startswith(f"{target}/") for target in targets)


def matches_task(record: dict, tokens: set[str]) -> bool:
    if not tokens:
        return False
    values = {record.get("area", ""), *record.get("roles", [])}
    return bool(tokens & {value.lower() for value in values})


def required_docs(index: dict, records: list[dict], docs_dir: str, branch: str) -> list[str]:
    docs = set(index.get("required_entrypoints", []))
    docs.update(
        [
            "AGENTS.md",
            f"{docs_dir}/README.md",
            f"{docs_dir}/changes/INDEX.md",
            f"{docs_dir}/branches/INDEX.md",
            branch_doc_relative(docs_dir, branch),
            branch_change_relative(docs_dir, branch),
        ]
    )
    for record in records:
        docs.update(record.get("memory_docs", []))
        area_doc = f"{docs_dir}/changes/by-area/{record.get('area', 'root')}.md"
        docs.add(area_doc)
    return sorted(docs)


def read_order(index: dict, records: list[dict], docs_dir: str, branch: str) -> list[str]:
    ordered = [
        branch_doc_relative(docs_dir, branch),
        branch_change_relative(docs_dir, branch),
        "AGENTS.md",
        f"{docs_dir}/README.md",
        f"{docs_dir}/branches/INDEX.md",
        f"{docs_dir}/changes/INDEX.md",
        f"{docs_dir}/generated/repository-understanding.md",
        f"{docs_dir}/generated/memory-index.json",
        f"{docs_dir}/generated/code-understanding.md",
    ]
    for doc in index.get("required_entrypoints", []):
        ordered.append(doc)
    for record in records:
        for doc in sorted(record.get("memory_docs", [])):
            if "/changes/by-area/" not in doc:
                ordered.append(doc)
    for area in sorted({record.get("area", "root") for record in records}):
        ordered.append(f"{docs_dir}/changes/by-area/{area}.md")
    return dedupe(ordered)


def dedupe(values: list[str]) -> list[str]:
    seen = set()
    rows = []
    for value in values:
        if value not in seen:
            seen.add(value)
            rows.append(value)
    return rows


def related_changes(root: Path, docs_dir: str, records: list[dict], max_records: int, branch: str) -> list[str]:
    areas = {record.get("area", "") for record in records}
    branch_rows = parse_change_index(root / branch_change_relative(docs_dir, branch))
    rows = parse_change_index(root / docs_dir / "changes" / "INDEX.md")
    matched = [row for row in rows if not areas or row_area(row) in areas]
    combined = dedupe(branch_rows + (matched or rows))
    return combined[:max_records]


def parse_change_index(path: Path) -> list[str]:
    rows = []
    for raw in read_text(path, 120000).splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 5 or cells[0].lower() == "date" or cells[0].startswith("---"):
            continue
        rows.append(" | ".join(cells[:5]))
    return rows


def row_area(row: str) -> str:
    cells = [cell.strip() for cell in row.split("|")]
    return cells[1] if len(cells) > 1 else ""


def render_report(root: Path, docs_dir: str, task: str, targets: list[str], index: dict, max_records: int = 8) -> str:
    branch = current_branch(root)
    records = select_records(index, targets, task)
    docs = required_docs(index, records, docs_dir, branch)
    ordered_docs = read_order(index, records, docs_dir, branch)
    changes = related_changes(root, docs_dir, records, max_records, branch)
    return "\n".join(
        [
            "# Repository Memory Query",
            "",
            f"- Task: {task or 'No task description provided.'}",
            f"- Docs directory: `{docs_dir}`",
            f"- Current branch: `{branch}`",
            "",
            "## Target Paths",
            bullet(targets or ["No target paths provided."]),
            "",
            "## Read Order",
            bullet(f"`{doc}`" for doc in ordered_docs),
            "",
            "## Required Memory Files",
            bullet(f"`{doc}`" for doc in docs),
            "",
            "## Matching Repository Records",
            bullet(record_line(record) for record in records) if records else "- No matching records found.",
            "",
            "## Related Change Records",
            bullet(changes) if changes else "- No change records found.",
            "",
        ]
    )


def bullet(values) -> str:
    rows = [f"- {value}" for value in values]
    return "\n".join(rows)


def record_line(record: dict) -> str:
    roles = ", ".join(record.get("roles", []))
    priority = record.get("read_priority", "n/a")
    confidence = record.get("confidence", "unknown")
    reason = record.get("reason", "No reason recorded.")
    return f"`{record['path']}` area=`{record['area']}` roles={roles} priority={priority} confidence={confidence} reason={reason}"


def main() -> int:
    args = parse_args()
    root = Path(args.root).resolve()
    docs_dir = detect_docs_dir(root, args.docs_dir)
    index = load_index(root, docs_dir)
    rows, errors = query_knowledge(root, docs_dir, args.task)
    print(render_report(root, docs_dir, args.task, args.path, index, max(0, args.max_records)))
    print("\n## Scenario and Evidence Routing\n" + bullet(rows))
    if errors:
        print("\nKnowledge cannot support current implementation until reviewed:\n" + bullet(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    configure_stdio()
    raise SystemExit(main())
