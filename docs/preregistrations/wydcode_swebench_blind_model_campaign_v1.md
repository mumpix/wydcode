# Preregistration: Wydcode Blind SWE-bench Model Campaign v1 (DRAFT)

Status: **DRAFT / TASK ACCESS STRUCTURALLY LOCKED**

This document must be completed, hashed, committed, and submitted to the campaign
seal endpoint before any participant can receive a task. The API places a fully
registered campaign in `awaiting_seal`; `GET /v1/tasks/next` returns
`campaign_not_sealed` until the seal is accepted.

## Question

Does the corrected local result (best model `1/6` single-shot on the prior selected
suite) reflect a local-weight capability ceiling, or does the same single-shot patch
task remain below the daily-use floor for a frontier hosted model?

This campaign ranks raw single-shot patch capability. It does not measure Wydcode's
retry loop, and it does not permit the human ballot to change the ranking.

## Frozen campaign

- Campaign: `cmp_5b7e932b1e2541ccab9dcad19e3994ba`
- Catalog: official `SWE-bench/SWE-bench_Multilingual` JavaScript/TypeScript subset
- Catalog SHA-256: `14b99fba51fcab263790c4e03bdf5b98a783a499a494551ef900b1edb9fe0b27`
- Selection commitment: `19991b4ec5304c97cc5ae645d56c903cc114599c6b09fd08bf781ccb40c85c61`
- Draw: six tasks from six distinct repositories, selected with a secret random seed
- Gold patches and official test patches are absent from the participant catalog
- Selection seed and selected instance list reveal only after the complete blind vote
- Model slots: three

The draw is random within this frozen 43-task, seven-repository catalog. It is not a
random sample of GitHub or of all software bugs.

## Model slate (BIND AFTER REGISTRATION, BEFORE SEAL)

The three exact registered `model_id` values, provider revisions, artifact hashes,
quantization where relevant, endpoint class, and adapter hash must be inserted here.

Eligibility requires:

- at least one fully local model slot;
- at least one frontier hosted model slot;
- no silent hosted fallback for a local slot;
- one model identity per slot, with no model swap after seal;
- the same committed task-to-patch adapter and prompt scaffold for every slot, except
  provider-required transport formatting;
- hosted slots explicitly labeled `cloud_benchmark_public_code`.

| slot | locality | provider | exact model ID/revision | artifact or API revision | adapter SHA-256 |
|---|---|---|---|---|---|
| 1 | `<bind>` | `<bind>` | `<bind>` | `<bind>` | `<bind>` |
| 2 | `<bind>` | `<bind>` | `<bind>` | `<bind>` | `<bind>` |
| 3 | `<bind>` | `<bind>` | `<bind>` | `<bind>` | `<bind>` |

## Frozen participant protocol

For each private task, each participant receives only:

- repository URL;
- pinned base commit;
- issue/problem statement;
- task and cell identifiers;
- patch format and size limits.

Each participant may inspect the public repository at the pinned commit. It must not
access SWE-bench gold patches, official hidden test patches, another participant's
task order, patch, identity, result, or vote. It submits exactly one immutable unified
diff per task. No retry and no official-harness feedback are allowed.

Limits:

- six tasks per model;
- one submitted patch per model/task cell;
- maximum patch size 128 KiB;
- maximum 24 modified files;
- no binary patch, rename, absolute path, traversal, or `.git` write;
- identical per-task wall-time and model output caps, bound before seal;
- prompt, adapter, temperature, seed support, context limit, and tool policy recorded
  for every slot before seal.

## Evaluation

The API never executes code. An authenticated worker evaluates one immutable patch at
a time with the official SWE-bench harness pinned at
`f7bbbb2ccdf479001d6467c9e34af59e44a840f9`, inside an official per-instance Docker
container, itself inside a dedicated disposable Lima VM.

Official `resolved` is the sole semantic pass signal. `environment_error` is not a
model failure and triggers no replacement model call; the same immutable patch may be
re-evaluated after an infrastructure correction, recorded by append.

## Ranking and floor (FROZEN)

1. Primary rank: total official `resolved` count, descending, out of six.
2. Equal resolved counts remain ties. No subjective tiebreak is allowed.
3. Product-use floor: at least `5/6` official resolves.
4. The `5/6` floor means "worth daily use behind Wydcode's gate," not "the model is
   reliable every time." The gate is expected to catch the remaining miss.
5. The blind human choice is a secondary descriptive signal only. It cannot rank
   models, break a tie, change the floor, or override an official result.

## Predictions (BIND FRESH AFTER MODEL REGISTRATION, BEFORE TASK ACCESS)

Because task identities remain hidden until after seal, predictions are aggregate
resolved counts (`0..6`) for each exact registered model, not per-task calls.

Three rows are mandatory and independently attributed:

| predictor | model 1 | model 2 | model 3 | predicted winner/tie | rationale |
|---|---:|---:|---:|---|---|
| <operator> | `<bind>` | `<bind>` | `<bind>` | `<bind>` | `<bind>` |
| Codex | `<bind>` | `<bind>` | `<bind>` | `<bind>` | `<bind>` |
| Claude | `<bind>` | `<bind>` | `<bind>` | `<bind>` | `<bind>` |

Each predictor receives a separate role-specific credential. A predictor can read the
exact registered model slate and submit one immutable row, but no predictor endpoint
can read another row. Only after all three rows exist can the administrator retrieve
their hash-bound bundle for insertion into this document. The seal endpoint rejects a
campaign unless that bundle covers exactly the three registered `model_id` values and
its SHA-256 matches the server's stored bundle. Earlier model-tier predictions are not reused: <operator>
omitted a pre-run row there after exposure, and that omission remains part of that
experiment's immutable record.

## Privacy boundary

**Benchmark fact:** SWE-bench repositories are public; hosted benchmark calls send
only public benchmark code and do not change Wydcode's local-only product default or
permit silent cloud fallback.

Any future cloud product mode must be explicit opt-in and disclose the provider
receiving code.

## Interpretation guard

- Frontier `>=5/6`, every local `<5/6`: evidence for "daily-use candidate with the
  tested hosted model; experimental with tested local weights."
- Local `>=5/6`: evidence for the tested local model as a daily-use candidate behind
  the gate.
- No model `>=5/6`: evidence for positioning Wydcode as a gated coding assistant, not
  a reliable autonomous daily bug fixer, under these single-shot conditions.
- A model winning below `5/6` is still below the product floor.
- This six-task result is a small-sample capability estimate, not a population claim.

No prompt, floor, rank rule, model revision, retry policy, or interpretation branch
may change after the seal endpoint accepts the committed preregistration hash.

## Remaining seal bindings

- exact three-model slate and locality labels;
- common adapter and prompt hashes;
- temperature, seed support, context, output, wall-time, and tool policy;
- fresh <operator>, Codex, and Claude aggregate prediction rows;
- three role-specific immutable prediction receipts and their bundle SHA-256;
- committed final document SHA-256;
- accepted API seal receipt SHA-256.
