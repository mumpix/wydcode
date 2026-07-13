# Day.js Moment Transfer Router Calibration Preregistration v3

Status: preregistered before scoring

Date sealed: 2026-07-10

V2 is frozen and remains a negative result. At `T=0.6`, v2 achieved precision
`0.875`, recall `0.583`, and null-task spurious-fire rate `0.0`. Rule A failed
because recall was one true positive below its `0.60` floor. Two of the five
false negatives were batch-level abstentions caused by `finish_reason=length`.

## Hypothesis And Single Variable

V3 tests whether removing the batch-level output-death channel lifts recall
without increasing false fires.

Exactly one experimental variable changes:

- router scoring batch size changes from 8 genes to 1 gene per call.

Everything else is frozen from v2:

- calibration set and task text;
- calibration labels;
- 40-gene Moment pack;
- router prompt intent and exact prompt bytes;
- output schema and exact grammar bytes;
- `ornith-1.0-35b-Q6_K.gguf` at temperature 0;
- 2048-token output cap per scoring call;
- malformed/length response becomes an abstention with score `0.0`;
- no retries for failed scoring calls;
- Rule A and the mechanical `N` rule.

Per-gene scoring produces 40 calls per task and 480 calls over the frozen
12-task calibration set. The existing batch grammar accepts arrays of one and
is reused byte-for-byte.

The runner journals a request-intent record before each call and an outcome
record after it. On resume, completed calls are never repeated; a journaled call
without an outcome is conservatively scored as an abstention. Endpoint and
model identity are checked before the first scoring call.

## Frozen Inputs

| Artifact | SHA-256 |
|---|---|
| `calibration_set_v1.json` | `f697b655179e5651a5e692cd6cb6edbd0c13c17ece25655b718926ddfa80e8a7` |
| `calibration_labels_v1.json` | `b972acde58107fd216de45af1003d8090352aaaa5a5fcedf38bad415dd5c5d97` |
| `moment_gene_pack_blind_v1.json` | `d59f72c90208d18478d7e83e99b72f06a57c18b7013b767076d2c40ed359d212` |
| `router_prompt_v1.md` | `9f3d6770df0401a85525f5a0a56058c462660269a81a9acc8bdba237274fade1` |
| `router_output_schema_v1.json` | `2025f2158b8e1263a9d0b10f5144db2f96e05304586f116eadafe0d56f1fc6c1` |
| `router_score_batch_grammar_v1.gbnf` | `468cecab606374655ffd5c00b388590632df1898d5e455f47856007f36568c4f` |

These inputs remain in the v2 artifact directory. V3 outputs must be written to
`docs/stress_tests/generated/dayjs_moment_transfer_v3/`; v2 artifacts may not be
overwritten.

## Frozen Decision Rule

Rule A is unchanged:

- select the smallest threshold `T` with precision `>= 0.80`, recall `>= 0.60`
  over positive-label tasks, and null-task spurious-fire rate `<= 0.10`;
- ties resolve toward the higher threshold;
- if no threshold satisfies all three constraints, record calibration failure
  and do not run E1-E5;
- if Rule A passes, set `N` to the ceiling of the 90th percentile of
  true-positive fired-gene counts per calibration task, bounded to `[1, 4]`.

## Predictions Sealed Before Scoring

Primary prediction:

- zero `finish_reason=length` scoring deaths;
- judgment-level recall remains near `0.70`;
- at least 8 of 12 labeled relevant genes score at or above a threshold that
  also clears the precision and null-fire constraints;
- Rule A passes and authorizes a separately receipt-bearing E1-E5 v3 rerun.

Disconfirming outcomes:

- Rule A still fails because isolated scoring lowers relevance judgments: the
  35B router needs cross-gene comparison or a different model/configuration;
- Rule A still fails with zero length deaths and similar semantic misses: output
  pathology was contributory but not the binding retrieval limit;
- any null-fire or precision degradation sufficient to block Rule A: per-gene
  scoring removed output coupling but harmed selectivity.

The result is decided by Rule A, not by whether it is one gene away from a
floor. No post-hoc threshold, label, prompt, grammar, cap, or retry adjustment is
allowed. Any adjustment creates v4.

## Gate After Calibration

- Rule A passes: record `T` and `N`, then prepare and seal the E1-E5 v3 rerun
  receipt before candidate scoring.
- Rule A fails: do not run E1-E5 and do not wire fix-pattern writeback into the
  trusted retrieval path.
