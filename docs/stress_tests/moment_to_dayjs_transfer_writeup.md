# What We Learned From Moment-to-Day.js Transfer

Socra's route-memory hypothesis was simple: if a local agent has seen a behavioral fix before, it should be able to reuse that recurrence on a related repository without asking a hosted model or stuffing the whole history into a prompt.

The Day.js stress tests did not prove that full claim. They proved a narrower and more useful one:

> Recurrence-based, validation-gated memory is the part that has earned trust. Cold retrieval and cold self-governance have not earned trust yet at this local-model class.

That is not a failed launch story. It is the boundary line.

## Method

The experiment chain used Day.js bug-fix tasks as a real-repo exam and Moment-derived behavioral genes as the transfer source.

The chain had three locked stages:

1. **Day.js exam**: measure what the local model could fix from task context alone.
2. **Transfer v1**: inject a blind Moment gene pack with lexical/category routing.
3. **Transfer v2 calibration**: before any E1-E5 rerun, calibrate an Ornith relevance router with null tasks and a preregistered threshold rule.

The important discipline was that bad outcomes were not patched mid-run. Hidden feedback stayed off where preregistered. Batch deaths counted as abstentions where preregistered. When v2 calibration failed, E1-E5 did not rerun.

## Result 1: Locality Was The First Boundary

The base Day.js exam produced three clean primary passes and two primary failures:

| Exam | Primary result | Interpretation |
| --- | --- | --- |
| E1 | clean pass | Local read-path initialization fix was solvable. |
| E2 | failed from spec | Cross-instance identity marker behavior did not transfer from task text alone. |
| E3 | clean pass | Locale nested merge/update behavior was solvable. |
| E4 | clean pass | Duration calendar arithmetic was solvable after visible feedback. |
| E5 | failed from spec | CustomParseFormat quarter/week parsing remained partial and regressed an existing parse case. |

That board put the first boundary at knowledge locality. The local model could solve several repo-local bugs, but the failures were exactly the sort of cross-file or cross-library behavior that route memory was supposed to help.

One separate systems finding appeared here: E4 attempt 1 used the entire generation budget on reasoning and produced no code (`finish_reason=length`, no content). Attempt 2 passed with visible feedback. That made output-budget failure a distinct class from wrong-code failure.

## Result 2: Cold Top-K Injection Harmed The System

Transfer v1 used a blind Moment gene pack with lexical/category routing. It failed the preregistered transfer claim.

| Candidate | Prediction | Result | Route fires | Verdict |
| --- | --- | --- | ---: | --- |
| E1 | hold clean | clean pass | 6 | Pass, but router did not stay quiet. |
| E2 | flip to full pass | unchanged fail | 6 | Identity genes did not fire. |
| E3 | hold clean | clean pass | 6 | Pass, but router did not stay quiet. |
| E4 | hold clean | regressed | 6 | No-regression arm failed. |
| E5 | partial improvement | unchanged partial/fail | 6 | Relevant genes fired but did not fix week parsing. |

The negative result was precise:

- the router did not retrieve the necessary identity genes for E2;
- it fired six genes on every task, including already-solvable tasks;
- duration-route noise regressed E4, which had passed without routes;
- even relevant week/parse genes were insufficient for E5's target-specific parser-table semantics.

So "more memory in the prompt" was not the answer. Ungoverned cold retrieval added cost and could make a passing fix worse.

## Result 3: Governed Routing Failed The Frozen Gate

Transfer v2 did not run E1-E5. It stopped at calibration, because the preregistered gate failed.

Rule A required all three:

- precision >= 0.80;
- recall >= 0.60 over positive-label tasks only;
- null-task spurious-fire rate <= 0.10.

No threshold satisfied all three. The most informative row was `T=0.6`:

| Metric | Count | Rate |
| --- | ---: | ---: |
| True positives | 7 | n/a |
| False positives | 1 | n/a |
| False negatives | 5 | n/a |
| Precision | 7/8 | 0.875 |
| Recall | 7/12 | 0.583 |
| Null spurious fires | 0/4 | 0.0 |

The recall miss was exactly one recovered gene below the preregistered floor. With 12 labeled relevant genes, recall >= 0.60 required at least 8 true positives; the router recovered 7.

The zero null-fire observation is also small-n. It is `0/4`, not proof that the true spurious-fire rate is reliably near zero. The honest read is asymmetric: the negative result is decided by the frozen rule, while the precision and abstention signals are promising but underpowered.

## The More Specific Router Finding

The v2 router did not primarily fail because it was noisy. It failed because recall was too low under the production rule.

The false-negative decomposition matters:

| False-negative type | Count | Meaning |
| --- | ---: | --- |
| Batch output death | 2 | The model hit `finish_reason=length`; the genes were never successfully judged. |
| Adjacent-but-too-narrow judgment | 3 | The model recognized nearby behavior but scored the labeled gene below threshold. |

Those two batch deaths consumed the entire one-gene margin. Of the 10 relevant genes that were actually scored, the router fired on 7: judgment-level recall was `7/10 = 0.70`, above the preregistered floor.

That does not rescue v2. The preregistered rule correctly counted batch death as abstention, because a production router that dies is a router that misses. But it changes the headline:

> Under the frozen rule, governed routing failed. Post-hoc decomposition shows the miss was driven by output-budget fragility plus a smaller residual of semantic narrowness, not broad relevance noise.

The three semantic misses were also informative:

- format unsupported year tokens: the router saw literal-token handling but separated parse behavior from format behavior;
- zh-HK meridiem formatting: the router saw meridiem but separated parse fixups from locale meridiem formatting;
- duration month constants: the router saw duration conversion adjacency but did not connect month constants to downstream fixed-unit rounding.

Those are real recognition-breadth misses. They are the residual boundary after the mechanical failure mode is removed.

## The Systemic Villain: Structured Emission Fragility

The same failure class appeared three times:

1. The large-context JSON diagnostic fit a narrower `28,947` token prompt, then hit `finish_reason=length` at exactly `32,768` total tokens and produced malformed JSON.
2. Day.js E4 attempt 1 spent the generation budget on reasoning, stopped at length, and produced no code.
3. Router calibration v2 had two relevant-gene false negatives caused by `batch_abstained_length`.

This is no longer an incidental bug. It is the central local-model systems finding from the chain:

> At the tested 35B/Q6 local-model configuration, the binding constraint was not only reasoning quality or retrieval judgment. It was reliable termination of structured output within budget.

That matters for product design. Socra v1 should not hide this class inside generic "model got it wrong" language. It should record `finish_reason=length`, content size, reasoning size, parser repair, and malformed-output paths as first-class events. It should classify output-budget failures separately from bad fixes, and it should prefer module-sized tasks and anchored edits over giant structured emissions.

## What This Says About Memory

The result chain is coherent:

- The base exam showed where local context was enough and where cross-repo behavioral knowledge was missing.
- Top-k route injection failed and caused a regression.
- Governed routing showed precision-with-abstention signals, but failed the frozen recall gate because two relevant genes died in structured output and three were scored too narrowly.

The demonstrated memory claim is therefore not "cold routes solve transfer." They did not.

The demonstrated claim is:

> Memory should enter the system as recurrence with validation and provenance, not as cold prompt stuffing. A route is not trusted because a model thinks it is relevant; it is trusted after it has recurred, been scoped, been replayed, and passed gates without regressions.

That is where Mumpix-style temporal/audit memory fits. It is not magic context. It is a ledger of what changed, why, when it helped, and when it should stay silent.

## What A v3 Would Test

A v3 is legitimate only as a new preregistered follow-up motivated by this distribution shape.

The cleanest next variable is batch size:

- freeze the same calibration set, labels, prompt intent, model, and Rule A;
- replace batch size 8 with per-gene scoring calls, or batches of 2-3;
- keep malformed or length-stopped calls as abstentions;
- predict explicitly whether removing the length-death channel lifts recall without increasing null fires.

If judgment-level recall holds near `0.70` with zero dead batches, Rule A may pass and an E1-E5 rerun would unlock. If recall drops without cross-gene contrast, that is a new finding: the model may need comparative relevance context rather than absolute per-gene judgment.

Either outcome is useful. Neither changes v2.

## Launch Claim

The launch claim should be narrow and strong:

> Socra is not a claim that local agents are magically smart. It is a way to make their work auditable, replayable, and gated. In our Moment-to-Day.js transfer chain, cold memory retrieval failed under preregistered tests. The trustworthy path was not bigger prompt injection; it was disciplined recurrence, provenance, output-contract accounting, and validation before promotion.

That is the story worth shipping.
