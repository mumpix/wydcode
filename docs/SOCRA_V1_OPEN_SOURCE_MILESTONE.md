# Socra v1 Open-Source Milestone

## Pitch

Autonomous overnight bug-fixing on your own repo, with a local model, where
nothing touches your tree without a hash-pinned diff you approve.

## Positioning

Socra is the trustworthy agent. Not the smartest; the one you can leave alone.

Differentiators:

- hash-gated promotion: the agent cannot modify your source outside promotion
- local-model first: no API bill, code never leaves the machine by default
- event-sourced jobs: every attempt, failure, intervention, and approval is replayable

Launch asset: the moment-to-Day.js transfer writeup plus the Day.js exam results.
Honest methodology plus negative results is the launch post people can trust.

## v1 Scope

### Naming Status

`socra` is not currently usable as a package or CLI name. Registry checks found
an existing npm package tied to `socra.com` and an active PyPI package described
as the official Python library of socra AI. Until a final name is chosen, local
development uses the existing `socra-harness` package/command and avoids adding
a bare `socra` entry point.

Final naming must clear four namespaces before the week-7 docs pass: npm, PyPI,
GitHub organization/user, and trademark-in-class. Run registry API checks,
GitHub org lookup, USPTO search, and general web search on a shortlist before
the name appears in public launch docs.

### Commands

| Command | Behavior |
| --- | --- |
| `socra-harness init` | Detect git repo, package manager, test command, and OpenAI-compatible endpoint; write `.socra/config.json`; refuse non-git repos and warn if dirty |
| `socra-harness fix "<description or issue URL>"` | Start and run an event-sourced job: plan, workspace-staging attempts, gate on repo tests, produce promotion candidate; `--plan-only` is the non-running smoke mode |
| `socra-harness status` | Show job state, attempts, last gate result, and event tail |
| `socra-harness review` | Present dry-run diff and record `promotion_diff_presented` with hash |
| `socra-harness approve` | Separate invocation; records `promotion_human_authorized` bound to the presented hash |
| `socra-harness promote` | Execute promotion: preimage checks, rollback snapshot, writes, post-write verification, receipts |
| `socra-harness rollback` | Restore from the rollback snapshot of the last promotion |

### Core Guarantees

- Real source is never written outside `promote`.
- Every non-promoted edit lives in `.socra/` as workspace staging, not a hardened security sandbox.
- Two-step review and approval are hash-bound and enforced; combined review/approval exits with code `2`.
- Every job is replayable from `events.jsonl`.
- Gates use the repo's own test command plus syntax/build checks. Socra does not invent success.
- Git is required. Without git, Socra refuses to run.
- Attempt failures use the fixed v1 taxonomy: `length_death`,
  `malformed_output`, `gate_failed`, `endpoint_error`, and `interrupted`.
- v1 repair scope is explicit-first: `--declared-file` is the honest path.
  Without it, Socra uses deterministic filename/path-token matching against the
  bug description plus a toy-repo single-file fallback. Ambiguous scope fails
  closed and asks for `--declared-file` instead of spending a model call on a
  broad entry-file guess. Failing-test stack-trace inference remains a post-v1.0
  planner feature.

### Security Boundary

Socra's v1 staging area is not a security sandbox. Project tests and commands run
with the current user's privileges. Use a VM or container for hostile or
untrusted repositories.

### Model Support

v1 supports any OpenAI-compatible chat endpoint, including Ollama, llama.cpp
server, LM Studio, and cloud APIs with a key.

Config fields:

- `endpoint`
- `model`
- `context_budget`
- `max_output`

Ship tuned defaults for the validated envelope:

- module-sized tasks
- at most two declared files for JSON-style file output
- anchored-edit output contract for files above roughly 300 lines
- `finish_reason=length` with no code classified separately from wrong code

### Platforms

- macOS and Linux
- Windows through WSL only, documented but not natively supported
- Node 18+ repositories only for v1

Python support is intentionally cut from v1. Adding pytest detection and a
Python edit contract is the v1.1 generalization proof.

## Cut From v1

- exam/benchmark framework; returns as an exam command in v1.1
- gene packs and MumpixDB governed routes
- multi-model routing and planner/creator model split
- LaunchAgent or daemon management
- GitHub Action wrapper
- frontend UI

## Build Order

### Weeks 1-2: De-<operator>-fication

Remove hardcoded local paths, Ornith-specific assumptions, and LaunchAgent
dependencies. Add config schema and `init` detection. Run end-to-end on a fresh
Linux VM against a toy git repo.

Exit test: clean-machine clone, init, fix, promote in under five minutes of setup.

### Weeks 3-4: Model Generality

Add OpenAI-compatible client support, Ollama quirks, context/output budget
config, anchored-edit default for large files, and explicit
`finish_reason=length` handling.

Exit test: same toy bug fixed through Ollama, llama.cpp, and one cloud API.

### Weeks 5-6: Promotion UX

Polish `review`, `approve`, `promote`, and `rollback`: readable diff
presentation, human-readable receipts, and crisp errors for blocked states.
Dogfood Socra on Socra for small issues and ledger the results.

Exit test: the review/approval/promote loop feels obvious to someone who has
never seen the docs.

### Week 7: Docs And Hardening

Write README, SECURITY.md, config reference, "how it works", and issue templates.

Exit test: two strangers install from README alone, unassisted.

### Week 8: Launch Prep

Publish the moment-to-Day.js transfer writeup, publish the repo, publish npm
package, and launch.

Launch trigger: transfer experiment written up, whatever the result.

Timebox rule: any week that slips twice gets scope cut, not deadline moved.

## License And IP

- CLI and harness core: BUSL-1.1, with a production-use grant except for offering
  the work to third parties as a commercial hosted service. Each version converts
  to Apache-2.0 on its Change Date.
- Hold-back: MumpixDB governed routes, gene packs, and RLP verification layer.
- Final package/product name decision before npm publish.
- Patent conversion deadline: 2027-04-13. Calendar review for 2027-01.

Confirm the BUSL/patent strategy against the non-provisional plan before the
repo goes public.

## Monetization Sequence

1. v1: free. Goal is users and issues, not dollars.
2. v1.x: exam command free as the marketing engine.
3. Paid: memory layer, team approvals, multi-repo, hosted dashboards, GitHub App.

## 90-Day Success Criteria

- 500 GitHub stars or 20 strangers with a completed fix-to-promote loop
- at least 5 issues filed by non-<operator> humans
- 1 external contributor PR merged
- zero reports of Socra modifying a tree without approval

## Risks

- Setup friction kills adoption.
- Local models disappoint on strangers' repos.
- Scope creep from the cut list.
- Competing VDSX projects stretch the 8-week plan into 16 weeks.
