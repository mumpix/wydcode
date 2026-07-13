from __future__ import annotations

import hashlib
import json
import posixpath
import re
from pathlib import Path, PurePosixPath
from typing import Any


IDENTIFIER_RE = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$.#:\-/]*$")
SPACE_RE = re.compile(r"\s+")
LINE_COLUMN_RE = re.compile(r":\d+(?::\d+)?$")
FORBIDDEN_BEHAVIOR_MARKERS = ("```", "@@ ", "=>", "{", "}", ";")
MAX_BEHAVIOR_CHARS = 2400
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("ascii")).hexdigest()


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


def compile_recurrence_card(card: object) -> dict[str, Any]:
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
            "owning_production_symbol_or_exported_api": normalize_symbol(card.get("owning_symbol_or_api")),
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
        return {"card_id": card_id, "status": "recurrence_key_unassignable", "reason": str(error)}
    return {
        "card_id": card_id,
        "status": "assignable",
        "recurrence_key": key,
        "recurrence_key_sha256": sha256_json(key),
        "compiler": "exact_recurrence_normalization_v1",
    }


def load_recurrence_card(path: Path) -> dict[str, Any]:
    result = compile_recurrence_card(json.loads(path.read_text(encoding="utf-8")))
    if result.get("status") != "assignable":
        raise ValueError(str(result.get("reason") or "recurrence_key_unassignable"))
    return result


def validate_behavior_preference(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("behavior card must be a JSON object")
    allowed = {"approach", "invariants_to_preserve", "checks_to_run", "known_nonmatches"}
    if set(value) - allowed:
        raise ValueError(f"behavior card has unknown fields: {sorted(set(value) - allowed)}")
    approach = str(value.get("approach") or "").strip()
    if not approach:
        raise ValueError("behavior approach is required")
    result: dict[str, Any] = {"approach": approach}
    for field in ("invariants_to_preserve", "checks_to_run", "known_nonmatches"):
        items = value.get(field)
        if not isinstance(items, list) or not items or not all(isinstance(item, str) and item.strip() for item in items):
            raise ValueError(f"behavior {field} must be a non-empty string list")
        result[field] = [item.strip() for item in items]
    strings = [approach, *result["invariants_to_preserve"], *result["checks_to_run"], *result["known_nonmatches"]]
    for text in strings:
        if "\n" in text or "\r" in text:
            raise ValueError("behavior entries must be single-line prose")
        if text.startswith(("+", "-")) or any(marker in text for marker in FORBIDDEN_BEHAVIOR_MARKERS):
            raise ValueError("behavior card appears to contain source or patch text")
    rendered = canonical_json(result)
    if len(rendered) > MAX_BEHAVIOR_CHARS:
        raise ValueError(f"behavior card exceeds {MAX_BEHAVIOR_CHARS} characters")
    return result


def load_behavior_preference(path: Path) -> dict[str, Any]:
    return validate_behavior_preference(json.loads(path.read_text(encoding="utf-8")))


def behavior_overlaps_patch(preference: dict[str, Any], patch_text: str) -> bool:
    haystack = SPACE_RE.sub(" ", patch_text).lower()
    strings = [
        preference["approach"],
        *preference["invariants_to_preserve"],
        *preference["checks_to_run"],
        *preference["known_nonmatches"],
    ]
    return any(len(text) >= 20 and SPACE_RE.sub(" ", text).lower() in haystack for text in strings)


def validate_gene_evidence(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("gene evidence must be a JSON object")
    allowed = {"status", "probe_sha256", "hidden_feedback_used", "description"}
    if set(value) - allowed:
        raise ValueError(f"gene evidence has unknown fields: {sorted(set(value) - allowed)}")
    if value.get("status") != "passed":
        raise ValueError("gene evidence status must be passed")
    probe_sha256 = str(value.get("probe_sha256") or "").lower()
    if not SHA256_RE.fullmatch(probe_sha256):
        raise ValueError("gene evidence probe_sha256 must be 64 lowercase hex characters")
    if value.get("hidden_feedback_used") is not False:
        raise ValueError("gene evidence hidden_feedback_used must be false")
    description = str(value.get("description") or "").strip()
    if len(description) > 500 or "\n" in description or "\r" in description:
        raise ValueError("gene evidence description must be at most 500 single-line characters")
    return {
        "status": "passed",
        "probe_sha256": probe_sha256,
        "hidden_feedback_used": False,
        "description": description,
    }


def load_gene_evidence(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    evidence = validate_gene_evidence(json.loads(raw.decode("utf-8")))
    return {**evidence, "artifact_sha256": hashlib.sha256(raw).hexdigest()}


def task_instance_sha256(task: dict[str, Any]) -> str:
    return sha256_json(
        {
            "description": task.get("description"),
            "acceptance": task.get("acceptance") or [],
            "declared_files": task.get("declared_files") or [],
        }
    )


def injection_budget_decision(
    context_budget_tokens: int,
    reserved_output_tokens: int,
    base_input_tokens_estimate: int,
    injection_tokens_estimate: int,
    safety_margin_tokens: int = 256,
) -> dict[str, Any]:
    available = (
        context_budget_tokens
        - reserved_output_tokens
        - base_input_tokens_estimate
        - safety_margin_tokens
    )
    return {
        "fits": available >= injection_tokens_estimate,
        "available_injection_tokens": available,
        "safety_margin_tokens": safety_margin_tokens,
    }


def select_exact_behavior(
    central_events: list[dict[str, Any]], project_scope_id: str, task: dict[str, Any]
) -> dict[str, Any]:
    recurrence = task.get("recurrence") if isinstance(task.get("recurrence"), dict) else {}
    key_sha = str(recurrence.get("recurrence_key_sha256") or "")
    target_key = recurrence.get("recurrence_key")
    if recurrence.get("status") != "assignable" or not key_sha:
        return {"status": "recurrence_key_unassignable", "fired": False}
    target_instance = task_instance_sha256(task)
    matches: list[dict[str, Any]] = []
    exact_replays = 0
    for event in central_events:
        if event.get("type") != "validated_fix_promoted":
            continue
        payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
        gene = payload.get("behavior_gene") if isinstance(payload.get("behavior_gene"), dict) else None
        if not gene:
            continue
        if gene.get("project_scope_id") != project_scope_id or gene.get("recurrence_key_sha256") != key_sha:
            continue
        if gene.get("recurrence_key") != target_key:
            continue
        if gene.get("privacy", {}).get("contains_patch_or_source") is not False:
            continue
        try:
            preference = validate_behavior_preference(gene.get("preference"))
        except ValueError:
            continue
        if gene.get("preference_sha256") != sha256_json(preference):
            continue
        if gene.get("source_task_instance_sha256") == target_instance:
            exact_replays += 1
            continue
        matches.append({"event": event, "gene": gene})
    if len(matches) > 1:
        return {"status": "recurrence_key_collision_abstain", "fired": False, "match_count": len(matches)}
    if not matches:
        return {
            "status": "exact_instance_replay_abstain" if exact_replays else "exact_recurrence_miss",
            "fired": False,
            "match_count": 0,
        }
    selected = matches[0]
    return {
        "status": "exact_recurrence_match",
        "fired": True,
        "match_count": 1,
        "source_central_event_sha256": selected["event"].get("event_sha256"),
        "gene": selected["gene"],
    }
