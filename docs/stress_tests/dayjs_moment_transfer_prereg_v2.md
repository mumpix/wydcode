# Day.js Moment Transfer Preregistration v2

Status: preregistered before calibration

Supersedes: none. Complements `dayjs_moment_transfer_prereg_v1`.

Rerun v1 result: negative. Uniform `route_fire_count: 6` on every candidate showed
that v1 used lexical top-k injection rather than governed selection. V2 tests
whether a governed router can fix the selection and injection-cost failures
without changing the gene pack, model, candidates, or hidden-feedback policy.

## Hypothesis And Single Variable

V2 changes exactly one variable: route selection.

Unchanged:

- Gene pack: `docs/stress_tests/generated/moment_gene_pack_blind_v1.json`
- Gene pack SHA-256: `d59f72c90208d18478d7e83e99b72f06a57c18b7013b767076d2c40ed359d212`
- Model: `ornith-1.0-35b-Q6_K.gguf`
- Model configuration: same 64k context and 16k output cap used in v1 unless a
  separate prereg is committed before calibration begins
- Candidates: E1-E5 at the same pre-fix Day.js commits
- Hidden-gate feedback: off for primary scoring
- Fresh checkout rule
- Score ladders from v1

Changed:

- Router: replace lexical top-k=6 with an Ornith relevance pre-pass, threshold,
  cap, and abstention.

Claim under test: self-governed retrieval. The same local model scores gene
relevance, then the same local model attempts the fix. This is not oracle
routing, embedding search, manual answer selection, or local-model
self-improvement.

## Router Specification

### Pre-Pass Mechanics

- Score genes in fixed batches of 8 genes per call.
- The 40-gene pack therefore requires 5 scoring calls per candidate.
- Grammar-constrained JSON output only.
- Hard output cap per scoring call: 2048 tokens.
- Router input per call:
  - task spec as given to the Planner
  - issue text visible to the Creator
  - the current batch's gene descriptions
- Router input may not include:
  - Day.js source files
  - hidden test files
  - hidden failure output
  - upstream fix diffs
  - v1 route-fire results for E1-E5

Per-gene schema:

```json
{
  "gene_id": "string",
  "relevance_score": 0.0,
  "reason": "string <= 200 chars",
  "fire": false
}
```

Failure rule:

- Any malformed scoring response or `finish_reason=length` scoring response
  causes the entire batch to abstain.
- A batch abstention scores every gene in that batch as `0.0`.
- The system may not retry a failed scoring batch until it gets a useful answer.
- Every batch abstention is recorded as `router_batch_abstained` with raw finish
  reason, response hash, and batch gene IDs.

### Fire Rule

The fire rule is:

- fire if `relevance_score >= T`
- cap fired genes at `N`
- if more than `N` genes clear `T`, fire the `N` highest-scoring genes
- if no gene clears `T`, abstain entirely and run the fix attempt with zero genes

The values of `T` and `N` are not chosen from E1-E5. They are chosen by the
calibration procedure below and ledgered before any v2 E1-E5 scoring call runs.

## Threshold Calibration

Calibration must happen on independent tasks only.

Allowed calibration sources:

- promotion-job traces
- n=50 recurrence benchmark tasks
- held-out Day.js issues outside E1-E5

The chosen calibration set must be named, hashed, and committed before router
scoring begins.

The calibration set must include null tasks: tasks where no moment-derived gene
would plausibly help a developer fix the task. At least one third of calibration
tasks must be null tasks. Null labels are represented by an empty
`relevant_gene_ids` list and `label_type: "null"`.

Calibration labels must be written and committed before router scores are
produced. Labels identify which genes are relevant to each calibration task.
Labels may not be edited after score inspection. Corrections require a new
calibration revision and therefore a new preregistered rerun version.

### Selected Threshold Rule

Rule A is selected. Rule B is explicitly rejected before commit to avoid hidden
degrees of freedom.

Rule A:

- choose the smallest threshold `T` that achieves precision `>= 0.80` on
  calibration labels while retaining recall `>= 0.60`
- recall is computed only over positive-label tasks because recall is undefined
  for null tasks
- null tasks contribute a separate constraint: spurious fire rate on null tasks
  must be `<= 0.10`
- ties are broken toward the higher `T`
- if no threshold satisfies all three constraints, record calibration failure
  and do not run E1-E5 under v2

`N` is chosen mechanically from the calibration fire-count distribution:

- set `N` to the 90th percentile of true-positive fired genes per calibration
  task after applying `T`
- minimum `N = 1`
- maximum `N = 4`
- round up to the nearest integer

Forbidden after this prereg is committed:

- adjusting `T`
- adjusting `N`
- adjusting batch size
- adjusting prompt wording
- adjusting grammar
- changing malformed-output handling
- changing max output cap
- rerunning calibration with changed labels after seeing E1-E5 route behavior

Any such change creates v3, not a v2 rescore.

## Predictions

<operator>:

- E1/E3/E4: router abstains or fires near zero; clean holds; no regression.
- E2: pure retrieval test; flips to pass if identity genes fire, fails otherwise.
- E5: relevant week genes may fire; still partial or fail on Day.js
  parser-table semantics.

Claude, conversation-level advisor prediction:

- E1/E3/E4: abstention on at least two of three; all three hold clean; E4
  returns to pass.
- E2: identity genes fire with probability around 0.7; conditional on firing,
  full pass probability around 0.6.
- E5: week genes fire; result improves to partial, such as `w` fixed or
  regression avoided, but does not fully pass.
- Most likely router pathology: score compression, with Ornith assigning most
  genes mid-range scores. If observed, this is a finding, not a reason to
  retune.

## Outcome Interpretation

These interpretations are committed before calibration and rerun.

- E2 flips with ledgered identity-gene fire: selection was the v1 bottleneck;
  self-governed retrieval is sufficient for direct-exemplar transfer.
- E2 fires identity genes but still fails: application, not selection, is the
  bottleneck; transfer claim narrows further.
- E1/E3/E4 hold with abstention or low fires: injection cost is controllable by
  abstention; governed routing beats top-k on the cost axis regardless of E2/E5.
- E4 regresses again despite abstention or low fires: injection cost is not the
  full explanation of the v1 E4 regression; investigate before any v3.
- Router batch-abstain rate greater than 40%: the pre-pass is not viable at this
  model/configuration and is reported as a negative feasibility result.
- Score compression prevents a threshold satisfying Rule A: self-governed
  relevance scoring is not separable enough under this model/configuration; do
  not run E1-E5 under v2.

## Required Artifacts Before Rerun

Each artifact must be hashed and committed before the E1-E5 rerun:

1. This prereg.
2. Calibration set definition and task hashes.
3. Calibration labels.
4. Router prompt and grammar files.
5. Calibration score distribution.
6. Ledgered `T` and `N`.
7. Rerun runner script.

## Rerun Artifacts

Each candidate must produce:

- route scoring ledger with every scored gene, score, reason, and fired/abstained
  status
- `router_batch_abstained` events where applicable
- fired gene IDs
- attempt events
- focused hidden gate result
- full-suite result when focused gate passes
- final score on the v1 ladders

Summary JSON must mirror
`docs/stress_tests/generated/dayjs_moment_transfer_rerun_v1_summary.json` and
add:

- `router_abstain_events`
- `fired_gene_ids`
- `scored_gene_ids`
- `threshold_T`
- `max_fired_N`
- `calibration_artifact_hash`

## Allowed Claims If V2 Passes

- "A governed, abstaining router reduced injection cost relative to lexical
  top-k routing."
- "Self-governed retrieval can select useful genes from a broad moment-derived
  pack under independently calibrated thresholds."
- "The observed lift, if any, is attributable to specific fired genes under
  hidden-feedback-off scoring."

## Blocked Claims

- "V2 proves general cross-repo transfer."
- "The threshold was tuned for E1-E5."
- "The local model became intrinsically better."
- "Static gene packs are production-ready."
- "A route fire is useful without hidden-gate evidence and no-regression checks."
