from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import json
import os
import warnings
from pathlib import Path
from typing import Any


EVENT_SCHEMA_VERSION = 1
IDEMPOTENT_DUPLICATE_EVENT_TYPES = {
    "creator_endpoint_health_checked",
}


class JobEventError(RuntimeError):
    pass


@dataclasses.dataclass(frozen=True)
class JobEvent:
    schema_version: int
    seq: int
    event_id: str
    timestamp: str
    job_id: str
    type: str
    payload: dict[str, Any]

    def to_json(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def event_id(seq: int) -> str:
    return f"evt-{seq:06d}"


def validate_event(data: dict[str, Any]) -> JobEvent:
    required = {"schema_version", "seq", "event_id", "timestamp", "job_id", "type", "payload"}
    missing = required - set(data)
    if missing:
        raise JobEventError(f"event missing required fields: {sorted(missing)}")
    if data["schema_version"] != EVENT_SCHEMA_VERSION:
        raise JobEventError(f"schema_migration_required: {data['schema_version']}")
    if not isinstance(data["seq"], int) or data["seq"] < 1:
        raise JobEventError("event seq must be a positive integer")
    if data["event_id"] != event_id(data["seq"]):
        raise JobEventError(f"event_id does not match seq: {data['event_id']} vs {event_id(data['seq'])}")
    if not isinstance(data["payload"], dict):
        raise JobEventError("event payload must be an object")
    return JobEvent(
        schema_version=data["schema_version"],
        seq=data["seq"],
        event_id=data["event_id"],
        timestamp=str(data["timestamp"]),
        job_id=str(data["job_id"]),
        type=str(data["type"]),
        payload=data["payload"],
    )


def read_events(path: Path) -> list[JobEvent]:
    if not path.exists():
        return []
    events: list[JobEvent] = []
    previous_seq = 0
    previous_fingerprint: str | None = None
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    final_line_may_be_torn = bool(lines) and not text.endswith("\n")
    for line_no, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as exc:
            if final_line_may_be_torn and line_no == len(lines):
                warnings.warn(f"dropping torn final event line in {path}: {exc}", RuntimeWarning)
                break
            raise JobEventError(f"invalid JSON at line {line_no}: {exc}") from exc
        event = validate_event(raw)
        if event.seq != previous_seq + 1:
            raise JobEventError(f"non-monotonic event seq at line {line_no}: {event.seq} after {previous_seq}")
        fingerprint_payload = {
            "job_id": event.job_id,
            "type": event.type,
            "payload": event.payload,
        }
        fingerprint = hashlib.sha256(json.dumps(fingerprint_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")).hexdigest()
        if previous_fingerprint == fingerprint and event.type not in IDEMPOTENT_DUPLICATE_EVENT_TYPES:
            warnings.warn(
                f"adjacent duplicate event content fingerprint in {path}: line {line_no}",
                RuntimeWarning,
            )
        previous_fingerprint = fingerprint
        previous_seq = event.seq
        events.append(event)
    return events


class JobEventLog:
    def __init__(self, path: Path, job_id: str):
        self.path = path
        self.job_id = job_id
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def next_seq(self) -> int:
        return len(read_events(self.path)) + 1

    def append(self, event_type: str, payload: dict[str, Any] | None = None) -> JobEvent:
        seq = self.next_seq()
        event = JobEvent(
            schema_version=EVENT_SCHEMA_VERSION,
            seq=seq,
            event_id=event_id(seq),
            timestamp=now_iso(),
            job_id=self.job_id,
            type=event_type,
            payload=payload or {},
        )
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event.to_json(), ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        return event
