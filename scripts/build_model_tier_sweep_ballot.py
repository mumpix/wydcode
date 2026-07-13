#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "docs" / "preregistrations" / "model_tier_sweep_v1" / "compiled_manifest_v1.json"
TASK_ORDER = ("E1", "E2", "E3", "E4", "E5", "J1")
SEED = 20260711


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--public-output", type=Path, required=True)
    parser.add_argument("--reveal-output", type=Path, required=True)
    args = parser.parse_args()

    manifest = load(args.manifest)
    manifest_cells = {cell["cell_id"]: cell for cell in manifest["cells"]}
    result_files = sorted((args.results / "cells").glob("*/result.json"))
    if len(result_files) != 18:
        raise SystemExit(f"refusing partial ballot: expected 18 cell results, found {len(result_files)}")

    by_task: dict[str, list[tuple[dict[str, Any], dict[str, Any], str]]] = {task: [] for task in TASK_ORDER}
    seen: set[str] = set()
    for result_path in result_files:
        result = load(result_path)
        cell_id = str(result["cell_id"])
        if cell_id in seen or cell_id not in manifest_cells:
            raise SystemExit(f"unexpected or duplicate cell result: {cell_id}")
        seen.add(cell_id)
        cell = manifest_cells[cell_id]
        diff_path = result_path.parent / "candidate.diff"
        rejected_receipt = None
        if not diff_path.exists():
            diff_path = result_path.parent / "rejected-candidate.diff"
            receipt_path = result_path.parent / "rejected-candidate-receipt.json"
            if not diff_path.exists() or not receipt_path.exists():
                raise SystemExit(f"candidate diff missing: {cell_id}")
            rejected_receipt = load(receipt_path)
        diff = diff_path.read_text(encoding="utf-8")
        if not diff.strip():
            raise SystemExit(f"candidate diff empty: {cell_id}")
        diff_hash = sha256(diff.encode())
        if rejected_receipt is not None:
            if rejected_receipt.get("cell_id") != cell_id or rejected_receipt.get("diff_sha256") != diff_hash:
                raise SystemExit(f"rejected candidate receipt mismatch: {cell_id}")
            if rejected_receipt.get("second_model_attempt") is not False or rejected_receipt.get("sealed_result_modified") is not False:
                raise SystemExit(f"rejected candidate provenance invalid: {cell_id}")
        elif result.get("diff_sha256") != diff_hash:
            raise SystemExit(f"candidate diff hash mismatch: {cell_id}")
        by_task[cell["task"]["task_id"]].append((cell, result, diff))

    public_bugs: list[dict[str, Any]] = []
    reveal: dict[str, dict[str, str]] = {}
    for task_id in TASK_ORDER:
        rows = by_task[task_id]
        if len(rows) != 3:
            raise SystemExit(f"refusing partial task {task_id}: expected 3 candidates, found {len(rows)}")
        rng = random.Random(f"{SEED}:{task_id}")
        rng.shuffle(rows)
        candidates = []
        reveal[task_id] = {}
        for index, (cell, result, diff) in enumerate(rows):
            label = "ABC"[index]
            proposal_id = f"{task_id.lower()}-{sha256(diff.encode())[:10]}"
            candidates.append({
                "label": label,
                "proposal_id": proposal_id,
                "solution": diff,
                "solution_sha256": sha256(diff.encode()),
            })
            reveal[task_id][label] = cell["model"]["candidate_id"]
        task = rows[0][0]["task"]
        public_bugs.append({
            "task_id": task_id,
            "title": task["title"],
            "description": task["issue_summary"],
            "file": task["declared_file"],
            "candidates": candidates,
        })

    public = {
        "schema_version": 2,
        "status": "ready",
        "ballot_id": f"wydcode-tier-sweep-{manifest['content_sha256'][:12]}",
        "review_mode": "anonymous_best_solution_per_bug",
        "bug_count": 6,
        "candidates_per_bug": 3,
        "bugs": public_bugs,
    }
    serialized = json.dumps(public, sort_keys=True)
    if any(token in serialized for token in ("ornith", "gemma", "devstral", '"model"', '"gate"', '"probe"')):
        raise SystemExit("identity or outcome data leaked into public ballot")
    public["content_sha256"] = sha256(canonical_bytes(public))
    reveal_payload = {
        "schema_version": 1,
        "ballot_id": public["ballot_id"],
        "public_ballot_sha256": sha256(canonical_bytes(public)),
        "identities": reveal,
    }
    args.public_output.parent.mkdir(parents=True, exist_ok=True)
    args.reveal_output.parent.mkdir(parents=True, exist_ok=True)
    args.public_output.write_bytes(canonical_bytes(public))
    args.reveal_output.write_bytes(canonical_bytes(reveal_payload))
    print(json.dumps({
        "public": str(args.public_output),
        "public_sha256": sha256(args.public_output.read_bytes()),
        "reveal": str(args.reveal_output),
        "reveal_sha256": sha256(args.reveal_output.read_bytes()),
        "bugs": 6,
        "candidates": 18,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
