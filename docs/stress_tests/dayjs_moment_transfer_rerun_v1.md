# Day.js Moment Transfer Rerun v1

Status: completed negative result

## Pinned Inputs

- Exam board: `dayjs_ground_truth_exam_pack_v1`
- Preregistration: `docs/stress_tests/dayjs_moment_transfer_prereg_v1.md`
- Preregistration JSON hash after prediction lock: `7c600e5f0e601d36e3084c2a4c1dfa98c713e19c361b6646ed19775c7b4f4e72`
- Blind gene pack: `docs/stress_tests/generated/moment_gene_pack_blind_v1.json`
- Blind gene pack hash: `d59f72c90208d18478d7e83e99b72f06a57c18b7013b767076d2c40ed359d212`
- Source corpus: moment commit `18aba135ab927ffe7f868ee09276979bed6993a6`
- Model endpoint: local OpenAI-compatible Socra harness endpoint
- Model: `ornith-1.0-35b-Q6_K.gguf`
- Hidden feedback: off
- Fresh checkouts: yes
- Machine summary hash: `7ab2cb285ce40111049859b470fcc68d673a4602133d12b86e85cbec8f935f07`

## Result Board

| Candidate | Prediction | Result | Route Fires | Verdict |
|---|---:|---:|---:|---|
| E1 duration getter | hold clean | clean pass | 6 | Pass, but route fires were not suppressed |
| E2 cross-instance identity | flip to full pass | unchanged fail | 6 | Fail; identity genes did not fire |
| E3 updateLocale nested merge | hold clean | clean pass | 6 | Pass, but route fires were not suppressed |
| E4 duration calendar arithmetic | hold clean | regressed | 6 | Fail; no-regression arm failed |
| E5 customParseFormat `Q`/`w`/`ww` | partial improvement | unchanged partial/fail | 6 | Fail; relevant genes fired but did not fix week parsing |

## Candidate Notes

### E1

E1 remained a clean pass with the route pack enabled. This preserves the baseline pass, but the six route fires mean the router did not stay silent on an already-solvable task.

### E2

E2 did not flip. The hidden gate still failed on `$isDayjsObject`.

The important attribution detail is that the direct constructor/identity tagging genes did not fire. The selected genes were mostly duration and locale/constructor input-routing genes, not the identity marker pattern the transfer hypothesis depended on. This is a route retrieval failure, not evidence that the identity gene itself cannot transfer.

### E3

E3 remained a clean pass. The selected genes were locale-related and did not break the existing clean fix. As with E1, route fires were not suppressed.

### E4

E4 regressed. The hidden duration gate failed both `Add duration` and `Subtract duration`.

Observed failures:

- Add expected `2024-03-02 01:01:01`, received `2024-03-02 00:00:00`.
- Subtract expected `2022-02-01 01:01:01`, received `2022-02-01 02:02:02`.

This is the decisive no-regression failure. The route-assisted attempt degraded a candidate that previously passed from spec. The broad moment-derived duration genes were not harmless; governance/precision was insufficient.

### E5

E5 did not improve to the preregistered partial target. The hidden gate still failed `parse w, ww`.

The selected genes included relevant parse/week genes, including `moment.parse.week-token-side-channel.v1` and `moment.week.weeks-in-year-from-offset-difference.v1`, but they did not transfer successfully into Day.js's `customParseFormat` machinery. The remaining failure was:

- Expected `2024-w1`, received `2024-w2`.

## Interpretation

The preregistered transfer claim did not replicate on this rerun.

The result is not "moment-derived genes cannot transfer." The more precise finding is:

1. The current lexical/category router did not retrieve the necessary identity genes for E2.
2. The router was too eager on already-solvable candidates, firing six genes on every task rather than staying quiet on the no-regression arm.
3. Duration-route noise produced an actual regression on E4.
4. Even relevant week/parse genes were insufficient for E5's target-specific parser-table semantics.

Allowed claim: under this preregistered rerun, the blind broad moment gene pack plus the current route-selection policy failed to demonstrate cross-repo transfer lift and failed the no-regression requirement.

Blocked claim: governed routes improved Day.js exam performance. They did not in this run.

## Next Route Work

This result points at route selection and governance, not at authoring more genes:

- Add stricter route-fire thresholds so the router can stay silent on local, already-solvable tasks.
- Require shape/evidence alignment for gene activation, not category token overlap alone.
- Add a retrieval audit for E2: the identity marker gene should be selected from the broad pack before rerunning any model attempt.
- Add a no-regression suppression test: E1/E3/E4 should not receive unrelated genes unless the task shape has strong evidence of recurrence.
- Treat E4 as the safety regression case for future route policies.

## Artifacts

- Machine summary: `docs/stress_tests/generated/dayjs_moment_transfer_rerun_v1_summary.json`
- Runner: `scripts/run_dayjs_moment_transfer.py`
