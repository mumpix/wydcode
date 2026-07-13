# Day.js Moment Transfer Router Calibration Result v3

Status: **COMPLETE - RULE A FAILED - E1-E5 NOT AUTHORIZED**

Date: 2026-07-10

V3 completed all 480 preregistered per-gene calls with the frozen
`ornith-1.0-35b-Q6_K.gguf` model. The runner resumed after a battery interruption
without repeating completed calls; call 82 was conservatively recorded as the
preregistered interrupted abstention.

## Frozen Verdict

No threshold satisfies Rule A. At the most informative quiet threshold,
`T=0.8`:

| Measure | Count / value |
|---|---:|
| True positives | 6 |
| False positives | 3 |
| False negatives | 6 |
| Precision | 0.667 |
| Recall | 0.500 |
| Null spurious fires | 0/4 |

The frozen requirements were precision `>=0.80`, recall `>=0.60`, and null
spurious-fire rate `<=0.10`. V3 therefore fails, sets no `T` or `N`, and does
not authorize E1-E5.

## Output And Judgment Decomposition

Per-gene scoring reduced the blast radius of an output death, but did not
eliminate output failures:

- 471/480 outcomes were valid;
- 5/480 ended with `finish_reason=length`;
- 3/480 failed the reason contract;
- 1/480 was the battery-interrupted call;
- 2 of the 12 labeled relevant genes were length deaths.

At `T=0.8`, the model scored 6 of the 10 actually judged relevant genes above
threshold, for judgment-only recall `0.60`. Precision remained `6/9 = 0.667`.

A post-hoc sensitivity check, explicitly not a replacement for the frozen
verdict, gives both relevant length deaths the best possible outcome. That would
produce 8 TP, 3 FP, precision `0.727`, recall `0.667`, and zero null fires at
`T=0.8`: still a Rule A failure. Mechanical output failures remained, but they
cannot rescue the result; selectivity is independently below the trust floor.

## Two-Run Boundary

V2 and v3 both fail the same preregistered gate under different scoring shapes:

- v2 batch scoring at `T=0.6`: precision `0.875`, recall `0.583`, null fires
  `0/4`;
- v3 per-gene scoring at `T=0.8`: precision `0.667`, recall `0.500`, null fires
  `0/4`.

The supported conclusion is narrow: cold self-governed relevance scoring with
Ornith-35B cannot reliably separate relevant from irrelevant genes at this
frozen task granularity and gene population. This is a measured capability
boundary for this model and protocol, not a claim about every model or about
trace-keyed recurrence retrieval.

## Consequences

- Do not run E1-E5 v3.
- Do not seal or run the model-scored within-repository writeback v1 draft.
- Any model-size sweep is a new preregistration with one frozen model variable.
- Any recurrence-keyed writeback path is a new preregistration whose retrieval
  mechanism is trace matching, not cold model-scored relevance.

## Artifact Hashes

| Artifact | SHA-256 |
|---|---|
| Ledger | `6a00c61802afb5e19ffd2569d550b1737551ff7b32078edd4448b1b770f289e7` |
| Distribution file | `6ff17be3a50629f5d07648d92d7f3a7b8076f4684ece1a6cdf406a367aece09f` |
| Threshold file | `6c9d83aaec33b5a6cb5833ed49441568a7891645cbe0ed894bec2cbaeba40141` |
| Model | `b3da60c3643af02e7979eb47267c3046dc3f6e3a5c88b6790db12208c051116c` |

The machine-readable receipt is
`generated/dayjs_moment_transfer_v3/calibration_result_v1.json`.
