# Packaging Plan

The public package is `wydcode`.

The npm package is a generated artifact of the canonical source tree. It is a
thin Node launcher around the Python CLI, ships the Python source, and executes:

```bash
python -m socra_harness.cli
```

from the user repository after selecting Python `3.11+` and adding the installed
package root to `PYTHONPATH`.

```bash
npm install -g wydcode
wydcode --help
```

The Python package remains valid:

```bash
pipx install wydcode
```

The package intentionally separates:

- raw GGUF weights
- Socra Harness repair/routing logic
- local UI/dashboard state

This keeps conditional behavior out of unconditional model weights.

## Commands

- `wydcode eval humaneval`
- `wydcode serve`
- `wydcode scan`
- `wydcode tui`

## Local-first rule

Hosted fallback is not part of the default package. The local server wrapper only binds loopback hosts.
