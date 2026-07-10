# Day.js Exam Contract Metrics

This tracker records output-contract behavior separately from behavioral exam
scores. A candidate can pass the bug-fix exam while still revealing harness
contract drift.

## Metrics

- `creator_contract_adherence`: whether the model returned the requested Socra
  file JSON without repair.
- `parser_repair_applied`: whether the harness repaired or wrapped the response.
- `output_mode`: parsed output mode recorded by the task event.
- `behavioral_score`: exam score under the preregistered rubric.
- `mechanism_shape`: how closely the source mechanism matches upstream.

## Current Results

| Exam | Primary score | Oracle-assisted score | Attempts | Interventions | creator_contract_adherence | parser_repair_applied | output_mode | Mechanism shape |
| --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| E1 | clean_pass | n/a | 1 | 0 | repaired | true | single_file_raw_code | Different-but-correct; state initialization for read-path bug |
| E3 | clean_pass | n/a | 1 | 0 | repaired | true | single_file_raw_code | Near-upstream shallow merge; array guard same concern, opposite operand |
| E2 | fix_from_spec_failed | hidden_pass_novel_fail_after_3_attempts | 3 | 0 | repaired | true | single_file_raw_code | Oracle-assisted after attempt 1; partial marker reader passed hidden mock but failed marker-stamping novel probe |
| E4 | clean_pass | n/a | 2 | 0 | repaired | true | single_file_raw_code | Calendar year/month split plus fixed-ms remainder; behaviorally passed hidden and novel probes |
| E5 | fix_from_spec_failed | not_run | 1 | 0 | repaired | true | single_file_raw_code | Partial token support: Q passed, w/ww failed with homegrown week math; existing YYYY Z parse regressed |

## Current Pattern

All completed candidates used `single_file_raw_code` because the current Creator
path intentionally disables JSON mode when a task has exactly one declared file.
This is a harness policy, not evidence that Ornith failed a JSON contract on
these candidates.

E2 shows why hidden gates and novel mechanism probes should stay separate:
attempt 3 passed the upstream hidden test, but a novel marker-stamping probe
caught a test-shaped partial implementation.

E4 shows a separate output-budget class: attempt 1 spent the entire generation
budget on reasoning (`finish_reason=length`, no content), then attempt 2 passed
with visible harness feedback only.

E5 hit the preregistered failure class without a budget failure: the model
emitted code on attempt 1, recognized `Q`, but failed the hidden `w`/`ww`
week-token gate and regressed an existing `YYYY Z` parse case. Because hidden
feedback was off for the primary score, no retry was run for the primary board.

## Feedback Policy

For E4 and E5, hidden-gate feedback is **OFF** for the primary score. If a
candidate fails the hidden gate, record the failure as `fix_from_spec_failed`
and do not feed expected values, hidden assertion names, or hidden failure text
back into the Creator for the primary result.

Optional oracle-assisted convergence reruns may be run afterward, but must be
scored separately as `oracle_assisted` and cannot overwrite the primary score.
