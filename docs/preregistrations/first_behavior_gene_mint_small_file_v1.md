# Preregistration: First Behavior Gene Mint, Small-File Envelope v1 - SEALED

Bind date: 2026-07-12. Nothing below changes after the first model call.

## Purpose

Mint one retrieval-ready behavior gene on the small, locally derivable target
class where Ornith has previously produced validated fixes. This is acquisition
only; it cannot establish retrieval, reuse, or capability lift.

## Target

- Repository: `github.com/mumpix/wydcode`
- Baseline commit: `3d68c16`
- File: `socra_harness/events.py` (under 1 KiB)
- Symbol: `read_events`
- Model: `ornith-1.0-35b-Q6_K`, local AXIOM physical-slot lease
- Hosted fallback: disabled

## Bug

`read_events(path, limit=0)` returns every event because `lines[-0:]` is the
same slice as `lines[0:]`. A zero bound must return no events. Positive limits
must retain the newest events in chronological order, malformed lines remain
ignored, and a missing file remains an empty result.

## Frozen artifacts

- Recurrence key: `first_behavior_gene_mint_small_file_recurrence_card_v1.json`
- Behavior card: `first_behavior_gene_mint_small_file_behavior_card_v1.json`
- Held-out probe: `scripts/probe_read_events_zero_limit.py`

The probe is baseline-red, never shown to the model, and never used in retry
feedback. Exact retrieval must miss; any fire is a run-integrity failure.

## Acceptance

Accept only if the full unittest suite and held-out probe pass, review finds the
change minimal and correctly scoped, the frozen behavior card contains no patch
text, promotion succeeds in an isolated checkout, and the central ledger and
Mumpix index both report zero pending events afterward.

## Evidence boundary

A pass creates one validated seed. It does not show the seed can recur, fire,
help a later fix, or support a learning claim.
