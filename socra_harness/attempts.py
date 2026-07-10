from __future__ import annotations

from enum import Enum
from typing import Any

from .job.events import JobEvent


class AttemptFailure(str, Enum):
    LENGTH_DEATH = "length_death"
    MALFORMED_OUTPUT = "malformed_output"
    GATE_FAILED = "gate_failed"
    ENDPOINT_ERROR = "endpoint_error"
    INTERRUPTED = "interrupted"


IN_PROGRESS_EVENTS = {
    "task_started",
    "creator_request_written",
    "creator_call_started",
    "creator_output_received",
    "patch_written",
    "gate_started",
}

TERMINAL_EVENTS = {
    "task_passed",
    "task_failed",
    "task_blocked",
    "job_paused",
    "job_completed",
    "job_failed",
    "job_interrupted",
}


def attempt_failure_payload(kind: AttemptFailure, **extra: Any) -> dict[str, Any]:
    payload = {"failure_type": kind.value}
    payload.update(extra)
    return payload


def classify_creator_finish(finish_reason: str | None) -> AttemptFailure | None:
    if finish_reason == "length":
        return AttemptFailure.LENGTH_DEATH
    return None


def detect_interrupted_attempt(events: list[JobEvent]) -> dict[str, Any] | None:
    task_id: str | None = None
    start_seq: int | None = None
    last_in_progress: JobEvent | None = None

    for event in events:
        if event.type == "task_started":
            task_id = str(event.payload.get("task_id") or "")
            start_seq = event.seq
            last_in_progress = event
        elif task_id and event.type in IN_PROGRESS_EVENTS:
            last_in_progress = event
        elif event.type in TERMINAL_EVENTS:
            event_task = str(event.payload.get("task_id") or "")
            if not event_task or event_task == task_id:
                task_id = None
                start_seq = None
                last_in_progress = None

    if not task_id or not start_seq or last_in_progress is None:
        return None
    return {
        "failure_type": AttemptFailure.INTERRUPTED.value,
        "task_id": task_id,
        "started_seq": start_seq,
        "last_event_type": last_in_progress.type,
        "last_event_seq": last_in_progress.seq,
    }
