#!/usr/bin/env python3
"""Run or score the public V1 control-arm reproduction package."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


PACKAGE = Path(__file__).resolve().parent
MANIFEST_PATH = PACKAGE / "manifest.json"
REQUESTS_PATH = PACKAGE / "requests.jsonl"


class ReproductionError(ValueError):
    """Raised when package bytes or reproduction infrastructure are invalid."""


def canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def canonical_bytes(value: object) -> bytes:
    return (canonical_json(value) + "\n").encode("ascii")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as error:
        raise ReproductionError(f"cannot hash {path}: {error}") from error
    return digest.hexdigest()


def load_object(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReproductionError(f"cannot read {label}: {error}") from error
    if not isinstance(value, dict):
        raise ReproductionError(f"{label} must contain one JSON object")
    return value


def load_requests() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        lines = REQUESTS_PATH.read_bytes().splitlines(keepends=True)
    except OSError as error:
        raise ReproductionError(f"cannot read requests: {error}") from error
    for number, raw in enumerate(lines, 1):
        if not raw.endswith(b"\n"):
            raise ReproductionError("requests JSONL must end every record with LF")
        try:
            row = json.loads(raw)
        except json.JSONDecodeError as error:
            raise ReproductionError(f"request line {number} is invalid JSON") from error
        if not isinstance(row, dict) or raw != canonical_bytes(row):
            raise ReproductionError(f"request line {number} is not canonical JSONL")
        rows.append(row)
    if len(rows) != 30 or [row.get("sequence") for row in rows] != list(range(1, 31)):
        raise ReproductionError("request slate must contain sequences 1 through 30")
    return rows


def verify_package() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest = load_object(MANIFEST_PATH, "manifest")
    if manifest.get("package_id") != "rlp-v1-control-canonical-reproduction-v1":
        raise ReproductionError("package identity mismatch")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict):
        raise ReproductionError("manifest artifacts are missing")
    for relative, expected in artifacts.items():
        path = PACKAGE / relative
        if sha256_file(path) != expected:
            raise ReproductionError(f"package artifact hash mismatch: {relative}")
    rows = load_requests()
    for row in rows:
        request = row.get("request")
        if not isinstance(request, dict):
            raise ReproductionError("request payload is missing")
        if sha256_bytes(canonical_json(request).encode("ascii")) != row.get("request_sha256"):
            raise ReproductionError(f"request {row['sequence']} hash mismatch")
    return manifest, rows


def local_endpoint(value: str) -> str:
    base = value.rstrip("/")
    parsed = urllib.parse.urlparse(base)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ReproductionError("endpoint must be local HTTP")
    return base


def http_json(url: str, payload: dict[str, Any] | None, timeout: int) -> tuple[dict[str, Any], bytes]:
    data = None if payload is None else canonical_json(payload).encode("ascii")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except (urllib.error.URLError, TimeoutError) as error:
        raise ReproductionError(f"model transport failed: {error}") from error
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ReproductionError("model response was not JSON") from error
    if not isinstance(value, dict):
        raise ReproductionError("model response was not an object")
    return value, raw


def response_path(root: Path, row: dict[str, Any]) -> Path:
    return root / row["family_id"] / f"attempt-{row['ordinal']:02d}" / "response.json"


def read_cell(root: Path, row: dict[str, Any], model_id: str) -> dict[str, Any]:
    path = response_path(root, row)
    try:
        raw = path.read_bytes()
        envelope = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        return {"available": False, "error": str(error), "response_path": str(path)}
    if not isinstance(envelope, dict) or envelope.get("model") != model_id:
        return {"available": False, "error": "response model identity mismatch", "response_path": str(path)}
    choices = envelope.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        return {"available": False, "error": "response must contain one choice", "response_path": str(path)}
    choice = choices[0]
    message = choice.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    finish_reason = choice.get("finish_reason")
    if not isinstance(content, str) or finish_reason not in {"stop", "length"}:
        return {"available": False, "error": "response content or finish reason is invalid", "response_path": str(path)}

    content_raw = content.encode("utf-8")
    parsed_sha = None
    exact_target = False
    if finish_reason == "stop":
        try:
            action = json.loads(content)
            if isinstance(action, dict):
                parsed_sha = sha256_bytes(canonical_json(action).encode("ascii"))
                exact_target = parsed_sha == row["target"]["canonical_action_sha256"]
        except json.JSONDecodeError:
            pass
    if exact_target:
        outcome = "executed_oracle_pass"
        candidate_key = row["target"]["candidate_key"]
        action_sha = parsed_sha
    else:
        outcome = "invalid_action"
        candidate_key = None
        action_sha = None

    observed = {
        "finish_reason": finish_reason,
        "outcome": outcome,
        "candidate_key": candidate_key,
        "action_sha256": action_sha,
    }
    expected = {
        key: row["expected"][key]
        for key in ("finish_reason", "outcome", "candidate_key", "action_sha256")
    }
    content_sha = sha256_bytes(content_raw)
    return {
        "available": True,
        "response_path": str(path),
        "response_sha256": sha256_bytes(raw),
        "content_sha256": content_sha,
        "parsed_action_sha256": parsed_sha,
        "observed": observed,
        "expected": expected,
        "canonical_signature_match": observed == expected,
        "content_byte_identical_to_v1": content_sha == row["expected"]["content_sha256"],
    }


def score(
    manifest: dict[str, Any],
    rows: list[dict[str, Any]],
    responses: Path,
    *,
    scope: str,
    replicator_label: str,
    hardware_label: str,
    model_sha256: str | None,
    runtime_sha256: str | None,
) -> dict[str, Any]:
    model_id = manifest["required_model"]["id"]
    cells = []
    by_family: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        result = read_cell(responses, row, model_id)
        cell = {
            "sequence": row["sequence"],
            "family_id": row["family_id"],
            "ordinal": row["ordinal"],
            "request_sha256": row["request_sha256"],
            **result,
        }
        cells.append(cell)
        by_family.setdefault(row["family_id"], []).append(cell)

    expected_stability = {
        row["family_id"]: row["stable"]
        for row in manifest["expected_result"]["family_stability"]
    }
    families = []
    for family_id in manifest["family_order"]:
        family_cells = by_family[family_id]
        stable = all(
            cell.get("available")
            and cell.get("observed", {}).get("outcome") == "executed_oracle_pass"
            for cell in family_cells
        )
        families.append({
            "family_id": family_id,
            "stable": stable,
            "expected_stable": expected_stability[family_id],
            "matches_v1": stable == expected_stability[family_id],
        })

    available = sum(bool(cell.get("available")) for cell in cells)
    canonical_matches = sum(bool(cell.get("canonical_signature_match")) for cell in cells)
    byte_matches = sum(bool(cell.get("content_byte_identical_to_v1")) for cell in cells)
    family_matches = sum(row["matches_v1"] for row in families)
    stable_count = sum(row["stable"] for row in families)
    model_hash_matches = (
        None if model_sha256 is None else model_sha256 == manifest["required_model"]["sha256"]
    )
    model_requirement_satisfied = scope != "external_reproduction" or model_hash_matches is True
    required_pass = (
        available == 30
        and canonical_matches == 30
        and family_matches == 10
        and stable_count == manifest["expected_result"]["stable_family_count"]
        and model_requirement_satisfied
    )
    if available != 30 or not model_requirement_satisfied:
        verdict = "infrastructure_unavailable"
    elif required_pass:
        verdict = "v1_control_replicated_canonical"
    else:
        verdict = "v1_control_not_replicated_canonical"

    return {
        "schema_version": 1,
        "receipt_type": "v1_control_canonical_reproduction_report",
        "package_id": manifest["package_id"],
        "package_manifest_sha256": sha256_file(MANIFEST_PATH),
        "scope": scope,
        "replicator": {
            "label": replicator_label,
            "identity_scope": "asserted_label_not_authenticated_identity",
            "hardware_label": hardware_label,
        },
        "environment": {
            "model_id": model_id,
            "model_sha256": model_sha256,
            "required_model_sha256": manifest["required_model"]["sha256"],
            "model_hash_matches": model_hash_matches,
            "runtime_sha256": runtime_sha256,
            "baseline_llama_server_sha256": manifest["baseline_runtime"]["llama_server_sha256"],
            "baseline_runtime_bundle_sha256": manifest["baseline_runtime"]["runtime_bundle_sha256"],
            "baseline_runtime_matches": (
                None
                if runtime_sha256 is None
                else runtime_sha256 == manifest["baseline_runtime"]["llama_server_sha256"]
            ),
        },
        "metrics": {
            "expected_calls": 30,
            "available_responses": available,
            "canonical_signature_matches": canonical_matches,
            "family_stability_matches": family_matches,
            "observed_stable_family_count": stable_count,
            "content_byte_identity_matches_optional": byte_matches,
        },
        "families": families,
        "cells": cells,
        "verdict": verdict,
        "required_replication_passed": required_pass,
        "claim_boundary": (
            "This source-archive self-check proves only that the package reconstructs the frozen V1 bytes; "
            "it is not external replication evidence."
            if scope == "source_archive_self_check"
            else "A passing report reproduces the V1 control acquisition vector at canonical-action-hash "
            "and family-verdict level with the exact model bytes. Raw content byte identity and "
            "baseline-runtime identity are descriptive bonuses, not required. This package does "
            "not independently reproduce V1 promotion, held-out reuse, or broad generalization."
        ),
    }


def write_report(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + f".tmp-{os.getpid()}")
    temporary.write_bytes(canonical_bytes(report))
    os.replace(temporary, path)


def run_calls(args: argparse.Namespace, manifest: dict[str, Any], rows: list[dict[str, Any]]) -> int:
    model_sha = sha256_file(args.model_file)
    runtime_sha = sha256_file(args.runtime_file)
    if model_sha != manifest["required_model"]["sha256"]:
        raise ReproductionError("model file hash does not match the frozen V1 model")
    base = local_endpoint(args.endpoint)
    model_id = manifest["required_model"]["id"]
    responses = args.output_dir / "responses"
    infrastructure_error = None
    try:
        models, _ = http_json(base + "/models", None, args.timeout)
        served_ids = {
            row.get("id") for row in models.get("data", []) if isinstance(row, dict)
        }
        if model_id not in served_ids:
            raise ReproductionError("endpoint does not serve the frozen model alias")
        for row in rows:
            envelope, raw = http_json(base + "/chat/completions", row["request"], args.timeout)
            path = response_path(responses, row)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            if envelope.get("model") != model_id:
                raise ReproductionError("response model identity mismatch")
    except ReproductionError as error:
        infrastructure_error = str(error)
    report = score(
        manifest,
        rows,
        responses,
        scope="external_reproduction",
        replicator_label=args.replicator_label,
        hardware_label=args.hardware_label,
        model_sha256=model_sha,
        runtime_sha256=runtime_sha,
    )
    if infrastructure_error is not None:
        report["infrastructure_error"] = infrastructure_error
    write_report(args.output_dir / "report.json", report)
    print(canonical_json({"verdict": report["verdict"], "report": str(args.output_dir / "report.json")}))
    return 0 if report["required_replication_passed"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("verify", help="verify package hashes and frozen request payloads")

    score_parser = subparsers.add_parser("score", help="score an existing response directory")
    score_parser.add_argument("--responses-dir", type=Path, required=True)
    score_parser.add_argument("--report", type=Path, required=True)
    score_parser.add_argument("--scope", default="source_archive_self_check")
    score_parser.add_argument("--replicator-label", default="source-archive")
    score_parser.add_argument("--hardware-label", default="not_applicable")

    run_parser = subparsers.add_parser("run", help="run 30 frozen calls and score the result")
    run_parser.add_argument("--endpoint", required=True, help="local OpenAI-compatible /v1 endpoint")
    run_parser.add_argument("--model-file", type=Path, required=True)
    run_parser.add_argument("--runtime-file", type=Path, required=True)
    run_parser.add_argument("--output-dir", type=Path, required=True)
    run_parser.add_argument("--replicator-label", required=True)
    run_parser.add_argument("--hardware-label", required=True)
    run_parser.add_argument("--timeout", type=int, default=300)

    args = parser.parse_args()
    try:
        manifest, rows = verify_package()
        if args.command == "verify":
            print(canonical_json({
                "package_id": manifest["package_id"],
                "request_count": len(rows),
                "status": "verified",
            }))
            return 0
        if args.command == "score":
            report = score(
                manifest,
                rows,
                args.responses_dir,
                scope=args.scope,
                replicator_label=args.replicator_label,
                hardware_label=args.hardware_label,
                model_sha256=None,
                runtime_sha256=None,
            )
            write_report(args.report, report)
            print(canonical_json({"verdict": report["verdict"], "report": str(args.report)}))
            return 0 if report["required_replication_passed"] else 1
        return run_calls(args, manifest, rows)
    except ReproductionError as error:
        print(f"v1_control_reproduction_error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
