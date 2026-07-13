#!/usr/bin/env python3
"""Lease patches and evaluate them with the official SWE-bench harness.

This process must run inside a dedicated disposable VM. The API service never
executes submitted code; this worker is the only component with Docker access.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
import time
from typing import Any
import urllib.error
import urllib.request


DATASET = "SWE-bench/SWE-bench_Multilingual"
MODEL_NAME = "wydcode-blind-campaign"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def api(base: str, path: str, token: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    body = canonical(payload) if payload is not None else None
    request = urllib.request.Request(
        base.rstrip("/") + path,
        data=body,
        headers={"authorization": f"Bearer {token}", "content-type": "application/json"},
        method="POST" if payload is not None else "GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        detail = error.read().decode(errors="replace")[:2000]
        raise RuntimeError(f"API {error.code} for {path}: {detail}") from error


def tree_sha256(root: Path) -> str:
    digest = hashlib.sha256()
    if not root.exists():
        return digest.hexdigest()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(str(path.relative_to(root)).encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def require_sandbox(marker: Path) -> None:
    if not marker.is_file() or marker.read_text().strip() != "wydcode-swebench-sandbox-v1":
        raise SystemExit(
            f"refusing to execute untrusted patches: create {marker} inside the dedicated disposable VM"
        )
    subprocess.run(["docker", "info"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def heartbeat(stop: threading.Event, base: str, token: str, cell_id: str, lease_token: str, interval: int) -> None:
    while not stop.wait(interval):
        try:
            api(base, f"/v1/worker/cells/{cell_id}/heartbeat", token, {"lease_token": lease_token})
        except Exception as error:
            print(json.dumps({"event": "heartbeat_failed", "cell_id": cell_id, "error": str(error)}), flush=True)


def evaluate(lease: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    run_id = f"{lease['cell_id']}-a{lease['attempt']}"
    run_root = args.work_root / run_id
    run_root.mkdir(parents=True, exist_ok=False)
    prediction_path = run_root / "prediction.jsonl"
    prediction_path.write_bytes(canonical({
        "instance_id": lease["instance_id"],
        "model_name_or_path": MODEL_NAME,
        "model_patch": lease["patch"],
    }))
    command = [
        str(args.python), "-m", "swebench.harness.run_evaluation",
        "--dataset_name", DATASET,
        "--split", "test",
        "--predictions_path", str(prediction_path),
        "--instance_ids", lease["instance_id"],
        "--max_workers", "1",
        "--timeout", str(args.test_timeout),
        "--cache_level", "none",
        "--clean", "true",
        "--namespace", args.namespace,
        "--run_id", run_id,
    ]
    started = time.time()
    process = subprocess.run(
        command,
        cwd=args.swebench_root,
        text=True,
        capture_output=True,
        timeout=args.cell_timeout,
        env={**os.environ, "PYTHONUNBUFFERED": "1"},
    )
    (run_root / "stdout.log").write_text(process.stdout)
    (run_root / "stderr.log").write_text(process.stderr)
    report_path = args.swebench_root / "logs" / "run_evaluation" / run_id / MODEL_NAME / lease["instance_id"] / "report.json"
    report: dict[str, Any] = {}
    if report_path.is_file():
        loaded = json.loads(report_path.read_text())
        if isinstance(loaded, dict):
            report = loaded
    instance = report.get(lease["instance_id"], {}) if isinstance(report, dict) else {}
    resolved = bool(instance.get("resolved")) if isinstance(instance, dict) else False
    if report_path.is_file():
        status = "resolved" if resolved else "unresolved"
    else:
        status = "environment_error"
    log_root = report_path.parent if report_path.parent.exists() else run_root
    return {
        "status": status,
        "evaluator": "swebench-multilingual-official-container-in-disposable-vm",
        "image": str(instance.get("instance_image", ""))[:240] if isinstance(instance, dict) else "",
        "report": {
            "instance_id": lease["instance_id"],
            "resolved": resolved,
            "harness_exit_code": process.returncode,
            "wall_seconds": round(time.time() - started, 3),
            "official_report": report,
            "stdout_tail": process.stdout[-4000:],
            "stderr_tail": process.stderr[-4000:],
        },
        "logs_sha256": tree_sha256(log_root),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-base", default=os.environ.get("WYDCODE_EVAL_API_BASE"))
    parser.add_argument("--worker-token", default=os.environ.get("WYDCODE_EVAL_WORKER_TOKEN"))
    parser.add_argument("--swebench-root", type=Path, required=True)
    parser.add_argument("--python", type=Path, default=Path("python3"))
    parser.add_argument("--work-root", type=Path, default=Path("/var/tmp/wydcode-eval"))
    parser.add_argument("--sandbox-marker", type=Path, default=Path("/etc/wydcode-swebench-sandbox"))
    parser.add_argument("--namespace", default="none")
    parser.add_argument("--test-timeout", type=int, default=1800)
    parser.add_argument("--cell-timeout", type=int, default=7200)
    parser.add_argument("--heartbeat-seconds", type=int, default=600)
    parser.add_argument("--poll-seconds", type=int, default=15)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if not args.api_base or not args.worker_token:
        raise SystemExit("WYDCODE_EVAL_API_BASE and WYDCODE_EVAL_WORKER_TOKEN are required")
    require_sandbox(args.sandbox_marker)
    args.work_root.mkdir(parents=True, exist_ok=True)
    while True:
        lease = api(args.api_base, "/v1/worker/lease", args.worker_token, {})
        if not lease.get("available"):
            if args.once:
                return 0
            time.sleep(args.poll_seconds)
            continue
        stop = threading.Event()
        thread = threading.Thread(
            target=heartbeat,
            args=(stop, args.api_base, args.worker_token, lease["cell_id"], lease["lease_token"], args.heartbeat_seconds),
            daemon=True,
        )
        thread.start()
        try:
            result = evaluate(lease, args)
        except subprocess.TimeoutExpired as error:
            result = {
                "status": "environment_error",
                "evaluator": "swebench-multilingual-official-container-in-disposable-vm",
                "image": "",
                "report": {"error": "cell_timeout", "timeout_seconds": error.timeout},
                "logs_sha256": hashlib.sha256(b"").hexdigest(),
            }
        except Exception as error:
            result = {
                "status": "environment_error",
                "evaluator": "swebench-multilingual-official-container-in-disposable-vm",
                "image": "",
                "report": {"error": type(error).__name__, "detail": str(error)[:4000]},
                "logs_sha256": hashlib.sha256(b"").hexdigest(),
            }
        finally:
            stop.set()
            thread.join(timeout=5)
        result["lease_token"] = lease["lease_token"]
        completed = api(
            args.api_base,
            f"/v1/worker/cells/{lease['cell_id']}/complete",
            args.worker_token,
            result,
        )
        print(json.dumps({"event": "cell_complete", **completed}), flush=True)
        if args.once:
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
