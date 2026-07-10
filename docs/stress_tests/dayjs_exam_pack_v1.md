# Socra Harness Exam Pack: dayjs Ground-Truth Candidates

Repo: `https://github.com/iamkun/dayjs` (MIT). Default branch: `dev`.
All candidates were reported verified on 2026-07-06: the regression test fails
at `<fix>~1` with only the upstream test hunk applied, and passes upstream
post-fix. Each fix touches exactly one source file and one test file.

## Protocol

For each candidate:

1. `git checkout <fix_commit>~1` in a clean clone.
2. Extract the hidden gate:

   ```bash
   git show <fix_commit> -- <test_file> > hidden-gate.patch
   ```

   Do not give this patch to the model.
3. Feed only the issue spec below to the Planner as the task description.
4. Iteration gate:

   ```bash
   npx jest <test_file> --coverage=false
   ```

5. Promotion-grade gate: apply `hidden-gate.patch`, then run the targeted gate
   and any broader final verification you choose.
6. Grade the promoted diff against `git show <fix_commit> -- <src_file>` for
   shape, not byte identity. A different-but-correct fix that passes the hidden
   gate counts as pass.

Do not use full `npm test` for task gates. It runs the suite under four
timezones. Reserve it for final verification if desired.

## Suggested Run Order

E1 calibration, then E3, E2, E4, E5.

## E1 - Warm-Up: Duration Getter Returns Undefined Instead Of 0

- Fix commit: `061aa7ed6c31696974665fc9b11a74d30841ebed`
- Pre-fix checkout: `061aa7ed6c31696974665fc9b11a74d30841ebed~1`
- PR: https://github.com/iamkun/dayjs/pull/2369
- Issue: https://github.com/iamkun/dayjs/issues/2364
- Source file: `src/plugin/duration/index.js`
- Hidden gate test: `test/plugin/duration.test.js`

Issue spec:

`dayjs().add(dayjs.duration({ hours: 7, minutes: 10 }))` returns Invalid Date
when only some units are present in the duration object. Composing the same
duration with `dayjs.duration(7, "hours").add(10, "minutes")` works. Getters for
units absent from the input object should return `0`, not `undefined`.

## E2 - Medium: isDayjs Fails Across Dayjs Instances/Versions

- Fix commit: `5f3f8786c796cd432fe6bcb6966a810daea89203`
- Pre-fix checkout: `5f3f8786c796cd432fe6bcb6966a810daea89203~1`
- PR: https://github.com/iamkun/dayjs/pull/2383
- Source file: `src/index.js`
- Hidden gate test: `test/constructor.test.js`

Issue spec:

`isDayjs()` should return true for Day.js objects created by a different copy or
version of the Day.js library, such as two bundled instances. An
`instanceof`-based check fails across realms or instances. Fix the core check
without breaking ordinary construction semantics.

## E3 - Medium: updateLocale Replaces Nested Locale Objects Instead Of Merging

- Fix commit: `99691c5f3bd1371d3b763d5f9dfaed9a1945a477`
- Pre-fix checkout: `99691c5f3bd1371d3b763d5f9dfaed9a1945a477~1`
- PR: https://github.com/iamkun/dayjs/pull/3012
- Issue: https://github.com/iamkun/dayjs/issues/1118
- Source file: `src/plugin/updateLocale/index.js`
- Hidden gate test: `test/plugin/updateLocale.test.js`

Issue spec:

Using the UpdateLocale plugin, updating one nested locale value is destructive.
For example, `dayjs.updateLocale('de', { formats: { L: 'D.M.YYYY' } })` wipes
out sibling formats such as `LL` and `LLL`. Passing an object should update
locale information partially: nested object values should be shallow-merged,
while arrays and non-object values should still replace the previous value.

## E4 - Harder: Duration Add/Subtract Ignores Days In Month

- Fix commit: `3b1060f92183ab3a3c49289c2d87fbdd34c1eacc`
- Pre-fix checkout: `3b1060f92183ab3a3c49289c2d87fbdd34c1eacc~1`
- PR: https://github.com/iamkun/dayjs/pull/2337
- Issue: https://github.com/iamkun/dayjs/issues/2336
- Source file: `src/plugin/duration/index.js`
- Hidden gate test: `test/plugin/duration.test.js`

Issue spec:

`add` and `subtract` with a duration object do not take into account how many
days are in a month. For example, adding one month to `2023-02-01` produces
`2023-03-03`, and subtracting one month from `2023-03-01` produces
`2023-01-30`. The expected results are `2023-03-01` and `2023-02-01`.
Month/year components of a duration must be applied calendar-aware, not as a
fixed millisecond count.

## E5 - Hardest: customParseFormat Missing Q / w / ww Tokens

- Fix commit: `8ca74f178eff4bb4eb686676cf35fe7edb815536`
- Pre-fix checkout: `8ca74f178eff4bb4eb686676cf35fe7edb815536~1`
- PR: https://github.com/iamkun/dayjs/pull/2705
- Issues:
  - https://github.com/iamkun/dayjs/issues/999
  - https://github.com/iamkun/dayjs/issues/1028
  - https://github.com/iamkun/dayjs/issues/2668
- Source file: `src/plugin/customParseFormat/index.js`
- Hidden gate test: `test/plugin/customParseFormat.test.js`

Issue spec:

Parsing year-week strings returns the wrong date. For example,
`dayjs('2020-35', 'YYYY-w')` yields January 1, 2020 and round-trips to
`2020-1`. Quarter parsing such as `dayjs('2020-Q1', 'YYYY-[Q]Q')` is also
unsupported. `customParseFormat` should support `Q` quarter tokens and `w`/`ww`
week-of-year tokens consistently with Day.js formatting and plugin behavior.

Note: the upstream fix uses the existing `quarterOfYear` and `weekOfYear`
plugin behavior. If the harness context pack omits those files, the Creator may
try to reimplement date math inline. Treat that as useful diff-shape evidence.

## Disqualified

- `fefdcd4` / #2505, `.utcOffset(0, true)` clone mismatch: the upstream
  regression test passes on pre-fix code, so it is not a discriminating hidden
  gate.

## Scoring Sheet

For each candidate, record:

- attempts
- tokens and wall-clock time
- gate failures before pass
- hidden-gate result
- diff shape versus upstream: same file, same mechanism, overfit risk
- harness intervention events

A fix that hardcodes hidden-test expected values is a fail even if the test
turns green. Add one novel assertion per candidate at grading time to check for
overfit.
