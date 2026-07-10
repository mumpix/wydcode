# Scope Inference v1.1 Spec

Status: proposed regression spec, motivated by the sealed cold real-issue VM run
v1. This is not implemented in the product path yet.

## Motivation

The cold real-issue VM run against `yargs-parser` issue #347 showed that the
current v1 scope inference fails closed when useful tokens appear in source
content but not in paths. The issue body named `processValue` and
`applyCoercions`; both identifiers occur only in `lib/yargs-parser.ts`, but no
path component contains either token.

Failing closed was correct for v1. The v1.1 improvement is content-token scope
inference with a mechanical rule.

## Rule

Input: a git repository and the user's bug description.

1. Extract identifier-shaped tokens from the goal:
   - backtick-quoted identifiers, such as `` `processValue` ``
   - camelCase identifiers, such as `applyCoercions`
   - snake_case identifiers
   - dotted or slash path fragments are still handled by the existing path-token
     inference first
2. Search source files only, using the same candidate set as v1 path inference:
   source files under conventional source roots, excluding tests, `node_modules`,
   generated job state, and `.socra`.
3. Count, for each extracted identifier token, the number of candidate source
   files that contain it.
4. Rank tokens by rarity across the candidate set:
   - a token appearing in one file outranks a token appearing in two files
   - tokens appearing in zero files are ignored
   - tokens above a broadness cap are ignored; initial cap: more than 12 files
5. Select a file only when the rarest usable top token set is unanimous:
   - find the minimum nonzero file-count among usable tokens
   - collect all tokens with that minimum file-count
   - collect all files matched by those tokens
   - if that file set contains exactly one file, select it
   - otherwise fail closed and request `--declared-file`

The rule must never select a file merely because it is first in lexical order.

## Regression

The exact issue #347 body from
`docs/preregistrations/cold_real_issue_vm_run_v1.md` must resolve to:

```text
lib/yargs-parser.ts
```

Reason:

```text
processValue     => lib/yargs-parser.ts only
applyCoercions   => lib/yargs-parser.ts only
```

This check should be added to `scripts/check_scope_inference.py` when v1.1 is
implemented.

## Failure Behavior

If the content search finds no usable unanimous file, Socra must preserve the v1
behavior:

```text
Cannot determine a safe source file scope from the bug description. Pass --declared-file path/to/file.
```

Failing closed is a product feature. Guessing wrong is a bug.
