# V1 Reproduction Package Usability Audits

The 2026-07-18 audit series used fresh-context agents as epistemic strangers to
test whether the detached five-file package could be understood, run, checked,
and published without ambient project knowledge. The agents had no network
access, downloaded nothing, made no model calls, and did not edit the package.

Four completed audits failed and each failure hardened the package. They found
missing prerequisites, weak provenance fields, an unpinned runtime revision, a
report that was not reconstructed from response evidence, and provenance rules
that ran too late. The fifth completed audit returned `self_contained_pass` on
manifest SHA-256
`341766d534595c3795f5577c894fedecb83dd97067ce2a94c8903a4c5b131f43`.

This is a `self_run` usability audit. It is not a scientific replication, does
not authenticate an independent principal, and does not earn or contribute to
the program's 55% independent-reproduction rung. A qualifying report still
requires an unaffiliated principal to execute or authorize the package and bind
their identity to a passing result.

The machine-readable audit record is [2026-07-18.json](2026-07-18.json).
