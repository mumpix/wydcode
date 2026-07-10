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

Interactive sandbox commands are separate from product promotion. If you enable
network or install access for interactive agents, keep it inside disposable
sandbox workspaces and review outputs before copying anything into source.

## Reporting

This repository is not public yet. Until it is, report security issues directly
to the project owner through the private channel where you received access.
