# Preregistration: Third Behavior Gene Mint, Valid JSON Shape v1 - SEALED

Bind date: 2026-07-12. Nothing below changes after the first model call.

## Purpose

Run the published `wydcode@0.4.2` loop on a real defect in its released source
and attempt to mint a third retrieval-ready behavior gene. This run also checks
the anchored-edit output contract on a large file after release. Retrieval stays
enabled, but both existing exact keys must abstain.

## Target

- Repository: `github.com/mumpix/wydcode`
- Baseline tag: `v0.4.2`
- Baseline commit: `7a5c4922ae83877eaca53cf84a608e12b83f3e7d`
- File: `socra_harness/tui/app.py`
- Symbol: `read_chat`
- Model: `ornith-1.0-35b-Q6_K.gguf`, local AXIOM physical-slot lease
- Hosted fallback: disabled

## Bug

`read_chat` catches malformed JSON syntax but assumes every successfully decoded
JSON value is an object. A valid JSON array, scalar, or null value therefore
raises when role filtering calls object methods. Non-object rows must be ignored
while valid user, assistant, and system rows retain their existing order and
limit behavior.

## Frozen Artifacts

- Recurrence key: `third_behavior_gene_mint_valid_json_shape_recurrence_card_v1.json`
- Behavior card: `third_behavior_gene_mint_valid_json_shape_behavior_card_v1.json`
- Held-out probe: `scripts/probe_read_chat_non_object_json.py`

The probe is baseline-red, never shown to the model, and never used in retry
feedback. Exact retrieval must miss. A fire or collision is a run-integrity
failure.

## Acceptance

Accept only if the complete unittest suite and held-out probe pass, review finds
the anchored change minimal and correctly scoped, the behavior card contains no
source or patch text, promotion succeeds only in an isolated checkout, and the
central ledger and Mumpix index both report zero pending events afterward.

## Evidence Boundary

A pass creates a third validated seed. It does not establish retrieval, reuse,
or capability lift.
