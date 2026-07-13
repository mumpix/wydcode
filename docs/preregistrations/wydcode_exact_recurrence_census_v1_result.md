# Result: wydcode Exact-Recurrence Census v1

Status: **COMPLETE - HISTORICAL EVIDENCE INSUFFICIENT**

Seal commit: `98b0e06`

Runner commit: `673f97f`

Run date: 2026-07-10

## Decision

Terminal outcome: `historical_evidence_insufficient`

No repository is selected for trace-keyed writeback v1. The writeback draft
remains unsealed and must not run.

This result does **not** establish that exact recurrence is rare or absent. It
establishes that the sealed public-issue evidence path could not construct the
exact recurrence keys needed to measure recurrence.

## Aggregate Board

- repositories scanned: `12/12` in frozen order;
- closed bug issues admitted by the frozen GitHub query: `3,006`;
- cards satisfying the complete pre-fix evidence contract: `0`;
- compiled exact keys: `0`;
- eligible four-instance families: `0`;
- eligible repositories: `0`;
- selected repository: none.

| Pos. | Repository | Issues | Assignable cards | Keys with 4+ | Eligible |
|---:|---|---:|---:|---:|---|
| 1 | `freeCodeCamp/freeCodeCamp` | 0 | 0 | 0 | no |
| 2 | `nilbuild/developer-roadmap` | 390 | 0 | 0 | no |
| 3 | `n8n-io/n8n` | 0 | 0 | 0 | no |
| 4 | `microsoft/vscode` | 500 | 0 | 0 | no |
| 5 | `iptv-org/iptv` | 105 | 0 | 0 | no |
| 6 | `excalidraw/excalidraw` | 286 | 0 | 0 | no |
| 7 | `microsoft/TypeScript` | 500 | 0 | 0 | no |
| 8 | `supabase/supabase` | 500 | 0 | 0 | no |
| 9 | `angular/angular` | 194 | 0 | 0 | no |
| 10 | `ant-design/ant-design` | 0 | 0 | 0 | no |
| 11 | `tailwindlabs/tailwindcss` | 31 | 0 | 0 | no |
| 12 | `puppeteer/puppeteer` | 500 | 0 | 0 | no |

## Why Cards Abstained

The first failing rule per issue was counted:

- no unique production stack frame: `2,755`;
- multiple production stack frames: `193`;
- error/assertion class missing or non-unique after a unique frame: `26`;
- no explicit expected relation after a unique frame and error class: `32`.

These mutually exclusive first-failure categories total `3,006`.

## Evidence Handling

Raw GitHub responses were hashed in each per-repository summary and then removed
before commit. They contained third-party profile data and produced ambiguous
secret-pattern matches. The repository retains:

- raw-response SHA-256 values;
- normalized cards (empty under the sealed rule);
- deterministic compiler outputs;
- per-repository summaries;
- this aggregate decision.

The public GitHub API is mutable. A later replication may observe edited issue
bodies, labels, or metadata. It must report both count differences and raw
response hash differences rather than forcing byte equality.

## Interpretation

The sealed key was intentionally strict, but strictness was not the immediate
bottleneck. The issue tracker rarely carried the production stack path, symbol,
assertion class, and expected relation together in pre-fix public evidence.

A new experiment may test a different evidence source, such as repository CI
logs or locally reproduced failing tests. That requires a new preregistration;
it may not be called a rerun or repair of this census. The exact-key schema may
remain unchanged, but the evidence-acquisition claim would be different.
