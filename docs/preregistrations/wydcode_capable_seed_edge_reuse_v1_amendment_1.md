# Amendment 1: Capable-Seed / Edge-Reuse v1 Entry Gate

Date: 2026-07-12

This is an append-only amendment to
`wydcode_capable_seed_edge_reuse_v1.md`. The draft remains byte-identical and
unsealed.

The original draft was a rescue design conditioned on the premise that frozen
Ornith-35B could not mint validated source fixes. The ten-attempt frozen series
ended at 0 actual promotions, but mechanism analysis found five semantically
correct tail artifacts rejected only because Wydcode removed their final
newlines.

After deterministic final-newline preservation was committed at `048f454`, a
sealed five-task tail replication produced:

- 5/5 immutable artifacts repaired by exactly one final newline with all prior
  semantic scores preserved;
- 4/5 fresh hash-bound, human-reviewed, promoted fixes;
- 1/5 fresh human rejection for a genuine case-sensitivity regression;
- 5/5 automatic hygiene-normalization events;
- zero infrastructure failures and zero pending trace-index events.

Result receipt:
`docs/generated/wydcode_final_newline_repair_tail_replication_result_v1_20260712.json`.

Therefore the original rescue premise is **not satisfied under the repaired
small-file regime**. The capable-seed / edge-reuse v1 draft must not seal from
the operational `0/10` label alone. A future seeder-transfer experiment remains
scientifically available, but it must be a new version framed as optional
cross-model capability transfer rather than necessary acquisition bootstrap.

The four fresh promotions are validated experimental seed traces. They do not
automatically satisfy the longitudinal real-use corpus gate or the `n* = 3`
trusted-gene threshold.
