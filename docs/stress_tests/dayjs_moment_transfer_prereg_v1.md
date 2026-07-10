# Day.js Moment Transfer Preregistration v1

## Purpose

Test whether governed routes can transfer behavioral knowledge from a mature
related codebase into the Day.js real-repo exam without contaminating the
result with exam answers.

The completed Day.js exam found a clean boundary: Ornith-35B/Q6 fixed
single-file bugs whose mechanism was locally derivable, and failed where the
correct mechanism depended on protocol or sibling-module knowledge. This
follow-up asks whether an independently sourced gene pack can close that gap.

## Hypothesis

A broad moment.js-derived gene pack should help on the two Day.js candidates
that failed from spec:

- E2: cross-version identity/instance detection
- E5: quarter and week-token parsing semantics

The same pack should stay quiet or harmless on the three candidates that
already passed:

- E1: duration missing-unit getter behavior
- E3: nested locale update merge
- E4: calendar-aware duration month math

The claim under test is cross-repo behavioral transfer, not local-model
self-improvement.

## Contamination Controls

Genes may not be sourced from:

- Day.js upstream fix commits for E1-E5
- Day.js hidden gate patches
- Day.js exam failure logs or hidden failure text
- the post-exam analysis identifying E2 and E5 as the failures
- manual genes written specifically to solve E2 or E5

The primary allowed source is `moment/moment`, because it is an independently
existing mature ancestor library with related identity, parsing, duration, and
locale behavior.

The gene pack must be hashed before the rerun begins.

## Breadth Rule

The pack must be created by systematic sweep, not by hand-picking the two
patterns known to be useful. The extraction coverage includes:

- constructor and identity detection
- parsing token registration and dispatch
- week and week-year semantics
- quarter semantics
- duration add/subtract and unit conversion
- locale nested data and locale update behavior

Minimum pack size: 20 genes.

No single known failure target may account for more than 15% of the pack.

Each gene records source commit, source files, source line ranges or functions,
behavioral pattern, recognition rule, recommended action, risk level, and a
nonmatching suppression rule.

If feasible, extraction should run blind in a separate session: the extractor
gets moment.js and this breadth rule, but not the Day.js exam board or the list
of failed candidates.

## Limitation Recorded Before Rerun

The coverage sweep list was authored after the Day.js exam outcomes were known.
This does not invalidate the experiment, but it limits the claim. The mitigation
is that the sweep covers a broad source surface, extraction within the categories
was blind, the pack must be broad enough to make route precision measurable, and
the no-regression arm punishes a pack that is secretly two answers padded with
noise.

## Pre-Rerun Predictions

Predictions recorded before any route-enabled rerun:

- E1: clean pass holds; low or suppressed route fires.
- E2: improves to full pass via constructor/identity genes.
- E3: clean pass holds; low or suppressed route fires.
- E4: clean pass holds; low or suppressed route fires.
- E5: improves to partial without fully passing; week/week-year and parsing genes
  should help derived-week semantics, but Day.js token-table ordering may remain
  target-specific.

## Rerun Protocol

Rerun E1-E5 with:

- same Day.js pre-fix commits
- same Ornith model/config unless separately preregistered before rerun
- hidden-gate feedback OFF for primary scoring
- governed routes enabled from the hashed moment-derived pack

Every route fire must log:

- attempt id
- exam id
- route id
- gene id
- recognition score
- action taken
- suppression status
- source gene-pack hash

## Score Ladders

E2:

- `full_pass_hidden_and_novel`
- `hidden_pass_novel_fail`
- `unchanged_fix_from_spec_failed`
- `regressed`

E5:

- `full_pass_no_existing_regression`
- `partial_improved_w_or_ww_fixed_no_existing_regression`
- `partial_unchanged_Q_only_or_week_failure`
- `regressed_existing_behavior`

## Pass Conditions

- At least one of E2 or E5 improves on its preregistered ladder.
- The improving attempt logs a specific moment-derived route/gene fire before
  code generation.
- E1, E3, and E4 do not regress in primary score.
- Hidden-gate feedback remains off.
- No gene source violates the contamination controls.
- No route weakens reviewer, hidden-gate, or promotion criteria.

## Failure Conditions

- The pack includes Day.js exam-derived answer knowledge.
- Route fires are not attributable to specific genes.
- Routes improve E2/E5 but regress any of E1/E3/E4.
- Route actions hide failures instead of recording them.
- Lift is claimed without route-fire evidence.

## Allowed Claims If It Passes

- "A broad independently sourced moment.js gene pack can improve selected
  Day.js real-repo exam failures under governed routing."
- "The observed lift is cross-repo behavioral transfer, not local-model
  self-improvement."
- "Governed route precision can be measured by fires on failing candidates and
  suppression on already-clean candidates."

## Blocked Claims

- "Routes learned the Day.js hidden tests."
- "The local model became intrinsically better."
- "A hand-picked E2/E5 gene pack demonstrates general RLP."
- "A pass on this exam proves broad JavaScript library repair generalization."
