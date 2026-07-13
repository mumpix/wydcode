# Wydcode Ornith-35B Acquisition Stopping Rule v1

Status: **SEALED BEFORE ATTEMPT 6**

Bind date: 2026-07-12. This rule may not change after the next model call.

## Question

Can the frozen Ornith-35B runtime produce any fully validated promotion while
Wydcode is used on ten distinct, real bugs? This is an acquisition-floor check,
not an estimate from independent and identically distributed samples.

## Frozen Runtime

- model: `ornith-1.0-35b-Q6_K.gguf`
- model SHA-256: `9f902f99f54de331bfcfb874c168dbe39e9fbdb81eb8f77828ba8a64d95bd097`
- endpoint class: lease-bound local AXIOM inference pool
- hosted fallback: disabled
- context window: 32,768 tokens
- maximum output: 8,192 tokens
- attempts per bug: one cold product-shaped Creator call

## Eligibility

Attempts 6 through 10 are admitted in chronological discovery order. An
attempt must concern a distinct real bug encountered in ordinary use or a
frozen external selection walk. Before inference it must have:

1. a pinned pre-fix checkout;
2. a baseline-green visible suite or focused regression suite;
3. a held-out probe that is red on the unfixed checkout;
4. no expected patch, hidden-probe output, or prior solution in model context;
5. at most two declared source files and no replay of an earlier attempt;
6. an immutable receipt whether the result passes, is rejected, truncates, or
   encounters infrastructure failure.

For attempts 6 through 10, target source is limited to 12 KiB per declared file
unless the discovered bug cannot be represented below that boundary. An
exception remains in the operational denominator but is excluded from the
semantic fair-shot subset if it ends in length death. The size guard isolates
semantic acquisition after the already measured large-file rewrite pathology;
it is not a claim about Wydcode's unrestricted envelope.

## Existing Count At Seal

Five immutable real-use attempts precede this seal:

| Attempt | Target | Terminal mechanism | Validated |
| --- | --- | --- | --- |
| 1 | shilp-sutra #133 | incomplete semantic fix; held-out probe red | no |
| 2 | thock #458 | incomplete multi-file fix; held-out probe red | no |
| 3 | KnightMind #154 | full-file rewrite truncated at output cap | no |
| 4 | Wydcode monorepo init | partial contract fix; held-out probe red | no |
| 5 | Wydcode finite Vitest command | incorrect argument forwarding; held-out probe red | no |

Operational count at seal: **0 validated / 5 attempts**.

Semantic fair-shot count at seal: **0 validated / 4 attempts**. Attempt 3 is
excluded from this denominator because `finish_reason=length` prevented a
complete patch. Attempts with independently prepared gates remain semantic
when the immutable patch and discriminating probe could be scored despite a
separately ledgered infrastructure failure.

## Two Denominators

The final receipt reports both:

- **Operational acquisition:** validated promotions divided by all ten eligible
  product-shaped attempts.
- **Semantic fair-shot acquisition:** validated promotions divided by attempts
  where the frozen model returned a complete patch and the immutable artifact
  received a valid held-out score. Endpoint failures, runner-unavailable cases
  without an independent score, malformed/no-patch output, and length deaths
  are excluded only from this second denominator and remain reported by count.

Neither denominator is described as IID. Report exact counts, target classes,
and mechanisms rather than percentages alone.

## Stopping Rule

- Stop after attempt 10 reaches an immutable terminal classification.
- Do not extend the series to search for a validating success.
- Do not stop early because of rejections, infrastructure failures, or length
  deaths.
- If any fully validated promotion occurs by attempt 10, the terminal label is
  `acquisition_observed_ornith35b`; report its position and do not describe the
  model as acquisition-starved under this protocol.
- If the result is 0 validated promotions in 10 operational attempts, the
  terminal label is `acquisition_starved_ornith35b`.

`acquisition_starved_ornith35b` means only that this frozen model/runtime did
not mint a validated seed in this heterogeneous ten-attempt real-use series. It
does not prove a zero population pass rate and may not be generalized to other
models, retry policies, larger context/output budgets, or curated bug classes.

## Gene Boundary

A validated promotion is an acquisition event, not automatically a trusted
gene. The existing `n* = 3` recurrence requirement remains unchanged. One pass
before attempt 10 prevents the starvation label but does not establish learned
reuse or authorize the separate seeded-reuse experiment.

## Integrity

Every attempt must preserve the real source tree until review and approval,
record model identity and `finish_reason`, bind visible and held-out results to
artifact hashes, export a central trace, and leave no pending trace index entry.
Any amendment is append-only and may clarify execution; it may not change the
denominators, eligibility, or stop boundary.
