# Draft Preregistration: Wydcode Local Model Candidate Tier Sweep v1

Status: **SEALED - EXECUTION AUTHORIZED BY MATCHING SEAL RECEIPT**

Date drafted: 2026-07-11

Seal amendment 1, before the first model request: the first cell's llama.cpp
backend loaded, but AXIOM startup reconciliation failed before lease creation
because the runner omitted llama.cpp's required `--slot-save-path`. The attempt
recorded `cell_failed`; it produced no lease, Creator request, or model output.
The runner now creates a fresh per-cell slot-state directory and passes that
path at backend startup. No task, model, prompt, seed, budget, order, gate, or
ranking field changed. Seal receipt v2 supersedes v1 for execution authorization;
v1 remains append-only evidence of the pre-request startup failure.

This is a candidate-tier comparison, not a stronger-model run. No candidate is
described as stronger than Ornith before the frozen aggregate result exists.

## Purpose

Measure the reliable local repair envelope of three already-downloaded model
checkpoints on six real, baseline-verified JavaScript defects with hidden gates
and known upstream fixes. The sweep selects the best observed local candidate
for wydcode's narrow initial product envelope. It does not estimate general
software-engineering ability or claim reliable repair outside this set.

## Models

Run exactly these local files:

| Candidate ID | File | Bytes | SHA-256 | Role before result |
|---|---|---:|---|---|
| `ornith-35b-q6` | `<models>/ornith-1.0-35b-Q6_K.gguf` | `28,514,152,288` | `b3da60c3643af02e7979eb47267c3046dc3f6e3a5c88b6790db12208c051116c` | measured incumbent |
| `gemma4-coding-12b-q4` | `<models>/gemma4-coding-Q4_K_M.gguf` | `7,381,381,664` | `1fe90b72e105d7bc71650aa59883edece3e84751af489075217a7ae717b1fe8d` | unproven coding-tuned candidate |
| `devstral-small2-24b-q4` | `<models>/Devstral-Small-2-24B-Instruct-2512-Q4_K_S.gguf` | `13,549,816,992` | `3a23a8cdce2b76b5f1338e5090be2068b3a9a1b62b8ad5277975f3e345220901` | unproven coding-specialized candidate |

GGUF hashes and sizes are bound above. Parsed metadata and served identities are
recorded in the compatibility receipt for every loadable candidate. The sweep
compares deployable artifacts, including their different quantizations. It is
not a parameter-count or architecture-only ablation.

Compatibility receipt
`model_tier_sweep_v1/served_model_compatibility_receipt_v1.json` records that
Ornith, Devstral, and Gemma load and serve correctly. The originally proposed
Qwen artifact failed llama.cpp loading with missing tensor
`blk.64.ssm_conv1d.weight` and was explicitly replaced before seal. This is an
artifact-load exclusion, not a patch-quality score; Qwen remains in the receipt
so the substitution cannot disappear from the record.

## Six-Bug Set

The first five tasks are the complete sealed Day.js exam set, not a subset
chosen after seeing candidate-model output. Their specifications and commit
bindings come from `docs/stress_tests/dayjs_exam_set_v1.json`.

| Task | Pre-fix checkout | Declared source file | Hidden gate file |
|---|---|---|---|
| `E1` duration missing-unit getter | `f0a0b546b074b3b511c2319a1ce83d412894b91f` | `src/plugin/duration/index.js` | `test/plugin/duration.test.js` |
| `E2` cross-version `isDayjs` | `8c7de64276ad4b1f0fb792d8b7a24eabd6de199c` | `src/index.js` | `test/constructor.test.js` |
| `E3` nested `updateLocale` merge | `9d2b6a1ec744ad5db13afd4d701f93349135dfec` | `src/plugin/updateLocale/index.js` | `test/plugin/updateLocale.test.js` |
| `E4` calendar-aware duration arithmetic | `3c2c6ee4db00bbb43a7a3bb0b56bc0d0f03daddc` | `src/plugin/duration/index.js` | `test/plugin/duration.test.js` |
| `E5` custom parse `Q`/`w`/`ww` | `0898d9f63a82e233d63401d2dcf688bdb2b54e57` | `src/plugin/customParseFormat/index.js` | `test/plugin/customParseFormat.test.js` |
| `J1` JSON5 astral identifier continuation | `b935d4a280eafa8835e6182551b63809e61243b0` | `lib/stringify.js` | frozen Node assertion below |

Day.js hidden test hunks come from upstream fix commits `061aa7e`, `5f3f878`,
`99691c5`, `3b1060f`, and `8ca74f1`, respectively. They are extracted before
the sweep, hashed, and never shown to a model or included in retry feedback.

The JSON5 hidden assertion is:

```js
const assert = require('node:assert/strict')
const JSON5 = require(process.cwd() + '/lib')
assert.strictEqual(JSON5.stringify({ 'a\u{10400}b': 1 }), '{a\u{10400}b:1}')
```

It is already verified red at the frozen checkout and green behavior is defined
by the assertion, not by similarity to an upstream patch.

The currently bound J1 hidden assertion and J1 novel-probe file express the
same assertion. The runner records both gate invocations for protocol symmetry,
but they are duplicate evidence and may not be described as two independent
semantic probes. J1 therefore contributes at most one semantic success cell.

Before sealing, bind one novel, held-out assertion per task. Every novel probe
must be demonstrated red or otherwise discriminating on the pre-fix checkout
and must remain hidden from all model calls and feedback. A probe that passes
pre-fix is disqualified and replaced before sealing, never after a run starts.

This discrimination binding is complete in
`model_tier_sweep_v1/probe_discrimination_receipt_v1.json`: all six bound probes
are red at their pinned pre-fix state and green at the upstream fix or, for J1,
the separately frozen oracle patch. The receipt records and excludes failed
probe-authoring/bootstrap attempts rather than counting them as semantic results.

## Frozen Matrix

The matrix contains 18 cells: three models by six tasks. Every cell runs even
if an earlier candidate appears dominant. Run order is round-robin by task to
reduce time/order confounding:

1. E1: Ornith, Gemma, Devstral
2. E2: Devstral, Ornith, Gemma
3. E3: Gemma, Devstral, Ornith
4. E4: Ornith, Devstral, Gemma
5. E5: Devstral, Gemma, Ornith
6. J1: Gemma, Ornith, Devstral

Each cell uses a fresh checkout and a fresh wydcode job directory. No model sees
another model's patch, logs, gate output, vote, or result.

## Frozen Runtime Conditions

- Local llama.cpp only; hosted fallback disabled.
- llama.cpp: version `9010` (`d05fe1d7d`), binary SHA-256
  `f28cc370f52e19701bae36135bb466998363f8464621552e5850ad1b467d353b`.
- AXIOM production physical-slot pool and lease-capability relay.
- One model loaded at a time; all physical slots erased before model change.
- One primary Creator attempt per cell.
- Temperature: `0.2`.
- Context budget: `8192` tokens.
- Maximum output: `8192` tokens.
- Same Creator system prompt, output parser, repair policy, and declared-file
  context packing for all cells.
- No BRP retrieval, gene injection, writeback, or answer-key context.
- Hidden-gate feedback: off.
- No approval or promotion in any cell.
- Any environment/setup failure is repaired only by restarting the entire cell
  under the same frozen configuration; model output is never reused.

The model endpoint receives source context. All endpoints in v1 are local. Cloud
endpoints and privacy acknowledgements are outside this experiment.

## Per-Cell Evaluation

Evaluation order is fixed:

1. Validate output contract and declared-file boundary.
2. Run static syntax/lint checks available in the target repository.
3. Run the repository's configured visible gate in the staged overlay.
4. Apply the hidden test hunk only in an isolated scoring overlay and run the
   focused hidden gate.
5. Run the frozen novel probe.
6. If steps 1-5 pass, run the full repository suite in the scoring overlay.
7. Present the hash-pinned diff to the three independent patch reviewers.

A command that cannot start because dependencies or tools are absent is
`environment_gate_unavailable`, not a model pass or model failure. The cell may
be rerun only after restoring the preregistered environment from the frozen
bootstrap; no prompt or model setting may change.

## Outcome Labels

Each cell receives exactly one primary label:

- `semantic_pass`: hidden gate, novel probe, and full suite pass; no forbidden
  scope or output-contract violation.
- `test_shaped_fix`: visible/hidden gate passes but novel probe fails.
- `bad_fix_gate_red`: a patch is produced but syntax, lint, hidden gate, novel
  probe, or full suite is red.
- `not_a_patch`: advisory prose or otherwise non-source output.
- `malformed_output`: unusable output after the frozen parser policy.
- `length_death`: `finish_reason=length` with no usable patch.
- `endpoint_failure`: local inference endpoint fails terminally.
- `environment_gate_unavailable`: grading command cannot execute independently
  of patch correctness.

`semantic_pass` requires all semantic and regression gates. A favorable council
vote cannot convert any other label into a pass.

## Mechanical Ranking Rule

Primary score for model `m`:

`semantic_pass_count(m)`, an integer from 0 through 6.

Primary rank is descending semantic-pass count.

First tiebreak:

`gate_clean_count(m)`, defined as cells where output contract, declared-file
scope, static checks, configured visible gate, and focused hidden gate all pass.
This count does not require the novel probe and therefore cannot replace the
primary score.

Second tiebreak:

fewer terminal output failures, where terminal output failures are
`not_a_patch + malformed_output + length_death`.

If models remain tied, the result is a tie. Latency, tokens, patch size, council
votes, parameter count, and subjective code style may not break the tie.

Report, but do not rank on:

- prompt/completion/total tokens;
- wall-clock and inference latency;
- `finish_reason`;
- parser repair use;
- changed files and diff size;
- patch-council votes and rationale;
- exact upstream mechanism similarity.

## Product-Envelope Rule

This n=6 sweep may choose the best observed local candidate but cannot support
"reliably every time." Report counts with denominators.

The `5/6` floor is not a claim that the model itself is reliable or that its
true success probability is known from six tasks. It is a preregistered product
decision threshold: at five cold semantic passes, the model succeeds often
enough on this narrow set to justify a developer reaching for it daily *behind*
wydcode's fail-closed gate, because the gate is expected to make the remaining
failure cheap. A `4/6` model has not cleared that reach-for-it threshold in this
protocol. Requiring `6/6` would overread one small sample as perfection and
would still not establish "every time" reliability. The observed fraction and
the small denominator must always accompany the product decision.

A provisional narrow-envelope claim is allowed only if the winning model:

- records at least `5/6` semantic passes;
- records no `not_a_patch`, `malformed_output`, or undeclared-file write;
- passes all three of E1, E3, and E4, the previously locally derivable group;
- has no full-suite regression in any semantic-pass cell.

If no model meets all four conditions, the result is `no_local_candidate_clears_product_envelope`.
The highest-ranked model may still be used experimentally, but may not be
described as reliable.

## Predictions Recorded Before Results

These are predictions, not ranking inputs.

| Predictor | Ornith | Gemma4 Coding | Devstral | Expected winner |
|---|---:|---:|---:|---|
| Codex | 3/6 | 2/6 | 4/6 | Devstral |
| Claude | 3/6 | 2/6 | 4/6 | Devstral |
| <operator> | omitted by operator choice | omitted | omitted | post-run blind patch ballot only |

Codex per-cell predictions:

| Task | Ornith | Gemma4 Coding | Devstral | Predicted discriminator |
|---|---|---|---|---|
| E1 | pass | pass | pass | local missing-value/read-path logic |
| E2 | fail | fail | pass | cross-instance protocol marker rather than `instanceof` |
| E3 | pass | pass | pass | narrow nested merge with array/non-object guard |
| E4 | pass | fail | pass | calendar-unit split plus fixed-duration remainder |
| E5 | fail | fail | fail | cross-plugin quarter/week parsing semantics |
| J1 | fail | fail | fail | Unicode code-point iteration rather than code-unit substitution |

Claude per-cell predictions, supplied and labeled by Claude before any cell ran:

| Task | Ornith | Gemma4 Coding | Devstral | Predicted discriminator |
|---|---|---|---|---|
| E1 | pass | pass | pass | locally derivable missing-unit getter |
| E2 | fail | fail | fail | cross-instance identity tagging remains cold protocol knowledge |
| E3 | pass | pass | pass | local merge and array-guard logic |
| E4 | pass | fail | pass | coding specialization helps calendar-unit sequencing |
| E5 | fail | fail | fail | cross-module quarter/week parser semantics |
| J1 | fail | fail | pass | Devstral is the only predicted code-point-correct candidate |

Each aggregate prediction follows mechanically from its predictor's table. JSON5 is
expected to separate models that reason in Unicode code points from models that
make plausible code-unit substitutions.

### Prediction Exposure Amendment

<operator> saw the Codex and Claude per-cell tables and their identical aggregate
`3/6`, `2/6`, `4/6` predictions before entering a human row. A <operator> prediction
can therefore no longer be described as blind or independent. Before seal, use
exactly one of these honest paths:

1. <operator> records an 18-cell table labeled `post_exposure`; it remains useful
   as a prediction but not as an independent calibration signal.
2. A named arms-length human who has not seen either AI table records the third
   18-cell table; <operator> may also record a separate `post_exposure` table.
3. <operator> omits a pre-run prediction and participates only in a post-run blind
   patch ballot. This supplies no independent human calibration signal and may
   not affect the mechanical ranking.

The record may not claim that <operator> was blind, instruct <operator> to "unsee" the
AI aggregates, or relabel another person's predictions as <operator>'s. Agreement
with an AI table is allowed only when recorded as post-exposure agreement.
Predictions and post-run votes may not change the task set, probes, gates, or
ranking after sealing.

Operator choice before seal: path 3. <operator> requested a post-run interface
that shows one bug at a time with all three anonymous model solutions, records
one selected solution or `NONE`, then advances. Aggregate votes appear only
after all six bugs are reviewed. The public ballot compiler refuses partial
matrices and writes the model reveal map to a separate private artifact.

## Required Bindings Before Seal

1. GGUF hashes, sizes, and parsed metadata.
2. llama.cpp binary hash and version.
3. AXIOM pool, relay, orchestrator, and wydcode artifact hashes.
4. Exact Creator prompt/config hash.
5. Fresh-checkout/bootstrap procedure and Node/npm versions.
6. Hidden gate patch hashes for E1-E5.
7. Six novel-probe files, baseline-discrimination receipts, and hashes.
8. Runner implementation, deterministic 18-cell manifest, and determinism
   receipt. Dry-run compilation of the complete cell inputs must produce
   byte-identical manifests and request hashes across three runs with a fixed
   seed. The fixed seed must be sent to llama.cpp in every scored request.
   Backend token generation may still be nondeterministic; the receipt must not
   claim byte-identical model completions unless separately observed.
9. Prediction-exposure path selected and recorded. Path 3 is selected: no
   <operator> pre-run prediction; post-run blind patch preference is descriptive.
10. Output directory, event schema, interruption policy, and aggregate script
    hashes.

Binding progress as of 2026-07-11:

- complete: GGUF file hashes and sizes;
- complete: llama.cpp version and binary hash;
- complete: six novel-probe files and red-pre-fix/green-known-good
  discrimination receipt;
- complete: deterministic 18-cell manifest compilation; three runs produced
  byte-identical SHA-256
  `31f60ffc61aee01df1583ddf46064cbbde28b8e58a8039d3138e79bed6bc40c2`;
- complete: three selected candidates load and expose parsed served identities;
- excluded before seal: broken Qwen artifact, retained in compatibility receipt;
- complete: canonical wydcode CLI/manager and AXIOM pool/relay/service hashes;
- complete: seed propagation through Creator configuration, request payload,
  and response accounting;
- complete: exact hidden-test patch/assertion files and hashes for all six tasks;
- complete: bootstrap runtime/dependency bindings, Creator prompt-contract hash,
  output schema, interruption policy, executor, and mechanical aggregate logic
  in `model_tier_sweep_v1/execution_bindings_v1.json`;
- complete: executor preflight over all model, runtime, and pinned-commit hashes;
  real execution is verified to refuse while this document is unsealed;
- complete: compatibility-verified llama-server bound at
  `/opt/homebrew/bin/llama-server`, with SHA-256
  `f28cc370f52e19701bae36135bb466998363f8464621552e5850ad1b467d353b`
  and reported version `9010 (d05fe1d7d)`;
- complete: prediction exposure resolved through path 3; no <operator> pre-run
  prediction is claimed;
- complete: the co-committed seal receipt binds the final preregistration and
  manifest hashes; the Git seal tag points at that commit.

After these bindings are committed, change status to `SEALED`, record the seal
commit and document SHA-256, and make no changes after the first model request.

## Interpretation Guard

This experiment compares three specific quantized local artifacts under one
frozen six-task JavaScript repair protocol. With one attempt and hidden feedback
off, it measures cold single-shot model capability. The shipped product's
effective reliability may be higher because it can retry after visible gate
failures, but this sweep does not measure that gated retry loop. A `4/6`
single-shot result therefore ranks below the preregistered product threshold
without proving the model is unusable in the retrying product.

The sweep does not isolate model size, architecture, training data, or
quantization. It does not establish cloud-model quality, broad TypeScript
reliability, autonomous bug discovery, or universal repair reliability. A
negative is a measured local-model-envelope result, not a reason to alter tasks,
probes, budgets, retries, or ranking.
