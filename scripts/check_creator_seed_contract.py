#!/usr/bin/env python3
from __future__ import annotations

import json
from unittest.mock import patch

from socra_harness.job.manager import call_creator_model


class Response:
    def __init__(self, payload: dict):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def main() -> int:
    captured = []

    def fake_urlopen(request, timeout):
        captured.append(json.loads(request.data.decode()))
        return Response({"model": "fixture", "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}], "usage": {}})

    with patch("urllib.request.urlopen", fake_urlopen):
        seeded = call_creator_model({"endpoint": "http://fixture/v1", "seed": 20260711}, [{"role": "user", "content": "x"}], json_mode=False)
        unseeded = call_creator_model({"endpoint": "http://fixture/v1"}, [{"role": "user", "content": "x"}], json_mode=False)

    assert captured[0]["seed"] == 20260711
    assert "seed" not in captured[1]
    assert seeded["request_seed"] == 20260711
    assert unseeded["request_seed"] is None
    print(json.dumps({"seed_transmitted": True, "unseeded_omitted": True, "request_seed_recorded": True}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
