#!/usr/bin/env python3
"""Compile deterministic exact-recurrence keys from pre-fix bug cards."""

from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import sys
from pathlib import PurePosixPath


SCHEMA_VERSION = 1
IDENTIFIER_RE = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$.#:\-/]*$")
SPACE_RE = re.compile(r"\s+")
LINE_COLUMN_RE = re.compile(r":\d+(?::\d+)?$")


def canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def normalize_repository(value: object) -> str:
    text = str(value or "").strip()
    text = re.sub(r"^(?:https?://|ssh://git@|git@)", "", text, flags=re.I)
    text = text.replace(":", "/", 1) if text.lower().startswith("github.com:") else text
    text = text.rstrip("/")
    if text.endswith(".git"):
        text = text[:-4]
    text = text.lower()
    match = re.fullmatch(r"github\.com/([^/]+)/([^/]+)", text)
    if not match:
        raise ValueError("repository_identity must be github.com/<owner>/<repo>")
    return f"github.com/{match.group(1)}/{match.group(2)}"


def normalize_path(value: object) -> str:
    text = str(value or "").strip().replace("\\", "/")
    text = LINE_COLUMN_RE.sub("", text)
    if not text or text.startswith("/") or re.match(r"^[A-Za-z]:/", text):
        raise ValueError("owning_path must be a non-empty repository-relative path")
    normalized = posixpath.normpath(text)
    if normalized in (".", "..") or normalized.startswith("../"):
        raise ValueError("owning_path escapes repository root")
    if any(part in ("", ".", "..") for part in PurePosixPath(normalized).parts):
        raise ValueError("owning_path is not canonical")
    return normalized


def normalize_symbol(value: object) -> str:
    text = str(value or "").strip()
    if not text or not IDENTIFIER_RE.fullmatch(text):
        raise ValueError("owning_symbol_or_api must be one exact identifier")
    return text


def normalize_invariant_part(value: object, field: str) -> str:
    text = SPACE_RE.sub(" ", str(value or "").strip().lower())
    if not text:
        raise ValueError(f"invariant.{field} is required")
    if any(char in text for char in "\r\n\t"):
        raise ValueError(f"invariant.{field} contains control whitespace")
    return text


def compile_card(card: object) -> dict[str, object]:
    if not isinstance(card, dict):
        return {"status": "recurrence_key_unassignable", "reason": "card_not_object"}

    card_id = str(card.get("card_id") or "").strip()
    if not card_id:
        return {"status": "recurrence_key_unassignable", "reason": "card_id_missing"}

    try:
        invariant = card.get("invariant")
        if not isinstance(invariant, dict):
            raise ValueError("invariant must be a structured object")
        key = {
            "canonical_repository_identity": normalize_repository(card.get("repository_identity")),
            "repository_relative_owning_production_path": normalize_path(card.get("owning_path")),
            "owning_production_symbol_or_exported_api": normalize_symbol(
                card.get("owning_symbol_or_api")
            ),
            "normalized_violated_invariant_signature": {
                "error_or_assertion_class": normalize_invariant_part(
                    invariant.get("error_or_assertion_class"), "error_or_assertion_class"
                ),
                "operation": normalize_invariant_part(invariant.get("operation"), "operation"),
                "expected_relation": normalize_invariant_part(
                    invariant.get("expected_relation"), "expected_relation"
                ),
            },
        }
    except ValueError as error:
        return {
            "card_id": card_id,
            "status": "recurrence_key_unassignable",
            "reason": str(error),
        }

    key_json = canonical_json(key)
    return {
        "card_id": card_id,
        "status": "assignable",
        "recurrence_key": key,
        "recurrence_key_sha256": hashlib.sha256(key_json.encode("ascii")).hexdigest(),
    }


def run(input_path: str, output_path: str) -> None:
    source = sys.stdin if input_path == "-" else open(input_path, "r", encoding="utf-8")
    try:
        rows = []
        seen_ids = set()
        for line_number, raw in enumerate(source, start=1):
            if not raw.strip():
                continue
            try:
                card = json.loads(raw)
            except json.JSONDecodeError as error:
                rows.append(
                    {
                        "line_number": line_number,
                        "status": "recurrence_key_unassignable",
                        "reason": f"invalid_json:{error.msg}",
                    }
                )
                continue
            result = compile_card(card)
            card_id = result.get("card_id")
            if card_id and card_id in seen_ids:
                result = {
                    "card_id": card_id,
                    "status": "recurrence_key_unassignable",
                    "reason": "duplicate_card_id",
                }
            if card_id:
                seen_ids.add(card_id)
            rows.append(result)
    finally:
        if source is not sys.stdin:
            source.close()

    payload = {
        "schema_version": SCHEMA_VERSION,
        "compiler": "compile_exact_recurrence_keys.py",
        "cards_seen": len(rows),
        "assignable": sum(row.get("status") == "assignable" for row in rows),
        "unassignable": sum(row.get("status") != "assignable" for row in rows),
        "rows": rows,
    }
    rendered = canonical_json(payload) + "\n"
    if output_path == "-":
        sys.stdout.write(rendered)
    else:
        with open(output_path, "w", encoding="ascii", newline="\n") as target:
            target.write(rendered)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="JSONL card input or - for stdin")
    parser.add_argument("--output", required=True, help="canonical JSON output or - for stdout")
    args = parser.parse_args()
    run(args.input, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
