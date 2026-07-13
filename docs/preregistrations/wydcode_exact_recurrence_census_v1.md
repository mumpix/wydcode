# Draft Protocol: wydcode Exact-Recurrence Census v1

Status: **COMPLETE - `historical_evidence_insufficient`**

Result: [`wydcode_exact_recurrence_census_v1_result.md`](wydcode_exact_recurrence_census_v1_result.md)

The sealed scan completed all 12 repositories. No issue supplied enough pre-fix
structured evidence to instantiate a key, so recurrence frequency was not
measured and no writeback corpus was selected.

Purpose: measure the historical base rate of exact recurrence before choosing a
repository for `wydcode_trace_keyed_writeback_v1`. This census may select a
corpus. It may not tune or loosen the recurrence key.

## Boundary

The census runs the trace-key extractor only. It does not mint BRPs, call a
Creator, inject context, run paired arms, or inspect expected solution diffs.
Its result is a corpus-feasibility receipt, not evidence of retrieval benefit.

The recurrence schema is frozen before repository history is scanned:

```text
(
  canonical repository identity,
  repository-relative owning production path,
  owning production symbol or exported API,
  normalized violated-invariant signature
)
```

Normalization must be byte-identical to the writeback draft. No field may be
removed, generalized, synonym-expanded, or replaced after recurrence counts are
observed. Any schema or compiler change invalidates this census and requires a
new version with the prior result retained.

## Seal Inputs

The binding values are frozen in
[`wydcode_exact_recurrence_census_v1_binding.md`](wydcode_exact_recurrence_census_v1_binding.md)
and its JSON companion. The git commit containing that receipt is the seal
commit. Bound values:

- candidate rule and ordered manifest SHA-256:
  `fb431c7939c25dca73d47c5844b74d198971a4ef438811b8e8b5b7d2f6c8cfdf`;
- maximum repositories: `12`;
- historical window: `2021-01-01` through `2025-12-31` UTC;
- historical card inclusion rule: pre-fix public bug evidence with merged-fix
  lineage and every structured key field present;
- trace-key compiler and card normalizer SHA-256:
  `5ef7b96b6383b81f2749a2e1750a4f19cf36eb522fa544d767af38c23ddc7d4c`;
- normalization grammar SHA-256:
  `e036b949e1a4eccf6ff7b13bff8721621c6aa2ef5af4e8f2c78d79cd8d6af409`;
- operator: Codex local agent; seal authority and role custodian: <operator>;
- planned start: no earlier than `2026-07-10T22:45:00-07:00` and only after
  the seal commit.

The repository list must be chosen without inspecting exact recurrence counts.
A defensible rule may target an independently defined structural class such as
plugin farms, monorepos, or generated-code-adjacent projects, but every
repository satisfying the frozen rule is scanned in manifest order. No
repository may be skipped because its rate looks poor or its history is awkward.

## Historical Cards

Each historical bug card is generated from evidence available before that fix:

- normalized issue or task text;
- visible failing-test command and normalized failure output, when available;
- first relevant repository-relative production frame;
- owning production symbol/API;
- normalized violated-invariant signature;
- pre-fix commit and fixed commit for temporal ordering only.

Cards exclude solution diffs, expected patches, hidden tests, BRP text, model
output, and post-fix explanations. A card lacking a unique path, symbol/API, or
invariant signature is `recurrence_key_unassignable` and remains in the
denominator.

## Census Procedure

For each repository in frozen order:

1. generate all cards admitted by the frozen inclusion rule;
2. run the compiler three times from clean state and require byte-identical
   output;
3. group assignable cards by exact complete key;
4. sort instances within each key by committed temporal lineage;
5. count keys with at least four temporally ordered, disjoint instances: one
   potential source plus at least three later potential held-out instances;
6. count potential hard negatives sharing path or symbol/API with an eligible
   key while differing on the invariant signature;
7. publish every repository's counts before applying corpus eligibility.

The census must not designate actual source or held-out roles. That role reveal
belongs to the later sealed writeback experiment.

## Frozen Metrics

Report per repository and in aggregate:

- historical cards admitted;
- assignable and unassignable cards;
- unique exact keys;
- singleton keys;
- repeated keys with two, three, and four-or-more instances;
- eligible four-or-more-instance families;
- fraction of assignable cards belonging to an eligible family;
- temporal-lineage failures;
- exact duplicate-instance exclusions;
- potential hard-negative count;
- compiler nondeterminism or extraction errors;
- all manifest, compiler, grammar, and output hashes.

## Corpus Eligibility Rule

A repository is eligible for the writeback binding session only if the frozen
census finds all of:

1. at least four distinct exact keys with at least four temporally ordered,
   disjoint instances each;
2. at least ten potential null tasks;
3. at least five potential hard negatives sharing path or symbol/API with an
   eligible key while differing on invariant signature;
4. zero compiler nondeterminism;
5. enough pre-fix evidence to construct role-blinded cards without solution
   leakage.

Select the first eligible repository in the frozen manifest order. If none is
eligible, record `insufficient_exact_recurrence` and do not seal writeback v1.
The result may motivate a new candidate-pool protocol, but it may not loosen
the key schema or retrospectively reorder this manifest.

## Outcomes

```text
eligible_corpus_found
insufficient_exact_recurrence
candidate_manifest_invalid
historical_evidence_insufficient
compiler_nondeterministic
schema_or_compiler_drift
```

The complete census output and selection decision must be committed before any
writeback source, held-out, or null role is assigned.
