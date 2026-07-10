# MumpixDB Admin Dashboard Long-Running Job Preregistration v1

## Purpose

Stress-test Socra Harness durable jobs on a real project from the local stack.
The run should dogfood resume-by-replay, checkpoints, review gates, sandbox
execution, and promotion boundaries while producing a useful MumpixDB admin
dashboard.

## Project

- Project root: `<workspace>/mumpixDB/mumpix frontend`
- Existing stack: Vite, React, Tailwind, Express backend
- Durable job id: `mumpix-admin-dashboard-stress-v1`
- Job root: `.socra/jobs/mumpix-admin-dashboard-stress-v1`

## Product Target

Build a local MumpixDB admin dashboard with:

- WAL/event timeline viewer
- Gene inspector
- Route-fire timeline
- Benchmark/result viewer
- Local file/sample data adapters for existing MumpixDB artifacts
- Clear empty/loading/error states
- No hosted calls by default

## Preregistered Task Count

Expected plan size: **36 tasks**.

Milestones:

1. Inventory and API contract: 5 tasks
2. WAL/gene/benchmark data adapters: 8 tasks
3. Dashboard shell and navigation: 8 tasks
4. Charts, timelines, and live-tail UX: 7 tasks
5. Review gates, docs, polish, and promotion package: 8 tasks

The final task count may change only through an explicit `plan_revised` event
that records why the original 36-task scope was split, merged, or blocked.

## Expected Human Interventions

Target: **0-5 human interventions**.

Allowed interventions:

- Approve risk-tier escalation
- Approve dependency install if a charting package is required
- Resolve ambiguous product choice
- Approve final promotion from sandbox to project
- Stop the run if safety gates fail

Interventions that count as failures:

- Manually fixing code outside the job system
- Manually editing `events.jsonl`, `job.json`, or `plan.json`
- Re-running from scratch instead of resuming after a crash

## Success Criteria

The stress test succeeds if all are true:

- The job can be resumed from `events.jsonl` at every checkpoint.
- No event log corruption, duplicate `seq`, or lock contention corruption occurs.
- At least one crash/interruption recovery path is tested or simulated.
- The dashboard builds with the project command selected by the Runner.
- The dashboard renders a useful local view of at least three data families:
  WAL/events, genes/routes, and benchmark/results.
- Promotion is atomic: all accepted changes apply together or rollback cleanly.
- `handoff.md` stays sufficient for a resumed agent to continue without reading
  the full event log.

## Failure Criteria

The stress test fails if any are true:

- Replay cannot derive the current job state.
- Two writers corrupt `events.jsonl`.
- A checkpoint written mid-task is treated as authoritative.
- The agent applies changes outside the declared project or sandbox scope.
- The run cannot resume after an interrupted task.
- The dashboard requires hosted model/API calls for core local inspection.

## Risk Ladder

- Tier 0: scan, inventory, plan, API contract
- Tier 1: sandbox-only source edits
- Tier 2: project source edits behind Reviewer checks
- Tier 3: project commands, build, preview server
- Tier 4: dependency install or backend route changes
- Tier 5: promotion to the real project

The scheduler should prefer the lowest tier that can make progress. Failed
Runner checks should demote the task to Planner for split/replan instead of
silently retrying at higher risk.

## Claims Allowed After Completion

Allowed if the success criteria pass:

- "Socra Harness can resume a multi-task app build from replayed events."
- "The durable job system can build and promote a local dashboard through
  explicit review gates."
- "The dashboard is useful for inspecting local MumpixDB artifacts."

Not allowed from this run alone:

- "The agents can build arbitrary big apps autonomously."
- "No human approval is ever needed."
- "The dashboard is production-ready for external users."
