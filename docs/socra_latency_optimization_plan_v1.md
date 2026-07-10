# Socra Latency Optimization Plan v1

Socra's latency strategy starts with the route layer: if a governed route recognizes a recurring shape, the Creator model does not need to generate the answer at all. Speculative decoding can make non-route generation faster, but route-level replay skips generation entirely.

## Ranked Levers

1. Route-level skip
   - Scope: production route replay path.
   - Measurement: compare route-hit wall time against model Creator wall time for equivalent task families.
   - Guardrail: route scope, suppression, and regression gates remain unchanged.

2. llama.cpp n-gram lookup speculation
   - Scope: experiment-only non-route generation.
   - Available server flags include `--spec-type ngram-cache`, `ngram-simple`, `ngram-map-k`, `ngram-map-k4v`, and `ngram-mod`.
   - Measurement: non-route wall-clock latency, token throughput, and acceptance-equivalent task results before/after.
   - Rule: run as an A/B diagnostic on the same task shape before enabling it for a job stream. Do not flip it on mid-run and then treat later task speed as comparable to earlier task speed.
   - Guardrail: cannot change route replay behavior, output format, streaming, or local-first counters.

3. Prefix/KV cache discipline
   - Current prompt layout: `stable_prefix_v1_system_handoff_files_task_feedback`.
   - Order: fixed system contract, handoff, declared files, task spec, retry feedback.
   - Measurement: `creator_call_ms`, `task_wall_ms`, prompt tokens, completion tokens, and reasoning chars in job events.

4. Grammar-constrained JSON
   - Scope: Creator JSON contract for multi-file tasks.
   - Goal: reduce malformed-output retries, especially on large files.
   - Measurement: `creator_output_malformed` rate and attempt count before/after a GBNF grammar.

5. iOS tiered runtime
   - Phone-native: shape lookup, MumpixDB recall, route suppression, small verification.
   - Tiered generation: larger Creator models stay on Mac, Jetson, or another local host.
   - Guardrail: do not claim Ornith 35B runs locally on iPhone.

## Event Fields

Model-backed task events now record:

- `prompt_layout`
- `creator_call_ms`
- `task_wall_ms`
- `usage`
- `content_chars`
- `reasoning_chars`
- `finish_reason`
- `output_mode`
- `review_level`

These fields let a long-running job become the benchmark harness: every task can be compared before and after latency changes without changing the correctness gates.

## Context-Window Finding

The large-context JSON diagnostic in `mumpix-admin-dashboard-stress-v1` showed a serving-window limit, not a general model-limit claim:

- The four-file server decomposition prompt was `34,980` tokens before generation, exceeding the current `32,768` token serving context.
- The narrower `server.js + artifactReaders.js` prompt fit at `28,947` tokens, but reached `finish_reason: length` at exactly `32,768` total tokens and produced malformed JSON.
- The module-sized JSON tasks passed under the same parser and output-budget configuration.

Current operating policy: use module-sized declared files for Creator tasks. If a future task genuinely needs whole-app context, test a larger serving window first instead of assuming the model cannot do the task.

Potential serving knobs to test separately:

- larger `--ctx-size` on hardware with enough memory,
- llama.cpp KV cache quantization such as `--cache-type-k q8_0 --cache-type-v q8_0`,
- prompt/context pruning before increasing model context.

## Promotion Boundary

Lookup/speculative decoding can move toward runtime only after it proves:

- lower latency on non-route tasks,
- no route behavior change,
- no regression in accepted outputs,
- JSON and streaming contracts still hold,
- local-first and hosted-fallback counters stay clean.
