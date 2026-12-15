import dataclasses

import pytest

from harness.audit import AuditEvent, InMemoryAuditLog, JsonlAuditLog


def ev(i):
    return AuditEvent("k", "alice", "allow", {"i": i})


def test_chain_detects_tampering():
    log = InMemoryAuditLog()
    for i in range(3):
        log.append(ev(i))
    assert log.verify()
    log._records[1] = dataclasses.replace(log._records[1], event=ev(99))
    assert not log.verify()


def test_interface_is_append_only():
    assert not any(hasattr(InMemoryAuditLog, n) for n in ("update", "delete", "remove", "clear"))
    with pytest.raises(dataclasses.FrozenInstanceError):
        log = InMemoryAuditLog()
        log.append(ev(0)).event.outcome = "deny"


def test_jsonl_persists_and_reloads(tmp_path):
    p = tmp_path / "a.audit.jsonl"
    log = JsonlAuditLog(p)
    log.append(ev(1)); log.append(ev(2))
    again = JsonlAuditLog(p)
    assert len(again.records()) == 2 and again.verify()
    again.append(ev(3))
    assert JsonlAuditLog(p).verify()
