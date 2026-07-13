# Preregistration: First Exact-Recurrence Behavior Gene Mint v1 - SEALED

Bind date: 2026-07-12. The target checkout is pinned before this artifact and the
held-out probe enter history. Nothing below may change after the first model call.

## Purpose

Mint the first retrieval-ready behavior gene through the published `wydcode@0.4.0`
path. This run tests gene acquisition only. It cannot establish retrieval, reuse,
capability lift, or learning outside training.

## Target

- Repository: `github.com/mumpix/wydcode`
- Baseline commit: `1990943`
- Declared file: `socra_harness/recurrence.py`
- Owning symbol: `validate_behavior_preference`
- Model: `ornith-1.0-35b-Q6_K`, served locally through an AXIOM physical-slot lease
- Hosted fallback: disabled

## Bug

Behavior cards are intended to contain behavior rather than source or patch text.
The validator rejects multiline and marker-bearing patches, but accepts compact
source-shaped entries such as a return statement or assignment. Tighten admission
so compact source fragments are rejected while ordinary single-line behavioral
guidance remains valid.

## Frozen recurrence key

The exact-key card is `first_behavior_gene_mint_recurrence_card_v1.json`. Retrieval
is expected to abstain because no prior retrieval-ready gene has this key. A fire is
a run-integrity failure for this acquisition run.

## Frozen behavior card

The reviewer-authored PREFER card is
`first_behavior_gene_mint_behavior_card_v1.json`. It was written before inference
and must not be edited to resemble the generated patch.

## Held-out probe

`scripts/probe_behavior_preference_source_shape.py` is never shown to the model and
never used in retry feedback. It must:

1. fail on baseline commit `1990943`;
2. reject representative compact Python and JavaScript source fragments; and
3. continue accepting ordinary single-line behavioral prose.

The probe runs against the staged overlay before approval and against the promoted
isolated tree after promotion. Its SHA-256 is bound in the execution receipt.

## Acceptance criteria

Accept only when all conditions hold:

1. the repository's full unittest suite passes;
2. the held-out probe passes without entering model feedback;
3. the diff is confined to behavior-card admission and focused regression tests;
4. ordinary behavioral prose remains admissible;
5. review finds no patch text in the frozen behavior card; and
6. promotion produces one hash-chained, retrieval-ready gene and no pending index event.

Reject on overbroad prose filtering, unrelated edits, hidden-probe leakage, a
retrieval fire, or any red gate. The real canonical checkout is never a promotion
target; promotion occurs only in the isolated run checkout.

## Evidence boundary

Success means one validated seed is available to exact retrieval. It does not mean
that recurrence exists, retrieval has fired, the gene helped, or the thesis is
confirmed. Those claims require later real recurrence and a paired cold control.
