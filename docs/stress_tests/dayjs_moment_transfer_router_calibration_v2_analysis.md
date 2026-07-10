# Day.js Moment Transfer Router Calibration v2 Analysis

This is a post-hoc descriptive analysis of the frozen v2 calibration result. It does not change the preregistered Rule A threshold rule, does not choose a new threshold, and does not authorize an E1-E5 rerun.

## Frozen Result

The calibration failed Rule A. No threshold satisfied all three preregistered constraints:

- precision >= 0.80
- recall >= 0.60 over positive-label tasks only
- null-task spurious-fire rate <= 0.10

At the most informative threshold, `T=0.6`, the router was precise but under-recalled:

- true positives: `7`
- false positives: `1`
- false negatives: `5`
- precision: `7/8 = 0.875`
- recall: `7/12 = 0.583`
- null spurious fire rate: `0/4 = 0.0`

The recall miss is exactly one recovered gene below the preregistered floor: with 12 labeled relevant genes, recall >= 0.60 requires at least 8 true positives.

The zero null-fire observation should be read with small-n caution. It is `0/4`, not strong evidence that the true spurious-fire rate is near zero. The positive-leaning precision and abstention observations are therefore promising but underpowered; the negative result is still decided by the frozen rule.

## False Negatives At T=0.6

The five false negatives fall into two groups.

### Output Abstention Misses

Two misses were caused by batch-level abstention after the model hit the length limit rather than by an explicit low relevance judgment.

- `CAL-P02-locale-ordinal-en-au`
  - missed gene: `moment.format.token-cache-and-long-format-expansion.v1`
  - score: `0.0`
  - model reason: `batch_abstained_length`
  - task: en-AU locale ordinal output should match Moment-compatible rules.

- `CAL-P03-da-first-week-year`
  - missed gene: `moment.week.locale-default-dow-doy.v1`
  - score: `0.0`
  - model reason: `batch_abstained_length`
  - task: Danish locale first-week-of-year settings should match Moment-compatible behavior.

Interpretation: these are scorer-output failures under the frozen prompt/runtime, not clean evidence that the model judged the genes irrelevant.

### Adjacent-But-Too-Narrow Semantic Misses

Three misses received nonzero scores but stayed below `T=0.6`. In each case, the model recognized an adjacent domain but treated the labeled gene as not directly relevant enough.

- `CAL-P01-format-unsupported-year-tokens`
  - missed gene: `moment.parse.unknown-token-literal-regex.v1`
  - score: `0.4`
  - model reason: analogous literal-handling concept, but parse rather than format.
  - interpretation: cross-surface token literal handling was visible but scoped too narrowly.

- `CAL-P04-zh-hk-format-meridiem`
  - missed gene: `moment.parse.meridiem-and-era-post-token-fixup.v1`
  - score: `0.3`
  - model reason: mentions meridiem but covers parsing fixups, not format-time meridiem string generation.
  - interpretation: the model separated parse meridiem mechanics from locale meridiem formatting instead of seeing the shared Moment-compatible behavior.

- `CAL-P07-duration-month-constant`
  - missed gene: `moment.duration.as-fixed-unit-rounding.v1`
  - score: `0.2`
  - model reason: covers rounding rules for fixed units but not the month conversion constant itself.
  - interpretation: the model recognized duration conversion adjacency but did not link month constants to downstream fixed-unit rounding behavior.

## Readout

The v2 router did not fail primarily because it was noisy. At `T=0.6`, it showed high precision and no null-task fires in a small sample, but missed too much relevant material to clear the preregistered recall floor.

The sharper result is: Ornith-as-router produced precision-with-abstention under the frozen calibration, but did not recover enough relevant genes. A follow-up v3, if run, should be preregistered as an exploratory successor motivated by this distribution shape, not as a continuation of v2.
