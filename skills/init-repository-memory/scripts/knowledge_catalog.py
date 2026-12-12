"""Small typed evidence model. Metadata is portable; connection bindings stay local."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional
import shutil

from memory_io import BACKUP_DIR, LOCAL_DIR, read_json, relative_path, safe_path, write_text_atomic, reject_credential_text


CATALOG = "knowledge/catalog.json"
COLLECTIONS = ("sources", "services", "scenarios", "claims")
ID = re.compile(r"[a-z][a-z0-9._-]{0,95}\Z")
FIELDS = {
    "sources": {"id", "kind", "role", "scope", "environment", "location", "snapshot", "captured_at"},
    "services": {"id", "name", "code_sources", "connections"},
    "scenarios": {"id", "name", "domain", "summary", "doc", "aliases", "services", "depends_on", "owner"},
    "claims": {"id", "subject", "statement", "kind", "environment", "status", "data_kind", "evidence", "checked_at", "review_after", "supersedes"},
}


def empty_catalog() -> dict:
    return {"generated_by": "init-repository-knowledge", "schema_version": 1, **{key: [] for key in COLLECTIONS}}


def catalog_path(root: Path, docs_dir: str) -> Path:
    return safe_path(root, f"{docs_dir}/{CATALOG}")


def load_catalog(root: Path, docs_dir: str) -> Optional[dict]:
    path = catalog_path(root, docs_dir)
    return read_json(path) if path.exists() else None


def git(root: Path, *args: str, optional: bool = False) -> bytes:
    try:
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=30)
    except FileNotFoundError:
        if optional:
            return b""
        raise ValueError("Git is unavailable; source version was not verified.")
    except subprocess.TimeoutExpired:
        raise ValueError("Git inspection timed out; source version was not verified.")
    if result.returncode and not optional:
        # stderr can contain private repository URLs and paths.
        raise ValueError("Git inspection failed; check repository access and HEAD locally.")
    return result.stdout if result.returncode == 0 else b""


def prepare_private_storage(root: Path) -> None:
    """Protect before writing. An ignore rule cannot untrack an existing secret."""
    ignore = safe_path(root, ".gitignore")
    safe_path(root, f"{LOCAL_DIR}/bindings.json")
    if shutil.which("git") and git(root, "rev-parse", "--is-inside-work-tree", optional=True).strip() == b"true":
        if git(root, "ls-files", "-z", "--", LOCAL_DIR, BACKUP_DIR, ".repository-memory.lock"):
            raise ValueError("Private memory files are already tracked. Review and untrack them before continuing; ignoring does not remove Git history.")
    text = ignore.read_text(encoding="utf-8-sig") if ignore.exists() else ""
    rules = [f"/{BACKUP_DIR}/", f"/{LOCAL_DIR}/", "/.repository-memory.lock"]
    # Append after existing negations so the local folder cannot be re-included.
    suffix = "\n".join(rules) + "\n"
    if not text.endswith(suffix):
        write_text_atomic(ignore, text.rstrip() + "\n\n# Private repository memory bindings\n" + suffix, root)


def resolve_location(root: Path, location: dict) -> Path:
    if set(location) == {"path"}:
        return safe_path(root, location["path"])
    if set(location) != {"binding"} or not ID.fullmatch(str(location["binding"])):
        raise ValueError("Source location must contain one relative path or binding ID.")
    bindings = read_json(safe_path(root, f"{LOCAL_DIR}/bindings.json"))
    paths = bindings.get("paths", {})
    value = paths.get(location["binding"]) if isinstance(paths, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Local path binding is missing.")
    path = Path(value)
    if not path.is_absolute():
        raise ValueError("Local path bindings must be absolute.")
    # Explicit local bindings may point outside the knowledge repository.
    # Refuse linked ancestors to avoid silently following a changed destination.
    from memory_io import is_reparse_point
    if any(is_reparse_point(part) for part in [path, *path.parents]):
        raise ValueError("Local source binding traverses a symlink or reparse point.")
    return path


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git_snapshot(path: Path, docs_dir: str = "docs") -> dict:
    top = Path(git(path, "rev-parse", "--show-toplevel").decode("utf-8").strip()).resolve()
    if top != path.resolve():
        raise ValueError("Git source must bind the repository root, not a subdirectory.")
    commit = git(path, "rev-parse", "--verify", "HEAD").decode("ascii").strip()
    branch = git(path, "symbolic-ref", "--quiet", "--short", "HEAD", optional=True).decode("utf-8").strip() or "detached"
    excludes = [docs_dir, LOCAL_DIR, "AGENTS.md", ".init-repository-knowledge-state.json", ".repository-memory.lock"]
    pathspec = [".", *[f":(exclude){item}" for item in excludes]]
    staged = git(path, "diff", "--cached", "--binary", "--no-ext-diff", "--no-textconv", "HEAD", "--", *pathspec)
    unstaged = git(path, "diff", "--binary", "--no-ext-diff", "--no-textconv", "--", *pathspec)
    untracked = git(path, "ls-files", "-z", "--others", "--exclude-standard", "--", *pathspec)
    digest = hashlib.sha256(staged + b"\0" + unstaged)
    for raw in sorted(filter(None, untracked.split(b"\0"))):
        name = raw.decode("utf-8")
        source = safe_path(path, name)
        digest.update(raw + b"\0" + file_hash(source).encode("ascii"))
    return {"commit": commit, "branch": branch, "dirty": bool(staged or unstaged or untracked), "worktree_sha256": digest.hexdigest()}


def capture_snapshot(root: Path, source: dict, docs_dir: str) -> dict:
    location = resolve_location(root, source["location"])
    if source["kind"] == "file":
        return {"sha256": file_hash(location)}
    return git_snapshot(location, docs_dir if location.resolve() == root.resolve() else "docs")


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def valid_date(value, optional: bool = False) -> bool:
    if value is None and optional:
        return True
    try:
        date.fromisoformat(value)
        return True
    except (TypeError, ValueError):
        return False


def valid_timestamp(value) -> bool:
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return stamp.tzinfo is not None and stamp <= datetime.now(timezone.utc)
    except (AttributeError, TypeError, ValueError):
        return False


def string_list(value) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and item for item in value) and len(value) == len(set(value))


def enum_value(value, options) -> bool:
    return isinstance(value, str) and value in options


def validate_catalog(root: Path, docs_dir: str, payload: dict) -> list[str]:
    try:
        reject_credential_text(json.dumps(payload, ensure_ascii=False))
    except ValueError:
        return ["Credential-shaped catalog content; replace literal credentials with local references."]
    errors = []
    if payload.get("schema_version") != 1 or payload.get("generated_by") != "init-repository-knowledge" or set(payload) != {"schema_version", "generated_by", *COLLECTIONS}:
        return ["Unsupported knowledge catalog schema or fields; migrate explicitly."]
    objects = {}
    groups = {}
    for collection in COLLECTIONS:
        rows = payload[collection]
        if not isinstance(rows, list):
            return [f"{collection} must be an array."]
        for row in rows:
            if not isinstance(row, dict) or set(row) != FIELDS[collection]:
                errors.append(f"{collection}: missing or unknown fields; consult evidence-model.md.")
                continue
            key = row["id"]
            if not isinstance(key, str) or not ID.fullmatch(key) or key in objects:
                errors.append(f"{collection}: invalid or duplicate identity.")
                continue
            objects[key] = row
            groups[key] = collection
    if errors:
        return errors

    errors.extend(validate_sources(payload["sources"], root))
    errors.extend(validate_services(payload["services"], objects, groups))
    errors.extend(validate_scenarios(payload["scenarios"], root, groups))
    errors.extend(validate_claims(payload["claims"], objects, groups))
    return errors


def validate_references(values, group: str, label: str, groups: dict) -> list[str]:
    if not string_list(values) or any(groups.get(value) != group for value in values):
        return [f"{label}: invalid, duplicate or dangling {group} reference."]
    return []


def validate_sources(rows: list, root: Path) -> list[str]:
    errors = []
    for source in rows:
        key = source["id"]
        if not enum_value(source["kind"], {"file", "git"}) or not enum_value(source["role"], {"code", "spec", "runtime", "test", "observation"}) or not enum_value(source["scope"], {"current", "historical"}):
            errors.append(f"{key}: invalid source kind, role or scope.")
        if not isinstance(source["environment"], str) or not ID.fullmatch(source["environment"]):
            errors.append(f"{key}: invalid environment ID.")
        location = source["location"]
        try:
            if not isinstance(location, dict) or len(location) != 1:
                raise ValueError()
            if "path" in location:
                safe_path(root, location["path"])
            elif "binding" not in location or not ID.fullmatch(location["binding"]):
                raise ValueError()
        except (TypeError, ValueError, SystemExit):
            errors.append(f"{key}: invalid or unsafe location; use a local binding for private paths.")
        snapshot = source["snapshot"]
        fields = {"sha256"} if source["kind"] == "file" else {"commit", "branch", "dirty", "worktree_sha256"}
        if not isinstance(snapshot, dict) or set(snapshot) != fields:
            errors.append(f"{key}: invalid snapshot fields.")
        elif source["kind"] == "file":
            if not re.fullmatch(r"[0-9a-f]{64}", str(snapshot["sha256"])):
                errors.append(f"{key}: invalid file fingerprint.")
        elif not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", str(snapshot["commit"])) or not isinstance(snapshot["dirty"], bool) or not isinstance(snapshot["branch"], str) or not re.fullmatch(r"[0-9a-f]{64}", str(snapshot["worktree_sha256"])):
            errors.append(f"{key}: invalid Git snapshot.")
        if not valid_timestamp(source["captured_at"]):
            errors.append(f"{key}: captured_at must be a past or present timestamp with timezone.")
    return errors


def validate_services(rows: list, objects: dict, groups: dict) -> list[str]:
    errors = []
    for service in rows:
        key = service["id"]
        errors.extend(validate_references(service["code_sources"], "sources", key, groups))
        if string_list(service["code_sources"]) and any(objects.get(item, {}).get("role") != "code" for item in service["code_sources"]):
            errors.append(f"{key}: code_sources must reference code evidence.")
        if not isinstance(service["name"], str) or not service["name"].strip() or not isinstance(service["connections"], list):
            errors.append(f"{key}: invalid service name or connections.")
            continue
        environments = set()
        for connection in service["connections"]:
            if not isinstance(connection, dict) or set(connection) != {"environment", "binding", "deployment"}:
                errors.append(f"{key}: invalid connection fields.")
                continue
            env, binding = connection["environment"], connection["binding"]
            if not isinstance(env, str) or not ID.fullmatch(env) or env in environments or not isinstance(binding, str) or not ID.fullmatch(binding):
                errors.append(f"{key}: invalid/duplicate environment or binding ID.")
                continue
            environments.add(env)
            deployed = connection["deployment"]
            if not isinstance(deployed, dict) or set(deployed) != {"status", "artifact", "evidence", "observed_at"}:
                errors.append(f"{key}: invalid deployment fields.")
                continue
            evidence = deployed["evidence"]
            reference_errors = validate_references(evidence, "sources", key, groups)
            errors.extend(reference_errors)
            has_runtime = not reference_errors and any(
                objects[item]["role"] == "runtime" and objects[item]["environment"] == env
                for item in evidence
            )
            status = deployed["status"]
            if not enum_value(status, {"unknown", "not-deployed", "observed"}):
                errors.append(f"{key}: invalid deployment status.")
            elif status == "not-deployed" and not has_runtime:
                errors.append(f"{key}: not-deployed needs runtime evidence in {env}. Use unknown without it.")
            artifact = deployed["artifact"]
            observed_at = deployed["observed_at"]
            if status == "observed":
                if not has_runtime or not valid_timestamp(observed_at) or not isinstance(artifact, str) or not artifact.strip():
                    errors.append(f"{key}: observed deployment needs an artifact, timestamp and runtime evidence in the same environment.")
            elif artifact is not None or observed_at is not None:
                errors.append(f"{key}: unobserved deployment must not claim an artifact or observation time.")
    return errors


def validate_scenarios(rows: list, root: Path, groups: dict) -> list[str]:
    errors = []
    for scenario in rows:
        key = scenario["id"]
        for field in ("name", "domain", "summary", "owner"):
            if not isinstance(scenario[field], str) or not scenario[field].strip():
                errors.append(f"{key}: {field} must be explicit (use 'unassigned' for unknown owner).")
        if not string_list(scenario["aliases"]):
            errors.append(f"{key}: invalid aliases.")
        errors.extend(validate_references(scenario["services"], "services", key, groups))
        errors.extend(validate_references(scenario["depends_on"], "scenarios", key, groups))
        try:
            if not safe_path(root, scenario["doc"]).is_file():
                raise ValueError()
        except (TypeError, ValueError, SystemExit):
            errors.append(f"{key}: scenario document is missing or unsafe.")
    return errors


def validate_claims(rows: list, objects: dict, groups: dict) -> list[str]:
    errors = []
    for claim in rows:
        key = claim["id"]
        if not isinstance(claim["subject"], str) or groups.get(claim["subject"]) not in {"scenarios", "services"}:
            errors.append(f"{key}: claim subject must reference a scenario or service.")
        if not isinstance(claim["statement"], str) or not claim["statement"].strip():
            errors.append(f"{key}: statement is required.")
        if not enum_value(claim["kind"], {"design", "implementation", "runtime"}) or not enum_value(claim["status"], {"unknown", "inferred", "verified", "conflicted", "retired"}) or not enum_value(claim["data_kind"], {"real", "simulated", "mixed", "historical", "unknown", "not-applicable"}):
            errors.append(f"{key}: invalid claim kind, status or data provenance.")
        if not isinstance(claim["environment"], str) or not ID.fullmatch(claim["environment"]):
            errors.append(f"{key}: invalid environment ID.")
        evidence = claim["evidence"]
        if not isinstance(evidence, list) or any(not isinstance(item, dict) or set(item) != {"source", "locator"} or not isinstance(item["source"], str) or groups.get(item["source"]) != "sources" or not isinstance(item["locator"], str) or not item["locator"].strip() for item in evidence):
            errors.append(f"{key}: evidence needs source IDs and exact locators.")
            evidence = []
        if not valid_date(claim["checked_at"], optional=True) or not valid_date(claim["review_after"], optional=True):
            errors.append(f"{key}: invalid review dates.")
        if claim["status"] == "verified":
            if not evidence or not valid_date(claim["checked_at"]) or claim["checked_at"] > date.today().isoformat():
                errors.append(f"{key}: verified claims need evidence and a non-future check date.")
            if valid_date(claim["review_after"]) and claim["review_after"] < date.today().isoformat():
                errors.append(f"{key}: review is overdue; recheck before reuse.")
            if claim["kind"] == "runtime" and not any(objects[item["source"]]["role"] == "runtime" and objects[item["source"]]["environment"] == claim["environment"] for item in evidence):
                errors.append(f"{key}: runtime claim lacks runtime evidence in its environment.")
        errors.extend(validate_references(claim["supersedes"], "claims", key, groups))
        if string_list(claim["supersedes"]):
            for prior in claim["supersedes"]:
                if prior == key or objects.get(prior, {}).get("status") != "retired" or objects.get(prior, {}).get("subject") != claim["subject"]:
                    errors.append(f"{key}: superseded claim must be retired and belong to the same subject.")
    return errors


def check_sources(root: Path, docs_dir: str, payload: dict, selected: Optional[set] = None) -> list[str]:
    errors = []
    for source in payload["sources"]:
        if source["scope"] != "current" or (selected is not None and source["id"] not in selected):
            continue
        key = source["id"]
        try:
            snapshot = capture_snapshot(root, source, docs_dir)
            if snapshot != source["snapshot"]:
                errors.append(f"{key}: source drift; inspect the change, create a new source ID and review dependent claims. Do not merely replace the fingerprint.")
        except (OSError, ValueError, SystemExit):
            errors.append(f"{key}: source unavailable or unsafe; current facts are unverified.")
    return errors


def affected_subjects(payload: dict, source_ids: set) -> list[str]:
    subjects = {claim["subject"] for claim in payload["claims"] if any(item["source"] in source_ids for item in claim["evidence"])}
    subjects.update(service["id"] for service in payload["services"] if set(service["code_sources"]) & source_ids or any(set(conn["deployment"]["evidence"]) & source_ids for conn in service["connections"]))
    # Reverse dependency closure with a visited set; cycles never trigger an infinite walk.
    while True:
        added = {scene["id"] for scene in payload["scenarios"] if set(scene["services"] + scene["depends_on"]) & subjects} - subjects
        if not added:
            return sorted(subjects)
        subjects.update(added)


def label_matches(label: str, task: str) -> bool:
    if re.search(r"[\u3400-\u9fff]", label):
        return label.casefold() in task.casefold()
    return re.search(r"(?<![\w.-])" + re.escape(label) + r"(?![\w.-])", task, re.IGNORECASE) is not None


def query_knowledge(root: Path, docs_dir: str, task: str) -> tuple[list[str], list[str]]:
    payload = load_catalog(root, docs_dir)
    if payload is None:
        return ["Knowledge catalog is not enabled; source freshness is unverified."], []
    errors = validate_catalog(root, docs_dir, payload)
    if errors:
        return [], errors
    scenes = []
    for scene in payload["scenarios"]:
        labels = [scene["id"], scene["name"], scene["domain"], *scene["aliases"]]
        if not task or any(label_matches(label, task) for label in labels):
            scenes.append(scene)
    rows = [f"{scene['id']} [{scene['domain']}]: {scene['summary']} -> `{scene['doc']}`; direct dependencies: {', '.join(scene['depends_on']) or 'none declared'}" for scene in scenes[:12]]
    if len(scenes) > 12:
        rows.append("More than 12 matches; narrow the domain or scenario ID.")
    selected = {scene["id"] for scene in scenes[:12]}
    selected.update(service for scene in scenes[:12] for service in scene["services"])
    sources = set()
    for claim in payload["claims"]:
        if claim["subject"] in selected:
            rows.append(f"{claim['id']}: {claim['status']}, {claim['kind']}, environment={claim['environment']}, data={claim['data_kind']}; evidence=" + ", ".join(f"{item['source']} ({item['locator']})" for item in claim["evidence"]))
            sources.update(item["source"] for item in claim["evidence"])
    for service in payload["services"]:
        if service["id"] in selected:
            sources.update(service["code_sources"])
            for conn in service["connections"]:
                sources.update(conn["deployment"]["evidence"])
                rows.append(f"{service['id']}: {conn['environment']} deployment={conn['deployment']['status']}; local connection reference={conn['binding']}")
    errors.extend(check_sources(root, docs_dir, payload, sources))
    for source in payload["sources"]:
        if source["id"] in sources:
            rows.append(f"{source['id']}: {source['kind']}, {source['scope']}; locator={source['location']}; snapshot={source['snapshot']}")
    rows.append("Read the full matching scene and only necessary dependencies; no match means a coverage gap, not absence of impact. Hash checks do not prove semantic truth.")
    return rows, errors
