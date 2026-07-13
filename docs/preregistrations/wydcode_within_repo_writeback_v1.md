# Draft Preregistration: wydcode Within-Repository Fix Writeback v1

Status: **DRAFT - NOT SEALED - MUST NOT RUN**

Drafted: 2026-07-10 while router v3 and stranger testing remain sealed and
untouched.

This document becomes an executable preregistration only after all `[BIND AT
SEAL]` fields are filled, its JSON companion matches it, and a distinct seal
commit is recorded before any writeback candidate is extracted or any
evaluation task is scored.

## Program Position

The experiment tests the next link in the RLP + BRP learning chain:

```text
validated real-repo fix
  -> project-scoped PREFER BRP promotion
  -> retrieval before a later same-repo Creator call
  -> fresh diff generation
  -> focused + full-suite + held-out validation
  -> trace-backed reuse accounting
```

It does not test weight updates. It tests whether the deployed system gains a
reusable behavioral advantage from validated repository experience while the
model artifact remains byte-identical.

## Hard Entry Gate

The experiment must not begin unless Day.js Moment-transfer router v3:

1. completes all 480 preregistered per-gene calibration calls;
2. records a complete ledger, score distribution, and threshold artifact;
3. satisfies frozen Rule A: precision `>= 0.80`, recall `>= 0.60`, and null-task
   spurious-fire rate `<= 0.10`;
4. demonstrates that the preregistered self-governed scoring mechanism can
   satisfy Rule A under per-gene calls;
5. is committed with its result artifacts and interpretation.

At seal, bind:

- router-v3 result commit: `[BIND AT SEAL]`
- threshold artifact SHA-256: `[BIND AT SEAL]`
- router ledger SHA-256: `[BIND AT SEAL]`
- model SHA-256: `[BIND AT SEAL]`

If router v3 fails Rule A, this experiment remains blocked. A different router,
threshold, prompt, model, or routing policy requires a new preregistration; it
may not be substituted into this v1.

Router-v3's threshold and cap are not portable to this experiment. Its prompt,
genes, and score distribution are Moment/Day.js-specific. V3 is an entry gate
for the self-governed scoring mechanism, not a license to reuse its `T/N` on a
new BRP population.

## Writeback-Specific Router Calibration

Before any held-out writeback task is scored, v1 must independently calibrate
the project-scoped PREFER router.

At seal bind:

- generic project-PREFER router prompt and SHA-256: `[BIND AT SEAL]`
- output schema and grammar SHA-256: `[BIND AT SEAL]`
- scoring batch size: `1`
- model and model SHA-256: `[BIND AT SEAL]`
- output cap and finish-reason policy: `[BIND AT SEAL]`
- independent calibration-set manifest SHA-256: `[BIND AT SEAL]`
- calibration-label manifest SHA-256: `[BIND AT SEAL]`

The calibration set must be from the same repository and may share the frozen
recurrence families so it can contain genuine positive labels, but every
calibration bug instance must be disjoint from source fixes and held-out
evaluation bugs. No exact prompt, diff, test, or issue instance may overlap. At
least one third of calibration tasks are null tasks. Each promoted BRP needs at
least one positive calibration instance. Labels and task hashes are committed
before scoring.

For every family, temporal order must be source fix first, positive calibration
instance second, and held-out evaluation bugs last. A family without this
ordering is ineligible.

The decision rule is the same off-board Rule A:

- smallest `T_writeback` with precision `>= 0.80`, positive-label recall
  `>= 0.60`, and null-task spurious-fire rate `<= 0.10`;
- ties toward the higher threshold;
- `N_writeback` is the ceiling of the 90th percentile of true-positive fire
  counts, bounded to `[1, 4]`;
- no satisfying threshold blocks held-out evaluation.

Calibration output deaths abstain at one gene-task pair, are never retried into
usefulness, and remain in the denominator. Prompt, labels, batch size, grammar,
model, output cap, `T_writeback`, and `N_writeback` may not change after score
inspection. Any change creates v2.

## Hypothesis

A fix that has been human-approved, applied, and validated on a real repository
can be converted into a project-scoped PREFER BRP. On later disjoint bugs from
the same recurrence family and codebase, governed retrieval of that BRP before
generation will increase validated fix success or reduce validated work without
introducing route regressions.

The claim is deliberately narrower than cross-repository transfer. Existing
receipts support same-domain recurrence; cold Moment-to-Day.js transfer has not
yet passed its gate.

## Learned Unit

Repository fixes are diff-shaped evidence, not browser-style verb sequences.
V1 therefore mints a PREFER BRP, never a DO BRP.

Required schema:

```json
{
  "brp_id": "project-fix::<project_scope_id>::<family>::v1",
  "brp_type": "PREFER",
  "scope": {
    "level": "project",
    "project_scope_id": "sha256:<canonical-repository-identity>",
    "cross_project_allowed": false
  },
  "trigger": {
    "bug_shape": "behavioral failure signature",
    "language": "string",
    "framework_or_package": "string",
    "path_and_symbol_hints": ["string"],
    "positive_markers": ["string"],
    "suppression_markers": ["string"]
  },
  "preference": {
    "approach": "implementation strategy learned from the validated fix",
    "invariants_to_preserve": ["string"],
    "checks_to_run": ["string"],
    "known_nonmatches": ["string"]
  },
  "provenance": {
    "source_job_id": "string",
    "source_task_id": "string",
    "source_commit": "git sha",
    "approved_diff_sha256": "sha256",
    "promotion_event_hash": "sha256",
    "focused_gate_hash": "sha256",
    "full_suite_hash": "sha256",
    "heldout_probe_hash": "sha256"
  },
  "lifecycle": {
    "state": "probationary",
    "validated_reuse_count": 0,
    "requires_n_star": 3
  }
}
```

The BRP may describe the successful strategy and safety invariants. It may not
contain a directly applicable patch, exact held-out solution, hidden test text,
or an instruction to bypass generation, review, or promotion gates.

## Project Scope

V1 retrieval is permitted only when the source and target share the same frozen
`project_scope_id`. The ID is derived from a normalized canonical repository
identity and recorded in every job receipt. Local paths are excluded.

The following are out of scope:

- another repository, including a behavioral analog;
- an unrelated fork unless its lineage rule is explicitly bound at seal;
- global or organization-wide retrieval;
- cross-language retrieval;
- a task outside the frozen source recurrence family;
- exact-instance replay.

Scope mismatch forces abstention and model fallback with zero injected BRPs.

## Write Path And Promotion Guards

A candidate may be extracted only after the source fix has all of:

1. `creator_output_received` with non-length completion;
2. a staged diff confined to declared files;
3. focused task gate green;
4. exact diff presented for review;
5. human approval bound to that diff hash;
6. successful promotion to the real tree;
7. full repository suite green;
8. a preregistered held-out or novel probe green;
9. no hidden-feedback contamination of the primary fix attempt;
10. complete hashes for the source trace and all gate outputs.

Candidate extraction source must be recorded as one of:

- deterministic trace compiler;
- bound local model and prompt hash;
- frontier analyst, which permanently narrows the autonomy claim.

The candidate is rejected when:

- required provenance is missing;
- the trigger is only a filename or issue ID;
- the preference is an exact patch or source-code payload;
- suppression markers are absent;
- action type is DO;
- project scope is missing or global;
- any required gate was skipped, red, or run only after manual repair;
- secrets, absolute paths, personal data, or hidden test content are present.

Passing the guards creates a probationary BRP. Promotion does not count as
reuse and does not establish capability gain.

## Corpus And Disjointness

At seal bind one real repository and at least four naturally recurring fix
families. Each family must provide:

- one source fix used for candidate promotion;
- at least three later, distinct held-out bug instances;
- at least ten same-repository null/nonmatching tasks across the overall set,
  frozen before arm execution.

Required artifacts:

```text
source_fix_manifest.json
gene_freeze_manifest.json
heldout_bug_manifest.json
null_task_manifest.json
```

The gene freeze occurs after all source BRPs are promoted and before held-out
scoring. The held-out manifest records task IDs, pre-fix commits, issue-text
hashes, hidden-gate hashes, expected-fix hashes, and creation timestamps.

### Mechanical recurrence-family assignment

Family assignment is completed before source, calibration, held-out, or null
roles are revealed to the assigner. A third party receives randomly ordered,
role-blinded bug cards containing only evidence available before each fix:

- normalized issue text;
- focused failing-test command and normalized failure output;
- repository-relative production path identified by the failing stack, or by an
  exact path named in the issue when no production frame exists;
- primary production symbol identified by that stack frame or exact issue text;
- normalized violated-invariant signature.

The assigner may not see commit chronology, source-fix designation, solution
diffs, expected-fix hashes, hidden tests, promoted BRP text, arm output, route
scores, or model output. Bug-card content and randomization order are hashed and
committed before assignment. Bug-card normalization replaces issue/PR numbers,
commit hashes, dates, and release labels that reveal chronology or role with
typed placeholders while preserving the behavioral failure description.

The family key is the exact tuple:

```text
(
  canonical repository identity,
  repository-relative owning production path,
  owning production symbol or exported API,
  normalized violated-invariant signature
)
```

Normalization is mechanical and frozen at seal:

1. paths are repository-relative, symlinks resolved, path separators normalized
   to `/`, and line/column numbers removed;
2. the owning symbol is the innermost named production symbol in the first
   relevant stack frame, or an exact backtick/code identifier from the issue;
3. the invariant signature is `error-or-assertion-class + operation + expected
   relation`, with literal values, timestamps, UUIDs, addresses, and line numbers
   replaced by typed placeholders;
4. no semantic-similarity score, embedding distance, solution inspection, or
   discretionary synonym expansion is allowed;
5. cards without a unique path, symbol/API, and invariant signature are
   `family_unassignable` and ineligible rather than manually forced into a family.

Two bugs share a recurrence family if and only if all four tuple fields are
identical. After keys are frozen, a separate custodian reveals roles and temporal
order. A key is eligible only when it contains one temporally prior source fix,
at least one disjoint calibration instance, and at least three later held-out
instances. Null tasks must have keys unequal to every promoted family key; at
least half of nulls must be hard negatives sharing either owning path or owning
symbol/API with a promoted family while differing on the invariant signature.

Required pre-score artifacts:

```text
role_blinded_bug_cards.jsonl
bug_card_randomization_receipt.json
recurrence_family_assignment.jsonl
recurrence_family_assignment_policy_sha256.txt
role_reveal_and_temporal_eligibility.json
```

Every held-out bug must occur later in repository history than its source fix.
The source fix commit must be an ancestor of the held-out pre-fix commit, or a
separately frozen temporal-lineage proof must establish the same ordering. This
prevents retrospective "learning" from a future fix.

Evaluation relevance labels and recurrence-family assignments are frozen and
committed before any arm runs. They are unavailable to the runtime router and
are revealed only to the evaluator after route decisions are ledgered.

Mechanical exclusion rules:

- held-out task ID appears in any source trace;
- held-out issue hash appears in the source prompt or promotion trace;
- held-out expected-diff hash equals or is embedded in the BRP;
- source and held-out pre-fix commits are the same exact bug instance;
- held-out test contents were exposed to the Creator;
- task requires a different project scope;
- recurrence-family label was assigned after observing arm results.
- source fix is not temporally prior to the held-out bug.

Any violation excludes the task from route-benefit claims and is reported as a
disjointness failure. Families with fewer than three eligible held-out tasks
cannot cross `n*`.

## Paired Evaluation Arms

Every held-out and null task runs from separate fresh checkouts at the same
pre-fix commit with the same model hash, endpoint class, prompt envelope,
temperature, token budget, attempt budget, visible feedback policy, declared
files, and gates.

Both arms receive the same maximum of five attempts and the same per-attempt
output cap. The model context window and output reservation are frozen at seal.
Each call must reserve the full output cap before input is admitted, so PREFER
injection consumes input budget only and may never reduce output headroom. If the
writeback prompt exceeds `context_window - reserved_output_tokens`, fired PREFER
content is truncated by a deterministic policy frozen at seal; model output cap,
attempt budget, and non-PREFER prompt content are not reduced. A runtime that
cannot enforce this reservation blocks the experiment before either arm runs.

Per attempt, both arms ledger input tokens, injected PREFER tokens, reserved
output tokens, emitted output tokens, `finish_reason`, context truncation, gate
result, and wall time. `finish_reason=length`, malformed output, and zero-content
completion retain their frozen failure labels and count against the five-attempt
budget. Finish-reason and length-death distributions are compared across arms;
any Arm-B failure associated with injection pressure remains a route regression
under the primary rule and is additionally labeled `injection_budget_regression`.

- **Arm A - raw:** writeback store disabled; no BRP scoring or injection.
- **Arm B - writeback:** project-scoped store enabled; router scores eligible
  BRPs using frozen `T_writeback` and `N_writeback`; fired PREFER BRPs enter
  Creator context before generation.

Arm order is randomized by a seed committed at seal. Checkouts, model sessions,
and job directories are isolated. An arm never sees the other arm's output,
diff, test failure, or result.

There is no oracle route. Family labels are used only for evaluation after the
router has made its decision.

## What Counts

### Route fire

A threshold-clearing BRP selected before the Creator call. A route fire alone
is not reuse.

### Trace-backed validated reuse

All are required:

1. eligible project-scoped BRP fired before generation;
2. Creator output produced a fresh diff rather than replaying stored patch text;
3. diff passed the focused gate;
4. full suite passed;
5. held-out or novel probe passed;
6. no route regression, undeclared-file write, or approval bypass occurred;
7. route ID, BRP hash, diff hash, gate hashes, and decision source are present
   in the append-only ledger.

### Route-attributable capability lift

Arm B records a trace-backed validated reuse and passes the task while paired
Arm A fails under its frozen attempt budget. This is the primary evidence for
capability gained outside training.

If both arms pass, the event may count as validated reuse but not capability
lift. Efficiency improvement is reported separately and must not be called a
new capability.

### Route regression

Arm A passes and Arm B fails, or Arm B introduces a gate failure attributable
to fired BRP context. Any route regression blocks the primary pass.

## Frozen Metrics

Report:

- router precision and recall against the pre-run frozen evaluation labels;
- null-task spurious-fire rate;
- per-gene validated reuse count;
- genes reaching `n* = 3` distinct held-out validated reuses;
- paired raw and writeback pass rates;
- route-attributable capability-lift count;
- route-regression count;
- abstention count and reasons;
- attempts, generated tokens, and wall time per validated pass;
- per-arm input tokens, injected tokens, reserved output headroom, finish-reason
  distribution, length deaths, and deterministic input truncations;
- disjointness violations;
- exact-instance replay violations;
- model hash equality across arms.

## Primary Decision Rule

V1 passes the real-repository learning gate only if all are true:

1. at least two independently promoted BRPs each achieve at least three
   trace-backed validated reuses on distinct held-out bugs (`n*` crossed twice);
2. at least one held-out task is a route-attributable capability lift;
3. route regressions equal `0`;
4. exact-instance replay violations equal `0`;
5. disjointness violations equal `0`;
6. null-task spurious-fire rate is `<= 0.10`;
7. all compared arms use the same frozen model hash;
8. every counted reuse has complete provenance and gate receipts.

Secondary success may be reported if validated reuse crosses `n*` without an
Arm-B-only pass, but it supports recurrence/efficiency only, not capability
gained outside training.

## Failure Taxonomy

- `entry_gate_router_v3_failed`
- `candidate_rejected_promotion_guard`
- `project_scope_mismatch_abstain`
- `router_false_negative`
- `router_spurious_fire`
- `prefer_context_no_behavioral_effect`
- `route_assisted_gate_failure`
- `injection_budget_regression`
- `route_regression`
- `exact_instance_replay_violation`
- `disjointness_violation`
- `provenance_incomplete`
- `n_star_not_reached`
- `validated_reuse_without_capability_lift`

## Required Receipts

- sealed preregistration commit and file hashes;
- router-v3 binding block;
- writeback-router calibration tasks, labels, score ledger, distribution, and
  frozen `T_writeback/N_writeback` artifact;
- model and runtime hashes;
- project identity receipt;
- source-fix and held-out manifests;
- candidate extraction prompt/compiler hash;
- promotion-guard decisions;
- frozen BRP pack and hashes;
- randomization seed and arm schedule;
- per-arm event logs and Creator responses;
- fired, suppressed, and abstained BRP records;
- staged diffs and approval hashes;
- focused, full-suite, and hidden/novel gate outputs;
- paired result table and primary-rule evaluation;
- fossil/retirement events, if any.

## Allowed Claims If Primary Rule Passes

- "wydcode promoted validated fixes into project-scoped behavioral memory and
  reused at least two fix patterns beyond break-even on later disjoint bugs in
  the same repository."
- "With frozen model weights, the writeback arm solved at least one later
  real-repository bug that the paired raw arm did not solve under the same
  budget, with zero route regressions."
- "RLP + BRP produced measured system-level behavioral learning outside
  training within the tested repository and recurrence families."

## Blocked Claims

- cross-repository transfer;
- general coding improvement;
- model-weight learning or self-training;
- autonomous gene discovery if a frontier or human analyst extracted the BRP;
- exact patch replay as behavioral generalization;
- production readiness from this experiment alone;
- capability gain when both paired arms pass;
- validated reuse from a route fire without all gates and provenance.
