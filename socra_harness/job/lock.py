from __future__ import annotations

import dataclasses
import json
import os
import time
from pathlib import Path
from typing import Any


class JobLockError(RuntimeError):
    pass


@dataclasses.dataclass
class JobLock:
    path: Path
    stale_after_seconds: int = 24 * 60 * 60

    def __enter__(self) -> JobLock:
        self.acquire()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.release()

    def acquire(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        while True:
            try:
                fd = os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                if self._remove_if_stale():
                    continue
                raise JobLockError(f"job is already locked: {self.path}") from None
            payload = {
                "pid": os.getpid(),
                "created_at": time.time(),
            }
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, indent=2) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            return

    def release(self) -> None:
        try:
            payload = self._read_payload()
            if int(payload.get("pid", -1)) == os.getpid():
                self.path.unlink()
        except FileNotFoundError:
            return
        except (OSError, ValueError):
            return

    def _read_payload(self) -> dict[str, Any]:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _remove_if_stale(self) -> bool:
        try:
            payload = self._read_payload()
            pid = int(payload.get("pid", -1))
            created_at = float(payload.get("created_at", 0))
        except (OSError, ValueError, json.JSONDecodeError):
            pid = -1
            created_at = 0

        if pid > 0 and self._pid_is_alive(pid):
            return False

        if created_at and time.time() - created_at < self.stale_after_seconds and pid > 0:
            return False

        try:
            self.path.unlink()
            return True
        except FileNotFoundError:
            return True
        except OSError:
            return False

    @staticmethod
    def _pid_is_alive(pid: int) -> bool:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True
