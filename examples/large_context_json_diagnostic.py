from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from socra_harness.job.events import JobEventLog, read_events
from socra_harness.job.lock import JobLock
from socra_harness.job.manager import (
    CREATOR_PROMPT_LAYOUT,
    build_creator_messages,
    call_creator_model,
    declared_file_set,
    endpoint_health,
    latest_passed_artifacts_by_path,
    load_plan,
    parse_creator_json,
    read_declared_file_context,
    sha256_file,
    sha256_text,
    validate_creator_declared_files,
)
from socra_harness.job.planner import materialize_plan_from_events
from socra_harness.job.state import replay


def elapsed_ms(start: float) -> int:
    return int(round((time.monotonic() - start) * 1000))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a large-context JSON-contract diagnostic against a Socra job.")
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--diagnostic-id", default="large-context-json-v1")
    parser.add_argument(
        "--declared-file",
        action="append",
        dest="declared_files",
        default=[],
        help="Relative file to include. Repeatable. Defaults to the server decomposition stress shape.",
    )
    args = parser.parse_args()

    project = args.project.expanduser().resolve()
    job_dir = project / ".socra" / "jobs" / args.job_id
    declared_files = args.declared_files or [
        "server.js",
        "server/admin/artifactReaders.js",
        "server/admin/walAdapter.js",
        "server/admin/geneRouteAdapter.js",
    ]

    with JobLock(job_dir / ".lock"):
        events = read_events(job_dir / "events.jsonl")
        state = replay(events)
        plan = materialize_plan_from_events(events, load_plan(job_dir))
        creator = state.creator_config or {}
        log = JobEventLog(job_dir / "events.jsonl", state.job_id or args.job_id)

        health = endpoint_health(str(creator.get("endpoint") or "http://127.0.0.1:11439/v1"))
        expected_model = str(creator.get("expected_served_model_id") or Path(str(creator.get("model") or "")).name)
        if expected_model:
            served_ids = [str(item) for item in health.get("model_ids") or []]
            health["expected_served_model_id"] = expected_model
            health["model_identity_ok"] = expected_model in served_ids
            health["served_model_ids"] = served_ids

        task = {
            "id": args.diagnostic_id,
            "description": (
                "Diagnostic only: test whether the current Creator configuration can return valid JSON "
                "for a large multi-file context. Preserve existing behavior and return full file contents."
            ),
            "acceptance": [
                "response is valid Creator JSON",
                "all returned paths stay within declared files",
                "finish_reason indicates a complete response",
            ],
            "risk_tier": 0,
            "declared_files": declared_files,
        }

        effective_sources = latest_passed_artifacts_by_path(job_dir, plan)
        file_context = read_declared_file_context(project, task, effective_sources)
        context_sources = [
            {
                "path": item.get("path"),
                "source": item.get("source"),
                "source_task_id": item.get("source_task_id"),
                "sandbox_path": item.get("sandbox_path"),
                "sha256": item.get("sha256"),
                "exists": item.get("exists"),
                "content_chars": len(str(item.get("content") or "")),
            }
            for item in file_context
        ]

        artifact_dir = job_dir / "artifacts" / "diagnostics" / args.diagnostic_id
        artifact_dir.mkdir(parents=True, exist_ok=True)
        messages = build_creator_messages(job_dir, project, task, file_context, retry_feedback=[])
        request_path = artifact_dir / "creator-request.json"
        write_json(request_path, {"messages": messages})

        start_event = log.append(
            "large_context_json_diagnostic_started",
            {
                "diagnostic_id": args.diagnostic_id,
                "declared_files": declared_files,
                "context_sources": context_sources,
                "prompt_layout": CREATOR_PROMPT_LAYOUT,
                "request_path": str(request_path.relative_to(job_dir)),
                "request_sha256": sha256_file(request_path),
                "endpoint_health": health,
            },
        )

        response: dict[str, Any] | None = None
        parse_ok = False
        violations: list[str] = []
        parse_error = ""
        creator_call_start = time.monotonic()
        try:
            if not health.get("ok") or not health.get("model_identity_ok"):
                raise RuntimeError("diagnostic_endpoint_unavailable_or_model_mismatch")
            response = call_creator_model(creator, messages, json_mode=True)
            payload = parse_creator_json(str(response.get("content") or ""))
            violations = validate_creator_declared_files(payload, declared_file_set(task))
            parse_ok = not violations
        except Exception as exc:  # noqa: BLE001 - diagnostic records failures instead of raising.
            parse_error = str(exc)
        creator_call_ms = elapsed_ms(creator_call_start)

        response_path = artifact_dir / "creator-response.json"
        write_json(response_path, response or {"error": parse_error})

        finish_reason = response.get("finish_reason") if response else None
        if parse_ok and finish_reason == "stop":
            verdict = "pass_large_context_json_current_config"
        elif finish_reason == "length":
            verdict = "fail_probable_truncation"
        elif finish_reason == "stop":
            verdict = "fail_large_context_json_contract_despite_complete_response"
        else:
            verdict = "fail_incomplete_or_unclassified_response"

        result = {
            "diagnostic_id": args.diagnostic_id,
            "started_event_seq": start_event.seq,
            "declared_files": declared_files,
            "context_sources": context_sources,
            "prompt_layout": CREATOR_PROMPT_LAYOUT,
            "request_path": str(request_path.relative_to(job_dir)),
            "request_sha256": sha256_file(request_path),
            "response_path": str(response_path.relative_to(job_dir)),
            "response_sha256": sha256_file(response_path),
            "creator_call_ms": creator_call_ms,
            "request_model": response.get("request_model") if response else None,
            "response_model": response.get("response_model") if response else None,
            "content_sha256": sha256_text(str(response.get("content") or "")) if response else None,
            "content_chars": len(str(response.get("content") or "")) if response else 0,
            "reasoning_chars": len(str(response.get("reasoning_content") or "")) if response else 0,
            "finish_reason": finish_reason,
            "usage": response.get("usage") if response and isinstance(response.get("usage"), dict) else {},
            "parse_ok": parse_ok,
            "declared_file_violations": violations,
            "parse_error": parse_error,
            "verdict": verdict,
        }
        result_path = artifact_dir / "result.json"
        write_json(result_path, result)
        log.append("large_context_json_diagnostic_completed", {**result, "result_path": str(result_path.relative_to(job_dir)), "result_sha256": sha256_file(result_path)})

    print(json.dumps(result, indent=2))
    return 0 if parse_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())

