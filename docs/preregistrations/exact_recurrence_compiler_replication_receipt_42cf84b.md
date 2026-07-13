# Exact-Recurrence Compiler Replication Receipt

Status: **PASS - LOCAL CLEAN BUNDLE REPLICATION**

Date: 2026-07-10

Bundle commit: `42cf84b`

Bundle SHA-256:
`af7eb38496e6a9a6d75f24e329e6160b9796d6836b4f2ebc44d33ee5e86de252`

## Scope Labels

- `compiler_logic_replicated`
- `sanitized_summary_aggregation_replicated`
- `corpus_sweep_not_replicated_auth_required`
- `local_clean_bundle_replication`
- `not_a_second_machine_signature`

## Procedure

The tarball was hash-verified, extracted into a fresh temporary directory outside
the source checkout, and executed using Python 3.12 with a separate bytecode
cache.

Observed compiler result:

```json
{"output_sha256":"4d1b33e2559703d06d592d43f6d03feb2ab6583c8b5fd3cb07d7553692c988ab","runs":3,"status":"pass"}
```

Observed sanitized-summary aggregation:

```json
{"assignable_cards":0,"issues_reaggregated":3006,"status":"pass","summary_hashes_verified":12}
```

## Interpretation

This receipt confirms that the packaged compiler logic is deterministic and
that the sanitized per-repository summaries are internally consistent with the
aggregate result. It does not independently confirm that 3,006 live GitHub issue
records currently produce those summaries. That requires an authenticated
second corpus sweep, and GitHub record mutability must be reported as hash drift.
