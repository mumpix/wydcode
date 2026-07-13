#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo.resolve()))

    from socra_harness.events import read_events

    with tempfile.TemporaryDirectory() as raw:
        root = Path(raw)
        path = root / "events.jsonl"
        rows = [{"event": "first"}, {"event": "second"}, {"event": "third"}]
        path.write_text(
            "\n".join([json.dumps(rows[0]), "not-json", json.dumps(rows[1]), json.dumps(rows[2])]) + "\n",
            encoding="utf-8",
        )
        assert read_events(path, limit=0) == []
        assert read_events(path, limit=1) == [rows[2]]
        assert read_events(path, limit=3) == rows[1:]
        assert read_events(root / "missing.jsonl", limit=0) == []
    print("probe passed: zero bound empty and positive bounds preserve newest-event order")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
