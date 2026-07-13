# Exact-Recurrence Compiler Replication

Scope: **compiler logic only; authenticated corpus replication pending**

Primary seal: `98b0e06`

Primary result: `6eee5a7`

## What This Bundle Can Replicate

1. The frozen manifest and normalization grammar parse.
2. The compiler produces byte-identical output over three clean runs.
3. A complete structured card receives a deterministic exact key.
4. An incomplete or escaping card returns `recurrence_key_unassignable`.
5. The 12 sanitized summaries reproduce the aggregate count of 3,006 admitted
   issues and zero assignable cards.

Run:

```bash
python3 scripts/check_exact_recurrence_compiler.py
```

Expected result:

```json
{"output_sha256":"4d1b33e2559703d06d592d43f6d03feb2ab6583c8b5fd3cb07d7553692c988ab","runs":3,"status":"pass"}
```

## What This Bundle Cannot Replicate

It does not contain raw GitHub issue payloads. Those were hashed and removed to
avoid republishing third-party profile data and possible credentials. Repeating
the 3,006-issue corpus sweep requires an authenticated GitHub account and may
observe later edits to issue bodies, labels, or metadata.

An independent receipt must therefore distinguish:

- `compiler_logic_replicated`;
- `corpus_sweep_not_replicated_auth_required`;
- any count or raw-response hash drift caused by mutable GitHub records.

It must not describe compiler replication as independent confirmation of the
3,006-issue empirical count.
