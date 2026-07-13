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
        root = Path(raw)
        missing = root / "missing.jsonl"
        chat = root / "chat.jsonl"
        rows = [
            {"role": "user", "content": "first"},
            {"role": "tool", "content": "ignored"},
            {"role": "assistant", "content": "second"},
            {"role": "system", "content": "third"},
        ]
        chat.write_text(
            json.dumps(rows[0])
            + "\nnot-json\n"
            + "\n".join(json.dumps(row) for row in rows[1:])
            + "\n",
            encoding="utf-8",
        )

        assert read_chat(missing, limit=1) == []
        assert read_chat(chat, limit=-1) == []
        assert read_chat(chat, limit=0) == []
        assert read_chat(chat, limit=1) == [rows[3]]
        assert read_chat(chat, limit=2) == [rows[2], rows[3]]


if __name__ == "__main__":
    main()
