"""The audit log must be C-18 correct and must not block the event loop.

Live run 2026-11-08 (RL-44): Home Assistant flagged ``open`` calls from
``audit.py`` inside the event loop. Writes are now deferred to a private
single-worker thread when the log is bound to a site; the chain, the sequence
numbers and the in-memory records are still built synchronously.
"""

from __future__ import annotations

import json

from custom_components.fleetassistant.audit import AuditLog


def _records(path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_writes_are_inline_by_default(tmp_path) -> None:
    path = tmp_path / "audit.jsonl"
    audit = AuditLog(path)
    audit.append("price.resolve", {"import": 0.31})
    assert len(_records(path)) == 1


def test_deferred_writes_keep_order_and_flush_in_one_go(tmp_path) -> None:
    path = tmp_path / "audit.jsonl"
    audit = AuditLog(path, defer_writes=True)
    for index in range(50):
        audit.append("dispatch.tick", {"index": index})
    audit.flush()

    stored = _records(path)
    assert [record["payload"]["index"] for record in stored] == list(range(50))
    assert [record["seq"] for record in stored] == list(range(50))


def test_deferred_log_still_verifies_after_reload(tmp_path) -> None:
    path = tmp_path / "audit.jsonl"
    audit = AuditLog(path, defer_writes=True)
    audit.append("haeo.apply", {"status": "applied"})
    audit.append("price.resolve", {"import": 0.31})
    audit.flush()
    audit.close()

    reloaded = AuditLog(path)
    assert len(reloaded) == 2
    assert reloaded.verify() is True


def test_close_releases_the_writer_and_keeps_the_file(tmp_path) -> None:
    path = tmp_path / "audit.jsonl"
    audit = AuditLog(path, defer_writes=True)
    audit.append("control.adapters", {"adapters": []})
    audit.close()
    assert len(_records(path)) == 1
    # A second append after close writes inline instead of raising.
    audit.append("control.adapters", {"adapters": []})
    assert len(_records(path)) == 2


def test_memory_only_log_defers_nothing(tmp_path) -> None:
    audit = AuditLog(defer_writes=True)
    audit.append("control.adapters", {"adapters": []})
    audit.flush()
    assert len(audit) == 1
