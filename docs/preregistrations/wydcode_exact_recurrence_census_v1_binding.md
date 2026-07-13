# Binding Receipt: wydcode Exact-Recurrence Census v1

Status: **SEALED BY THE GIT COMMIT CONTAINING THIS RECEIPT - SCAN NOT STARTED**

Bound: 2026-07-10T22:42:47-07:00

The git commit containing this receipt is the seal commit. No candidate history
was scanned for recurrence counts before this binding.

## Candidate Selection

GitHub REST Search snapshot:

```text
query: language:TypeScript stars:>20000 archived:false fork:false
sort: stars
order: desc
page size: 100
```

From API order, retain repositories created no later than
`2021-07-10T23:59:59Z`, with reported size at least `50000` KB and issues
enabled. Take the first 12. Do not skip a retained repository for being
documentation-heavy, data-heavy, difficult to build, or unlikely to recur.

Ordered manifest:

- `wydcode_exact_recurrence_candidate_manifest_v1.json`
- SHA-256 `fb431c7939c25dca73d47c5844b74d198971a4ef438811b8e8b5b7d2f6c8cfdf`
- maximum repositories scanned: `12`
- selection: first repository satisfying the frozen census eligibility rule

## Historical Evidence Window

- issue creation: `2021-01-01T00:00:00Z` through `2025-12-31T23:59:59Z`
- issue state: closed
- issue label at collection: case-insensitive exact `bug` or repository's
  documented bug-equivalent label frozen before issue retrieval
- ordering: ascending issue creation time, then numeric issue ID
- cap: first `500` admitted issue records per repository
- required lineage: issue linked to a merged fix PR or commit reachable from the
  frozen default branch

An issue becomes a compiler card only when pre-fix public evidence uniquely
provides all of:

1. task/issue text;
2. visible failing-test command and normalized failure output;
3. one repository-relative owning production path from that output or exact
   issue text;
4. one owning production symbol/API from that output or exact code identifier;
5. structured invariant class, operation, and expected relation;
6. pre-fix and fixed commits sufficient for temporal ordering.

Solution diffs, post-fix explanations, hidden tests, expected patches, model
outputs, and analyst synonym expansion are forbidden. Records failing any field
remain `recurrence_key_unassignable` in the denominator.

## Compiler And Grammar

| Artifact | SHA-256 |
|---|---|
| `scripts/compile_exact_recurrence_keys.py` | `5ef7b96b6383b81f2749a2e1750a4f19cf36eb522fa544d767af38c23ddc7d4c` |
| `exact_recurrence_normalization_grammar_v1.json` | `e036b949e1a4eccf6ff7b13bff8721621c6aa2ef5af4e8f2c78d79cd8d6af409` |
| compiler fixture | `06bbacc50def2696486fb471200b0874ac7bb35ca0a47d5987e4c25336130f04` |
| compiler check | `85b3cc635b487ebe7d902c84b7daf6f662282d0fd47825b2d1912bb318334a92` |
| determinism output | `4d1b33e2559703d06d592d43f6d03feb2ab6583c8b5fd3cb07d7553692c988ab` |

The compiler is also the card normalizer. It accepts structured fields only and
does not infer semantic similarity from issue prose.

## Roles

- execution operator: Codex local agent;
- public-data source: GitHub issue, pull-request, commit, and CI records;
- seal authority and role custodian: <operator>;
- card editor: none after compilation;
- writeback role reveal: prohibited during the census;
- outcome interpretation: mechanical eligibility rule in the protocol.

<operator>'s instruction to produce the receipt and binding authorizes creation of
this seal packet. It does not authorize changing keys or repository order after
counts are observed.

## Planned Start

Earliest scan start: immediately after the seal commit, not before
`2026-07-10T22:45:00-07:00`.

The scan may stop early only when the first eligible repository is fully
verified. Counts for every earlier repository must still be published. If no
candidate qualifies, the terminal result is `insufficient_exact_recurrence`.
