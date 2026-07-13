# Independent Replication Acceptance

Status: **ACCEPTED AT STATED SCOPE**

Accepted: 2026-07-11

External receipt:
`exact_recurrence_replication_independent_receipt.json`

External receipt SHA-256:
`3224f5cc9b910ce0b58151e5f9ff2572b689071fb7e6561fc2019a389ae7d311`

## Local Verification

The received receipt's inner artifact hashes match the sealed repository:

- compiler: `5ef7b96b6383b81f2749a2e1750a4f19cf36eb522fa544d767af38c23ddc7d4c`;
- checker: `85b3cc635b487ebe7d902c84b7daf6f662282d0fd47825b2d1912bb318334a92`;
- fixture: `06bbacc50def2696486fb471200b0874ac7bb35ca0a47d5987e4c25336130f04`;
- three-run output: `4d1b33e2559703d06d592d43f6d03feb2ab6583c8b5fd3cb07d7553692c988ab`.

Local reaggregation of the committed summaries again produced:

- summaries: `12`;
- admitted records: `3,006`;
- exact keys: `0`.

## Transport Hash Distinction

The external receipt records `a240751f...` for a ZIP created during phone
transfer. The original tarball SHA-256 remains
`af7eb38496e6a9a6d75f24e329e6160b9796d6836b4f2ebc44d33ee5e86de252`.
These hashes identify different transport containers and are not expected to
match. The replicated inner-file hashes bind both transports to the same
compiler inputs.

## Accepted Claim

The compiler logic and sanitized-summary arithmetic have an independent
second-machine signature.

The GitHub corpus scrape does not. The empirical statement remains: the primary
scrape produced summaries totaling 3,006 admitted records and zero exact keys,
and two machines agree that those committed summaries were processed correctly.
