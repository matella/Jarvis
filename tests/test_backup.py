"""Durability unit tests — backup retention selection and local-only backup. No DB/docker."""

from __future__ import annotations

import os
import subprocess

import pytest

from jarvis.ops import backup
from jarvis.ops.backup import _files_to_prune


def test_retention_keeps_newest_n() -> None:
    files = [
        "jarvis-20260101T000000Z.sql.gz",
        "jarvis-20260103T000000Z.sql.gz",
        "jarvis-20260102T000000Z.sql.gz",
        "jarvis-20260104T000000Z.sql.gz",
    ]
    prune = _files_to_prune(files, keep=2)
    # newest two kept (04, 03); oldest two pruned (02, 01)
    assert sorted(prune) == [
        "jarvis-20260101T000000Z.sql.gz",
        "jarvis-20260102T000000Z.sql.gz",
    ]


def test_retention_keep_all_when_under_limit() -> None:
    files = ["jarvis-20260101T000000Z.sql.gz"]
    assert _files_to_prune(files, keep=14) == []


def test_run_backup_skips_remote_ssh_when_unset(
    monkeypatch: pytest.MonkeyPatch, tmp_path,
) -> None:
    (tmp_path / "jarvis-20250101T000000Z.sql.gz").write_bytes(b"old")
    (tmp_path / "jarvis-20250102T000000Z.sql.gz").write_bytes(b"older")

    cfg = type("S", (), {
        "docker_context": "",
        "postgres_container": "pg",
        "postgres_user": "u",
        "postgres_db": "db",
        "backup_offbox_dir": str(tmp_path),
        "backup_remote_dir": "/backups",
        "backup_retention_count": 1,
        "remote_ssh": "",
    })()
    cmds: list[list[str]] = []
    events: list = []

    def fake_run(cmd, **kw):
        cmds.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 0, stdout=b"-- sql dump\n")

    monkeypatch.setattr(backup, "get_settings", lambda: cfg)
    monkeypatch.setattr(backup.subprocess, "run", fake_run)
    monkeypatch.setattr(backup, "emit_event", events.append)

    res = backup.run_backup()
    assert len(cmds) == 1 and cmds[0][0] == "docker"  # no ssh invocation
    assert len(events) == 1 and events[0].type == "backup.completed"
    remaining = [f for f in os.listdir(tmp_path) if f.endswith(".sql.gz")]
    assert remaining == [res["file"]]
