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
REPORT_CLASS_SCOPES = {
    "self_run": (
        "The package author or an affiliated operator controls this run. An agent "
        "using that operator's infrastructure remains part of the self-run."
    ),
    "platform_attested": (
        "A third-party platform attests execution, but no unaffiliated authenticated "
        "principal is bound to the report."
    ),
    "independent": (
        "An unaffiliated principal claims responsibility for this run. The claim "
        "remains asserted until separately authenticated."
    ),
}
ALLOWED_SCOPES = {"external_reproduction", "source_archive_self_check"}
VERDICTS = {
    "v1_control_replicated_canonical",
    "v1_control_not_replicated_canonical",
    "infrastructure_unavailable",
}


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


def nonblank(value: str | None, label: str) -> str:
    if value is None or not value.strip():
        raise ReproductionError(f"{label} must be nonblank")
    return value.strip()


def public_evidence_uri(value: str | None, label: str, *, required: bool = False) -> str | None:
    if value is None:
        if required:
            raise ReproductionError(f"{label} is required")
        return None
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ReproductionError(f"{label} must be an absolute HTTPS URI")
    return value


def optional_sha256(value: str | None, label: str, *, required: bool = False) -> str | None:
    if value is None:
        if required:
            raise ReproductionError(f"{label} is required")
        return None
    if len(value) != 64 or any(character not in "0123456789abcdef" for character in value):
        raise ReproductionError(f"{label} must be a lowercase SHA-256 digest")
    return value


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
    reported_path = str(
        Path("responses") / row["family_id"] / f"attempt-{row['ordinal']:02d}" / "response.json"
    )
    try:
        raw = path.read_bytes()
        envelope = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        return {"available": False, "error": str(error), "response_path": reported_path}
    if not isinstance(envelope, dict) or envelope.get("model") != model_id:
        return {"available": False, "error": "response model identity mismatch", "response_path": reported_path}
    choices = envelope.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        return {"available": False, "error": "response must contain one choice", "response_path": reported_path}
    choice = choices[0]
    message = choice.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    finish_reason = choice.get("finish_reason")
    if not isinstance(content, str) or finish_reason not in {"stop", "length"}:
        return {"available": False, "error": "response content or finish reason is invalid", "response_path": reported_path}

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
        "response_path": reported_path,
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
    report_class: str,
    replicator_label: str,
    hardware_label: str,
    model_sha256: str | None,
    runtime_sha256: str | None,
    platform_attestation_uri: str | None = None,
    platform_attestation_sha256: str | None = None,
    identity_evidence_uri: str | None = None,
    identity_evidence_sha256: str | None = None,
) -> dict[str, Any]:
    if scope not in ALLOWED_SCOPES:
        raise ReproductionError(f"unknown report scope: {scope}")
    replicator_label = nonblank(replicator_label, "replicator label")
    hardware_label = nonblank(hardware_label, "hardware label")
    platform_attestation_uri = public_evidence_uri(
        platform_attestation_uri,
        "platform attestation URI",
        required=report_class == "platform_attested",
    )
    platform_attestation_sha256 = optional_sha256(
        platform_attestation_sha256,
        "platform attestation SHA-256",
        required=report_class == "platform_attested",
    )
    if report_class != "platform_attested" and (
        platform_attestation_uri is not None or platform_attestation_sha256 is not None
    ):
        raise ReproductionError("platform attestation fields require platform_attested class")
    identity_evidence_uri = public_evidence_uri(
        identity_evidence_uri,
        "identity evidence URI",
    )
    identity_evidence_sha256 = optional_sha256(
        identity_evidence_sha256,
        "identity evidence SHA-256",
        required=identity_evidence_uri is not None,
    )
    if identity_evidence_sha256 is not None and identity_evidence_uri is None:
        raise ReproductionError("identity evidence SHA-256 requires an identity evidence URI")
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

    if report_class not in REPORT_CLASS_SCOPES:
        raise ReproductionError(f"unknown report class: {report_class}")
    if report_class == "self_run":
        milestone_status = "not_eligible_self_run"
    elif report_class == "platform_attested":
        milestone_status = "not_eligible_platform_attested"
    elif required_pass:
        milestone_status = "pending_authenticated_principal_binding"
    else:
        milestone_status = "pending_passing_verdict"

    return {
        "schema_version": 1,
        "receipt_type": "v1_control_canonical_reproduction_report",
        "package_id": manifest["package_id"],
        "package_manifest_sha256": sha256_file(MANIFEST_PATH),
        "scope": scope,
        "report_class": report_class,
        "report_class_scope": REPORT_CLASS_SCOPES[report_class],
        "replicator": {
            "label": replicator_label,
            "identity_scope": "asserted_label_not_authenticated_identity",
            "hardware_label": hardware_label,
            "platform_attestation_uri": platform_attestation_uri,
            "platform_attestation_sha256": platform_attestation_sha256,
            "identity_evidence_uri": identity_evidence_uri,
            "identity_evidence_sha256": identity_evidence_sha256,
        },
        "environment": {
            "model_id": model_id,
            "model_sha256": model_sha256,
            "required_model_sha256": manifest["required_model"]["sha256"],
            "model_hash_matches": model_hash_matches,
            "runtime_sha256": runtime_sha256,
            "endpoint_binding_scope": (
                "served_alias_checked_supplied_files_hashed_process_paths_not_api_attested"
            ),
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
        "independent_reproduction_milestone": {
            "status": milestone_status,
            "authenticated_principal_required": True,
            "note": (
                "The runner records a self-selected provenance class. It does not "
                "authenticate the replicator or independently award the milestone."
            ),
        },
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


def validate_report(report: dict[str, Any]) -> None:
    manifest = load_object(MANIFEST_PATH, "manifest")
    requests = load_requests()
    required = {
        "schema_version", "receipt_type", "package_id", "package_manifest_sha256",
        "scope", "report_class", "report_class_scope", "replicator", "environment",
        "metrics", "families", "cells", "verdict", "required_replication_passed",
        "independent_reproduction_milestone", "claim_boundary",
    }
    missing = sorted(required - report.keys())
    if missing:
        raise ReproductionError(f"report is missing required fields: {', '.join(missing)}")
    if report.get("schema_version") != 1:
        raise ReproductionError("report schema version mismatch")
    if report.get("receipt_type") != "v1_control_canonical_reproduction_report":
        raise ReproductionError("report receipt type mismatch")
    if report.get("package_id") != "rlp-v1-control-canonical-reproduction-v1":
        raise ReproductionError("report package identity mismatch")
    digest = report.get("package_manifest_sha256")
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ReproductionError("report manifest digest is invalid")
    if digest != sha256_file(MANIFEST_PATH):
        raise ReproductionError("report manifest digest does not match this package")
    if report.get("scope") not in ALLOWED_SCOPES:
        raise ReproductionError("report scope is invalid")
    report_class = report.get("report_class")
    if report_class not in REPORT_CLASS_SCOPES:
        raise ReproductionError("report class is invalid")
    if report.get("report_class_scope") != REPORT_CLASS_SCOPES[report_class]:
        raise ReproductionError("report class scope mismatch")

    replicator = report.get("replicator")
    if not isinstance(replicator, dict):
        raise ReproductionError("report replicator is invalid")
    nonblank(replicator.get("label"), "replicator label")
    nonblank(replicator.get("hardware_label"), "hardware label")
    if replicator.get("identity_scope") != "asserted_label_not_authenticated_identity":
        raise ReproductionError("report identity scope mismatch")
    public_evidence_uri(
        replicator.get("platform_attestation_uri"),
        "platform attestation URI",
        required=report_class == "platform_attested",
    )
    optional_sha256(
        replicator.get("platform_attestation_sha256"),
        "platform attestation SHA-256",
        required=report_class == "platform_attested",
    )
    if report_class != "platform_attested" and (
        replicator.get("platform_attestation_uri") is not None
        or replicator.get("platform_attestation_sha256") is not None
    ):
        raise ReproductionError("platform attestation fields require platform_attested class")
    identity_uri = public_evidence_uri(
        replicator.get("identity_evidence_uri"), "identity evidence URI"
    )
    identity_sha = optional_sha256(
        replicator.get("identity_evidence_sha256"),
        "identity evidence SHA-256",
        required=identity_uri is not None,
    )
    if identity_sha is not None and identity_uri is None:
        raise ReproductionError("identity evidence SHA-256 requires an identity evidence URI")

    environment = report.get("environment")
    if not isinstance(environment, dict):
        raise ReproductionError("report environment is invalid")
    if environment.get("model_id") != manifest["required_model"]["id"]:
        raise ReproductionError("report model identity mismatch")
    model_sha = optional_sha256(environment.get("model_sha256"), "report model SHA-256")
    required_model_sha = optional_sha256(
        environment.get("required_model_sha256"), "required model SHA-256", required=True
    )
    if required_model_sha != manifest["required_model"]["sha256"]:
        raise ReproductionError("report required model digest mismatch")
    expected_model_match = None if model_sha is None else model_sha == required_model_sha
    if environment.get("model_hash_matches") is not expected_model_match:
        raise ReproductionError("report model-hash comparison is inconsistent")
    runtime_sha = optional_sha256(environment.get("runtime_sha256"), "report runtime SHA-256")
    baseline_runtime_sha = optional_sha256(
        environment.get("baseline_llama_server_sha256"),
        "baseline runtime SHA-256",
        required=True,
    )
    if baseline_runtime_sha != manifest["baseline_runtime"]["llama_server_sha256"]:
        raise ReproductionError("report baseline runtime digest mismatch")
    optional_sha256(
        environment.get("baseline_runtime_bundle_sha256"),
        "baseline runtime bundle SHA-256",
        required=True,
    )
    expected_runtime_match = None if runtime_sha is None else runtime_sha == baseline_runtime_sha
    if environment.get("baseline_runtime_matches") is not expected_runtime_match:
        raise ReproductionError("report runtime comparison is inconsistent")
    nonblank(environment.get("endpoint_binding_scope"), "endpoint binding scope")

    metrics = report.get("metrics")
    if not isinstance(metrics, dict):
        raise ReproductionError("report metrics are invalid")
    metric_names = (
        "expected_calls", "available_responses", "canonical_signature_matches",
        "family_stability_matches", "observed_stable_family_count",
        "content_byte_identity_matches_optional",
    )
    if any(type(metrics.get(name)) is not int for name in metric_names):
        raise ReproductionError("report metrics must be integers")
    if metrics["expected_calls"] != 30:
        raise ReproductionError("report expected call count mismatch")
    for name in ("available_responses", "canonical_signature_matches", "content_byte_identity_matches_optional"):
        if not 0 <= metrics[name] <= 30:
            raise ReproductionError(f"report metric is out of range: {name}")
    if not 0 <= metrics["family_stability_matches"] <= 10:
        raise ReproductionError("report family stability count is out of range")
    if not 0 <= metrics["observed_stable_family_count"] <= 10:
        raise ReproductionError("report stable-family count is out of range")

    families = report.get("families")
    cells = report.get("cells")
    if not isinstance(families, list) or len(families) != 10:
        raise ReproductionError("report must contain ten families")
    if not isinstance(cells, list) or len(cells) != 30:
        raise ReproductionError("report must contain thirty cells")
    expected_stability = {
        row["family_id"]: row["stable"]
        for row in manifest["expected_result"]["family_stability"]
    }
    family_ids = []
    for expected_family_id, family in zip(manifest["family_order"], families):
        if not isinstance(family, dict) or any(
            type(family.get(name)) is not bool
            for name in ("stable", "expected_stable", "matches_v1")
        ):
            raise ReproductionError("report family record is invalid")
        family_id = nonblank(family.get("family_id"), "family id")
        if family_id != expected_family_id:
            raise ReproductionError("report family order or identity mismatch")
        if family["expected_stable"] is not expected_stability[family_id]:
            raise ReproductionError("report expected family stability mismatch")
        if family["matches_v1"] != (family["stable"] == family["expected_stable"]):
            raise ReproductionError("report family comparison is inconsistent")
        family_ids.append(family_id)
    if len(set(family_ids)) != 10:
        raise ReproductionError("report family identities are not unique")
    if metrics["family_stability_matches"] != sum(bool(row["matches_v1"]) for row in families):
        raise ReproductionError("report family stability metric is inconsistent")
    if metrics["observed_stable_family_count"] != sum(bool(row["stable"]) for row in families):
        raise ReproductionError("report stable-family metric is inconsistent")

    sequences = []
    available = canonical = byte_matches = 0
    for request, cell in zip(requests, cells):
        if not isinstance(cell, dict) or type(cell.get("sequence")) is not int:
            raise ReproductionError("report cell record is invalid")
        sequences.append(cell["sequence"])
        if cell["sequence"] != request["sequence"]:
            raise ReproductionError("report cell sequence mismatch")
        if nonblank(cell.get("family_id"), "cell family id") != request["family_id"]:
            raise ReproductionError("report cell family identity mismatch")
        if type(cell.get("ordinal")) is not int or cell["ordinal"] not in {1, 2, 3}:
            raise ReproductionError("report cell ordinal is invalid")
        if cell["ordinal"] != request["ordinal"]:
            raise ReproductionError("report cell ordinal mismatch")
        if cell.get("request_sha256") != request["request_sha256"]:
            raise ReproductionError("report cell request digest mismatch")
        if type(cell.get("available")) is not bool:
            raise ReproductionError("report cell availability is invalid")
        available += bool(cell["available"])
        if cell["available"]:
            observed = cell.get("observed")
            expected = cell.get("expected")
            if not isinstance(observed, dict) or not isinstance(expected, dict):
                raise ReproductionError("available report cell lacks comparison records")
            frozen_expected = {
                key: request["expected"][key]
                for key in ("finish_reason", "outcome", "candidate_key", "action_sha256")
            }
            if expected != frozen_expected:
                raise ReproductionError("report cell expected record mismatch")
            if type(cell.get("canonical_signature_match")) is not bool:
                raise ReproductionError("available report cell lacks canonical comparison")
            if cell["canonical_signature_match"] != (observed == expected):
                raise ReproductionError("report cell canonical comparison is inconsistent")
            if type(cell.get("content_byte_identical_to_v1")) is not bool:
                raise ReproductionError("available report cell lacks byte comparison")
        canonical += bool(cell.get("canonical_signature_match"))
        byte_matches += bool(cell.get("content_byte_identical_to_v1"))
    if sequences != list(range(1, 31)):
        raise ReproductionError("report cell sequences must be 1 through 30")
    if metrics["available_responses"] != available:
        raise ReproductionError("report available-response metric is inconsistent")
    if metrics["canonical_signature_matches"] != canonical:
        raise ReproductionError("report canonical-match metric is inconsistent")
    if metrics["content_byte_identity_matches_optional"] != byte_matches:
        raise ReproductionError("report byte-identity metric is inconsistent")

    verdict = report.get("verdict")
    passed = report.get("required_replication_passed")
    if verdict not in VERDICTS or type(passed) is not bool:
        raise ReproductionError("report verdict fields are invalid")
    if passed != (verdict == "v1_control_replicated_canonical"):
        raise ReproductionError("report verdict and pass flag are inconsistent")
    model_requirement_satisfied = (
        report["scope"] != "external_reproduction"
        or environment.get("model_hash_matches") is True
    )
    computed_pass = (
        metrics["available_responses"] == 30
        and metrics["canonical_signature_matches"] == 30
        and metrics["family_stability_matches"] == 10
        and metrics["observed_stable_family_count"]
        == manifest["expected_result"]["stable_family_count"]
        and model_requirement_satisfied
    )
    if passed != computed_pass:
        raise ReproductionError("report pass flag does not match frozen criteria")
    if verdict == "infrastructure_unavailable" and metrics["available_responses"] == 30:
        if environment.get("model_hash_matches") is not False:
            raise ReproductionError("infrastructure verdict lacks a failed required condition")
    expected_verdict = (
        "infrastructure_unavailable"
        if metrics["available_responses"] != 30 or not model_requirement_satisfied
        else (
            "v1_control_replicated_canonical"
            if computed_pass
            else "v1_control_not_replicated_canonical"
        )
    )
    if verdict != expected_verdict:
        raise ReproductionError("report verdict does not match frozen criteria")

    milestone = report.get("independent_reproduction_milestone")
    if not isinstance(milestone, dict) or milestone.get("authenticated_principal_required") is not True:
        raise ReproductionError("report milestone record is invalid")
    expected_status = {
        "self_run": "not_eligible_self_run",
        "platform_attested": "not_eligible_platform_attested",
        "independent": (
            "pending_authenticated_principal_binding" if passed else "pending_passing_verdict"
        ),
    }[report_class]
    if milestone.get("status") != expected_status:
        raise ReproductionError("report milestone status is inconsistent")
    nonblank(report.get("claim_boundary"), "claim boundary")


def verify_report_against_responses(report: dict[str, Any], responses: Path) -> None:
    validate_report(report)
    manifest, rows = verify_package()
    replicator = report["replicator"]
    environment = report["environment"]
    reconstructed = score(
        manifest,
        rows,
        responses,
        scope=report["scope"],
        report_class=report["report_class"],
        replicator_label=replicator["label"],
        hardware_label=replicator["hardware_label"],
        model_sha256=environment["model_sha256"],
        runtime_sha256=environment["runtime_sha256"],
        platform_attestation_uri=replicator["platform_attestation_uri"],
        platform_attestation_sha256=replicator["platform_attestation_sha256"],
        identity_evidence_uri=replicator["identity_evidence_uri"],
        identity_evidence_sha256=replicator["identity_evidence_sha256"],
    )
    comparable = dict(report)
    comparable.pop("infrastructure_error", None)
    if comparable != reconstructed:
        raise ReproductionError("report does not reconstruct from the supplied responses")


def write_report(path: Path, report: dict[str, Any]) -> None:
    validate_report(report)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + f".tmp-{os.getpid()}")
    temporary.write_bytes(canonical_bytes(report))
    os.replace(temporary, path)


def run_calls(args: argparse.Namespace, manifest: dict[str, Any], rows: list[dict[str, Any]]) -> int:
    if args.output_dir.exists():
        if not args.output_dir.is_dir() or any(args.output_dir.iterdir()):
            raise ReproductionError("output directory must be absent or empty")
    nonblank(args.replicator_label, "replicator label")
    nonblank(args.hardware_label, "hardware label")
    attestation_uri = public_evidence_uri(
        args.attestation_uri,
        "platform attestation URI",
        required=args.report_class == "platform_attested",
    )
    attestation_sha = optional_sha256(
        args.attestation_sha256,
        "platform attestation SHA-256",
        required=args.report_class == "platform_attested",
    )
    if args.report_class != "platform_attested" and (
        attestation_uri is not None or attestation_sha is not None
    ):
        raise ReproductionError("platform attestation fields require platform_attested class")
    identity_uri = public_evidence_uri(args.identity_evidence_uri, "identity evidence URI")
    identity_sha = optional_sha256(
        args.identity_evidence_sha256,
        "identity evidence SHA-256",
        required=identity_uri is not None,
    )
    if identity_sha is not None and identity_uri is None:
        raise ReproductionError("identity evidence SHA-256 requires an identity evidence URI")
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
        report_class=args.report_class,
        replicator_label=args.replicator_label,
        hardware_label=args.hardware_label,
        model_sha256=model_sha,
        runtime_sha256=runtime_sha,
        platform_attestation_uri=args.attestation_uri,
        platform_attestation_sha256=args.attestation_sha256,
        identity_evidence_uri=args.identity_evidence_uri,
        identity_evidence_sha256=args.identity_evidence_sha256,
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
    verify_report_parser = subparsers.add_parser(
        "verify-report", help="validate a published report's structure and internal semantics"
    )
    verify_report_parser.add_argument("--report", type=Path, required=True)
    verify_report_parser.add_argument("--responses-dir", type=Path, required=True)

    score_parser = subparsers.add_parser("score", help="score an existing response directory")
    score_parser.add_argument("--responses-dir", type=Path, required=True)
    score_parser.add_argument("--report", type=Path, required=True)
    score_parser.add_argument(
        "--scope",
        choices=["source_archive_self_check"],
        default="source_archive_self_check",
    )
    score_parser.add_argument("--replicator-label", default="source-archive")
    score_parser.add_argument("--hardware-label", default="not_applicable")

    run_parser = subparsers.add_parser("run", help="run 30 frozen calls and score the result")
    run_parser.add_argument("--endpoint", required=True, help="local OpenAI-compatible /v1 endpoint")
    run_parser.add_argument("--model-file", type=Path, required=True)
    run_parser.add_argument("--runtime-file", type=Path, required=True)
    run_parser.add_argument("--output-dir", type=Path, required=True)
    run_parser.add_argument(
        "--report-class",
        choices=sorted(REPORT_CLASS_SCOPES),
        required=True,
    )
    run_parser.add_argument("--replicator-label", required=True)
    run_parser.add_argument("--hardware-label", required=True)
    run_parser.add_argument("--attestation-uri")
    run_parser.add_argument("--attestation-sha256")
    run_parser.add_argument("--identity-evidence-uri")
    run_parser.add_argument("--identity-evidence-sha256")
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
        if args.command == "verify-report":
            report = load_object(args.report, "report")
            verify_report_against_responses(report, args.responses_dir)
            print(canonical_json({"report": str(args.report), "status": "verified"}))
            return 0
        if args.command == "score":
            report = score(
                manifest,
                rows,
                args.responses_dir,
                scope=args.scope,
                report_class="self_run",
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
