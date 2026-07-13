# Public Redactions

This repository is a sanitized public snapshot. Public receipts are
derivatives of private originals. Every changed JSON receipt embeds its
`original_sha256`; other changed evidence files have an adjacent provenance
sidecar. Redactions substitute machine paths and maintainer identifiers only.
They do not alter outcomes, measurements, classifications, or artifact hashes.

Private canonical source commit: `3e434032a88664ac32e74578281e1362aff06c38`

Files intentionally omitted from the public snapshot:

- `docs/NAMING_SHORTLIST_V1.md` (private naming deliberation)
- `docs/launch_post_draft_v1.md` (staged launch copy pending the human gate)
- `scripts/build_public_snapshot.py` (private publication-boundary tooling)
- model-tier sweep binding, compiler, rescore, and runner scripts (private evaluation infrastructure)

## Derivative Manifest

| Public derivative | Original SHA-256 | Public SHA-256 | Substitutions | Provenance |
| --- | --- | --- | --- | --- |
| `docs/SOCRA_V1_OPEN_SOURCE_MILESTONE.md` | `7888056c01941560bdceda1a0779af53633c61ded3c412fb41be10c0add59d45` | `2b6119eb6ca35e73957a29e955cafd3248667fb6945c6bfe0d56966fa8101098` | `operator_identifier` | `docs/SOCRA_V1_OPEN_SOURCE_MILESTONE.md.redaction.json` |
| `docs/generated/container_plumbing_check_0776b0f5.json` | `dc93c15df0923e43c7ba773ff1e51958b81130465acbefb8e8360c5ba544f53f` | `56f7fa7dd37b8cb1190e476fcae32124467f9a50d86cf8fa106cde2703364cc9` | `linux_home_directory` | `embedded` |
| `docs/generated/npm_package_smoke_20260709.json` | `d7b1145e8c2a72fb5f7a7fd348474510fa1b8062130f21b1e3644dafa449910a` | `0cf820c1f93d7a5504e378f4194b86467b29e32f11a6545bfa7e08c2243ac5cc` | `canonical_builder_path`, `temporary_directory` | `embedded` |
| `docs/generated/product_five_step_check_local.json` | `f9f0ecb8cd1ae35bb06b23c61913799a4ed6373be4d8a076d07fcf5363cf4da2` | `c7e394cc5ae5d1461a7eb7c3fb7a9a10b3918f3026417aa76a728ea282731425` | `canonical_builder_path`, `home_directory`, `macos_temporary_directory` | `embedded` |
| `docs/generated/readme_rehearsal_builder_machine_20260709.json` | `b019d418d02c8d1c5d333b4e879335193c72bd8e66857e4efe8fbdac9e4edb92` | `93f85585d13f4f9f366e2b88a0627e5dd8a18d5f51b45cc24d9497de7a6de50e` | `temporary_directory` | `embedded` |
| `docs/generated/wydcode_full_loop_rehearsal_20260710.json` | `6ae43587838785bc9fced8d0937a2b4c8d72a3a308fd967bf76b784174a57016` | `be6b20563e2c688234deb782d60a8f5d8aa6f906b5b8e6d198795aa970744adc` | `temporary_directory` | `embedded` |
| `docs/generated/wydcode_public_rehearsal_20260710.json` | `7928c5825a8e78ffc688f994a603420b670543b3f05ee451634327fb46ce05bc` | `bd5b9068ebdd21b8ecb031c62af117195ba5bd85088868bbb4907b3c0a95b3fc` | `canonical_builder_path`, `temporary_directory` | `embedded` |
| `docs/generated/wydcode_registry_action_20260710.json` | `b12211ca8ce79166842b6d03ef3f3da4daa83f96bfd46a157bbc0af9896f0058` | `599507fd4951e859f6c374981462a1cbdedbc6c841e7c7cca65d7ccee6530d55` | `canonical_builder_path` | `embedded` |
| `docs/preregistrations/cold_real_issue_vm_run_v1.md` | `b0b4066ff02dc260bd9841c6aabd893261f59f09a8b915c36b1680141e947e71` | `29a5b813a95fd1a2d36851fc8db68b2eacd1bb57aac94a2d2da81243694dc1b4` | `operator_identifier` | `docs/preregistrations/cold_real_issue_vm_run_v1.md.redaction.json` |
| `docs/preregistrations/overnight_real_repo_run_v1.md` | `6226addc0ebd6afc7414dbbbb7ca08fe3928c279b39e9b5f9c03c0da7e22d23e` | `bd307e3324fe6c0c0f31fbf5c6af4a9281652e6b8632dff7955dee01075744a4` | `operator_identifier` | `docs/preregistrations/overnight_real_repo_run_v1.md.redaction.json` |
| `docs/product_five_step_fixture_demo_v1.md` | `ad85f19c2be1d872c58e7c74f37277792b55ed39a9782e610a4ff3398f396e70` | `470a0f1f96d3897195dcf6323e521778026b1731c3c4232a977a770106dd5624` | `temporary_directory` | `docs/product_five_step_fixture_demo_v1.md.redaction.json` |
| `docs/stress_tests/dayjs_moment_transfer_prereg_v2.json` | `465ee1fa51a6b5d7e2efbfefdfff4f240ea3ce8e6ce731338c6d872e3df90c20` | `6dd4031c80d6b3f58a4c0b3b68ddc791239763495ad1ac2574a5edfa3558b139` | `operator_identifier` | `embedded` |
| `docs/stress_tests/dayjs_moment_transfer_prereg_v2.md` | `fcfd5dae5b04a4784ad6ac22d2aa991c50aaef757ee9406b1984f169378b168a` | `f52af38aeabe9d2035c8cd00a901e1624cdcad1817dd3a8955dd7497368e9353` | `operator_identifier` | `docs/stress_tests/dayjs_moment_transfer_prereg_v2.md.redaction.json` |
| `docs/stress_tests/generated/dayjs_moment_transfer_rerun_v1_summary.json` | `7ab2cb285ce40111049859b470fcc68d673a4602133d12b86e85cbec8f935f07` | `df9cf5da8e0198720b0fc21a55ec9d2be2f0dc090d35b5a084e21c1e0ff4fcba` | `workspace_path`, `temporary_directory` | `embedded` |
| `docs/stress_tests/generated/dayjs_moment_transfer_v2/calibration_set_v1.json` | `f697b655179e5651a5e692cd6cb6edbd0c13c17ece25655b718926ddfa80e8a7` | `6e703c849532bb64fbe8e48e0c100a8e7a6addad5def3d65fc257a2f107d80c4` | `workspace_path` | `embedded` |
| `docs/stress_tests/generated/dayjs_moment_transfer_v2/ornith_router_serve_events_v1.jsonl` | `f16c786b42ef41857ff69ca163b0726de6b85a023e7c39596e4d77f0a78da35f` | `68b3cb69aa18b22d8cfb911468d58a974de0d8b5ec237a7c87e2be5fad328f5f` | `model_directory` | `docs/stress_tests/generated/dayjs_moment_transfer_v2/ornith_router_serve_events_v1.jsonl.redaction.json` |
| `docs/stress_tests/generated/dayjs_moment_transfer_v2/server-state.json` | `31ee2c41c5360ff1c4aaf045e33e9296b3c13d469a130bc5b43c803a92976bd5` | `c298130082c98492752c6bd02f3db6634de8ad087f87055d33138bf4a66f4b13` | `model_directory` | `embedded` |
| `docs/stress_tests/generated/moment_gene_pack_blind_v1_ledger.json` | `70a3ec51d8993b2dfaf5b50fe9f74a41d1fe70028cff694c05493af2137ad616` | `16aaa42c980bf1e00ff60f4642f5191fc0398839e68f2665f7dcebb4b7c782e5` | `canonical_builder_path`, `workspace_path` | `embedded` |
| `docs/stress_tests/harness_event_log_route_mining_prereg_v1.json` | `e827d7976225e359a1a6f34dad31889a2bcfa023c330a0c96c35ce665b31a83e` | `98194307df3eeaaee847ea3bf3096fce2543b5699ea30995053766988099b7ee` | `workspace_path` | `embedded` |
| `docs/stress_tests/harness_event_log_route_mining_prereg_v1.md` | `2ddc2d7a014c1cfe72dcc435fdf0e3f802659aa1a45dff270613cd2043fa61a8` | `dd067a29da78a9aaf372a0a14a7e3ef7bd4ecf457f2390d2e8ef7ed7fec32ee4` | `workspace_path` | `docs/stress_tests/harness_event_log_route_mining_prereg_v1.md.redaction.json` |
| `docs/stress_tests/mumpix_admin_dashboard_prereg_v1.json` | `4ae051f767951fdbdd991105be3b7ddbd962b85d2f5698181601f9753ea8e997` | `b3a898e9ff22624033df5fb442edafcce34e75557ab43a687c9fb858d2399bfc` | `workspace_path` | `embedded` |
| `docs/stress_tests/mumpix_admin_dashboard_prereg_v1.md` | `ee96190b045dad7a1870780079e578795593a570adc1c335e92ac83a63ab8a3c` | `b5aef8164392c7add3e3215899f53a220e89f1c5172d004f3913f1263c9b7790` | `workspace_path` | `docs/stress_tests/mumpix_admin_dashboard_prereg_v1.md.redaction.json` |
| `examples/humaneval-ornith.md` | `1082d2c92372124d948a04b5892714b6183b8dc06b72c97264b8e0ea4bb250cb` | `595fc73e26ea731262b5648ec2ee545e6c4f01b1005a48c447a589f3eea3f587` | `workspace_path`, `model_directory` | `examples/humaneval-ornith.md.redaction.json` |

The private originals are not published. The hashes preserve an auditable
link without exposing the identifiers removed at the publication boundary.
