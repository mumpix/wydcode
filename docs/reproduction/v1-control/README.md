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

## Report Classes

Every live run must self-classify its provenance. The scientific verdict and
the provenance class are separate fields:

- `self_run`: the package author or an affiliated operator controls the run,
  including an agent using that operator's hardware, account, or API key. This
  is useful self-replication and cannot earn the independent-reproduction rung.
- `platform_attested`: a third-party CI or attested-compute platform publishes
  the execution logs and hashes, but no unaffiliated principal stakes an
  authenticated identity on the result. This is stronger chronology and
  execution evidence than a self-run, but it does not earn the rung.
- `independent`: an unaffiliated principal chooses to run or authorize the
  package and takes responsibility for the published report. An agent may be
  that principal's tooling. The report remains identity-asserted until it is
  separately signed or otherwise bound to an authenticated principal.

The runner records the selected class but cannot prove independence. A passing
`independent` report becomes milestone-eligible only after its principal binding
is verified outside this package.

An agent operated by the package author is still `self_run`, regardless of how
fresh its context is. A cold agent can audit whether these instructions are
self-contained; that is an epistemic-stranger usability audit, not reproduction
evidence and not an independent principal. If an unaffiliated person uses an
agent on their own authority and binds their identity to the result, the person
is the principal and the agent is only their tooling.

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
the hash before serving them. The frozen file is published at:

```text
https://huggingface.co/deepreinforce-ai/Ornith-1.0-35B-GGUF/resolve/main/ornith-1.0-35b-Q6_K.gguf
```

The file is approximately 28.5 GB. The original run used Apple Silicon with
48 GB unified memory; that is descriptive hardware context, not a requirement
for a canonical-level reproduction. Budget at least 35 GB of free storage for
the model, runtime, and report artifacts. Python 3.9 or newer is required.

Build `llama-server` with CMake and a C/C++ toolchain at the pinned upstream
revision corresponding to the archived V1 server fingerprint:

```bash
git clone https://github.com/ggml-org/llama.cpp.git
cd llama.cpp
git checkout 45cac7ca703fb9085eae62b9121fca01d20177f6
cmake -B build
cmake --build build --config Release --target llama-server
```

Then launch a single local slot in one terminal:

```bash
./build/bin/llama-server \
  --model /absolute/path/to/ornith-1.0-35b-Q6_K.gguf \
  --alias ornith-1.0-35b-Q6_K.gguf \
  --host 127.0.0.1 \
  --port 8080 \
  --ctx-size 8192 \
  --parallel 1 \
  --jinja
```

The runner accepts a different `llama-server` build because cross-hardware
canonical reproduction is the required layer. It hashes both supplied files and
checks the endpoint's served alias. The OpenAI-compatible API does not attest
that the endpoint process loaded those exact paths; independent or
platform-attested reports must publish their launch log alongside `report.json`.

The canonical public package path is:

```text
https://github.com/mumpix/wydcode/tree/main/docs/reproduction/v1-control
```

A detached copy's internal manifest proves consistency, not origin. Authenticate
it by comparing the full manifest SHA-256 with the digest published by a named
repository commit or release before running it.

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
run from a fresh output path that does not already contain files:

```bash
python3 run_reproduction.py run \
  --endpoint http://127.0.0.1:8080/v1 \
  --model-file /path/to/ornith-1.0-35b-Q6_K.gguf \
  --runtime-file /path/to/llama-server \
  --output-dir ./external-v1-result \
  --report-class independent \
  --replicator-label your-public-label \
  --hardware-label your-hardware-description \
  --identity-evidence-uri https://example.org/your-signed-report \
  --identity-evidence-sha256 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
```

For `platform_attested`, replace the report class and provide an absolute HTTPS
`--attestation-uri` pointing to the public CI, transparency, or TEE record plus
`--attestation-sha256` binding the cited evidence bytes. Identity evidence, when
supplied, likewise requires an absolute HTTPS URI and `--identity-evidence-sha256`.
The runner validates syntax and binding fields; it does not fetch or authenticate
the cited evidence. A self-run needs neither pair.

The runner verifies the package, requires a new or empty output directory,
hashes the full model and runtime files, checks the served model identity, sends
the 30 frozen payloads sequentially, archives every successfully parsed raw JSON
response, and writes `external-v1-result/report.json`. A transport failure or
invalid response envelope may leave no response body for that cell.

Required success:

```text
v1_control_replicated_canonical
```

`v1_control_not_replicated_canonical` is a completed negative replication.
`infrastructure_unavailable` means the required comparison was not completed.
Neither outcome may be rewritten as the other.

Validate the generated report before publication:

```bash
python3 run_reproduction.py verify-report \
  --report ./external-v1-result/report.json \
  --responses-dir ./external-v1-result/responses
```

The runner applies structural and cross-field checks before its atomic write.
The explicit command additionally recomputes every cell, metric, family result,
and verdict from the 30 archived response envelopes. It therefore detects both
later report tampering and a summary that is not bound to the published evidence.

Errors before report generation, such as a missing model file, wrong model hash,
nonlocal endpoint, nonempty output directory, or incomplete provenance fields,
exit with code `2` and do not create experimental evidence.

## Publish a Result

Publish these items together:

- `report.json`;
- the package manifest SHA-256;
- the public `wydcode` repository commit containing this package;
- the runtime binary SHA-256 and hardware description; and
- the exact server launch log; and
- the complete archived response directory.

Without the response directory, recipients can authenticate a signed assertion
but cannot independently reconstruct the report's scientific verdict.

The `replicator_label` is an asserted label. It does not authenticate identity
unless the resulting report is separately signed through an authenticated key.
The report's `independent_reproduction_milestone` field therefore never treats
the self-selected provenance class alone as proof of independence.

## Source-Archive Self-Check

Maintainers can verify that the package reconstructs the checked-in V1 result:

```bash
python3 run_reproduction.py score \
  --responses-dir ../../preregistrations/generated/rlp_research_brp_acquisition_v1/run-v2/acquisition \
  --report /tmp/v1-source-archive-self-check.json \
  --scope source_archive_self_check
```

That command must not be represented as independent reproduction evidence.
It requires the full source repository; it is intentionally unavailable from a
detached five-file package.
