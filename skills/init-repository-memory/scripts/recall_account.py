#!/usr/bin/env python3
"""Recall a known testing account by exact scope, without reading credentials or logging in."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from knowledge_catalog import ID, valid_date
from memory_io import configure_stdio, LOCAL_DIR, read_json, safe_path


ACCOUNT_FIELDS = {"service", "environment", "purposes", "username", "permissions", "credential_ref", "status", "last_verified", "expires_on"}


def select_account(bindings: dict, service: str, environment: str, purpose: str) -> dict:
    accounts = bindings.get("accounts", {})
    if not isinstance(accounts, dict):
        raise ValueError("Invalid accounts collection.")
    matches = []
    for key, value in accounts.items():
        if not isinstance(key, str) or not ID.fullmatch(key) or not isinstance(value, dict) or set(value) != ACCOUNT_FIELDS:
            raise ValueError("Invalid account fields; store credential references, never password/token values.")
        for field in ("service", "environment", "username", "permissions", "credential_ref", "status"):
            if not isinstance(value[field], str) or not value[field].strip():
                raise ValueError("Account identity, scope and credential reference must be explicit.")
        if not isinstance(value["purposes"], list) or any(not isinstance(item, str) or not item for item in value["purposes"]):
            raise ValueError("Account purposes must be explicit IDs.")
        if not re.fullmatch(r"(?:env|keychain|vault|password-manager|config|manual):[^\r\n]+", value["credential_ref"]):
            raise ValueError("Use a credential-store reference with a supported prefix.")
        if not valid_date(value["last_verified"], optional=True) or not valid_date(value["expires_on"], optional=True):
            raise ValueError("Invalid account review/expiry date.")
        if value["status"] not in {"unknown", "user-confirmed", "verified", "disabled", "expired"}:
            raise ValueError("Invalid account status.")
        if value["status"] == "verified" and (value["last_verified"] is None or value["last_verified"] > date.today().isoformat()):
            raise ValueError("Verified account needs a non-future verification date.")
        if value["service"] == service and value["environment"] == environment and purpose in value["purposes"]:
            if value["status"] in {"unknown", "disabled", "expired"} or (value["expires_on"] and value["expires_on"] < date.today().isoformat()):
                continue
            matches.append({"id": key, **value})
    if len(matches) != 1:
        raise ValueError("No unique usable account in this service/environment/purpose. Check remembered context; clarify only the missing or conflicting choice.")
    return matches[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--service", required=True)
    parser.add_argument("--environment", required=True)
    parser.add_argument("--purpose", required=True)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    try:
        result = select_account(read_json(safe_path(root, f"{LOCAL_DIR}/bindings.json")), args.service, args.environment, args.purpose)
    except OSError:
        raise ValueError("Local account bindings are unavailable. Account choice remains unknown.")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("Remembered identity only. Credentials were not resolved and no authentication was attempted.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    configure_stdio()
    try:
        raise SystemExit(main())
    except ValueError as exc:
        raise SystemExit(str(exc))
