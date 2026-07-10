# Harness Event-Log Route Mining Preregistration v1

## Purpose

Test whether a completed durable Socra job can teach the next job to avoid
known failure shapes. The dashboard stress run is not just a product build; it
is the first structured corpus of Creator failures, replans, reviewer catches,
retry-feedback repairs, and promotion gates.

## Hypothesis

Frontier models should be used as failure analysts and Planners, not as the
routine Creator for every task. A frontier pass over a completed `events.jsonl`
should extract reusable route candidates from the log:

- task-shape rules, such as when multi-file JSON responses should be split
- model-serving envelopes, such as context/output ceilings and truncation signs
- reviewer/regression surfaces that should become mechanical checks
- retry-feedback patterns that reliably convert a failure into a pass
- promotion/policy gates that should be hard preconditions

Those candidates should reduce retries, wall-clock, parser failures, and manual
interventions on a later comparable job without weakening gates.

## Source Run

- Project: `<workspace>/mumpixDB/mumpix frontend`
- Job id: `mumpix-admin-dashboard-stress-v1`
- Corpus source: `.socra/jobs/mumpix-admin-dashboard-stress-v1/events.jsonl`
- Minimum source state before mining: dashboard run completed or explicitly
  stopped with a final status event.

## Division Of Labor

- Frontier model: one-time Planner/failure analyst over the completed event log.
- Local model: routine Creator turns in the next job.
- Harness: route enforcement, replay, review gates, retry scheduling, and
  promotion policy.
- Human: final promotion review and interpretation of claims.

This experiment may not claim that the local model alone discovered the routes
if a frontier model mined the log.

## Mining Output

The mining pass should produce a machine-readable route candidate pack with:

- `route_id`
- `source_event_ranges`
- `failure_signature`
- `recognition_rule`
- `recommended_action`
- `gate_or_suppression_rule`
- `expected_metric_effect`
- `risk_level`
- `requires_human_review`

Allowed recommended actions include:

- split a task into single-file or smaller module tasks
- switch output mode or grammar
- add a reviewer check
- add a retry-feedback template
- block promotion until a named precondition exists

Disallowed recommended actions:

- silently loosen reviewer or promotion gates
- directly promote source changes
- treat AI review as human approval
- rewrite historical events

## Evaluation

Run a second comparable durable job with the mined route pack enabled and compare
against the dashboard run baseline.

Primary metrics:

- attempt count per passed task
- parser-repair rate
- creator-output-malformed rate
- reviewer failure rate
- wall-clock per task shape
- number of plan revisions caused by task-shape failure
- human intervention count

Pass condition:

- at least one mined route fires on a valid matching task shape
- the route prevents or shortens a failure mode observed in the source run
- no reviewed regression, promotion-policy bypass, or undeclared-file write is
  introduced
- the second run's claims remain scoped to the measured task families

Failure condition:

- routes fire on nonmatching tasks
- route actions hide failures instead of recording them
- route pack reduces apparent failures by weakening gates
- frontier-mined routes are later described as local-model self-improvement

## Claims Allowed If It Passes

- "Socra Harness can mine completed job logs into candidate routes."
- "A frontier Planner pass can reduce repeated local-Creator failure shapes."
- "RLP applies to harness reasoning history, not only user code history."

## Claims Not Allowed From This Experiment Alone

- "The harness autonomously improves without any frontier or human analysis."
- "Routes learned from one job generalize to all projects."
- "The local Creator model became more capable."

