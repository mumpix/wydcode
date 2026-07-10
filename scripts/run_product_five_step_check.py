from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE = REPO_ROOT / "fixtures" / "failing-node-repo"
DEFAULT_ENDPOINT = "http://127.0.0.1:11439/v1"
DEFAULT_MODEL = "qwen2.5-coder:14b"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_step(label: str, argv: list[str], *, cwd: Path, timeout: int = 360) -> dict[str, Any]:
    start = time.monotonic()
    result = subprocess.run(
        argv,
        cwd=cwd,
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    elapsed_ms = int(round((time.monotonic() - start) * 1000))
    return {
        "label": label,
        "argv": argv,
        "cwd": str(cwd),
        "returncode": result.returncode,
        "elapsed_ms": elapsed_ms,
        "stdout_tail": (result.stdout or "")[-8000:],
        "stderr_tail": (result.stderr or "")[-8000:],
    }


def command_version(argv: list[str]) -> dict[str, Any]:
    executable = shutil.which(argv[0])
    payload: dict[str, Any] = {
        "argv": argv,
        "available": bool(executable),
        "path": executable,
    }
    if not executable:
        return payload
    try:
        result = subprocess.run(
            argv,
            text=True,
            capture_output=True,
            timeout=10,
            check=False,
        )
    except Exception as exc:  # noqa: BLE001 - version probes are diagnostic only.
        payload.update({"returncode": None, "error": str(exc)})
        return payload
    payload.update(
        {
            "returncode": result.returncode,
            "stdout": (result.stdout or "").strip()[:1000],
            "stderr": (result.stderr or "").strip()[:1000],
        }
    )
    return payload


def detected_prerequisites() -> dict[str, Any]:
    return {
        "python": command_version([sys.executable, "--version"]),
        "git": command_version(["git", "--version"]),
        "node": command_version(["node", "--version"]),
        "npm": command_version(["npm", "--version"]),
        "ollama": command_version(["ollama", "--version"]),
    }


def require_ok(step: dict[str, Any]) -> None:
    if step["returncode"] != 0:
        print(json.dumps(step, indent=2), file=sys.stderr)
        raise SystemExit(f"{step['label']} failed with exit {step['returncode']}")


def event_subset(events_path: Path) -> list[dict[str, Any]]:
    wanted = {
        "creator_output_received",
        "milestone_runner_passed",
        "promotion_artifacts_generated",
        "promotion_diff_presented",
        "promotion_human_authorized",
        "promotion_applied",
    }
    rows: list[dict[str, Any]] = []
    for line in events_path.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event.get("type") not in wanted:
            continue
        payload = dict(event.get("payload") or {})
        if event["type"] == "creator_output_received":
            payload = {
                key: payload.get(key)
                for key in [
                    "task_id",
                    "request_model",
                    "response_model",
                    "finish_reason",
                    "content_chars",
                    "reasoning_chars",
                    "creator_call_ms",
                    "usage",
                    "parser_repair_applied",
                    "parser_repair",
                ]
            }
        rows.append({"seq": event.get("seq"), "type": event.get("type"), "payload": payload})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Socra's product five-step fixture check against a real local endpoint.")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Model id expected from /v1/models. Defaults to the clean-machine candidate.")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "docs" / "generated" / "product_five_step_check_latest.json")
    parser.add_argument("--work-root", type=Path, default=None)
    parser.add_argument(
        "--receipt-scope",
        default="local_workstation_smoke",
        choices=["local_workstation_smoke", "container_plumbing_check", "clean_machine_exit_test"],
    )
    parser.add_argument("--prerequisite-setup-seconds", type=float, default=None, help="Manual wall time for external setup such as installing Ollama and pulling the model.")
    parser.add_argument("--socra-install-seconds", type=float, default=0.0, help="Manual wall time for installing Socra before this script, if measured separately.")
    parser.add_argument("--prerequisite-note", action="append", default=[], help="Free-form note about machine setup; repeatable.")
    parser.add_argument("--keep-workdir", action="store_true")
    args = parser.parse_args()

    if not FIXTURE.exists():
        raise SystemExit(f"fixture missing: {FIXTURE}")

    run_id = f"product-five-step-{uuid.uuid4().hex[:8]}"
    retained_workdir = bool(args.keep_workdir or args.work_root)
    if args.work_root:
        work_root = args.work_root.expanduser().resolve()
        work_root.mkdir(parents=True, exist_ok=True)
        fixture_root = work_root / run_id
        shutil.copytree(FIXTURE, fixture_root)
        temp_dir: tempfile.TemporaryDirectory[str] | None = None
    elif args.keep_workdir:
        work_root = Path(tempfile.mkdtemp(prefix="socra-five-step-"))
        fixture_root = work_root / run_id
        shutil.copytree(FIXTURE, fixture_root)
        temp_dir = None
    else:
        temp_dir = tempfile.TemporaryDirectory(prefix="socra-five-step-")
        fixture_root = Path(temp_dir.name) / run_id
        shutil.copytree(FIXTURE, fixture_root)

    steps: list[dict[str, Any]] = []
    start = time.monotonic()

    def record(label: str, argv: list[str], *, cwd: Path = REPO_ROOT, timeout: int = 360) -> dict[str, Any]:
        step = run_step(label, argv, cwd=cwd, timeout=timeout)
        steps.append(step)
        print(f"{label}: exit={step['returncode']} elapsed_ms={step['elapsed_ms']}")
        if step["stdout_tail"]:
            print(step["stdout_tail"])
        if step["stderr_tail"]:
            print(step["stderr_tail"], file=sys.stderr)
        return step

    try:
        for step in [
            record("git init", ["git", "init"], cwd=fixture_root),
            record("git add", ["git", "add", "."], cwd=fixture_root),
            record(
                "git commit fixture",
                ["git", "-c", "user.name=Socra Smoke", "-c", "user.email=smoke@example.invalid", "commit", "-m", "fixture"],
                cwd=fixture_root,
            ),
        ]:
            require_ok(step)

        init = record(
            "wydcode init",
            [
                sys.executable,
                "-m",
                "socra_harness.cli",
                "init",
                "--project",
                str(fixture_root),
                "--endpoint",
                args.endpoint,
                "--model",
                args.model,
                "--force",
            ],
        )
        require_ok(init)

        job_id = "five-step-check-001"
        for step in [
            record(
                "wydcode fix",
                [
                    sys.executable,
                    "-m",
                    "socra_harness.cli",
                    "fix",
                    "Fix add so it returns the sum",
                    "--project",
                    str(fixture_root),
                    "--job-id",
                    job_id,
                    "--declared-file",
                    "src/math.js",
                ],
                timeout=600,
            ),
            record(
                "wydcode review",
                [
                    sys.executable,
                    "-m",
                    "socra_harness.cli",
                    "review",
                    "--project",
                    str(fixture_root),
                    "--job-id",
                    job_id,
                    "--reviewer-name",
                    "Socra Smoke",
                ],
            ),
            record(
                "wydcode approve",
                [
                    sys.executable,
                    "-m",
                    "socra_harness.cli",
                    "approve",
                    "--project",
                    str(fixture_root),
                    "--job-id",
                    job_id,
                    "--reviewer-name",
                    "Socra Smoke",
                    "--notes",
                    "five-step check approval",
                ],
            ),
            record(
                "wydcode promote",
                [
                    sys.executable,
                    "-m",
                    "socra_harness.cli",
                    "promote",
                    "--project",
                    str(fixture_root),
                    "--job-id",
                    job_id,
                ],
            ),
            record("npm test real tree", ["npm", "test"], cwd=fixture_root),
        ]:
            require_ok(step)

        source_path = fixture_root / "src" / "math.js"
        final_source = source_path.read_text(encoding="utf-8")
        if "return a + b;" not in final_source:
            raise SystemExit("promoted source did not contain expected fix")

        job_dir = fixture_root / ".socra" / "jobs" / job_id
        events_path = job_dir / "events.jsonl"
        artifacts = {
            "events_jsonl": events_path,
            "dry_run_diff": job_dir / "artifacts" / "tasks" / "task-002" / "dry-run-diff.md",
            "promotion_patch_bundle": job_dir / "artifacts" / "tasks" / "task-002" / "promotion-patch-bundle.json",
            "promotion_apply_receipt": job_dir / "artifacts" / "tasks" / "task-002" / "promotion-apply" / "promotion-apply-receipt.json",
            "promoted_source": source_path,
        }
        elapsed_ms = int(round((time.monotonic() - start) * 1000))
        step_ms = {str(step["label"]): int(step["elapsed_ms"]) for step in steps}
        fixture_prep_ms = sum(step_ms.get(label, 0) for label in ["git init", "git add", "git commit fixture"])
        wydcode_install_ms = int(round(args.socra_install_seconds * 1000))
        wydcode_init_ms = step_ms.get("wydcode init", 0)
        wydcode_setup_ms = wydcode_install_ms + wydcode_init_ms
        fix_loop_ms = sum(
            step_ms.get(label, 0)
            for label in ["wydcode fix", "wydcode review", "wydcode approve", "wydcode promote", "npm test real tree"]
        )
        prerequisite_setup_ms = None if args.prerequisite_setup_seconds is None else int(round(args.prerequisite_setup_seconds * 1000))
        receipt = {
            "schema_version": 1,
            "receipt_scope": args.receipt_scope,
            "run_id": run_id,
            "status": "passed",
            "elapsed_ms": elapsed_ms,
            "elapsed_seconds": round(elapsed_ms / 1000, 3),
            "timing_contract": {
                "budget_definition": "The five-minute setup budget governs wydcode setup only: wydcode install time when measured separately plus wydcode init. Prerequisite setup and model-dependent fix-loop time are reported but not counted against that budget.",
                "prerequisite_setup_ms": prerequisite_setup_ms,
                "prerequisite_setup_seconds": None if prerequisite_setup_ms is None else round(prerequisite_setup_ms / 1000, 3),
                "fixture_prep_ms": fixture_prep_ms,
                "fixture_prep_seconds": round(fixture_prep_ms / 1000, 3),
                "wydcode_install_ms": wydcode_install_ms,
                "wydcode_init_ms": wydcode_init_ms,
                "wydcode_setup_ms": wydcode_setup_ms,
                "wydcode_setup_seconds": round(wydcode_setup_ms / 1000, 3),
                "wydcode_setup_under_five_minutes": wydcode_setup_ms <= 300_000,
                "fix_loop_ms": fix_loop_ms,
                "fix_loop_seconds": round(fix_loop_ms / 1000, 3),
                "total_script_ms": elapsed_ms,
                "total_script_seconds": round(elapsed_ms / 1000, 3),
            },
            "under_five_minutes": wydcode_setup_ms <= 300_000,
            "endpoint": args.endpoint,
            "model": args.model,
            "machine_prerequisites": {
                "preinstalled_versions": detected_prerequisites(),
                "notes": args.prerequisite_note,
            },
            "fixture_root": str(fixture_root),
            "job_id": job_id,
            "task_id": "task-002",
            "steps": steps,
            "artifact_hashes": {name: sha256_file(path) for name, path in artifacts.items()},
            "events_of_interest": event_subset(events_path),
            "final_source": final_source,
            "workdir_retained": retained_workdir,
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        print(f"receipt: {args.out}")
        print(f"elapsed_seconds: {receipt['elapsed_seconds']}")
        print(f"wydcode_setup_seconds: {receipt['timing_contract']['wydcode_setup_seconds']}")
        print(f"wydcode_setup_under_five_minutes: {receipt['timing_contract']['wydcode_setup_under_five_minutes']}")
        print(f"fix_loop_seconds: {receipt['timing_contract']['fix_loop_seconds']}")
        print(f"fixture_root: {fixture_root}")
        return 0
    finally:
        if temp_dir is not None and not args.keep_workdir:
            temp_dir.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
