# Security

`wydcode` is a local workspace tool, not a security sandbox.

The internal engine and historical receipts may still use the Socra Harness
name. The public command and npm package are `wydcode`; `.socra/` remains the
state directory.

## What `wydcode` Does Protect

- Source changes are staged under `.socra/` before promotion.
- `review` presents a dry-run diff and records artifact hashes.
- `approve` is a separate command and is bound to the presented diff hash.
- `promote` is the only product command that writes the real source tree.
- Generated config disables hosted fallback by default.
- Validated-fix traces stay local under `~/.wydcode/traces` and contain hashes
  and metadata, not source or patch content.

## What `wydcode` Does Not Protect

- It does not make an untrusted model safe.
- It does not hide prompted source files from the configured model endpoint.
- It does not prevent a malicious local endpoint from logging prompts.
- It does not sandbox arbitrary dependency install scripts.
- It does not replace git, backups, code review, or CI.

## Safe Use

- Run `wydcode` only in git repositories.
- Start with small, module-scoped fixes.
- Use `--declared-file` when you know the file.
- Read the diff before approving it.
- Do not run `wydcode` on repositories containing secrets you would not send to the
  configured local endpoint.
- Prefer disposable VMs or containers for unfamiliar repositories.

## Network And Installs

Product `fix` uses the endpoint recorded in `.socra/config.json`.

The cross-project trace ledger and its MumpixDB index are local files. No trace
upload or hosted fallback occurs. Set `WYDCODE_TRACE_HOME` to move the store to
another local volume.

The hash-chained JSONL ledger is authoritative; the MumpixDB index is derived.
Treat a nonzero `wydcode traces status` pending count as an evidence-integrity
failure and run `wydcode traces sync --project .` before relying on retrieval.
The CLI surfaces index failures without rolling back an already-applied,
hash-receipted promotion.

Interactive sandbox commands are separate from product promotion. If you enable
network or install access for interactive agents, keep it inside disposable
sandbox workspaces and review outputs before copying anything into source.

## Reporting

Do not open a public issue for a suspected vulnerability or leaked credential.
Use GitHub's private vulnerability-reporting form for this repository:

https://github.com/mumpix/wydcode/security/advisories/new

Include the affected version, reproduction steps, impact, and any suggested
mitigation. If the report includes a credential, provide only enough of the
value to identify it; never paste a complete live secret.
