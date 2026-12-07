"""Versioned shared memory with compare-and-swap (PLAN.md §6 as changed by §9 / R1).

PLAN v0.1 checked the version and then os.replace'd; review/evidence/verify-review-2026-12-06T181114.txt
showed that loses writes (4/5) or crashes (1/5). Here the check and the write happen while holding an
exclusive lock file created with O_CREAT|O_EXCL, so only one writer at a time can compare and swap.

Every committed version is also kept as <name>.v<N>.json next to the file, and one line per
attempt (committed or rejected) goes to <name>.history.jsonl.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import threading
import time


class StaleWrite(Exception):
    def __init__(self, expected: int, found: int, writer: str):
        super().__init__(f"stale write by {writer}: expected version {expected}, found {found}")
        self.expected, self.found, self.writer = expected, found, writer


class LockTimeout(Exception):
    pass


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


class VersionedStore:
    def __init__(self, path, default: dict | None = None, lock_timeout: float = 10.0,
                 stale_lock_seconds: float = 60.0):
        self.path = pathlib.Path(path)
        self.lock = self.path.with_name(self.path.name + ".lock")
        self.history = self.path.with_name(self.path.stem + ".history.jsonl")
        self.default = default if default is not None else {}
        self.lock_timeout, self.stale_lock_seconds = lock_timeout, stale_lock_seconds

    # ---- read (no lock: os.replace is atomic, but Windows may refuse while a swap is in progress) ----
    def read(self) -> tuple[int, dict]:
        for _ in range(50):
            try:
                if not self.path.exists():
                    return 0, json.loads(json.dumps(self.default))
                doc = json.loads(self.path.read_text(encoding="utf-8"))
                return doc["version"], doc["data"]
            except PermissionError:
                time.sleep(0.02)
        raise PermissionError(f"could not read {self.path}")

    # ---- lock ----
    def _acquire(self, writer: str) -> None:
        deadline = time.monotonic() + self.lock_timeout
        while True:
            try:
                fd = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, json.dumps({"writer": writer, "at": _now(), "pid": os.getpid()}).encode())
                os.close(fd)
                return
            except FileExistsError:
                try:
                    age = time.time() - self.lock.stat().st_mtime
                    if age > self.stale_lock_seconds:         # holder crashed; record and break it
                        self.lock.unlink(missing_ok=True)
                        self._log({"event": "stale_lock_broken", "writer": writer, "age_s": round(age, 1)})
                        continue
                except FileNotFoundError:
                    continue
                if time.monotonic() > deadline:
                    raise LockTimeout(f"{writer}: lock {self.lock} held > {self.lock_timeout}s")
                time.sleep(0.01)

    def _release(self) -> None:
        self.lock.unlink(missing_ok=True)

    def _log(self, rec: dict) -> None:
        rec = {"at": _now(), **rec}
        with open(self.history, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")

    # ---- compare-and-swap ----
    def cas_write(self, expected_version: int, data: dict, writer: str) -> int:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._acquire(writer)
        try:
            found, _ = self.read()
            if found != expected_version:
                self._log({"event": "rejected_stale", "writer": writer, "expected": expected_version,
                           "found": found})
                raise StaleWrite(expected_version, found, writer)
            new = found + 1
            doc = {"version": new, "updated": _now(), "writer": writer, "data": data}
            body = json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True)
            tmp = self.path.with_name(f"{self.path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
            tmp.write_text(body, encoding="utf-8")
            for i in range(50):                               # a reader may hold the file open briefly
                try:
                    os.replace(tmp, self.path)
                    break
                except PermissionError:
                    if i == 49:
                        raise
                    time.sleep(0.02)
            self.path.with_name(f"{self.path.stem}.v{new}.json").write_text(body, encoding="utf-8")
            self._log({"event": "committed", "writer": writer, "version": new,
                       "sha256": hashlib.sha256(body.encode()).hexdigest()[:16]})
            return new
        finally:
            self._release()

    def update(self, fn, writer: str, max_rebases: int = 1, after_read=None, start=None) -> dict:
        """Read, apply fn(data) -> data, CAS-write. On StaleWrite, re-read the NEWER version and re-apply
        fn to it (a rebase, not an identical retry); at most max_rebases times, then give up.
        after_read(writer, version) is a test/trigger hook called between read and write.
        start=(version, data) makes the first attempt compare against an EARLIER read (PLAN S1)."""
        attempts = []
        for attempt in range(max_rebases + 1):
            v, data = start if (start is not None and attempt == 0) else self.read()
            if after_read and attempt == 0:
                after_read(writer, v)
            try:
                new = self.cas_write(v, fn(data), writer)
                attempts.append({"read": v, "result": f"committed v{new}"})
                return {"ok": True, "version": new, "attempts": attempts}
            except StaleWrite as e:
                attempts.append({"read": v, "result": f"StaleWrite (found v{e.found})"})
        return {"ok": False, "version": None, "attempts": attempts}
