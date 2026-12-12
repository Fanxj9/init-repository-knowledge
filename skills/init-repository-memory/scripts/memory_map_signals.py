"""High-signal memory-map helpers for generated repository docs."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from memory_scanner import read_text, rel


CODE_EXTS = {
    ".c",
    ".cc",
    ".cpp",
    ".cs",
    ".dart",
    ".ex",
    ".exs",
    ".go",
    ".h",
    ".hpp",
    ".java",
    ".js",
    ".jsx",
    ".kt",
    ".php",
    ".py",
    ".rb",
    ".rs",
    ".scala",
    ".swift",
    ".ts",
    ".tsx",
    ".vue",
    ".svelte",
}

MEMORY_DOC_LABELS = {
    "README.md": "memory repository entrypoint",
    "ARCHITECTURE.md": "architecture, boundaries, entrypoints, and commands",
    "generated/repository-map.md": "generated repository and memory map",
    "generated/code-understanding.md": "generated code edit anchors",
    "generated/memory-index.json": "structured path-to-memory lookup index",
    "generated/dependency-map.md": "dependency and build manifest map",
    "generated/db-schema.md": "persistence and schema notes",
    "product-specs/initial-request.md": "original initialization intent",
    "product-specs/PRD.md": "product requirement draft",
    "product-specs/index.md": "product requirement index",
    "branches/INDEX.md": "branch memory index",
    "changes/INDEX.md": "change ledger index",
    "changes/CURRENT.md": "current change notes",
    "changes/by-area/README.md": "area history index guide",
    "changes/by-branch/README.md": "branch history index guide",
}


def memory_repository_signals(root: Path, docs_dir: str = "docs") -> list[str]:
    rows = [
        "- `AGENTS.md`: compact repository rules and memory entry instructions",
    ]
    rows.extend(f"- `{docs_dir}/{path}`: {label}" for path, label in MEMORY_DOC_LABELS.items())
    rows.extend(change_history_signals(root, docs_dir))
    return sorted(set(rows))


def change_history_signals(root: Path, docs_dir: str = "docs", max_records: int = 12) -> list[str]:
    rows: list[str] = []
    index_relative = f"{docs_dir}/changes/INDEX.md"
    current_relative = f"{docs_dir}/changes/CURRENT.md"
    by_area_relative = f"{docs_dir}/changes/by-area"
    index_path = root / index_relative
    if index_path.exists():
        rows.append(f"- `{index_relative}`: change ledger index")
        for record in change_index_records(index_path, max_records):
            rows.append(f"- `{index_relative}`: {record}")
    current_path = root / current_relative
    if current_path.exists():
        rows.append(f"- `{current_relative}`: active change notes")
    by_area = root / by_area_relative
    if by_area.exists():
        for path in sorted(by_area.glob("*.md")):
            rows.append(f"- `{rel(root, path)}`: area change history")
    return sorted(set(rows))


def historical_docs_signals(root: Path, historical_path: Optional[Path], max_files: int = 80) -> list[str]:
    if not historical_path:
        return []
    if not historical_path.exists():
        return [f"- `{rel(root, historical_path)}`: historical docs backup path planned"]
    rows = []
    files = sorted(path for path in historical_path.rglob("*") if path.is_file())
    for path in files[:max_files]:
        rows.append(f"- `{rel(root, path)}`")
    if len(files) > max_files:
        rows.append(f"- ... {len(files) - max_files} more historical docs omitted")
    return rows or [f"- `{rel(root, historical_path)}`: historical docs directory is empty"]


def change_index_records(path: Path, max_records: int) -> list[str]:
    records: list[str] = []
    for raw in read_text(path, 120000).splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 5 or cells[0].lower() == "date" or cells[0].startswith("---"):
            continue
        records.append(" | ".join(cells[:5]))
        if len(records) >= max_records:
            break
    return records


def symbol_signals(root: Path, files: list[Path]) -> list[str]:
    rows = []
    for path in files:
        if path.suffix.lower() not in CODE_EXTS:
            continue
        rows.extend(file_symbol_signals(root, path, read_text(path, 120000)))
    return sorted(set(rows))


def file_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    ext = path.suffix.lower()
    if ext in {".js", ".jsx", ".ts", ".tsx"}:
        return js_symbol_signals(root, path, text)
    if ext == ".py":
        return python_symbol_signals(root, path, text)
    if ext == ".go":
        return go_symbol_signals(root, path, text)
    if ext == ".rs":
        return rust_symbol_signals(root, path, text)
    if ext == ".swift":
        return swift_symbol_signals(root, path, text)
    if ext == ".dart":
        return dart_symbol_signals(root, path, text)
    if ext == ".php":
        return php_symbol_signals(root, path, text)
    if ext == ".rb":
        return ruby_symbol_signals(root, path, text)
    if ext in {".ex", ".exs"}:
        return elixir_symbol_signals(root, path, text)
    if ext in {".c", ".cc", ".cpp", ".h", ".hpp"}:
        return c_like_symbol_signals(root, path, text)
    if ext in {".java", ".kt", ".cs", ".scala"}:
        return typed_symbol_signals(root, path, text)
    return []


def line_signals(root: Path, path: Path, text: str, patterns: list[tuple[str, str]]) -> list[str]:
    rows = []
    relative = rel(root, path)
    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith(("//", "#", "*")):
            continue
        for pattern, label in patterns:
            match = re.search(pattern, stripped)
            if match:
                rows.append(f"- `{relative}:{line_number}`: {label} `{match.group(1)}`")
                break
    return rows


def js_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"\bexports\.([A-Za-z_$][\w$]*)\s*=", "CommonJS export"),
            (r"\bmodule\.exports\.([A-Za-z_$][\w$]*)\s*=", "CommonJS export"),
            (r"\bexport\s+(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", "exported function"),
            (r"\bfunction\s+([A-Za-z_$][\w$]*)\s*\(", "function"),
            (r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(", "function value"),
            (r"\bclass\s+([A-Za-z_$][\w$]*)\b", "class"),
        ],
    )


def python_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"^(?:async\s+)?def\s+([A-Za-z_][\w]*)\s*\(", "function"),
            (r"^class\s+([A-Za-z_][\w]*)\b", "class"),
        ],
    )


def go_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"^func\s+(?:\([^)]+\)\s*)?([A-Za-z_][\w]*)\s*\(", "function"),
            (r"^type\s+([A-Za-z_][\w]*)\s+(?:struct|interface)\b", "type"),
        ],
    )


def typed_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"\b(?:class|interface|enum)\s+([A-Za-z_][\w]*)\b", "type"),
            (r"\b(?:public|private|protected|internal|static|final|open|override|async)\s+[\w<>\[\], ?]+\s+([A-Za-z_][\w]*)\s*\(", "method"),
        ],
    )


def rust_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"^(?:pub\s+)?fn\s+([A-Za-z_][\w]*)\s*\(", "Rust function"),
            (r"^(?:pub\s+)?(?:struct|enum|trait)\s+([A-Za-z_][\w]*)\b", "Rust type"),
        ],
    )


def swift_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"^(?:public\s+|private\s+|internal\s+|open\s+)?func\s+([A-Za-z_][\w]*)\s*\(", "Swift function"),
            (r"^(?:public\s+|private\s+|internal\s+|open\s+)?(?:class|struct|enum|protocol)\s+([A-Za-z_][\w]*)\b", "Swift type"),
        ],
    )


def dart_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"^(?:void|Future<[^>]+>|[A-Za-z_][\w<>?]*)\s+([A-Za-z_][\w]*)\s*\(", "Dart function"),
            (r"^class\s+([A-Za-z_][\w]*)\b", "Dart class"),
        ],
    )


def php_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"^(?:public\s+|private\s+|protected\s+)?function\s+([A-Za-z_][\w]*)\s*\(", "PHP function"),
            (r"^(?:final\s+|abstract\s+)?class\s+([A-Za-z_][\w]*)\b", "PHP class"),
        ],
    )


def ruby_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"^def\s+([A-Za-z_][\w!?=]*)\b", "Ruby method"),
            (r"^class\s+([A-Za-z_][\w:]*)\b", "Ruby class"),
        ],
    )


def elixir_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"^defmodule\s+([A-Za-z_][\w.]+)\s+do\b", "Elixir module"),
            (r"^def\s+([A-Za-z_][\w!?]*)\s*(?:\(|do\b)", "Elixir function"),
        ],
    )


def c_like_symbol_signals(root: Path, path: Path, text: str) -> list[str]:
    return line_signals(
        root,
        path,
        text,
        [
            (r"^(?:static\s+)?(?:inline\s+)?[A-Za-z_][\w\s\*]*\s+([A-Za-z_][\w]*)\s*\([^;]*\)\s*\{?", "C/C++ function"),
            (r"^(?:class|struct|enum)\s+([A-Za-z_][\w]*)\b", "C/C++ type"),
        ],
    )
