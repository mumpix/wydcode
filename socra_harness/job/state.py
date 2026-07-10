from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from .events import JobEvent, read_events


@dataclasses.dataclass
class JobState:
    job_id: str
    goal: str
    phase: str
    project: str
    active_task_id: str | None
    completed_tasks: list[str]
    blocked_tasks: list[str]
    last_error: str | None
    creator_config: dict[str, Any] | None
    last_seq: int


def initial_state() -> JobState:
    return JobState(
        job_id="",
        goal="",
        phase="created",
        project="",
        active_task_id=None,
        completed_tasks=[],
        blocked_tasks=[],
        last_error=None,
        creator_config=None,
        last_seq=0,
    )


def apply_event(state: JobState, event: JobEvent) -> JobState:
    state.last_seq = event.seq
    state.job_id = event.job_id
    payload = event.payload
    if event.type == "job_created":
        state.goal = str(payload.get("goal", state.goal))
        state.project = str(payload.get("project", state.project))
        state.phase = "planning"
    elif event.type == "plan_written":
        state.phase = "paused"
    elif event.type == "phase_changed":
        state.phase = str(payload.get("phase", state.phase))
    elif event.type == "task_started":
        state.phase = "executing"
        state.active_task_id = str(payload.get("task_id") or "")
    elif event.type == "creator_configured":
        state.creator_config = dict(payload)
    elif event.type == "task_passed":
        task_id = str(payload.get("task_id") or "")
        if task_id and task_id not in state.completed_tasks:
            state.completed_tasks.append(task_id)
        if state.active_task_id == task_id:
            state.active_task_id = None
        state.phase = "paused"
    elif event.type == "task_failed":
        task_id = str(payload.get("task_id") or "")
        if state.active_task_id == task_id:
            state.active_task_id = None
        state.last_error = str(payload.get("error") or "")
        state.phase = "paused"
    elif event.type == "task_retry_scheduled":
        state.phase = "paused"
        state.active_task_id = None
    elif event.type == "task_blocked":
        task_id = str(payload.get("task_id") or "")
        if task_id and task_id not in state.blocked_tasks:
            state.blocked_tasks.append(task_id)
        state.last_error = str(payload.get("error") or "")
        state.phase = "blocked"
    elif event.type == "job_paused":
        state.phase = "paused"
    elif event.type == "job_completed":
        state.phase = "done"
        state.active_task_id = None
    elif event.type == "job_failed":
        state.phase = "failed"
        state.last_error = str(payload.get("error") or "")
    return state


def replay(events: list[JobEvent]) -> JobState:
    state = initial_state()
    for event in events:
        apply_event(state, event)
    return state


def replay_path(path: Path) -> JobState:
    return replay(read_events(path))


def state_to_json(state: JobState) -> dict[str, Any]:
    return dataclasses.asdict(state)


def write_state_snapshot(path: Path, state: JobState) -> None:
    path.write_text(json.dumps(state_to_json(state), indent=2) + "\n", encoding="utf-8")
