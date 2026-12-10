"""Sonarr + Radarr connector — read-only queue (downloading now) + calendar (next 7 days).

One module for both: identical /api/v3 surface, only base URL + key differ. X-Api-Key header,
egress-guarded like every connector. Keys live in the box .env.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from jarvis.config import get_settings
from jarvis.security.egress import allowed, guarded_request

App = Literal["sonarr", "radarr"]


def _conf(app: App) -> tuple[str, str]:
    s = get_settings()
    if app == "sonarr":
        return s.sonarr_url.rstrip("/"), s.sonarr_api_key
    return s.radarr_url.rstrip("/"), s.radarr_api_key


def _get(app: App, path: str, *, timeout: float = 8.0) -> Any:
    base, key = _conf(app)
    if not key:
        raise ValueError(f"{app} api key not configured")
    host = base.split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0]
    if not allowed(host):
        raise ValueError(f"egress to {host} not allowlisted")
    resp = guarded_request(f"{base}/api/v3{path}", headers={"X-Api-Key": key}, timeout=timeout)
    try:
        return json.loads(resp.read())
    finally:
        close = getattr(resp, "close", None)
        if callable(close):
            close()


def reachable(app: App) -> bool:
    try:
        return bool(_get(app, "/system/status", timeout=5.0).get("version"))
    except Exception:  # noqa: BLE001 — any error → unreachable
        return False


def queue(app: App, limit: int = 10) -> list[dict[str, Any]]:
    """What's downloading right now (title, status, time left, % done)."""
    d = _get(app, f"/queue?pageSize={limit}&includeUnknownSeriesItems=true")
    records = d.get("records") if isinstance(d, dict) else []
    out = []
    for r in (records or [])[:limit]:
        size, left = float(r.get("size") or 0), float(r.get("sizeleft") or 0)
        pct = max(0.0, min(100.0, round((1 - left / size) * 100, 1))) if size > 0 else 0.0
        out.append({
            "title": r.get("title") or "?",
            "status": r.get("status") or "?",
            "time_left": r.get("timeleft") or "—",
            "done_pct": pct,
        })
    return out


def upcoming(app: App, days: int = 7, limit: int = 12) -> list[dict[str, Any]]:
    """The next `days` of releases — airing episodes (Sonarr) / movie releases (Radarr)."""
    start = datetime.now(UTC).date()
    end = start + timedelta(days=days)
    rows = _get(app, f"/calendar?start={start}&end={end}&includeSeries=true")
    if not isinstance(rows, list):
        return []
    out = []
    for r in rows[:limit]:
        if not isinstance(r, dict):
            continue
        if app == "sonarr":
            series = (r.get("series") or {}).get("title", "?")
            season = int(r.get("seasonNumber") or 0)
            episode = int(r.get("episodeNumber") or 0)
            label = f"{series} S{season:02d}E{episode:02d}"
            when = (r.get("airDateUtc") or r.get("airDate") or "")[:10]
        else:
            label = r.get("title", "?")
            when = (r.get("digitalRelease") or r.get("inCinemas") or "")[:10]
        out.append({"title": label, "date": when})
    return out
