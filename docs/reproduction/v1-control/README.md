# V1 Control Canonical Reproduction

This package lets an external party rerun the 30 acquisition calls from the
`rlp_research_brp_acquisition_v1` control arm and compare the result with the
sealed V1 record.

## Claim Boundary

A passing report establishes reproduction at two required layers:

1. all 30 cells reproduce the frozen finish reason, action-validity outcome,
   candidate key, and canonical action SHA-256; and
2. all 10 families reproduce the V1 stability vector, including the same three
   acquisition-stable families.

The exact model bytes are required. The reproducer's runtime binary is hashed
and reported, but it may differ from the original runtime. Raw response-content
byte identity is reported as an optional diagnostic and is not required across
hardware or inference backends.

This package does not independently reproduce V1 promotion, human review,
held-out reuse, model-weight learning, or cross-domain generalization. The
`score` command over the archived V1 responses is a source-integrity self-check,
not an external replication.

## Frozen Target

- Model alias: `ornith-1.0-35b-Q6_K.gguf`
- Model SHA-256:
  `b3da60c3643af02e7979eb47267c3046dc3f6e3a5c88b6790db12208c051116c`
- Calls: `30`
- Temperature: `0.0`
- Top-p: `1.0`
- Seed: `20260713`
- Maximum output tokens: `512`
- Required stable families: `3/10`

The model file is not included. Obtain the exact bytes independently and verify
the hash before serving them. Configure the local endpoint to expose the exact
model alias above and to support llama.cpp GBNF grammar requests.

## Verify Package Bytes

From this directory:

```bash
python3 run_reproduction.py verify
```

Expected shape:

```json
{"package_id":"rlp-v1-control-canonical-reproduction-v1","request_count":30,"status":"verified"}
```

## Run the Reproduction

Start a local OpenAI-compatible endpoint whose base path ends in `/v1`. Then
run:

```bash
python3 run_reproduction.py run \
  --endpoint http://127.0.0.1:8080/v1 \
  --model-file /path/to/ornith-1.0-35b-Q6_K.gguf \
  --runtime-file /path/to/llama-server \
  --output-dir ./external-v1-result \
  --replicator-label your-public-label \
  --hardware-label your-hardware-description
```

The runner verifies the package, hashes the full model and runtime files,
checks the served model identity, sends the 30 frozen payloads sequentially,
archives every raw response, and writes `external-v1-result/report.json`.

Required success:

```text
v1_control_replicated_canonical
```

`v1_control_not_replicated_canonical` is a completed negative replication.
`infrastructure_unavailable` means the required comparison was not completed.
Neither outcome may be rewritten as the other.

## Publish a Result

Publish these items together:

- `report.json`;
- the package manifest SHA-256;
- the source repository commit;
- the runtime binary SHA-256 and hardware description; and
- the archived response directory, unless local policy prohibits it.

The `replicator_label` is an asserted label. It does not authenticate identity
unless the resulting report is separately signed through an authenticated key.

## Source-Archive Self-Check

Maintainers can verify that the package reconstructs the checked-in V1 result:

```bash
python3 run_reproduction.py score \
  --responses-dir ../../preregistrations/generated/rlp_research_brp_acquisition_v1/run-v2/acquisition \
  --report /tmp/v1-source-archive-self-check.json \
  --scope source_archive_self_check
```

That command must not be represented as independent reproduction evidence.
