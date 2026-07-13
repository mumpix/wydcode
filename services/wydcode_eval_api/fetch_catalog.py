#!/usr/bin/env python3
"""Fetch and sanitize the official SWE-bench Multilingual JS/TS catalog."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import urllib.parse
import urllib.request

from server import JS_TS_REPOS, canonical


DATASET = "SWE-bench/SWE-bench_Multilingual"
API = "https://datasets-server.huggingface.co/rows"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for offset in range(0, 300, 100):
        query = urllib.parse.urlencode({
            "dataset": DATASET,
            "config": "default",
            "split": "test",
            "offset": offset,
            "length": 100,
        })
        with urllib.request.urlopen(f"{API}?{query}", timeout=60) as response:
            page = json.loads(response.read().decode())
        rows.extend(item["row"] for item in page["rows"])
    tasks = []
    for row in rows:
        if row.get("repo") not in JS_TS_REPOS:
            continue
        tasks.append({
            "instance_id": row["instance_id"],
            "repo": row["repo"],
            "base_commit": row["base_commit"],
            "problem_statement": row["problem_statement"],
            "created_at": row.get("created_at"),
            "version": row.get("version"),
        })
    tasks.sort(key=lambda item: item["instance_id"])
    if len(tasks) != 43 or len({task["repo"] for task in tasks}) != 7:
        raise SystemExit(f"expected 43 tasks across 7 repositories, got {len(tasks)} across {len({task['repo'] for task in tasks})}")
    payload = {
        "schema_version": 1,
        "source": DATASET,
        "source_split": "test",
        "gold_patches_included": False,
        "test_patches_included": False,
        "tasks": tasks,
    }
    encoded = canonical(payload)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(encoded)
    print(json.dumps({
        "output": str(args.output),
        "tasks": len(tasks),
        "repositories": len({task["repo"] for task in tasks}),
        "sha256": hashlib.sha256(encoded).hexdigest(),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
