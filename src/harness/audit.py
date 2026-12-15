"""Append-only audit log (principle 6).

Both the router and the policy engine write every decision here. The interface
has no update or delete. The file implementation hash-chains records so
tampering is detectable (`verify`). Payloads must never contain prompt or
document content: log ids, classes, hashes and sizes only.
"""
from __future__ import annotations

import hashlib
import json
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from . import telemetry

GENESIS = "0" * 64


@dataclass(frozen=True)
class AuditEvent:
    kind: str                      # e.g. "policy.decision", "route.decision"
    actor: str                     # user id (the human the agent acts for)
    outcome: str                   # allow | deny | require_approval | routed | refused | error
    data: dict[str, Any] = field(default_factory=dict)
    agent: str | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    ts: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    trace_id: str | None = None


@dataclass(frozen=True)
class AuditRecord:
    event: AuditEvent
    prev_hash: str
    hash: str


class AuditLog(Protocol):
    def append(self, event: AuditEvent) -> AuditRecord: ...
    def records(self) -> list[AuditRecord]: ...
    def verify(self) -> bool: ...


def _digest(event: AuditEvent, prev_hash: str) -> str:
    body = json.dumps(event.__dict__, sort_keys=True, default=str)
    return hashlib.sha256((prev_hash + body).encode()).hexdigest()


class InMemoryAuditLog:
    def __init__(self) -> None:
        self._records: list[AuditRecord] = []
        self._lock = threading.Lock()

    def append(self, event: AuditEvent) -> AuditRecord:
        if event.trace_id is None:
            event = AuditEvent(**{**event.__dict__, "trace_id": telemetry.current_trace_id()})
        with self._lock:
            prev = self._records[-1].hash if self._records else GENESIS
            rec = AuditRecord(event, prev, _digest(event, prev))
            self._records.append(rec)
            self._persist(rec)  # inside the lock: file order == chain order
        telemetry.record_event("audit.append", kind=event.kind, outcome=event.outcome, id=event.id)
        return rec

    def _persist(self, rec: AuditRecord) -> None:
        pass

    def records(self) -> list[AuditRecord]:
        return list(self._records)

    def verify(self) -> bool:
        prev = GENESIS
        for r in self._records:
            if r.prev_hash != prev or r.hash != _digest(r.event, prev):
                return False
            prev = r.hash
        return True


class JsonlAuditLog(InMemoryAuditLog):
    """Durable variant: one JSON line per record, opened append-only.

    Production would write to WORM/object-lock storage; this is the seam.
    """

    def __init__(self, path: str | Path) -> None:
        super().__init__()
        self.path = Path(path)
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                d = json.loads(line)
                self._records.append(AuditRecord(AuditEvent(**d["event"]), d["prev_hash"], d["hash"]))

    def _persist(self, rec: AuditRecord) -> None:
        line = {"event": rec.event.__dict__, "prev_hash": rec.prev_hash, "hash": rec.hash}
        with self.path.open("a") as f:
            f.write(json.dumps(line, default=str) + "\n")
