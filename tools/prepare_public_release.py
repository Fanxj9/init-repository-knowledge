#!/usr/bin/env python3
"""Audit committed content and optionally export a clean, pinned plugin directory.

No network, Git mutation, credential resolution or recursive workspace copy.
Findings contain locations/categories, never matched content. This is a bounded
review aid; project names, business data and arbitrary secrets need human review.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skills/init-repository-memory/scripts"))
from memory_io import credential_findings, is_reparse_point, relative_path


PRIVATE_PARTS = {
    ".git", ".idea", ".vscode", ".agents", ".codex", ".obsidian",
    ".repository-memory-local", ".init-repository-knowledge-backups",
    "__pycache__", ".pytest_cache", ".skill-up", "eval-results", "node_modules",
}
PRIVATE_SUFFIXES = {".pyc", ".pyo", ".pem", ".key", ".p12", ".pfx"}
PUBLIC_EXTENSIONS = {".md", ".py", ".ps1", ".json", ".yaml", ".yml"}
PATTERNS = {
    "host-path": r"(?i)(?:\b[A-Z]:[\\/](?:Users|Database)[\\/][^\s\"'<>`]+|/(?:Users|home)/[a-z0-9_.-]+/)",
    "private-ipv4": r"(?<![\d.])(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?![\d.])",
}


def git(root: Path, *args: str, data: bytes | None = None) -> bytes:
    result = subprocess.run(["git", "-C", str(root), *args], input=data, capture_output=True, timeout=60)
    if result.returncode:
        raise ValueError("Git inspection failed; inspect repository/ref access locally.")
    return result.stdout


def private_path(name: str) -> bool:
    path = PurePosixPath(name.lower())
    return bool(set(path.parts) & PRIVATE_PARTS or path.suffix in PRIVATE_SUFFIXES
                or path.name.startswith(".env") or path.name == ".repository-memory.lock")


def text_findings(text: str, deny_terms: list[str]) -> list[tuple[str, int]]:
    found = credential_findings(text, allow_synthetic=True)
    for category, pattern in PATTERNS.items():
        found.extend((category, text.count("\n", 0, match.start()) + 1)
                     for match in re.finditer(pattern, text))
    for match in re.finditer(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b", text):
        domain = match.group(1).lower()
        if domain not in {"example.com", "example.org", "example.net", "example.invalid", "users.noreply.github.com"} and match.group(0) != "noreply@github.com":
            found.append(("email-review", text.count("\n", 0, match.start()) + 1))
    for term in deny_terms:
        start = text.casefold().find(term.casefold())
        if start >= 0:
            found.append(("private-term", text.count("\n", 0, start) + 1))
    return sorted(set(found))


def tree(root: Path, commit: str) -> list[tuple[str, str, str]]:
    rows = []
    for raw in git(root, "ls-tree", "-rz", "--full-tree", commit).split(b"\0"):
        if raw:
            meta, name = raw.split(b"\t", 1)
            mode, kind, oid = meta.decode("ascii").split()
            rows.append((mode if kind == "blob" else kind, oid, name.decode("utf-8")))
    return rows


def objects(root: Path, ids: list[str]) -> dict[str, bytes]:
    raw = git(root, "cat-file", "--batch", data="".join(oid + "\n" for oid in ids).encode("ascii"))
    result = {}
    offset = 0
    for oid in ids:
        end = raw.index(b"\n", offset)
        header = raw[offset:end].split()
        if len(header) != 3 or header[0].decode() != oid:
            raise ValueError("Incomplete Git object inspection.")
        length = int(header[2])
        offset = end + 1
        result[oid] = raw[offset:offset + length]
        offset += length + 1
    return result


def audit(root: Path, ref: str, history: bool, deny_terms: list[str]) -> tuple[dict, dict[str, bytes]]:
    commit = git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    commits = git(root, "rev-list", "--all", commit).decode().splitlines() if history else [commit]
    trees = {item: tree(root, item) for item in commits}
    blob_ids = sorted({oid for rows in trees.values() for mode, oid, _ in rows if mode in {"100644", "100755"}})
    contents = objects(root, [*blob_ids, *commits])
    findings = []
    seen = set()

    def add(scope: str, name: str, oid: str, category: str, line: int = 0):
        # A path itself may contain sensitive information.
        display = "<sensitive-path>" if text_findings(name, deny_terms) else name
        key = (display, oid, category, line)
        if key not in seen:
            findings.append({"scope": scope, "path": display, "object": oid, "category": category, "line": line})
            seen.add(key)

    for item, rows in trees.items():
        scope = "release" if item == commit else "history"
        for mode, oid, name in rows:
            if mode not in {"100644", "100755"}:
                add(scope, name, oid, "linked-or-submodule-file")
                continue
            try:
                relative_path(name)
            except ValueError:
                add(scope, "<unsafe-path>", oid, "unsafe-path")
                continue
            if private_path(name):
                add(scope, name, oid, "private-file")
            for category, line in text_findings(name, deny_terms):
                add(scope, name, oid, category, line)
            data = contents[oid]
            try:
                body = data.decode("utf-8-sig")
            except UnicodeDecodeError:
                add(scope, name, oid, "binary-needs-review")
                continue
            for category, line in text_findings(body, deny_terms):
                add(scope, name, oid, category, line)
        for category, line in text_findings(contents[item].decode("utf-8", errors="replace"), deny_terms):
            add(scope, "<commit-metadata>", item, category, line)
    selected = {name: contents[oid] for mode, oid, name in trees[commit] if mode in {"100644", "100755"}}
    report = {"commit": commit, "commits_checked": len(commits), "blobs_checked": len(blob_ids),
              "files_at_commit": len(trees[commit]), "history_checked": history, "findings": findings}
    return report, selected


def export_plugin(root: Path, target: Path, files: dict[str, bytes], report: dict) -> None:
    if report["findings"]:
        raise ValueError("Resolve audit findings before exporting; no output was written.")
    if target.exists() or target.is_symlink() or any(is_reparse_point(p) for p in target.parents):
        raise ValueError("Export needs a new directory without linked ancestors; existing paths are never replaced.")
    if target.resolve().is_relative_to(root.resolve()):
        raise ValueError("Export outside the source repository to avoid recursively packaging local artifacts.")
    packaged = {name: raw for name, raw in files.items()
                if name == ".codex-plugin/plugin.json" or name.startswith("skills/") or PurePosixPath(name).name in {"LICENSE", "LICENSE.md", "LICENSE.txt", "NOTICE"}}
    required = {".codex-plugin/plugin.json", "skills/init-repository-memory/SKILL.md"}
    if not required <= packaged.keys():
        raise ValueError("Committed plugin manifest or skill entrypoint is missing.")
    for name in packaged:
        relative_path(name)
        if private_path(name) or (PurePosixPath(name).suffix not in PUBLIC_EXTENSIONS and PurePosixPath(name).name not in {"LICENSE", "NOTICE"}):
            raise ValueError("Unsupported plugin asset; review the explicit package inventory.")
    manifest = json.loads(packaged[".codex-plugin/plugin.json"])
    if manifest.get("name") != "init-repository-knowledge" or manifest.get("skills") != "./skills/":
        raise ValueError("Plugin layout changed; review the export inventory before installation.")
    receipt = {"source_commit": report["commit"], "plugin_version": manifest["version"],
               "files": {name: hashlib.sha256(raw).hexdigest() for name, raw in sorted(packaged.items())}}
    target.mkdir(parents=True, exist_ok=False)
    for name, raw in packaged.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    (target / "PUBLIC-RELEASE.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(REPO))
    parser.add_argument("--ref", default="HEAD", help="Exact committed content to review/export; working files are not packaged.")
    parser.add_argument("--history", action="store_true", help="Also inspect all locally reachable branches/tags and commit metadata.")
    parser.add_argument("--deny-file", help="Optional local UTF-8 list of private identifiers, one per line; never copy it into this repository.")
    parser.add_argument("--output-dir", help="New clean plugin directory outside the repository. No ZIP or install is performed.")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    terms = [line.strip() for line in Path(args.deny_file).read_text(encoding="utf-8-sig").splitlines() if line.strip()] if args.deny_file else []
    report, files = audit(root, args.ref, args.history, terms)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["findings"]:
        return 1
    if args.output_dir:
        export_plugin(root, Path(args.output_dir).absolute(), files, report)
        print("Clean plugin exported with PUBLIC-RELEASE.json hashes. Human content review is still required.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValueError as exc:
        raise SystemExit(str(exc))
    except (OSError, subprocess.TimeoutExpired):
        raise SystemExit("Release input/output is inaccessible or Git timed out; inspect local access. Raw paths and process output were omitted.")
