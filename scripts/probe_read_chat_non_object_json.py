from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from socra_harness.tui.app import read_chat


def main() -> None:
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "chat.jsonl"
        accepted = [
            {"role": "user", "content": "first"},
            {"role": "assistant", "content": "second"},
        ]
        rows = [
            json.dumps(accepted[0]),
            "[]",
            '"scalar"',
            "7",
            "true",
            "null",
            "not-json",
            json.dumps({"role": "tool", "content": "ignored"}),
            json.dumps(accepted[1]),
        ]
        path.write_text("\n".join(rows) + "\n", encoding="utf-8")

        assert read_chat(path, limit=10) == accepted
        assert read_chat(path, limit=1) == [accepted[1]]
        assert read_chat(path, limit=0) == []
        assert read_chat(path, limit=-1) == []


if __name__ == "__main__":
    main()
