# wydcode

Describe a bug at night; by morning there is a fix waiting that provably could
not have touched your source tree. `wydcode` gives you a hash-pinned diff to review
over coffee and promote with one command. The value is not "AI writes code"; a
dozen tools do that. It is delegation without supervision: leave it alone, get a
reviewable fix, and keep real writes behind a promotion gate.

`wydcode` is the public npm package and command. The implementation and some
historical receipts still use the Socra Harness engine name, and `.socra/`
remains the on-disk state directory.

## License

wydcode is source-available under the Business Source License 1.1 (BUSL-1.1).
You may use it in production except to offer wydcode or Socra Harness to third
parties as a commercial hosted service. Each version converts to Apache-2.0 on
the earlier of its stated Change Date or four years after its first public BUSL
distribution. This release's Change Date is 2030-07-09. See [LICENSE](LICENSE).

## External V1 Reproduction

The [V1 control canonical-reproduction package](docs/reproduction/v1-control/README.md)
contains 30 frozen OpenAI-compatible request payloads, the expected canonical
action and family-stability vector, a fail-closed runner, and a machine-readable
report schema. It requires the exact Ornith-35B model bytes but permits an
identified alternate runtime; canonical-hash and verdict-level agreement are
required, while raw response-byte identity is reported only as a diagnostic.

The package is ready for an independent party to run. Its checked-in
source-archive self-check is not external replication evidence and does not, by
itself, satisfy the program's independent-reproduction milestone.

## 90-Second Check

Prerequisites:

- Python `3.11+`
- `git`
- `node`
- `npm`
- internet access for first install and model pull
- `ollama` if you use the Ollama commands below

For the real-model check, also run an OpenAI-compatible local model endpoint.
With Ollama:

```bash
# in another terminal, if Ollama is not already running
ollama serve
```

Then:

```bash
ollama pull qwen2.5-coder:14b
```

Install `wydcode` from npm:

```bash
npm install -g wydcode
wydcode --help
```

Or install from this checkout:

```bash
npm install -g .
wydcode --help
```

Or install the Python package directly:

```bash
PYTHON="$(command -v python3.12 || command -v python3.11 || command -v python3)"
"$PYTHON" - <<'PY'
import sys
if sys.version_info < (3, 11):
    raise SystemExit("wydcode requires Python 3.11+. Install Python 3.11+ and rerun this block.")
PY
"$PYTHON" -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

Run the fixture loop:

```bash
python scripts/run_product_five_step_check.py \
  --endpoint http://127.0.0.1:11434/v1 \
  --model qwen2.5-coder:14b \
  --receipt-scope local_workstation_smoke \
  --keep-workdir
```

Expected shape:

```text
git init: exit=0
git add: exit=0
git commit fixture: exit=0
wydcode init: exit=0
wydcode fix: exit=0
wydcode review: exit=0
wydcode approve: exit=0
wydcode promote: exit=0
npm test real tree: exit=0
receipt: .../docs/generated/product_five_step_check_latest.json
wydcode_setup_under_five_minutes: True
```

The fixture starts with:

```js
export function add(a, b) {
  return a - b;
}
```

The promoted real tree should end with:

```js
export function add(a, b) {
  return a + b;
}
```

## Product Flow

Initialize a git repo:

```bash
wydcode init \
  --project ./my-repo \
  --endpoint http://127.0.0.1:11434/v1 \
  --model qwen2.5-coder:14b
```

Start a fix:

```bash
wydcode fix \
  "In the updateLocale plugin, partial updates to nested locale formats wipe out sibling formats." \
  --project ./my-repo \
  --declared-file src/plugin/updateLocale/index.js
```

Review, then approve and promote or reject:

```bash
wydcode review --project ./my-repo
wydcode approve --project ./my-repo
wydcode promote --project ./my-repo
# Or, when the staged patch is wrong:
wydcode reject --project ./my-repo --reason "Held-out probe fails for nested arrays"
```

Important expected behavior:

```text
review  -> prints the exact dry-run diff and records hashes
approve -> must be a separate command, bound to the presented diff hash
reject  -> records a terminal human rejection for that hash and exports its trace
promote -> the only product command that writes the real source tree
```

Every successful promotion, gate-rejected task attempt, and explicit human
rejection appends a
content-free trace to the local, cross-project ledger at
`~/.wydcode/traces/events.jsonl`. MumpixDB maintains a
rebuildable index of those traces; the hash-chained JSONL remains the source of
truth. Inspect the growing fix journal or repair a missed export with:

```bash
wydcode traces status
wydcode traces sync --project ./my-repo
```

`traces status` reports both indexed and pending event counts and exits nonzero
while pending events exist. A trace is
durable as soon as it reaches the hash-chained JSONL ledger, but it is not
available in the rebuildable MumpixDB index until the pending count returns to
zero. Exact recurrence routing reads and verifies the hash-chained source ledger
directly; it does not trust approximate index results for route selection.
`traces sync` exits nonzero when any index update remains incomplete.

Trace records contain repository identity, task and model accounting, gate and
artifact hashes, and changed-file paths. They do not contain source or patch
content, and they never infer a recurrence family during collection.

### Exact Recurrence Retrieval

Retrieval is exact-or-abstain. It never uses embeddings, model relevance
scores, thresholds, nearest neighbors, or approximate fallback. A fix opts in
with a structured card compiled under the frozen four-field grammar:

```bash
wydcode fix \
  "A later instance violates the same terminal-state invariant" \
  --project ./my-repo \
  --declared-file src/state.js \
  --recurrence-card recurrence-card.json
```

After reading a passing diff, a reviewer may bind behavior rather than source
or patch text. Minting also requires a passing held-out evidence artifact with
hidden feedback disabled:

```bash
wydcode approve \
  --project ./my-repo \
  --behavior-card behavior-preference.json \
  --heldout-evidence heldout-evidence.json
wydcode promote --project ./my-repo
```

The promotion mints a probationary project-scoped `PREFER` gene only when the
task gate, full-suite milestone, held-out probe, human authorization, bundle
hash, repository identity, and exact key all agree. A later task fires only
when exactly one prior gene has the same complete key. Missing keys, collisions,
project mismatches, and exact task replays abstain.
Injection also abstains unless the configured context budget preserves the full
output cap, the existing prompt, and a fixed safety margin; retrieval never
borrows output headroom.

For a paired cold control, create the same frozen task in an isolated checkout
with `--retrieval disabled`. A route fire or retrieval-backed promotion is not
by itself a capability lift; that claim requires the gene-backed arm to pass
where its paired cold arm fails under the same budgets and gates.

Examples: [recurrence card](examples/exact-recurrence-card.json),
[behavior card](examples/behavior-preference-card.json), and
[held-out evidence](examples/heldout-gene-evidence.json). Existing traces that
predate this mechanism are not retroactively enriched or treated as genes.

### Large-file output contract

For a single existing file whose estimated full replacement would consume at
least 75% of the reserved output budget, wydcode automatically requests exact
anchored edits instead of a full-file rewrite. Every anchor must match the
original file exactly once, edit ranges may not overlap, and paths must remain
inside the declared file set. Missing, repeated, overlapping, mixed-contract,
or otherwise malformed anchors fail closed before an artifact reaches the test
overlay. The harness then materializes accepted edits into the same atomic
sandbox and runs the ordinary syntax, test, review, approval, and promotion
gates; anchored mode does not bypass or weaken any gate.

Gate outcomes distinguish a patch failure from a gate that could not execute.
A syntax or test failure is evidence against the patch. A missing parser,
compiler, test runner, or dependency is reported as infrastructure unavailable
and blocks the task without classifying the patch as bad.

Plan-only smoke without a live model:

```bash
wydcode fix \
  "Fix add so it returns the sum" \
  --project ./my-repo \
  --declared-file src/math.js \
  --plan-only
```

## How To Delegate Well

Good bug descriptions name the area, plugin, file, function, or error surface.
This helps `wydcode` choose a narrow first scope or fail closed.

Better:

```text
In the updateLocale plugin, partial updates to nested locale formats wipe out sibling formats.
```

Also good:

```text
processValue appears to turn --timestamp into NaN before applyCoercions can run.
```

Weak:

```text
It breaks when I pass a timestamp.
```

If `wydcode` cannot determine a safe file scope, it stops and asks for
`--declared-file`. That is intentional. Failing closed is a product feature;
guessing wrong is a bug.

## Model Expectations

Small local models can be useful behind the gate, but they are not magic. In our
receipts, `qwen2.5-coder:14b` handled small local JavaScript fixes and failed on
a real TypeScript library by returning advice instead of a patch. The gate kept
that failure out of the source tree.

Use a stronger model when the repo is large, TypeScript-heavy, cross-file, or
semantically subtle. `wydcode`'s job is to make the attempt auditable and gated, not
to pretend every model can fix every bug.

## Safety Model

`wydcode` is a workspace tool, not a security sandbox.

- The model can see the source files included in its prompt.
- The model writes staged artifacts under `.socra/`.
- Product source writes require `review -> approve -> promote`.
- A reviewed patch can instead end with `reject`; that exact artifact hash can
  never be approved afterward.
- Approval is hash-bound to the exact presented diff.
- `fix` requires the configured local endpoint to be reachable before creating a
  real job.
- Hosted fallback is disabled in the generated config.
- Do not run `wydcode` on repositories containing secrets you would not show to the
  configured model endpoint.

See [SECURITY.md](SECURITY.md).

## Receipts

These are append-only evidence, not marketing claims.

| Run | Date | Model | Outcome | Lesson |
| --- | --- | --- | --- | --- |
| Clean VM exit test | 2026-07-09 | `qwen2.5-coder:14b` | pass | setup and the five-step loop worked on a fresh Ubuntu VM |
| Day.js real-repo exam | 2026-07-06 | `ornith-1.0-35b-Q6_K` | 3/5 clean primary passes | even a 35B local model has a real envelope |
| Overnight Day.js run | 2026-07-09 | `qwen2.5-coder:14b` | `human_rejects_diff` | the gate caught a plausible task-green but semantically unsafe fix |
| Cold yargs run | 2026-07-09 | `qwen2.5-coder:14b` | `bad_fix_gate_red`, subtype `not_a_patch` | advisory prose died at static review before tests or source writes |
| Scope inference rerun | 2026-07-09 | `qwen2.5-coder:14b` | scope fixed, patch still rejected | inference improved; model quality remained bounded |
| Acquisition false-negative audit | 2026-07-12 | `ornith-1.0-35b-Q6_K` | frozen `0/10`; repaired tail `4/5` promoted | failure-layer bucketing found a deterministic newline defect in Wydcode, not a pure model ceiling |

Receipt index:

- [Generated receipts](docs/generated/README.md)
- [Public package rehearsal](docs/generated/wydcode_public_rehearsal_20260710.json)
- [Public full-loop rehearsal](docs/generated/wydcode_full_loop_rehearsal_20260710.json)
- [Registry action receipt](docs/generated/wydcode_registry_action_20260710.json)
- [Clean VM exit test](docs/generated/clean_machine_exit_test_lima_qwen_20260709.json)
- [Overnight Day.js result](docs/generated/overnight_real_repo_run_v1_result.json)
- [Cold real-issue VM result](docs/generated/cold_real_issue_vm_run_v1_result.json)
- [Scope inference rerun receipt](docs/generated/scope_inference_after_overnight_arm_a.json)
- [Frozen acquisition result](docs/generated/ornith35b_acquisition_stopping_result_v1_20260712.json)
- [Repaired acquisition-tail result](docs/generated/wydcode_final_newline_repair_tail_replication_result_v1_20260712.json)
- [Moment-to-Day.js transfer writeup](docs/stress_tests/moment_to_dayjs_transfer_writeup.md)
- [Scope inference v1.1 spec](docs/SCOPE_INFERENCE_V1_1_SPEC.md)

## Clean-Machine Exit Test

On a fresh Ubuntu/Linux VM:

```bash
bash scripts/run_clean_machine_exit_test_ubuntu.sh
```

The script installs documented prerequisites when needed, starts Ollama, pulls
`qwen2.5-coder:14b`, installs `wydcode` into a local venv, and runs the five-step
fixture check with `receipt_scope=clean_machine_exit_test`.

Timing is split into:

- prerequisite setup: external tools and model acquisition
- `wydcode` setup: install time plus `wydcode init`
- fix loop: `fix -> review -> approve -> promote -> npm test`

Only `wydcode` setup is the under-five-minute setup claim. Model pull and inference
time are reported separately.

## Stranger-Test Protocol

This is the launch gate.

- two people who have never seen the project
- README only
- no coaching, hints, or touching their machine
- success means the fixture loop completes unassisted
- every stall is copied verbatim as a docs bug
- if either person stalls, patch docs and rerun with a fresh stranger
- if both pass, launch

## Pre-Launch Gate

- The repository must be public before Show HN or stranger testing.
- The npm metadata links must resolve publicly before the next public publish.
- The two-stranger gate must pass before the launch post is published.

## Source And Contributions

The source is licensed under BUSL-1.1; see [LICENSE](LICENSE). The `wydcode`,
Socra Harness, Socra, and MumpixDB names and logos are not licensed with the
source; see [TRADEMARKS.md](TRADEMARKS.md).

Security reports belong in the repository's private vulnerability-reporting
form, not a public issue. External code contributions require the contributor
terms described in [CONTRIBUTING.md](CONTRIBUTING.md) before merge.

## Current Limits

- v1 scope inference uses path and filename signals. v1.1 will add
  content-token rarity matching; see [Scope Inference v1.1](docs/SCOPE_INFERENCE_V1_1_SPEC.md).
- Historical receipts may mention `socra`, `socra-harness`, or Socra Harness.
  Those are the engine and pre-public-name labels; the public package and command
  are `wydcode`.
- The project is local-first. It assumes you control the endpoint you configure.

## Additional Harness Tools

Start an interactive local GGUF session:

```bash
wydcode start
```

Serve a GGUF through the local OpenAI-compatible endpoint:

```bash
wydcode serve \
  --model ~/models/model.gguf \
  --llama-server /path/to/llama-server \
  --alias MyLocalCoder \
  --port 11439
```

Benchmark a GGUF:

```bash
wydcode eval humaneval \
  --model ~/models/model.gguf \
  --llama-cli /path/to/llama-cli \
  --tasks /path/to/humaneval.jsonl \
  --mode socra
```

Scan a repo for repeatable candidates:

```bash
wydcode scan ./my-repo --out .socra/candidates.json
```

Show status:

```bash
wydcode status --project ./my-repo
```
