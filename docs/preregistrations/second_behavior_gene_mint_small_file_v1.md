# Preregistration: Second Behavior Gene Mint, Small-File Envelope v1 - SEALED

Bind date: 2026-07-12. Nothing below changes after the first model call.

## Purpose

Run the published learning loop on a second real small-file defect and attempt to
mint another retrieval-ready behavior gene. Retrieval remains enabled, but the
existing `read_events` gene must abstain because this task has a different exact
production path and symbol. This run cannot establish reuse or capability lift.

## Target

- Repository: `github.com/mumpix/wydcode`
- Baseline commit: `49adc1ad3134395030a1447e007865c73210a990`
- File: `socra_harness/tui/app.py`
- Symbol: `read_chat`
- Model: `ornith-1.0-35b-Q6_K.gguf`, local AXIOM physical-slot lease
- Hosted fallback: disabled

## Bug

`read_chat(path, limit=0)` returns every valid chat row because `rows[-0:]` is
the same slice as `rows[0:]`. A zero or negative bound must return no messages.
Positive limits must retain the newest accepted roles in chronological order,
malformed and unsupported rows remain ignored, and a missing file remains an
empty result.

## Frozen Artifacts

- Recurrence key: `second_behavior_gene_mint_small_file_recurrence_card_v1.json`
- Behavior card: `second_behavior_gene_mint_small_file_behavior_card_v1.json`
- Held-out probe: `scripts/probe_read_chat_zero_limit.py`

The probe is baseline-red, never shown to the model, and never used in retry
feedback. Exact retrieval must miss. A fire, collision, or replay status is a
run-integrity failure.

## Acceptance

Accept only if the complete unittest suite and held-out probe pass, review finds
the change minimal and correctly scoped, the frozen behavior card contains no
source or patch text, promotion succeeds only in an isolated checkout, and the
central ledger and Mumpix index both report zero pending events afterward.

## Evidence Boundary

A pass creates a second validated seed. It does not show that either seed can
recur, fire, help a later fix, or support a learning or capability-lift claim.
