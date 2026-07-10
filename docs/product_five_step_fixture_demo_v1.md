# Product Five-Step Fixture Demo v1

Date: 2026-07-09

Purpose: record the first full product-path loop on a standard failing fixture:

```text
init -> fix -> review -> approve -> promote -> npm test
```

This run used the real local Socra endpoint and no fake or mock service.

## Environment

- Harness commit before this receipt: `a195b8b`
- Fixture: `fixtures/failing-node-repo`
- Fixture run root: `<temporary>/socra-fixture-five-step-608d1a2e`
- Job id: `five-step-001`
- Task id: `task-002`
- Endpoint: `http://127.0.0.1:11439/v1`
- Served model: `ornith-1.0-35b-Q6_K.gguf`
- Hosted fallback: disabled by config

Endpoint health at verification time:

```json
{"status": "ready", "backend": "http://127.0.0.1:11440", "model": "ornith-1.0-35b-Q6_K"}
```

## Command Receipt

```bash
python3 -m socra_harness.cli init \
  --project <temporary>/socra-fixture-five-step-608d1a2e \
  --endpoint http://127.0.0.1:11439/v1 \
  --model ornith-1.0-35b-Q6_K.gguf \
  --force
```

Result: config initialized, npm test command detected, endpoint reachable.

```bash
python3 -m socra_harness.cli fix \
  "Fix add so it returns the sum" \
  --project <temporary>/socra-fixture-five-step-608d1a2e \
  --job-id five-step-001 \
  --declared-file src/math.js
```

Result: real Creator call succeeded, one sandbox artifact written, staged overlay passed `npm run test`.

```bash
python3 -m socra_harness.cli review \
  --project <temporary>/socra-fixture-five-step-608d1a2e \
  --job-id five-step-001 \
  --reviewer-name "Socra Smoke"
```

Presented diff:

```diff
--- a/src/math.js
+++ b/src/math.js
@@ -1,3 +1,3 @@
 export function add(a, b) {
-  return a - b;
+  return a + b;
 }
```

```bash
python3 -m socra_harness.cli approve \
  --project <temporary>/socra-fixture-five-step-608d1a2e \
  --job-id five-step-001 \
  --reviewer-name "Socra Smoke" \
  --notes "fixture smoke approval"
```

Result: human authorization recorded, bound to the presented bundle hash.

```bash
python3 -m socra_harness.cli promote \
  --project <temporary>/socra-fixture-five-step-608d1a2e \
  --job-id five-step-001
```

Result: one file promoted into the real source tree.

```bash
npm test
```

Run from `<temporary>/socra-fixture-five-step-608d1a2e`:

```text
✔ add returns the arithmetic sum
tests 1
pass 1
fail 0
```

Final promoted source:

```js
export function add(a, b) {
  return a + b;
}
```

## Artifact Hashes

- `events.jsonl`: `5b855c6a41b8395f2657367b83d57753afce809b7fc9c6f8d21d95faa60d7976`
- `dry-run-diff.md`: `6c66aed9bc5154caa9d5242df0f073956f226826bf5e76397070ba6f8f9be1c8`
- `promotion-patch-bundle.json`: `19ca4617880619f83ee83b3642ae06151cded008768143069f78d00210ebad2d`
- `promotion-apply-receipt.json`: `6398dc8a10293d537e34419f630ba04fd6f26dc565309a25204ab3ff48a2e50d`
- Promoted `src/math.js`: `762c16d89d6c4d34a056925c95168a210e18cf5028d66c2455d4817884059874`

## Event Receipt

- `creator_output_received`: model `ornith-1.0-35b-Q6_K.gguf`, `finish_reason=stop`, `content_chars=45`, `reasoning_chars=362`
- `milestone_runner_passed`: `npm run test`, return code `0`, overlays count `1`
- `promotion_artifacts_generated`: changed files `1`
- `promotion_diff_presented`: bundle hash `19ca4617880619f83ee83b3642ae06151cded008768143069f78d00210ebad2d`
- `promotion_human_authorized`: presentation event seq `22`, same bundle hash
- `promotion_applied`: applied files `1`, real project modified `true`

## Separation Guards

Product-level combined review/approval is structurally unavailable:

```bash
python3 -m socra_harness.cli review --approve-source-promotion \
  --project <temporary>/socra-fixture-five-step-608d1a2e
```

Result: exit `2`, `unrecognized arguments: --approve-source-promotion`.

Approve-before-review was also checked on a fresh real-model fixture run:

- Fixture root: `<temporary>/socra-fixture-approve-before-review-18dacdfb`
- `fix`: passed through the real local endpoint and test gate
- `approve` before `review`: exit `2`
- Reason: `promotion_diff_presentation_required`

## Remaining External Gate

This is not the clean-VM exit test. The next receipt must come from a machine
that is not the development workstation, with a pull-able local model such as
`qwen2.5-coder:14b`.
