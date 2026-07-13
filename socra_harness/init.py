from __future__ import annotations

import argparse
import json
import os
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_ENDPOINT = "http://127.0.0.1:11439/v1"
DEFAULT_CONTEXT_BUDGET = 8192
DEFAULT_MAX_OUTPUT = 8192


def run_git(project: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=project,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def require_git_repo(project: Path) -> Path:
    result = run_git(project, ["rev-parse", "--show-toplevel"])
    if result.returncode != 0:
        raise SystemExit("socra-harness init requires a git repository. Run git init first.")
    return Path(result.stdout.strip()).resolve()


def git_dirty(project: Path) -> bool:
    result = run_git(project, ["status", "--porcelain"])
    if result.returncode != 0:
        return True
    return bool(result.stdout.strip())


def detect_package_manager(project: Path) -> str | None:
    if (project / "pnpm-lock.yaml").exists():
        return "pnpm"
    if (project / "yarn.lock").exists():
        return "yarn"
    if (project / "bun.lockb").exists() or (project / "bun.lock").exists():
        return "bun"
    if (project / "package-lock.json").exists():
        return "npm"
    if (project / "package.json").exists():
        return "npm"
    return None


def load_package_json(project: Path) -> dict[str, Any]:
    path = project / "package.json"
    if not path.exists():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"package.json is not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise SystemExit("package.json must contain a JSON object.")
    return value


def package_command(package_manager: str, script: str) -> list[str]:
    if package_manager == "npm":
        return ["npm", "run", script]
    if package_manager == "pnpm":
        return ["pnpm", script]
    if package_manager == "yarn":
        return ["yarn", script]
    if package_manager == "bun":
        return ["bun", "run", script]
    return [package_manager, "run", script]


def detect_test_command(project: Path, package_manager: str | None) -> list[str] | None:
    package = load_package_json(project)
    scripts = package.get("scripts") if isinstance(package.get("scripts"), dict) else {}
    if package_manager and isinstance(scripts, dict):
        # Prefer explicitly finite CI/run scripts over watch-oriented defaults.
        for script in ["test:run", "test:ci", "ci:test", "test", "check", "build"]:
            value = scripts.get(script)
            if isinstance(value, str) and value.strip():
                return package_command(package_manager, script)
    return None


def detect_project_type(project: Path) -> str:
    if (project / "package.json").exists():
        package = load_package_json(project)
        deps = {}
        for key in ["dependencies", "devDependencies"]:
            if isinstance(package.get(key), dict):
                deps.update(package[key])
        if "next" in deps:
            return "node-nextjs"
        if "react" in deps or "vite" in deps:
            return "node-frontend"
        return "node"
    return "unknown"


def probe_endpoint(endpoint: str, timeout: float = 1.0) -> dict[str, Any]:
    base = endpoint.rstrip("/")
    candidates = [base.removesuffix("/v1") + "/health", base + "/models"]
    errors: list[str] = []
    for url in candidates:
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                body = response.read(4096).decode("utf-8", errors="replace")
            parsed: Any
            try:
                parsed = json.loads(body) if body else {}
            except json.JSONDecodeError:
                parsed = {"raw": body[:256]}
            return {"ok": True, "url": url, "status": "reachable", "response": parsed}
        except (OSError, urllib.error.URLError, TimeoutError) as exc:
            errors.append(f"{url}: {exc}")
    return {"ok": False, "status": "unreachable", "errors": errors}


def build_config(args: argparse.Namespace, project: Path, repo_root: Path) -> dict[str, Any]:
    package_manager = detect_package_manager(repo_root)
    test_command = detect_test_command(repo_root, package_manager)
    endpoint = args.endpoint or os.environ.get("SOCRA_ENDPOINT") or DEFAULT_ENDPOINT
    model = args.model or os.environ.get("SOCRA_MODEL")
    endpoint_probe = probe_endpoint(endpoint) if not args.skip_endpoint_probe else {"ok": None, "status": "skipped"}
    return {
        "schema_version": 1,
        "tool": "socra-harness",
        "project_root": str(repo_root),
        "initialized_from": str(project),
        "git": {
            "required": True,
            "root": str(repo_root),
            "dirty_at_init": git_dirty(repo_root),
        },
        "project": {
            "type": detect_project_type(repo_root),
            "package_manager": package_manager,
            "test_command": test_command,
        },
        "model": {
            "endpoint": endpoint,
            "model": model,
            "local_first": True,
            "hosted_fallback": False,
            "endpoint_probe": endpoint_probe,
        },
        "budgets": {
            "context_budget_tokens": args.context_budget,
            "max_output_tokens": args.max_output,
        },
        "output_contract": {
            "record_finish_reason": True,
            "record_content_chars": True,
            "record_reasoning_chars": True,
            "classify_length_without_content_separately": True,
            "prefer_module_sized_tasks": True,
        },
        "promotion": {
            "source_writes_require_promote": True,
            "review_and_approval_are_separate_steps": True,
            "approval_is_hash_bound": True,
        },
        "traces": {
            "cross_project": True,
            "home": "~/.wydcode/traces",
            "source_of_truth": "hash_chained_jsonl",
            "mumpix_index": True,
        },
    }


def init_main(args: argparse.Namespace) -> int:
    project = args.project.expanduser().resolve()
    if not project.exists():
        raise SystemExit(f"Project path does not exist: {project}")
    if not project.is_dir():
        raise SystemExit(f"Project path is not a directory: {project}")

    repo_root = require_git_repo(project)
    config = build_config(args, project, repo_root)
    socra_dir = repo_root / ".socra"
    socra_dir.mkdir(parents=True, exist_ok=True)
    config_path = socra_dir / "config.json"
    if config_path.exists() and not args.force:
        raise SystemExit(f"{config_path} already exists. Pass --force to overwrite.")
    config_path.write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"Initialized Socra config: {config_path}")
    print(f"Project: {repo_root}")
    if config["git"]["dirty_at_init"]:
        print("Warning: git worktree is dirty at init.")
    package_manager = config["project"]["package_manager"] or "not detected"
    print(f"Package manager: {package_manager}")
    print(f"Test command: {' '.join(config['project']['test_command']) if config['project']['test_command'] else 'not detected'}")
    probe = config["model"]["endpoint_probe"]
    print(f"Endpoint: {config['model']['endpoint']} ({probe.get('status')})")
    return 0
