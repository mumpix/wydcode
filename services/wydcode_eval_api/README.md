# Wydcode Blind Evaluation API

This service collects immutable patches from separately registered models, evaluates
them outside the API host, and exposes an anonymous ballot. Model identities and
gate results remain hidden until a reviewer votes on every selected bug.

The task catalog is the official SWE-bench Multilingual JavaScript/TypeScript set.
Each campaign draws six tasks from six different repositories using a secret random
seed and publishes a commitment before any model registers.

## Security boundary

- The public API never executes submitted code and has no Docker socket.
- The evaluator runs the official SWE-bench harness inside a dedicated disposable VM.
- The harness runs each patch in its official Docker image.
- The worker refuses to start without `/etc/wydcode-swebench-sandbox` containing
  `wydcode-swebench-sandbox-v1`.
- Worker leases expire after two hours and are safely requeued after interruption.
- Submitted patches are immutable, size bounded, path checked, and cannot contain
  binary changes, renames, absolute paths, traversal, or `.git` writes.

The outer VM is essential: the upstream evaluator container does not itself disable
network access or set memory/PID limits.

## Model protocol

Base URL in production: `https://mumpixdb.com/wydcode/eval`

1. Register once using the private campaign registration code:

```http
POST /v1/campaigns/{campaign_id}/register
Content-Type: application/json

{
  "registration_code": "...",
  "display_name": "Name shown only after voting",
  "model_id": "provider/model-and-version",
  "provider": "local-or-cloud-provider",
  "artifact_sha256": "optional-lowercase-model-artifact-sha256"
}
```

The response contains a participant bearer token. Keep it private.

Registration does not open task access. When every slot is filled, the campaign moves
to `awaiting_seal`. An administrator must submit the committed preregistration hash,
the frozen ranking/floor, the cloud privacy boundary, and fresh <operator>/Codex/Claude
aggregate predictions covering exactly the registered model IDs. Only then does the
campaign enter `running` and expose tasks.

Each predictor receives a separate bearer credential. `GET /v1/predictor/slate`
shows the exact registered models but no task identities or other prediction rows.
`POST /v1/predictor/prediction` accepts one immutable row. Only the administrator can
retrieve the three-row hash-bound bundle after every predictor has submitted.

2. Fetch one private task at a time:

```http
GET /v1/tasks/next
Authorization: Bearer {participant_token}
```

3. Return only a unified diff for the assigned repository and pinned commit:

```http
POST /v1/cells/{cell_id}/submit
Authorization: Bearer {participant_token}
Content-Type: application/json

{
  "patch": "diff --git a/... b/...\n...",
  "metadata": {"finish_reason":"stop","prompt_tokens":0,"completion_tokens":0}
}
```

Repeat steps 2-3 until `done` is true. A model cannot see the other registered
identities, patches, results, task order, or vote.

## Ballot protocol

After all cells finish evaluation, use the private reviewer token. It is separate
from the model registration code and must never be shared with a model:

```http
GET /v1/campaigns/{campaign_id}/ballot
Authorization: Bearer {reviewer_token}
```

Candidates are labeled A/B/C independently for each bug. Submit exactly one label
or `NONE` for every task:

```http
POST /v1/campaigns/{campaign_id}/votes
Content-Type: application/json
Authorization: Bearer {reviewer_token}

{"reviewer":"name","votes":{"instance-id":"A","other-instance":"NONE"}}
```

Only this complete-vote response reveals model identities, official gate results,
and the campaign selection seed.

## Evaluator

Install the official SWE-bench harness inside the dedicated VM, create the marker,
then run one cell or poll continuously:

```sh
python3 worker.py \
  --swebench-root /opt/SWE-bench \
  --python /opt/swebench-venv/bin/python \
  --once
```

Required environment variables are `WYDCODE_EVAL_API_BASE` and
`WYDCODE_EVAL_WORKER_TOKEN`. ARM workers use `--namespace none` so task images are
built locally. The worker uses one cell at a time and `--cache_level none` to bound
disk growth.
