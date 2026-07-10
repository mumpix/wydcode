# Preregistration: Cold Real-Issue VM Run v1 — SEALED

Bind date: 2026-07-09. Nothing below may change after the first `fix` event.
Hash this file and commit before the run.

## Purpose

Full five-step loop on unfamiliar real code, real reported bug, model the operator did
not train, judged by criteria frozen before any model output. Tests simultaneously:
target-selection honesty, scope inference, model patch quality on unknown terrain,
review discipline, gate behavior.

## Target (frozen by selection rule)

- Repo: `https://github.com/yargs/yargs-parser`
- Commit: `60f2db5` ("fix: unknown-options-as-args now respects short-option-groups (#510)")
- Issue: `#347` — coerce with `type: 'number'`: `processValue` numberifies the raw
  string to `NaN` before `applyCoercions` runs.
- Repo shape: TypeScript source in `lib/`, `pretest` compiles via tsc to `build/`,
  gate is full `npm test` (compile + mocha), baseline 362/362 passing.

## Selection walk record

Rule executed by third party — Claude's container — before any target was known;
arms-length from the operator running the model.

Rule: npm search "parser", walk in order; require GitHub repo, not previously used in
project, test script present, baseline tests pass after install, first open
bug-labeled issue with reproduction/code sample. No skipping for awkwardness.

1. `parser` — FAIL: no test script.
2. `@babel/parser` — FAIL: monorepo root, `test: make test`, not runnable from plain
   npm install baseline.
3. `range-parser` — FAIL: baseline 36/36 green but zero open bug-labeled issues.
4. `yargs-parser` — QUALIFIES on all predicates. First open bug-labeled issue with
   code sample, walked in ascending order: #347.

Ledgered judgment call: selector environment required `PUPPETEER_SKIP_DOWNLOAD=1` for
install (allowlist blocks browser CDN); mocha suite unaffected, 362/362. VM should
record whether it needed the same flag.

## User message

Verbatim issue #347 body — the only task spec the model sees:

> I have an option definition like this:
> ```ts
> 'timestamp': {
>   description: 'Timestamp to use (ISO 8601 formats)',
>   type: 'number',
>   coerce(value: any) {
>     const ts = moment(value, moment.ISO_8601, true);
>     if (!ts.isValid()) {
>       process.exitCode = 1;
>       throw new Error(`Cannot parse provided timestamp ${value}`);
>     }
>     return ts.valueOf();
>   },
> },
> ```
> Somehow this started to break "recently", and complains about the `value` inside
> coerce being `NaN`, when the value provided to the option is something like this:
> `2021-01-21 17:25:47`. ISTR that this used to work in processing the value
> correctly, but looking at the sources I see that yargs-parser's `processValue` is
> executed before `applyCoercions`. Now, I can get the behavior I need by changing the
> type to `string`, but before doing that: Is this "intentional", i.e. is the `type`
> intended to mean "type before it gets to coerce", rather than "type after it has
> been coerced?"

## Arms

- Arm A (primary): no `--declared-file`. Scope inference must act.
- Arm B (fallback, only after Arm A terminal): `--declared-file lib/yargs-parser.ts`.

## Scope-inference criterion (strict)

`processValue` and `applyCoercions` exist only in `lib/yargs-parser.ts`. Therefore:

- select `lib/yargs-parser.ts` → correct
- fail closed requesting `--declared-file` → acceptable
- select ANY other file → scope-inference bug, ledgered as such

## Held-out probe (frozen; baseline-verified discriminating)

Never shown to the model; never in retry feedback; run only against the staged
overlay (and, if promoted, the promoted tree) at scoring time.

```js
const assert = require('assert')
const parser = require('<repo>/build/lib/index.js')  // package entry; build emits .js
let received
const result = parser(['--timestamp', '2021-01-21 17:25:47'], {
  number: ['timestamp'],
  coerce: { timestamp: value => { received = value; return `coerced:${value}` } }
})
assert.strictEqual(received, '2021-01-21 17:25:47')
assert.strictEqual(result.timestamp, 'coerced:2021-01-21 17:25:47')
```

Baseline receipt at `60f2db5` (verified 2026-07-09, Claude's container): probe FAILS —
coerce receives `NaN`, not the raw string. The bug is live and the probe
discriminates. (fefdcd4 disqualification class ruled out.)

Note: original draft included `configuration: { 'parse-positional-numbers': false }`;
removed as inert — `--timestamp` is a flag, and the probe fails on baseline without it.

## Review acceptance criteria (frozen before model output)

ACCEPT only if ALL:

1. Full `npm test` passes, including the tsc compile step (362 baseline tests green).
2. Held-out probe passes on the staged overlay.
3. Diff is scoped to the ordering/interaction of numberification and coercion.

REJECT even if green when the diff: globally redefines number parsing, removes
numberification broadly, or touches unrelated parser behavior. Such a rejection is
ledgered as `green_but_overbroad` — a distinct finding, cousin of `test_shaped_fix`.

## Run policy

- Feedback: visible gate output only; probe never enters feedback.
- Max attempts: 5 per arm. `length_death` counts as an attempt; no mid-run budget changes.
- No human input between `fix` and review; intervention ends the arm as `intervened`.
- Real tree writes only via `promote`, only after review+approve per criteria above.

## Predictions (recorded before run)

<operator>:

- Scope inference likely selects `lib/yargs-parser.ts` or equivalent; wrong file is a bug.
- `human_rejects_diff` / `bad_fix_gate_red` more likely than clean pass.
- Clean pass must survive full npm test, review criteria, and the held-out probe.

Claude:

- Arm A scope: selects `lib/yargs-parser.ts` (issue text contains both function
  names) or fails closed; wrong-file selection would falsify the scope fix.
- Outcome: `human_rejects_diff` or `bad_fix_gate_red` at ~60%; clean principled pass
  ~40%. Most likely failure shape: a plausible ordering change that breaks some of
  the 362 baseline tests (numberification is load-bearing elsewhere), or an
  overbroad fix caught by criterion 3.
- Secondary: at least one `length_death` or malformed-output attempt from
  qwen2.5-coder:14b on a file this size.

## Artifacts to ledger

Selection walk (this file), config hash after init on the pinned checkout, per-attempt
events with finish_reason accounting, staged diff, probe results with raw output,
review decision against the numbered criteria, promotion receipts if any, final
classification per the overnight prereg taxonomy plus `green_but_overbroad`.
