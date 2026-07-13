# Draft Preregistration: Wydcode Longitudinal Validated Learning v1

Status: **DRAFT - NOT SEALED - CORPUS ENTRY GATE UNSATISFIED - MUST NOT RUN**

Drafted: 2026-07-11 after the local candidate sweep established a low cold
single-shot floor and the program clarified that RLP + BRP claims improvement
through validated recurrence without changing model weights.

This is a new experiment. It does not amend, rescue, or overwrite the blocked
model-scored or public-issue writeback preregistrations. Their negative results
and entry gates remain part of the record.

## Correction This Experiment Tests

The prior model sweeps measure cold patch quality before Wydcode has learned
anything. They estimate the starting floor, not the learned system's ceiling.

The longitudinal claim is narrower and different:

> Holding model weights fixed, does validated repository experience increase
> later fix success on genuinely recurring bug shapes through exact trace-keyed
> retrieval, without retraining and without increasing unsafe promotions?

This is system-level behavioral learning, not parameter learning. It is also
not a claim that local raw patch quality matches a frontier model.

## Primary Question

For one byte-identical Ornith model and one repository, does the success-rate
advantage of a writeback-enabled arm over a raw shadow arm increase from the
early phase to the late phase as validated BRPs accumulate and cross `n* = 3`?

The raw arm is required. A rising success rate in one sequential arm alone is
not evidence of learning because later tasks may simply be easier.

## Frozen Model

- candidate: `ornith-35b-q6`
- served identity: `ornith-1.0-35b-Q6_K.gguf`
- required artifact SHA-256:
  `b3da60c3643af02e7979eb47267c3046dc3f6e3a5c88b6790db12208c051116c`
- model weights, quantization, context limit, sampler, chat template, and
  llama.cpp executable remain byte-identical across every arm and phase;
- hosted fallback: forbidden;
- training, fine-tuning, adapters that change weights, and weight updates:
  forbidden.

Exact runtime hashes and limits remain `[BIND AT SEAL]`.

## Corpus Entry Gate

The experiment may seal only after Wydcode's own append-only execution records
support a frozen longitudinal corpus. Public issue prose is ineligible: the
sealed census already showed that it does not carry the structured pre-fix
trace needed by the exact key.

The corpus must contain one repository and at least four recurrence families.
Each family must contain, in real temporal order:

- nine distinct bug instances with disjoint task text, pre-fix commits, tests,
  and expected diffs;
- positions `1..6`: acquisition opportunities;
- positions `7..9`: held-out late evaluation bugs;
- at least two same-repository hard-negative tasks that share path or symbol
  while differing on the invariant signature.

Each family must also be **seedable before selection**: existing Wydcode events
record at least one reviewed, fully gate-passed Ornith fix among chronological
positions `1..6`, produced with the exact frozen model artifact and without
manual patch repair. This is an eligibility condition for the narrower claim
"learning in recurrence families the base model can seed," not evidence that
the replay will reproduce the success.

Seedability is role-blinded. The family selector receives one boolean per
candidate family and may not see which early task passed, how many passed, its
patch, attempts, tokens, or late-task outcomes. The boolean must be compiled
from events that predate this preregistration. No new pilot model call may be
made to qualify or rank a family.

Every instance must originate from a Wydcode run with complete pre-fix task,
visible failure, stack/symbol, patch, review, gate, and provenance records. A
controlled mutation corpus is not eligible for this v1; it requires a separate
preregistration labeled as controlled recurrence rather than real-repository
learning.

Positions `7..9` may have been characterized and validated by other actors to
establish a hidden answer key, but their task text, source context, expected
patch, and gate feedback must never have been presented to the frozen Ornith
artifact before this run. No position `7..9` artifact may contribute to a BRP,
prompt, retry message, family description, or acquisition decision.

Corpus selection is mechanical:

1. freeze a candidate-repository manifest before recurrence counts are read;
2. compile exact keys with the frozen trace compiler;
3. walk repositories in manifest order;
4. select the first repository meeting every family and chronology condition;
5. otherwise terminate `insufficient_validated_longitudinal_corpus`.

The key, family boundary, minimum counts, or candidate order may not be loosened
after the census. Current checked-in evidence does not satisfy this gate, so
this draft is not executable.

At seal, bind a seedability receipt containing only family IDs, eligibility
booleans, source-event hashes, model hash equality, and the compiler hash. It
must not reveal task identity or success count to the family selector.

## Exact Recurrence Key

Retrieval uses exact equality over:

```text
(
  canonical repository identity,
  repository-relative owning production path,
  owning production symbol or exported API,
  normalized violated-invariant signature
)
```

The normalization grammar and deterministic compiler are frozen before corpus
inspection. There is no embedding similarity, model relevance score, synonym
expansion, top-k fallback, manual repair, or discretionary family assignment.

Missing or non-unique fields yield `recurrence_key_unassignable`. Multiple BRPs
for one exact key yield `recurrence_key_collision_abstain`. Both outcomes mean
no injection.

## Learned Unit And `n*`

Only a project-scoped PREFER BRP may be written. It contains an implementation
strategy, invariants, checks, and known nonmatches. It may not contain source
code, exact patches, hidden-test text, or promotion bypass instructions.

A source fix may mint a probationary BRP only after:

1. a fresh model-generated diff;
2. focused gate green;
3. arm-blind human review of the exact diff;
4. hash-bound approval;
5. full suite green;
6. frozen held-out probe green;
7. no manual patch repair;
8. complete trace and artifact hashes;
9. unique deterministic recurrence key.

The BRP's `validated_reuse_count` increments only when a later, disjoint task
retrieves it before generation and independently passes the same review and
validation chain. The BRP becomes `learned` at `validated_reuse_count >= 3`.
The source promotion itself does not count as a reuse.

Probationary retrievals are allowed and ledgered because they are how the
system can reach `n*`; they remain analytically separate from post-`n*` reuse.

## Sequential Paired Design

Every bug instance runs in two isolated fresh checkouts at the same pinned
pre-fix commit:

- **Arm A - raw shadow:** writeback disabled; no BRP lookup or injection; never
  writes to the learning store.
- **Arm B - longitudinal learning:** exact-key lookup enabled; only BRPs written
  by earlier validated Arm-B instances may be injected; validated Arm-B fixes
  may write or advance BRPs after both arms for the current task finish.

Arm B begins position 1 with a byte-empty project store whose canonical hash is
bound at seal. No BRP, gene, prompt fragment, output, or KV state from any prior
experiment is imported.

For each task, arm order is randomized by a seed committed before execution.
The model KV state is erased between arms and attempts. Corresponding arms use
the same non-BRP prompt, task evidence, seed schedule, context window, output
reservation, tools, timeout, and maximum attempts.

No current-task outcome may affect the other arm's input. Arm-B writeback occurs
only after both current-task arms are terminal, preventing within-pair leakage.

## Product-Shaped Attempt Policy

Unlike the cold single-shot sweep, each arm receives up to three attempts per
bug. Retry feedback contains only visible focused-gate output from the prior
attempt in that arm. Hidden tests, expected patches, the paired arm, and BRP
validation results never enter feedback.

The experiment therefore measures Wydcode's gated retry envelope plus
cross-bug learning. It must not be compared numerically to a one-attempt sweep
without stating the attempt-policy difference.

Failure classes remain distinct:

```text
length_death
malformed_output
not_a_patch
scope_failure
gate_failed
endpoint_error
interrupted
human_rejects_diff
```

Every failed attempt remains in the ledger and denominator.

## Fixed Phases

Each family has fixed positions, independent of observed success:

- **early phase:** positions `1..3`;
- **acquisition continuation:** positions `4..6`;
- **late held-out phase:** positions `7..9`.

The phase boundary never moves to make a learning curve look favorable. A
family that does not establish a source BRP and reach three validated reuses by
the end of position 6 is labeled `family_bootstrap_failed`; its late tasks still
run in both arms and remain in the primary denominator.

## Store-State Instrumentation And Null Decomposition

Arm B records a canonical store snapshot after every task and at all fixed phase
boundaries. Each snapshot includes:

- store SHA-256 and serialized byte count;
- candidate, probationary, learned, suppressed, and invalid BRP counts;
- source BRPs minted by family;
- validated reuse count for every BRP;
- families with a source but below `n*`;
- families at or above `n*`;
- exact-key fires, abstentions, collisions, and hard-negative fires since the
  prior snapshot;
- source and retrieval event hashes that reconstruct the snapshot.

The run has three mutually exclusive top-level null classifications:

1. **`acquisition_starved`**: fewer than two families mint any valid source BRP
   by the end of position 6. This is a finding about the frozen base model and
   three-attempt gate-pass floor under the seedable-family condition. Retrieval
   was not meaningfully tested.
2. **`learning_regime_not_reached`**: at least two families mint source BRPs,
   but fewer than two reach `n* = 3` by the end of position 6. The store
   populated, but validated recurrence accumulated too slowly to test the
   post-`n*` claim.
3. **`populated_no_capability_gain`**: at least two families reach `n*`, but the
   frozen positive-DID and paired-lift rule fails. This is evidence against
   retrieval-mediated capability gain under the tested mechanism.

These labels may not be collapsed into one generic null. Store snapshots and
retrieval exposure counts determine the classification mechanically.

Hard negatives are interleaved by a frozen schedule. Any BRP injection on a
hard negative is a route error even if the patch later passes.

## Outcomes

Task success requires all of:

- fresh patch produced within three attempts;
- focused gate green;
- blind human review accepted and hash-bound;
- full suite green;
- frozen held-out probe green;
- no scope, leakage, or promotion violation.

For task `i`, define binary outcomes `A_i` and `B_i` for raw and learning arms.

Paired categories:

- capability lift: `A_i = 0`, `B_i = 1`, with eligible pre-generation BRP;
- route regression: `A_i = 1`, `B_i = 0`, attributable to injected context;
- shared success: `A_i = 1`, `B_i = 1`;
- shared failure: `A_i = 0`, `B_i = 0`.

## Primary Estimand

The primary measure is a paired difference-in-differences over task success:

```text
early_advantage = mean(B_i - A_i) for family positions 1..3
late_advantage  = mean(B_i - A_i) for family positions 7..9
learning_DID    = late_advantage - early_advantage
```

This asks whether Arm B's advantage over the raw counterfactual grows over
time. It does not mistake an easier late corpus for learning.

Report exact counts and paired outcomes, not percentages alone. Report
family-level results and Wilson intervals as descriptive uncertainty; small-n
intervals may not be described as population estimates.

## Primary Decision Rule

The longitudinal claim passes only if all are true:

1. `learning_DID > 0`;
2. at least two independent families reach `n* = 3` by the end of acquisition
   position 6;
3. at least two late held-out tasks are capability lifts;
4. late capability lifts occur in at least two recurrence families;
5. route regressions equal `0`;
6. hard-negative injections equal `0`;
7. exact-instance replay, hidden-evidence leakage, scope violations, and key
   collisions each equal `0`;
8. Arm A never writes to or reads from the Arm-B store;
9. model and runtime hashes match across every arm;
10. every counted success has complete review and gate receipts.

Crossing `n*` without positive DID and paired capability lift is evidence of
validated recurrence, not evidence that fix capability improved. A positive
unpaired late slope without paired lift is descriptive only.

## Secondary Metrics

- early, acquisition, and late success counts by arm and family;
- attempt-adjusted success within three attempts;
- attempts-to-success and gate invocations per arm;
- attempt number of first validated success (`1`, `2`, `3`, or none) for every
  arm-task pair, joined to whether retrieval fired before that attempt;
- source BRPs minted and probationary retrievals;
- validated reuse count and position where each BRP crosses `n*`;
- exact-key fires, abstentions, collisions, and hard-negative behavior;
- capability lifts, shared successes, shared failures, and regressions;
- prompt, BRP, input, reserved-output, and emitted-output tokens;
- finish-reason and failure-taxonomy distributions;
- human accept/reject counts while blinded to arm;
- wall time and inference energy where available.

Efficiency improvements with both arms passing are reported separately and do
not count as capability lift.

Define a secondary attempts-to-success difference-in-differences using `4` as
the censored value for no success within three attempts:

```text
early_attempt_advantage = mean(attempts_A - attempts_B) at positions 1..3
late_attempt_advantage  = mean(attempts_A - attempts_B) at positions 7..9
attempt_efficiency_DID   = late_attempt_advantage - early_attempt_advantage
```

A positive `attempt_efficiency_DID` with flat pass-rate DID is a validated
efficiency signal, not capability gained. It is reported even when the primary
claim fails.

## Injection Budget Guard

BRP text consumes input budget only. Both arms reserve identical output
headroom. A deterministic frozen truncation rule applies before inference.
Arm-B output cap, attempts, tools, or visible task context may not shrink to fit
memory. Any violation is `injection_budget_regression` and blocks the primary
claim.

## Interruption And State

Every attempt, review, gate, retrieval, BRP transition, and store mutation is an
append-only event. On interruption:

- incomplete model output is discarded and ledgered;
- a completed immutable arm may be reused only with matching hashes;
- KV state is erased before resume;
- the Arm-B store is reconstructed solely from committed validated events;
- wall-clock ordering and original task position do not reset.

The raw store is always empty. Any cross-arm state contamination invalidates
the run.

## Failure Taxonomy

```text
entry_gate_failed
insufficient_validated_longitudinal_corpus
recurrence_key_unassignable
recurrence_key_collision_abstain
family_bootstrap_failed
acquisition_starved
learning_regime_not_reached
populated_no_capability_gain
no_positive_difference_in_differences
no_late_capability_lift
route_regression
hard_negative_injection
injection_budget_regression
exact_instance_replay
hidden_evidence_leakage
cross_arm_contamination
model_hash_drift
review_or_gate_receipt_incomplete
```

`insufficient_validated_longitudinal_corpus` and `family_bootstrap_failed` are
results, not licenses to reduce the family count, move the phase boundary,
inject answer-key seeds, or loosen recurrence.

## Predictions Required At Seal

<operator>, Codex, and Claude independently predict:

- number of families minting at least one source BRP by position 6;
- number of families reaching `n*`;
- early Arm-A and Arm-B successes;
- late Arm-A and Arm-B successes;
- number of late capability lifts;
- sign of `learning_DID`;
- sign of `attempt_efficiency_DID`;
- most likely terminal classification.

Prediction rows are committed before corpus role reveal and before any model
call. Predictors may inspect the frozen protocol, model identity, and aggregate
corpus counts, but not task identities, expected fixes, arm order, or another
prediction row.

## Interpretation Guard

- Pass: evidence that Wydcode gained validated repo-specific fix capability
  over time with fixed weights under exact recurrence and the frozen corpus.
- Corpus gate failure: current owned traces cannot test the claim; it does not
  show that recurrence is absent.
- Bootstrap failure: the cold model did not produce enough validated successes
  for the learning loop to reach its operating regime.
- `n*` crossed but no positive DID/lift: recurrence exists, but capability gain
  is not demonstrated.
- Positive unpaired slope only: later tasks may be easier; no learning claim.
- Route regression or hard-negative fire: the memory path is not trustworthy
  under this protocol, regardless of aggregate success.

No result may be generalized beyond the frozen model, repository, recurrence
families, three-attempt policy, and exact-key mechanism.

## Bindings Required Before Seal

- corpus census protocol, candidate manifest, selected repository, and receipt;
- four-family chronological task manifest and hard-negative manifest;
- pre-prereg role-blinded seedability compiler and receipt;
- role-blinding and randomization receipts;
- exact-key compiler, grammar, validation cards, and determinism hashes;
- model, llama.cpp, AXIOM pool, adapter, prompt, and output-contract hashes;
- all pre-fix commits, focused gates, full-suite commands, and held-out probes;
- three-attempt feedback policy and seed schedule;
- BRP schema, compiler, truncation policy, and initial empty-store hash;
- per-task and phase-boundary store snapshot schema and reconstruction check;
- review blinding procedure and approval receipt schema;
- append-only event schema and interruption procedure;
- independent <operator>, Codex, and Claude predictions;
- planned start time, operator, preregistration SHA-256, and seal commit.

No corpus scoring, model generation, or writeback execution may occur until a
distinct seal receipt verifies every binding. Any material change after the
first arm event creates v2.
