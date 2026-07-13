# Draft Preregistration: wydcode Trace-Keyed Writeback v1

Status: **DRAFT - NOT SEALED - MUST NOT RUN**

Drafted: 2026-07-10 after the preregistered model-scored router failed its
trust gate twice at Ornith-35B.

This is a new experiment, not a rescue, amendment, or continuation of
`wydcode_within_repo_writeback_v1`. The blocked model-scored draft remains part
of the record and must not be edited into eligibility.

This document becomes executable only after every `[BIND AT SEAL]` field is
filled, its JSON companion matches it, all frozen manifests are committed, and
a distinct seal commit exists before any evaluation arm runs.

## Pre-Seal Corpus Census Gate

Gate result: **BLOCKED - `historical_evidence_insufficient`**

The sealed census completed all 12 repositories and admitted 3,006 public bug
issues, but zero supplied the complete pre-fix structured trace needed to
instantiate the frozen key. No repository was selected. This draft remains
unsealed and must not run. The result does not establish that exact recurrence
is absent; it establishes that this public-issue evidence path could not measure
it.

Result artifacts:

- `wydcode_exact_recurrence_census_v1_result.md` SHA-256
  `4805199bb5e2fbadeca3a8db880de480f0034766b9227bddb282550b4cb6998a`;
- `wydcode_exact_recurrence_census_v1_result.json` SHA-256
  `7cbb9ca7e6605b8a14b1fc3cde8ab31cd9ce104a51514e2889d1dbe1d6d423b8`.

Before this draft may bind a repository, the exact key schema and compiler must
be frozen in the separately sealed
[`wydcode_exact_recurrence_census_v1.md`](wydcode_exact_recurrence_census_v1.md).
That census runs the extractor alone over a candidate-repository manifest chosen
without inspecting recurrence counts.

The writeback corpus must be the first repository in frozen manifest order that
meets the census's precommitted eligibility rule. If no repository is eligible,
this experiment remains unsealed with outcome `insufficient_exact_recurrence`.
The key may not be loosened to manufacture hits. A different schema or compiler
requires a new census and a new writeback version while retaining this record.

At seal bind:

- census seal commit: `98b0e06`
- census result commit: the commit containing the result artifacts above
- census result SHA-256:
  `7cbb9ca7e6605b8a14b1fc3cde8ab31cd9ce104a51514e2889d1dbe1d6d423b8`
- selected repository and manifest position: none
- exact recurrence base-rate summary: not measured; zero assignable cards

## Question

Can a validated prior fix help solve later, disjoint bugs in the same repository
when retrieval is governed by an exact, mechanically derived recurrence key
rather than a model's cold relevance judgment?

The tested chain is:

```text
validated real-repo fix
  -> project-scoped PREFER BRP
  -> exact trace-key match on a later failure
  -> fresh Creator generation
  -> focused + full-suite + held-out validation
  -> trace-backed reuse or paired capability lift
```

The model artifact remains byte-identical. This tests system-level behavioral
learning outside training, not parameter learning.

## Prior Evidence And Branch Boundary

The entry evidence is the committed router-v3 negative:

- result commit: `3c64fd6`
- calls: `480/480` terminal outcomes, `471` valid and `9` abstained
- frozen Rule A result at `T=0.8`: precision `0.667`, recall `0.500`, null fires
  `0/4`
- optimistic correction of both relevant length deaths: precision `0.727`,
  still below the frozen `0.80` floor
- model SHA-256:
  `b3da60c3643af02e7979eb47267c3046dc3f6e3a5c88b6790db12208c051116c`

Therefore this experiment contains no learned relevance score, threshold,
top-k judgment, embedding similarity, synonym expansion, or fallback from an
inexact match. A future model-scored router requires its own preregistration.

## Hypothesis

Within one repository, later failures that reproduce the same owning path,
owning symbol/API, and violated-invariant signature as a validated prior fix can
retrieve that fix's project-scoped PREFER BRP by exact key equality. The BRP
will increase validated success or reduce validated work on disjoint recurrence
instances without causing a route regression or firing on hard negatives.

## Learned Unit

V1 writes only PREFER BRPs. A BRP may contain an implementation strategy,
invariants to preserve, checks to run, and known nonmatches. It may not contain
source code, an exact patch, hidden test text, or instructions to bypass review,
approval, promotion, or repository gates.

Required fields:

```json
{
  "brp_id": "project-fix::<project_scope_id>::<recurrence_key_sha256>::v1",
  "brp_type": "PREFER",
  "project_scope_id": "sha256:<canonical-repository-identity>",
  "recurrence_key": {
    "owning_path": "repo/relative/path",
    "owning_symbol_or_api": "identifier",
    "invariant_signature": "class + operation + expected relation"
  },
  "preference": {
    "approach": "validated strategy without patch text",
    "invariants_to_preserve": ["string"],
    "checks_to_run": ["string"],
    "known_nonmatches": ["string"]
  },
  "provenance": {
    "source_job_id": "string",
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

## Source-Fix Admission

A source fix may mint a candidate only after all of these are ledgered:

1. non-length Creator completion and a fresh staged diff;
2. focused gate green;
3. exact diff presented to a human;
4. approval bound to the presented diff hash;
5. promotion applied successfully;
6. full repository suite green;
7. preregistered held-out or novel probe green;
8. no hidden-feedback contamination or manual repair;
9. complete trace, diff, gate, approval, and promotion hashes;
10. deterministic recurrence-key extraction succeeds uniquely.

Candidate compilation source is bound at seal as one of `deterministic_trace_compiler`,
`bound_local_model`, or `frontier_analyst`. A non-deterministic compiler narrows
the autonomy claim permanently and may not determine the recurrence key.

## Exact Recurrence Key

The key is the exact tuple:

```text
(
  canonical repository identity,
  repository-relative owning production path,
  owning production symbol or exported API,
  normalized violated-invariant signature
)
```

The source and target key are independently compiled from evidence available
before their respective fixes. The target compiler sees only the task text,
visible failing-test command and normalized output, and production stack frames.
It may not see source roles, BRP text, expected diffs, hidden tests, arm results,
or post-fix artifacts.

Normalization is frozen at seal:

1. canonical repository identity excludes local paths and transports;
2. paths are repository-relative, symlinks resolved, separators normalized to
   `/`, and line/column numbers removed;
3. the symbol is the innermost named production symbol in the first relevant
   production frame, or one exact code identifier from the issue when no frame
   exists;
4. the invariant signature is `error-or-assertion-class + operation + expected
   relation`; literals, timestamps, UUIDs, addresses, issue numbers, commits,
   dates, and line numbers become typed placeholders;
5. no semantic similarity, embeddings, model scoring, discretionary synonyms,
   expected solution inspection, or manual key repair is allowed.

Missing or non-unique fields yield `recurrence_key_unassignable` and no
injection. More than one eligible BRP with the same exact key yields
`recurrence_key_collision_abstain`; V1 does not rank colliding memories.

## Extractor Validation Gate

Before evaluation, bind and freeze:

- trace-key compiler implementation and SHA-256: `[BIND AT SEAL]`
- normalization grammar and SHA-256: `[BIND AT SEAL]`
- role-blinded validation-card manifest SHA-256: `[BIND AT SEAL]`
- expected-key manifest SHA-256: `[BIND AT SEAL]`
- compiler determinism receipt SHA-256: `[BIND AT SEAL]`

The validation corpus is disjoint from source fixes and held-out evaluation
bugs. A role-blinded third party constructs expected keys using the same frozen
mechanical policy and without solutions or chronology. The gate requires:

- byte-identical keys over three clean compiler runs;
- `100%` exact agreement on assignable validation cards;
- `100%` abstention on cards designated unassignable;
- zero collisions among eligible promoted keys;
- zero use of hidden or post-fix evidence.

Any failure blocks evaluation. The compiler, grammar, cards, or expected keys
may not be changed after gate inspection; a change creates v2.

## Corpus, Roles, And Temporal Proof

At seal bind one real repository and at least four naturally recurring families.
Each family supplies one validated source fix and at least three later,
disjoint held-out bugs. Freeze at least ten same-repository null tasks; at least
half must be hard negatives sharing the owning path or symbol/API with a
promoted key while differing on the invariant signature.

Family assignment occurs before source, held-out, or null roles are revealed.
Randomized role-blinded cards include only normalized pre-fix task text, visible
failure output, owning path, owning symbol/API, and invariant signature. They
exclude chronology, solutions, diffs, hidden tests, BRP text, and arm output.

Two instances share a family if and only if their complete exact tuples match.
Every source commit must precede its held-out instances by repository ancestry
or a separately frozen lineage proof. Exact task, issue, prompt, test, commit,
or expected-diff replay is ineligible.

Required seal artifacts:

```text
source_fix_manifest.json
promoted_brp_freeze_manifest.json
role_blinded_bug_cards.jsonl
bug_card_randomization_receipt.json
recurrence_key_assignment.jsonl
role_reveal_and_temporal_eligibility.json
heldout_bug_manifest.json
null_task_manifest.json
```

## Runtime Retrieval Rule

Arm B retrieves a BRP if and only if all are true:

1. source and target `project_scope_id` are byte-identical;
2. all recurrence-key fields are present and byte-identical after frozen
   normalization;
3. exactly one eligible promoted BRP has that key;
4. source-before-target temporal proof is valid;
5. source promotion and validation provenance are complete;
6. no exact-instance, hidden-test, or expected-diff overlap exists.

Otherwise the system abstains and records the reason. There is no approximate
fallback. Null injection rate is therefore a direct test of whether the key is
too coarse or the manifests are contaminated.

## Paired Arms And Budgets

Every held-out and null task runs from isolated fresh checkouts at the same
pre-fix commit.

- **Arm A - raw:** writeback disabled; no BRP lookup or injection.
- **Arm B - recurrence:** exact trace-key lookup enabled; an eligible PREFER BRP
  is injected before Creator generation.

Both arms use the same frozen model hash, endpoint class, non-BRP prompt,
temperature, five-attempt budget, visible-feedback policy, declared files,
gates, context window, and per-attempt output cap. Arm order is randomized by a
seed committed at seal.

The full output cap is reserved before input admission. Injected PREFER content
consumes input budget only and may not reduce output headroom. Over-budget BRP
content is truncated by a frozen deterministic policy; the output cap, attempt
count, and non-BRP prompt are never reduced. A runtime unable to enforce this
blocks the run.

Each attempt records input and injected tokens, reserved and emitted output
tokens, truncation, `finish_reason`, gate result, and wall time. An Arm-B loss
associated with injection pressure is both a route regression and
`injection_budget_regression`.

## Counted Outcomes

**Trace-backed validated reuse** requires an eligible pre-generation retrieval,
a fresh diff, focused and full-suite gates green, held-out probe green, no scope
or promotion violation, and complete route/BRP/diff/gate hashes.

**Route-attributable capability lift** requires Arm B to record validated reuse
and pass while paired Arm A fails under the same frozen budget. If both pass,
the event may support reuse or efficiency but not capability lift.

**Route regression** is Arm A passing while Arm B fails, or any Arm-B gate
failure attributable to injected context. Any route regression blocks the
primary result.

## Primary Decision Rule

V1 passes only if all are true:

1. at least two independently promoted BRPs each reach `n* = 3` validated
   reuses on distinct held-out bugs;
2. at least one held-out task is a route-attributable capability lift;
3. route regressions equal `0`;
4. null-task injections equal `0`;
5. exact-instance replay, disjointness, leakage, and project-scope violations
   each equal `0`;
6. recurrence-key collisions among counted tasks equal `0`;
7. all paired arms use one frozen model hash;
8. every counted event has complete provenance and gate receipts.

Crossing `n*` without an Arm-B-only pass is secondary evidence for recurrence or
efficiency only. It may not be described as capability gained outside training.

## Failure Taxonomy

```text
entry_gate_failed
insufficient_exact_recurrence
recurrence_key_unassignable
recurrence_key_collision_abstain
temporal_lineage_failed
exact_instance_replay
project_scope_mismatch
hidden_evidence_leakage
null_key_collision
route_regression
injection_budget_regression
no_validated_reuse
no_capability_lift
source_promotion_invalid
```

## Frozen Metrics

Report exact-key fire precision and recall against frozen roles, null injections,
abstention reasons, collision count, validated reuse per BRP, BRPs crossing
`n*`, paired pass rates, capability lifts, route regressions, per-arm attempts
and token accounting, finish-reason distributions, exact replay and leakage
violations, temporal proof failures, model-hash equality, and all artifact hashes.

## Fields To Bind At Seal

- repository identity, commit lineage, and `project_scope_id`;
- model, endpoint class, model SHA-256, context window, temperature, and output
  cap;
- Creator prompt envelope and output-contract hashes;
- trace compiler and normalization grammar hashes;
- source/compiler/BRP/held-out/null manifests and hashes;
- focused, full-suite, and held-out gate commands;
- BRP truncation policy and randomization seed;
- candidate-compilation source;
- operator predictions and planned start time.

No evaluation task may run until the seal commit is recorded. After the first
arm event, any material change creates v2.
