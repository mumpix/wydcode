#!/usr/bin/env python3
"""Regression check for deterministic exact-recurrence key compilation."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "scripts" / "compile_exact_recurrence_keys.py"
FIXTURE = ROOT / "docs" / "preregistrations" / "exact_recurrence_compiler_fixture_v1.jsonl"


def compile_once(target: Path) -> bytes:
    subprocess.run(
        [sys.executable, str(COMPILER), "--input", str(FIXTURE), "--output", str(target)],
        check=True,
    )
    return target.read_bytes()


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="recurrence-compiler-") as raw:
        directory = Path(raw)
        outputs = [compile_once(directory / f"run-{index}.json") for index in range(3)]

    if not (outputs[0] == outputs[1] == outputs[2]):
        raise SystemExit("compiler output is not byte-identical over three runs")

    result = json.loads(outputs[0])
    assert result["cards_seen"] == 2
    assert result["assignable"] == 1
    assert result["unassignable"] == 1
    assigned = result["rows"][0]
    assert assigned["recurrence_key"]["canonical_repository_identity"] == "github.com/owner/repo"
    assert assigned["recurrence_key"]["repository_relative_owning_production_path"] == "src/parser.ts"
    assert result["rows"][1]["status"] == "recurrence_key_unassignable"
    print(
        json.dumps(
            {
                "status": "pass",
                "runs": 3,
                "output_sha256": hashlib.sha256(outputs[0]).hexdigest(),
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
