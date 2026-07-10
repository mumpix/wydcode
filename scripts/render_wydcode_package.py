#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path


DESCRIPTION = "Local-first long-running bug fixer: staged AI patches behind hash-bound human review."
KEYWORDS = [
    "coding-agent",
    "bug-fixer",
    "local-first",
    "code-review",
    "ai",
    "automation",
    "socra",
    "mumpix",
]

def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def patch_text(path: Path, replacements: dict[str, str]) -> None:
    text = read(path)
    for old, new in replacements.items():
        text = text.replace(old, new)
    write(path, text)


def rewrite_readme(path: Path) -> None:
    text = read(path)
    replacements = {
        "# Socra Harness": "# wydcode",
        "Socra Harness": "wydcode",
        "Socra gives you": "`wydcode` gives you",
        "Socra's job": "`wydcode`'s job",
        "Socra is a workspace tool": "`wydcode` is a workspace tool",
        "Do not run Socra": "Do not run `wydcode`",
        "Install Socra from this checkout": "Install from this checkout",
        "npm install -g .\nsocra-harness --help": "npm install -g .\nwydcode --help",
        "socra-harness init": "wydcode init",
        "socra-harness fix": "wydcode fix",
        "socra-harness review": "wydcode review",
        "socra-harness approve": "wydcode approve",
        "socra-harness promote": "wydcode promote",
        "socra-harness status": "wydcode status",
        "socra-harness": "wydcode",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)

    engine_line = "`wydcode` packages the Socra Harness engine behind a short npm command.\n\n"
    marker = "Describe a bug at night;"
    if engine_line not in text and marker in text:
        paragraph_end = text.find("\n\n", text.find(marker))
        if paragraph_end != -1:
            text = text[: paragraph_end + 2] + engine_line + text[paragraph_end + 2 :]

    write(path, text)


def render_package_json(package_dir: Path, version: str) -> None:
    payload = {
        "name": "wydcode",
        "version": version,
        "description": DESCRIPTION,
        "license": "BUSL-1.1",
        "author": "Mumpix",
        "type": "commonjs",
        "bin": {
            "wydcode": "bin/wydcode.js",
            "socra-harness": "bin/wydcode.js",
        },
        "engines": {"node": ">=18"},
        "files": [
            "bin/wydcode.js",
            "SOCRA_SOURCE.md",
            "docs",
            "!docs/launch_post_draft_v1.md",
            "!docs/generated/npm_package_smoke_20260709.json",
            "examples/*.md",
            "examples/*.py",
            "fixtures",
            "scripts/*.py",
            "scripts/*.sh",
            "!scripts/build_public_snapshot.py",
            "!scripts/build_wydcode_package.sh",
            "!scripts/render_wydcode_package.py",
            "socra_harness/**/*.py",
            "README.md",
            "SECURITY.md",
            "NOTICE",
            "TRADEMARKS.md",
            "pyproject.toml",
            "LICENSE",
        ],
        "keywords": KEYWORDS,
        "repository": {"type": "git", "url": "git+https://github.com/mumpix/wydcode.git"},
        "homepage": "https://github.com/mumpix/wydcode",
        "bugs": {"url": "https://github.com/mumpix/wydcode/issues"},
        "publishConfig": {"access": "public"},
    }
    (package_dir / "package.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def render_pyproject(path: Path, version: str) -> None:
    text = read(path)
    replacements = {
        'name = "socra-harness"': 'name = "wydcode"',
        'name = "wydcode"': 'name = "wydcode"',
        'version = "0.1.0"': f'version = "{version}"',
        'version = "0.3.2"': f'version = "{version}"',
        'version = "0.3.3"': f'version = "{version}"',
        'version = "0.3.4"': f'version = "{version}"',
        'description = "Local-first Socra harness for wrapping any GGUF with benchmark, repair, route, and terminal UI tooling."': 'description = "Local-first long-running bug fixer with hash-bound human review."',
        'license = {text = "Proprietary"}': 'license = {text = "BUSL-1.1"}',
        'license = {text = "Apache-2.0"}': 'license = {text = "BUSL-1.1"}',
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    if 'wydcode = "socra_harness.cli:main"' not in text:
        text = text.replace(
            'socra-harness = "socra_harness.cli:main"',
            'wydcode = "socra_harness.cli:main"\nsocra-harness = "socra_harness.cli:main"',
        )
    write(path, text)


def render_source(path: Path, source_commit: str, source_status: str, version: str) -> None:
    write(
        path,
        f"""# Socra Source Provenance

This npm package is the `wydcode` public distribution of the Socra Harness
engine. The public command and npm package are `wydcode`; the Python module and
some historical receipts still use the `socra_harness` / Socra Harness engine
name.

Canonical source repository:

```text
https://github.com/mumpix/wydcode
```

The source tree location is the repository root. Provenance identity is the
commit below; it never includes a builder-specific absolute path.

Canonical source reference used for `wydcode@{version}`:

```text
{source_commit}
```

Source status:

```text
{source_status}
```

Policy:

- Changes land in the canonical source tree first.
- `wydcode` is the public npm install identity.
- Changes should land in the canonical tree first, then this package should be
  regenerated from a pinned commit with `scripts/build_wydcode_package.sh`.
- Rehearsals for stranger-facing docs must use the public command name
  `wydcode`, not only the internal `socra-harness` alias.
""",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package-dir", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--source-status", default="unknown")
    args = parser.parse_args()

    package_dir = args.package_dir.resolve()
    render_package_json(package_dir, args.version)
    render_pyproject(package_dir / "pyproject.toml", args.version)
    render_source(package_dir / "SOCRA_SOURCE.md", args.source_commit, args.source_status, args.version)
    license_path = package_dir / "LICENSE"
    if not license_path.exists():
        raise FileNotFoundError("canonical LICENSE is required for generated packages")
    rewrite_readme(package_dir / "README.md")

    patch_text(
        package_dir / "bin" / "wydcode.js",
        {
            "PYTHONPATH: [packageRoot, process.env.PYTHONPATH].filter(Boolean).join(path.delimiter),": "SOCRA_CLI_NAME: 'wydcode',\n      PYTHONPATH: [packageRoot, process.env.PYTHONPATH].filter(Boolean).join(path.delimiter),",
            "socra-harness requires Python 3.11+.": "wydcode requires Python 3.11+.",
            "Failed to run socra-harness": "Failed to run wydcode",
        },
    )

    patch_text(
        package_dir / "socra_harness" / "cli.py",
        {
            "import argparse\n": "import argparse\nimport os\n",
            'parser = argparse.ArgumentParser(prog="socra-harness")': 'parser = argparse.ArgumentParser(prog=os.environ.get("SOCRA_CLI_NAME", "socra-harness"))',
        },
    )

    patch_text(
        package_dir / "socra_harness" / "init.py",
        {
            "socra-harness init requires a git repository. Run git init first.": "wydcode init requires a git repository. Run git init first.",
        },
    )

    patch_text(
        package_dir / "socra_harness" / "product.py",
        {
            "Run socra-harness init first.": "Run wydcode init first.",
            "Run socra-harness init --endpoint ...": "Run wydcode init --endpoint ...",
            'print("Next: socra-harness status")': 'print("Next: wydcode status")',
        },
    )

    patch_text(
        package_dir / "socra_harness" / "__init__.py",
        {
            '__version__ = "0.1.0"': f'__version__ = "{args.version}"',
        },
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
