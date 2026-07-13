#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path


MAX_TRACKED_BYTES = 5 * 1024 * 1024
REQUIRED_FILES = {
    "LICENSE",
    "NOTICE",
    "README.md",
    "REDACTIONS.md",
    "SECURITY.md",
    "TRADEMARKS.md",
}
SENSITIVE_NAMES = {
    ".env",
    ".npmrc",
    ".pypirc",
    "id_rsa",
    "id_ed25519",
}


def run(root: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(root), *args], text=True, stderr=subprocess.STDOUT
    )


def patterns() -> list[tuple[str, re.Pattern[str]]]:
    # Split literals so this scanner does not match its own policy source.
    return [
        ("mac_home_path", re.compile("/" + r"Users/[^/\s\"']+")),
        ("linux_home_path", re.compile("/" + r"home/[^/\s\"']+")),
        ("mac_temp_path", re.compile(r"(?:/private)?/var/" + r"folders(?:/[^\s\"']*)?")),
        ("private_temp_path", re.compile("/private/" + r"tmp(?:/[^\s\"']*)?")),
        ("production_host", re.compile("72" + r"\.60\.228\.77")),
        ("private_key", re.compile("BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE" + r" KEY")),
        ("github_token", re.compile("gh" + r"[opsu]_[A-Za-z0-9_]{20,}")),
        ("npm_token", re.compile("npm" + r"_[A-Za-z0-9]{20,}")),
        ("pypi_token", re.compile("pypi" + r"-[A-Za-z0-9_-]{20,}")),
        ("aws_access_key", re.compile("AK" + r"IA[0-9A-Z]{16}")),
        ("openai_style_key", re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}")),
    ]


def tracked_files(root: Path) -> list[str]:
    raw = subprocess.check_output(
        ["git", "-C", str(root), "ls-files", "-z"]
    )
    return [item.decode() for item in raw.split(b"\0") if item]


def audit(root: Path, require_clean: bool) -> dict[str, object]:
    findings: list[str] = []
    files = tracked_files(root)
    regexes = patterns()

    if require_clean:
        dirty = run(root, "status", "--porcelain=v1").strip()
        if dirty:
            findings.append("git worktree is not clean")

    missing = sorted(REQUIRED_FILES - set(files))
    for relative in missing:
        findings.append(f"required public file missing: {relative}")

    for relative in files:
        path = root / relative
        name = path.name.lower()
        if name in SENSITIVE_NAMES or path.suffix.lower() in {
            ".key", ".pem", ".p12", ".mobileprovision"
        }:
            findings.append(f"sensitive filename is tracked: {relative}")
        if path.is_symlink():
            findings.append(f"symbolic link is not allowed in public tree: {relative}")
            continue
        if not path.exists():
            continue
        size = path.stat().st_size
        if size > MAX_TRACKED_BYTES:
            findings.append(f"tracked file exceeds 5 MiB: {relative} ({size} bytes)")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, regex in regexes:
            for match in regex.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                findings.append(f"{label}: {relative}:{line}")

    license_text = (root / "LICENSE").read_text(encoding="utf-8") if (root / "LICENSE").exists() else ""
    if "Business Source License 1.1" not in license_text:
        findings.append("LICENSE is not BUSL-1.1")

    package_path = root / "package.json"
    if package_path.exists():
        package = json.loads(package_path.read_text(encoding="utf-8"))
        if package.get("license") != "BUSL-1.1":
            findings.append("package.json license is not BUSL-1.1")
        repository = package.get("repository", {})
        if repository.get("url") != "git+https://github.com/mumpix/wydcode.git":
            findings.append("package.json repository URL is not the public repository")

    result = {
        "status": "pass" if not findings else "fail",
        "root": str(root),
        "tracked_files": len(files),
        "findings": findings,
    }
    print(json.dumps(result, indent=2))
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--require-clean", action="store_true")
    args = parser.parse_args()
    result = audit(args.root.resolve(), args.require_clean)
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
