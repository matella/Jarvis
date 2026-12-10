"""Unit + gateway route tests for container listing (`GET /api/containers`, consumed by Aegis)."""

from __future__ import annotations

import subprocess

import pytest
from starlette.testclient import TestClient

import jarvis.gateway.app as appmod
from jarvis.ingest.reconcile import list_containers, parse_ps


def test_parse_ps_extracts_name_state_status_sorted() -> None:
    out = parse_ps(
        '{"Names":"storm-codex","State":"running","Status":"Up 3 days"}\n'
        '{"Names":"old","State":"Exited","Status":"Exited (0) 2 hours ago"}\n'
    )
    assert out == [
        {"name": "old", "state": "exited", "status": "Exited (0) 2 hours ago"},
        {"name": "storm-codex", "state": "running", "status": "Up 3 days"},
    ]


def test_parse_ps_skips_blank_malformed_and_non_dict_lines() -> None:
    assert parse_ps('\n   \n{not json}\n123\n["list"]\n') == []


def test_parse_ps_skips_entries_without_name() -> None:
    assert parse_ps('{"State":"running","Status":"Up"}\n') == []


def test_list_containers_omits_context_when_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict = {}

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        seen["timeout"] = kw.get("timeout")
        return subprocess.CompletedProcess(
            cmd, 0, stdout='{"Names":"redis","State":"running","Status":"Up 1h"}\n', stderr=""
        )

    monkeypatch.setattr("jarvis.ingest.reconcile.subprocess.run", fake_run)
    rows = list_containers("", timeout=7)
    assert rows == [{"name": "redis", "state": "running", "status": "Up 1h"}]
    assert "--context" not in seen["cmd"]
    assert seen["timeout"] == 7


def test_gateway_containers_endpoint_happy_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "jarvis.ingest.reconcile.list_containers",
        lambda ctx, timeout=10: [{"name": "nginx", "state": "running", "status": "Up 2d"}],
    )
    resp = TestClient(appmod.app).get("/api/containers")
    assert resp.status_code == 200
    assert resp.json() == {
        "containers": [{"name": "nginx", "state": "running", "status": "Up 2d"}]
    }


def test_gateway_containers_degrades_without_500_or_internal_leak(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(ctx, timeout=10):
        raise subprocess.CalledProcessError(1, ["docker", "--context", "secret-ctx", "ps"])

    monkeypatch.setattr("jarvis.ingest.reconcile.list_containers", boom)
    resp = TestClient(appmod.app).get("/api/containers")
    assert resp.status_code == 200
    body = resp.json()
    assert body["containers"] == []
    assert body["error"] == "docker unavailable"
    assert "secret-ctx" not in body["error"]
