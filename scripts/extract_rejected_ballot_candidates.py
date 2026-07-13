#!/usr/bin/env python3
"""Extract voteable diffs from model artifacts rejected before checkpointing."""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESULTS = ROOT / "docs" / "stress_tests" / "generated" / "model_tier_sweep_v1"
DEFAULT_MANIFEST = ROOT / "docs" / "preregistrations" / "model_tier_sweep_v1" / "compiled_manifest_v1.json"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    cells = {cell["cell_id"]: cell for cell in manifest["cells"]}
    extracted: list[dict[str, Any]] = []

    for result_path in sorted(args.results.glob("cells/*/result.json")):
        if (result_path.parent / "candidate.diff").exists():
            continue
        result = json.loads(result_path.read_text(encoding="utf-8"))
        cell = cells[result["cell_id"]]
        declared_file = cell["task"]["declared_file"]
        repo = result_path.parent / "repo"
        original = repo / declared_file
        artifacts = list((repo / ".socra" / "jobs").glob(f"*/sandbox/tasks/*/{declared_file}"))
        if len(artifacts) != 1:
            raise SystemExit(f"expected one rejected artifact for {result['cell_id']}, found {len(artifacts)}")
        artifact = artifacts[0]
        original_text = original.read_text(encoding="utf-8", errors="replace")
        artifact_text = artifact.read_text(encoding="utf-8", errors="replace")
        diff = "".join(difflib.unified_diff(
            original_text.splitlines(True), artifact_text.splitlines(True),
            fromfile=f"a/{declared_file}", tofile=f"b/{declared_file}",
        ))
        if not diff.strip():
            raise SystemExit(f"rejected artifact made no source change: {result['cell_id']}")

        diff_path = result_path.parent / "rejected-candidate.diff"
        diff_path.write_text(diff, encoding="utf-8")
        receipt = {
            "schema_version": 1,
            "receipt_type": "rejected_model_artifact_ballot_extraction",
            "cell_id": result["cell_id"],
            "classification_unchanged": result["classification"],
            "declared_file": declared_file,
            "original_sha256": sha256_bytes(original_text.encode()),
            "artifact_sha256": sha256_bytes(artifact_text.encode()),
            "diff_sha256": sha256_bytes(diff.encode()),
            "second_model_attempt": False,
            "sealed_result_modified": False,
        }
        receipt_path = result_path.parent / "rejected-candidate-receipt.json"
        receipt_path.write_bytes(canonical(receipt))
        extracted.append({"cell_id": result["cell_id"], "diff_sha256": receipt["diff_sha256"]})

    print(json.dumps({"extracted": extracted, "count": len(extracted)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
