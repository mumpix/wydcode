# Long-Running Agent Architecture

Socra needs a different execution shape for large apps than for one-shot vibe
coding. A big app should run as a durable local job with checkpoints, bounded
agent roles, sandboxed execution, and resumable state.

## Goal

Let a user say:

```text
Build me a full habit tracker app with auth screens, dashboard, charts, local storage, and tests.
```

Socra should be able to continue for hours without losing context, while still
keeping edits inspectable and recoverable.

## Core Model

Long-running work is a job, not a chat response.

Each job lives under:

```text
<project>/.socra/jobs/<job-id>/
```

Recommended layout:

```text
job.json                  durable job metadata and current phase
plan.json                 task graph produced by the planner
events.jsonl              append-only timeline
agent-loop.jsonl          creator/reviewer/runner stage records
artifacts/                generated prompts, summaries, reports
patches/                  patch bundles per completed task
sandbox/                  disposable execution workspace
checkpoints/              source snapshots or manifests per milestone
handoff.md                compact summary for resuming later
```

`job.json` may cache the latest known state for display, but it is not the
source of truth. Current state is derived by replaying `events.jsonl`.

## Agents

### 1. Planner

Turns the user's goal into a task graph.

Output:

```json
{
  "goal": "Build habit tracker app",
  "tasks": [
    {
      "id": "task-001",
      "title": "Create app shell",
      "risk": "low",
      "depends_on": [],
      "acceptance": ["App opens", "Navigation visible"]
    }
  ]
}
```

The planner should keep tasks small enough to review and revert.

Hard task-granularity rule:

> Every task must be completable in one Creator turn using only its declared
> file set.

If the Creator cannot complete a task in one turn, that is a planning failure.
The task is split or re-planned; the system must not stretch the context window
or run an unbounded Creator turn.

Preregistered task counts are reference lines, not targets. The Planner must
plan to the granularity rule and record any delta from the preregistered count
as evidence. It must not pad, merge, or split tasks merely to hit the expected
number.

Planner output enters the durable job as events:

- one `task_added` event per task
- optional `plan_count_delta_recorded` event when actual count differs from the
  preregistered reference
- one `plan_committed` event with a canonical hash over the immutable task spec

`plan.json` is materialized from those events for UI convenience. The event log
remains the source of truth.

### 2. Creator

Writes or edits files for one task at a time.

Inputs:

- current task
- relevant project files
- prior handoff summary
- reviewer/runner notes from failed attempts

Output:

```json
{
  "message": "Implemented app shell",
  "files": [
    {"path": "src/App.tsx", "content": "..."}
  ],
  "commands": [
    {"argv": ["npm", "install"], "cwd": "."}
  ]
}
```

Commands are optional and must run only in the job sandbox unless the user
explicitly approves direct project execution.

Creator execution events:

0. `creator_configured` pins model, exact served model id, endpoint,
   temperature, context budget, hosted-fallback policy, and any backend notes
   before the first task starts.
1. `creator_endpoint_health_checked` verifies endpoint liveness and exact model
   identity before every model-backed task.
2. `task_started`
3. `creator_request_written` records the bounded context pack sent to the
   model: task spec, acceptance criteria, `handoff.md`, and full contents of
   declared files.
4. For multi-file tasks, Creator returns strict JSON with full file contents.
   For multiline code, `content_lines` is preferred to avoid invalid JSON escaping:
   `{"files":[{"path":"relative/path","content_lines":["line 1","line 2"]}],"notes":"..."}`
   A single `content` string is also accepted.
   For the current Ornith 35B serving envelope, JSON-contract Creator tasks are
   limited to at most two declared files. Three-file JSON tasks in the MumpixDB
   dashboard run produced repeated contract failures; Planner must split them
   before execution.
   For exactly one declared file, Creator may return raw full-file code instead;
   the dispatcher wraps it into the single known path and emits
   `creator_output_repaired`.
5. The dispatcher strips optional Markdown JSON fences, parses the JSON, and
   validates every path against `declared_files` before any sandbox write.
6. `task_artifacts` lists atomically written sandbox files, hashes, and
   sandbox-relative paths. It also records `output_mode`, such as
   `json_contract` or `single_file_raw_code`.
7. Reviewer emits `review_completed` followed by `task_passed` or `task_failed`.
   The review event records `review_level`; raw-mode JavaScript/TypeScript files
   must pass a syntax parser before the task can pass.

If the Creator touches a file outside `declared_files`, the task hard-fails with
`declared_file_violation`. The job should not silently expand the file set after
the fact; the Planner must split or revise the task through events.

Creator failure attribution is intentionally split:

- `creator_output_malformed`: the model did not return parseable/schema-valid
  JSON.
- `declared_file_violation`: JSON parsed, but requested paths escaped the
  declared file set.
- `review_failed`: sandbox files were written, but static reviewer checks failed.

One narrow repair is allowed before `creator_output_malformed`: if the task has
exactly one declared file and the model returns raw full-file code, the
dispatcher may wrap that output into the single declared path and emit
`creator_output_repaired`. This preserves path safety without guessing.
For raw-mode `.js`, `.jsx`, `.ts`, or `.tsx` files, the Reviewer must run a
syntax check before `task_passed` so truncated code cannot pass as a file.

Before a model-backed task starts, the dispatcher emits
`creator_endpoint_health_checked`. Health requires both liveness and exact model
identity: the expected served model id from `creator_configured` must appear in
`/v1/models`. A live endpoint serving the wrong model blocks the task.

### 3. Reviewer

Checks the creator's changes without running the full app first.

Examples:

- syntax checks
- static imports
- obvious missing files
- unsafe paths
- package/config sanity
- generated file completeness

The reviewer produces notes, not code, unless a tiny deterministic fix is safe.

### 4. Runner

Runs the code in the sandbox.

Examples:

- static website preview smoke
- `npm test`
- `npm run build`
- `swift build`
- `xcodebuild`
- HTTP health checks

The runner records stdout/stderr and a pass/fail result. If something breaks,
the notes go back to the creator.

### 5. Promoter

Moves approved sandbox changes into the real project.

Default behavior:

- changes accumulate in sandbox or patch bundles
- user approves a milestone
- promoter applies the patch to the project

Direct-write mode can exist, but should be explicit.

## Job Phases

```text
created
planning
executing_task
reviewing
running
repairing
awaiting_approval
promoting
complete
failed
paused
```

Every phase transition writes an event.

At runtime, a job is always in exactly one effective state:

```text
planning
executing
reviewing
running
promoting
done
paused
blocked
failed
```

The effective state is replay-derived. `job.json` can mirror it for fast UI
display, but resume must not trust `job.json` alone.

## Event Log Source Of Truth

Resume must treat `events.jsonl` as the source of truth.

Checkpoints are acceleration artifacts, not authority. On resume:

1. Read `job.json` for the declared schema and latest known event offset.
2. Replay `events.jsonl` from the beginning or from the last verified compacted
   offset.
3. Validate the latest checkpoint against the replayed state.
4. If checkpoint and replay disagree, trust replay and mark the checkpoint
   stale.

This avoids promoting a half-written checkpoint after a crash.

Every event must include:

```json
{
  "schema_version": 1,
  "seq": 1,
  "event_id": "evt-000001",
  "timestamp": "2026-07-03T00:00:00Z",
  "job_id": "job-...",
  "type": "phase_changed",
  "payload": {}
}
```

`seq` is the replay ordering authority. Wall-clock timestamps are for humans and
must not be used for ordering because clocks can move backwards after sleep/wake
or NTP correction.

Event IDs are derived from `seq` and monotonic within a job. Event schemas can evolve, but resume must
either migrate old events or fail with a clear `schema_migration_required`
message. It should never silently reinterpret older events.

Event appends must be crash-safe: write one JSON line, flush, and `fsync` before
returning success. Replay must tolerate a torn final line from a crash by
dropping only that incomplete tail event and trusting the previous complete
event. Invalid JSON anywhere except the final unterminated line remains a hard
failure.

Each job directory has a single-writer `.lock` file. `job start`, `job resume`,
and future agent loops must acquire it before writing job state or appending
events. The lock records PID metadata and may be removed only when the owning
PID is gone or the lock is stale. This prevents two terminals from interleaving
event `seq` values.

## Task Graph Execution

`plan.json` is a DAG, not a checklist.

For planned jobs, the DAG is derived from `task_added` events and sealed by a
`plan_committed` event. Replans append `plan_revised`, then a fresh set of
`task_added` events, then a new `plan_committed` event. Replay uses the latest
committed revision.

Each task must include:

```json
{
  "id": "task-001",
  "description": "Create app shell",
  "acceptance": ["App launches", "Main navigation visible"],
  "risk_tier": 1,
  "status": "pending",
  "depends_on": [],
  "declared_files": ["src/App.tsx", "src/main.tsx"],
  "attempt_count": 0,
  "produced_artifacts": []
}
```

Allowed task statuses:

```text
pending
running
passed
failed
blocked
skipped
```

The scheduler selects the next ready task where:

- all dependencies are `passed` or explicitly `skipped`
- status is `pending`
- risk tier is the lowest available tier that can move the job forward

If a task exceeds `max_agent_loop_passes_per_task`, it becomes `blocked`.
Blocking a task emits a `task_blocked` event and invokes the Planner for a
re-plan around the failure. Re-planning is a normal event, not an exception.

## Context Budget

Each agent invocation gets a bounded context pack:

- active task spec
- regenerated `handoff.md`
- only the files declared by the task
- last N relevant events for the task
- reviewer/runner notes from the current attempt

Agents do not receive the full `agent-loop.jsonl` during normal execution. Raw
logs are audit material, not prompt context. If a task needs more files, the
Planner must update `declared_files` or split the task.

## Checkpoint Semantics

A checkpoint is taken only after a task passes reviewer and runner gates.

Checkpoint contents:

- sandbox source manifest
- `job.json` snapshot
- `plan.json` snapshot
- regenerated `handoff.md`
- produced artifact manifest

Never checkpoint mid-task. If Socra crashes during a task, resume starts from
the last passed-task checkpoint and re-runs the incomplete task from a clean
sandbox state.

## State Machine

```mermaid
flowchart TD
  A["User goal"] --> B["Planner creates task graph"]
  B --> C["Creator implements next task"]
  C --> D["Reviewer checks files"]
  D -->|fail| E["Creator repairs with reviewer notes"]
  E --> D
  D -->|pass| F["Runner executes in sandbox"]
  F -->|fail| G["Creator repairs with runner logs"]
  G --> D
  F -->|pass| H["Checkpoint task"]
  H --> I{"More tasks?"}
  I -->|yes| C
  I -->|no| J["Approval gate"]
  J --> K["Promoter applies approved changes"]
  K --> L["Complete"]
```

## Review Gates

Review happens at two levels:

Per-task reviewer:

- cheap/static checks
- syntax checks
- file existence and import sanity
- declared-file boundary checks
- `declared_file_violation` events when Creator output escapes the task file set

Per-milestone runner:

- project tests
- build commands
- preview smoke tests
- health checks
- explicit re-verification of any task marked `partial_smoke_only`

Milestone runner events record a `review_level`:

- `static_gate_only`: static or grep-like evidence; useful for narrow
  acceptance checks, but not promotion-grade.
- `build_gate`: build command executed on the sandbox overlay.
- `preview_gate`: preview/browser-style check executed on the sandbox overlay.

Only build/preview-style gates can be promotion-grade. A static gate may pass and
still leave build/preview checks open.

Promotion is allowed only from a milestone where both the reviewer and runner
passed.

Tasks with `review_level` such as `static_syntax_smoke` may be marked passed for
scheduling so downstream work can continue, but they are not promotion-grade
evidence. The milestone runner must fail with
`partial_smoke_tasks_require_reverification` until those tasks are explicitly
reverified by preview/build/acceptance evidence. This keeps smoke checkpoints
from silently turning into full review.

Reverification is recorded as `task_reverified` with one evidence row for every
acceptance criterion. Each criterion is marked `pass`, `fail`, or `not_checked`,
with artifacts and details attached. A task only clears the partial-smoke
milestone blocker when every acceptance criterion is `pass`; runner checks such
as build or preview can be included as supporting evidence without replacing the
criterion-level record.

For build/preview gates, the runner may prepare dependencies inside the overlay
with `--prepare-deps npm-ci` or `--prepare-deps npm-install`. That emits
`sandbox_env_prepared` with package and lockfile hashes, command status, and
whether `node_modules` was created in the overlay. This avoids depending on a
stale or quarantined real-project `node_modules`.

## Promotion Semantics

Promotion applies sandbox work to the real project with atomic per-file writes
and bundle-level rollback semantics. A multi-file promotion is not one
filesystem transaction: if a later file fails after earlier files landed, the
promoter records the applied subset, restores those files from the rollback
content snapshot on a best-effort basis, and emits `promotion_failed` with the
rollback result. A successful promotion requires every file to pass preimage and
post-write hash checks.

Required steps:

1. Create a rollback patch or restore manifest from the current project.
2. Present the exact dry-run diff artifact and record `promotion_diff_presented`
   with artifact hash, presentation method, rendered line count, process exit
   status, elapsed time, and `displayed_hash_matched_approval_target`.
3. Record human authorization with `promotion_human_authorized`.
4. Optionally record `promotion_human_review_attested` as a self-declared
   review claim. This is not mechanically provable and is intentionally
   separate from authorization.
5. Apply the milestone patch bundle with preimage hash checks, rollback content
   snapshot, sibling-temp atomic writes, and post-write hash verification.
6. Re-run the promotion gate on the real project or direct-write mirror.
7. If the gate fails, rollback all files.
8. Emit `promotion_applied`, `promotion_failed`, and the post-promotion receipt.

Partial promotion is not allowed as a final state. It is all files or none; a
mid-apply failure is recorded with the landed subset and rollback attempt.

AI review is a pre-screen only. A `promotion_dry_run_diff_reviewed` event from
Codex or another agent can flag composition problems, but it cannot authorize
real project writes. Diff presentation and human authorization must happen in
separate CLI invocations: presentation must complete before a later
authorization command can approve that exact artifact hash. Promotion requires a
matching `promotion_diff_presented` event and `promotion_human_authorized` with
`human_source_promotion_authorized=true`. Legacy
`promotion_human_diff_reviewed` events are read for old jobs, but new jobs
should treat them as compatibility records, not proof of observed review.

Dependency vulnerability policy is decided before promotion:

- critical/high vulnerabilities from `sandbox_env_prepared` block promotion
- moderate/low vulnerabilities are recorded in the promotion event
- unknown or unparsed audit output requires an explicit manual decision

This keeps dependency risk from becoming an ad-hoc judgment at release time.

## Risk Ladder

Long-running work should move up a risk ladder instead of starting with broad
edits.

| Level | Allowed work | Gate |
| --- | --- | --- |
| 0 | Read-only scan and plan | no writes |
| 1 | Low-risk source edits | syntax checks pass |
| 2 | Multi-file feature edits | reviewer + runner pass |
| 3 | Dependency installs in sandbox | explicit sandbox network/install flags |
| 4 | Project commands in sandbox | runner logs captured |
| 5 | Direct project writes / promotion | explicit user approval |

## Failure Demotion Policy

Failures move down the ladder deliberately.

Default policy:

- Reviewer failure at levels 1-2: stay on the same task and send notes back to
  Creator.
- Runner failure at level 2: send runner logs back to Creator for repair.
- Runner failure at level 3 or 4: demote to planning if the failure appears
  structural, such as missing dependency strategy, wrong framework choice, or
  repeated build failure.
- Any level 3-4 failure after the max repair attempts: stop at
  `awaiting_approval` with logs and a proposed next action.
- Level 5 promotion failure: stop immediately; do not retry direct project
  writes without user approval.

So the loop is autonomous for ordinary repair, but not for escalating risk.
When in doubt, demote to a lower-risk phase and write a new plan note instead
of forcing broader execution.

## Sandbox Policy

Network and installs are opt-in:

```bash
socra-harness start --allow-sandbox-network --allow-sandbox-installs
```

Even when enabled, commands run under:

```text
<project>/.socra/run-sandbox/command-workspace
```

The runner may copy files into a job sandbox to test them. It must not mutate
the source project directly unless the job is in direct-write mode.

## Resumability

After every task, Socra writes:

- `handoff.md`: short human-readable state
- `job.json`: current task, phase, attempt count, last error
- `events.jsonl`: timeline
- `plan.json`: remaining tasks

`handoff.md` is regenerated at every checkpoint, not appended. It is the compact
resume context for agents, so they do not need to re-read the whole
`agent-loop.jsonl` unless debugging. It should contain:

- current goal
- completed tasks
- active task
- known constraints
- recent failure notes
- next recommended action

On restart, Socra loads the latest incomplete job and offers:

```text
Continue job: Build habit tracker app
Start new job
```

## Stop Rules

A long-running job stops when:

- all tasks pass
- a task fails after the max repair attempts
- a command requires approval
- a dependency install is requested without sandbox install access
- the user pauses or quits
- disk/time budget is reached

## First Implementation Slice

Build this in small steps:

1. Add `socra-harness job start "<goal>"`.
2. Write `job.json`, `plan.json`, and `events.jsonl`.
3. Make the current creator/reviewer/runner loop operate on one task.
4. Add `socra-harness job resume`.
5. Add TUI job panel: current task, phase, attempts, pass/fail.
6. Add approval/promotion for sandbox patches.

This keeps the architecture honest: big app generation becomes a resumable,
auditable local job instead of one fragile prompt.
