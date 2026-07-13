# RLP + BRP Evidentiary Ladder

Status: paper-integration draft, 2026-07-10

## Thesis

RLP and BRP together are intended to let a deployed model system acquire,
validate, retain, and reuse new behavioral capabilities from real execution
without changing the model weights.

This is system-level behavioral learning outside training. It is not parameter
learning, online fine-tuning, or a claim that the frozen model itself changes.

## Receipt Status

| Link in the learning chain | Current status | Receipt boundary |
|---|---|---|
| Validated execution -> BRP promotion | Demonstrated, including four real-repo experimental seeds | RLP Experiment 1 recorded 144 promotions; BRP promotion guards reject structurally invalid actions. On 2026-07-12, repaired Wydcode produced four fresh fixes that passed repository tests, held-out probes, human review, hash-bound approval, and promotion. These are validated experimental seeds, not trusted genes; promotion and utilization remain independent. |
| Model-generated patch -> fail-closed gate decision | Demonstrated once on production local inference | On 2026-07-11, a seeded real JSON5 defect was reproduced and confirmed `3/3` by independent AXIOM reviewers. Ornith-35B then produced an incorrect sandbox patch through a lease-bound physical llama.cpp slot with hosted fallback disabled. The configured `npm run test` command started but stopped at its lint stage because the patch removed the final newline; an independent held-out Unicode probe also remained red. Wydcode classified the attempt `gate_failed` (evidence subtype `bad_fix_gate_red`), created no approval or promotion event, and left the tracked tree unchanged. Receipt: `AXIOM_WYDCODE_VERIFIED_CANDIDATE_RECEIPT_20260711.md`, SHA-256 `aa35000a172e1cd2666936dd59421f555c6fd14433c0382d24c323634187b5f2`. |
| BRP promotion -> later retrieval | Similarity-based cold self-governed retrieval failed twice at Ornith-35B; deterministic owned-trace retrieval is implemented but has zero eligible genes or real fires | Cold transfer v1 failed. Batched router v2 failed Rule A at precision `0.875`, recall `0.583`, and null fires `0/4`. Per-gene v3 completed 480/480 and also failed: at `T=0.8`, precision `0.667`, recall `0.500`, null fires `0/4`. Even an optimistic correction of both relevant length deaths leaves precision at `0.727`, below the frozen floor. A sealed public-issue census found that issue prose lacks the structured trace fields needed to measure exact recurrence. Commit `df89d44` implements complete-key equality, behavior-only injection, fail-closed abstention, hash-bound route events, and a retrieval-disabled paired control. The 15-event live ledger predates the mechanism and contains `0` eligible genes, so no retrieval or reuse claim exists yet. Receipts: `generated/wydcode_retrieval_runtime_readiness_audit_20260712.json` and `generated/wydcode_exact_recurrence_read_half_implementation_20260712.json`. |
| Later retrieval -> validated reuse | Demonstrated, thin | Three trace-backed `dna_match_valid` events on the Jetson reached the estimated break-even point `n* ~= 3`. This has not yet been demonstrated on real repository fixes. |
| Validated reuse -> capability gained outside training | Architecture claim, not yet measured on real repo work | Requires a frozen-weight paired comparison in which a promoted, disjoint BRP helps solve later real-repo tasks that the same runtime without retrieval does not solve, with no regressions and full route attribution. |

## Claim Discipline

The current evidence supports:

> The architecture can promote validated behavior and has produced a small
> number of trace-backed reuses without weight updates. Cold self-governed
> relevance routing failed its preregistered trust gate twice with Ornith-35B;
> real-repository capability gain remains unproven.

The current evidence does not yet support:

- "The system learns arbitrary new capabilities in the wild."
- "Cold cross-repository BRP retrieval works."
- "Promotion implies later use."
- "A route fire is a validated reuse."
- "The model weights improve during operation."

The production `bad_fix_gate_red` attempt is an admissible execution-failure
trace for gate evaluation and future failure-taxonomy calibration. It is not a
validated fix, must not be promoted into a BRP, and cannot seed the trusted
exact-recurrence writeback corpus.

## Methodology Case Study: A True Measurement Of The Wrong Thing

A frozen ten-attempt Ornith-35B acquisition series ended at `0/10` actual
promotions, satisfying its precommitted operational label
`acquisition_starved_ornith35b`. Failure-layer bucketing prevented that label
from being interpreted as a model ceiling: five of the ten artifacts passed
their semantic gates and were rejected only because full-file generation
removed the existing final newline.

Immutable replay changed each of those five artifacts by exactly one newline
and preserved all five semantic scores. After deterministic newline-state
preservation was added to Wydcode, a sealed fresh tail replication produced
four validated promotions out of five. Human review rejected the fifth for a
real case-sensitivity regression, showing that the repaired gate had not become
permissive.

This is evidence that preregistration and exact counts do not, by themselves,
guarantee a correct interpretation. A measured negative must also be decomposed
by failure layer before it is attributed to model capability. Receipts:
[`ornith35b_acquisition_stopping_result_v1_20260712.json`](generated/ornith35b_acquisition_stopping_result_v1_20260712.json)
and
[`wydcode_final_newline_repair_tail_replication_result_v1_20260712.json`](generated/wydcode_final_newline_repair_tail_replication_result_v1_20260712.json).

## Interpretation Amendment: Cold Floors Are Not Learned Ceilings

The local candidate sweep and blind SWE-bench campaign measure cold patch
quality before validated writeback has accumulated. Those results estimate the
starting floor for a fixed-weight model. They do not, by themselves, bound the
later capability of an RLP + BRP system after repository-specific validated
recurrence crosses `n*`.

The remaining thesis test is therefore within-model and longitudinal, not a
between-model cold bake-off: hold Ornith's weights fixed, accumulate only
reviewed and gate-passed project traces, and compare later recurring bugs
against a paired raw shadow arm. A rising unpaired success rate is insufficient;
the causal measure must show a growing writeback-arm advantage under the same
task sequence. Store-state snapshots distinguish a base-model acquisition
failure from a populated store that fails to improve capability. This test is drafted in
[`wydcode_longitudinal_validated_learning_v1.md`](preregistrations/wydcode_longitudinal_validated_learning_v1.md).

## Next Receipt

The model-scored within-repository writeback v1 draft is blocked because router
v3 did not clear its frozen entry gate. It must not seal or run.

The exact-key mechanism was first specified in the draft preregistration:
[`wydcode_trace_keyed_writeback_v1.md`](preregistrations/wydcode_trace_keyed_writeback_v1.md).
Validated prior fixes may be retrieved only by frozen exact recurrence keys and
lineage evidence, without cold model-scored relevance in the trusted path. The
separate
[`wydcode_exact_recurrence_census_v1.md`](preregistrations/wydcode_exact_recurrence_census_v1.md)
completed with `historical_evidence_insufficient`: 3,006 public bug issues across
12 repositories produced zero cards with the complete pre-fix trace needed to
instantiate the frozen key. Exact recurrence frequency was therefore not
measured, no corpus was selected, and writeback v1 remains unsealed. This branch
tests the weaker claim "retrieval when recurrence is exact"; retrieval under
similarity remains failed at Ornith-35B.

The thesis-aligned successor is the longitudinal paired design in
[`wydcode_longitudinal_validated_learning_v1.md`](preregistrations/wydcode_longitudinal_validated_learning_v1.md).
It asks whether the writeback arm's advantage grows from early to late tasks
while Ornith's weights remain fixed. It is currently blocked, before seal, on a
Wydcode-owned trace corpus with four genuine chronological recurrence families;
the corpus requirement may not be replaced with public issue prose or synthetic
padding inside v1.

Compiler determinism and sanitized-summary aggregation now have an independent
second-machine signature: three compiler runs reproduced output SHA-256
`4d1b33e2...`, and 12 summary hashes reaggregated to 3,006 admitted records and
zero exact keys. The authenticated GitHub corpus scrape was not independently
repeated, so the external signature validates processing and arithmetic, not the
underlying mutable issue payloads.

The next admissible evidence source is not another issue-text scrape. It is a
future corpus of wydcode's own validated execution traces, which records owning
path, symbol/API, failure class, expected relation, temporal lineage, and gate
provenance at production time. That corpus does not yet exist at sufficient
scale. A new preregistration must freeze its accumulation window and minimum
corpus size before testing recurrence; it may not reinterpret this census as a
recurrence-rate result.
