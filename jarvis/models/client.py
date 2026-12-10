"""Ollama client wrapper.

Thin functions over the official `ollama` client, normalizing responses to plain dicts
(the library returns pydantic objects in newer versions, dicts in older). Kept as
module-level functions so the router — and tests — can call/monkeypatch them directly.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from ollama import Client

from jarvis.config import get_settings


@lru_cache
def get_client() -> Client:
    # Explicit timeout (passed through to httpx): the default client has none, so a stuck model
    # call would hang the chat turn indefinitely. On timeout it raises → graceful degrade.
    s = get_settings()
    return Client(host=s.ollama_url, timeout=s.ollama_timeout_s)


@lru_cache
def _get_fast_client() -> Client:
    """Short-timeout client for quick control/introspection calls (/api/ps, /api/tags, unload)."""
    s = get_settings()
    return Client(host=s.ollama_url, timeout=min(5.0, float(s.ollama_timeout_s)))


def _as_dict(obj: Any) -> dict:
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    return dict(obj)


def chat(
    model: str,
    messages: list[dict],
    *,
    num_ctx: int,
    keep_alive: str,
    format: str | dict | None = None,
    think: bool | None = None,
) -> dict:
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "options": {"num_ctx": num_ctx},
        "keep_alive": keep_alive,
    }
    if format is not None:
        kwargs["format"] = format
    # think=False disables qwen3's chain-of-thought — essential for mechanical structured tasks
    # (translation, tagging): with thinking ON + a JSON schema the model burns its whole budget
    # reasoning and often returns empty (~15s → fallback); OFF is a clean ~0.8s answer.
    if think is not None:
        kwargs["think"] = think
    return _as_dict(get_client().chat(**kwargs))


def embeddings(model: str, text: str) -> list[float]:
    resp = _as_dict(get_client().embeddings(model=model, prompt=text))
    return [float(x) for x in resp["embedding"]]


def ps() -> list[str]:
    """Names of models currently loaded in VRAM."""
    resp = _as_dict(_get_fast_client().ps())
    names = [(m.get("model") or m.get("name")) for m in resp.get("models", [])]
    return [n for n in names if n]


def ps_detail() -> list[dict]:
    """Full detail of each model resident in VRAM (name, size, size_vram, expires_at) — the source
    for GPU-occupancy reporting. Each row is normalized to a plain dict."""
    resp = _as_dict(_get_fast_client().ps())
    return [_as_dict(m) for m in resp.get("models", [])]


def list_models() -> list[str]:
    """All models pulled on the host (Ollama `/api/tags`) — the homelab's available model menu."""
    resp = _as_dict(_get_fast_client().list())
    names = [(m.get("model") or m.get("name")) for m in resp.get("models", [])]
    return sorted(n for n in names if n)


def unload(model: str) -> bool:
    """Ask Ollama to evict a model now (keep_alive=0). Falls back to `/api/embed` for embedding-
    only models (which reject `/api/generate` with HTTP 400). Returns True if eviction succeeded."""
    c = _get_fast_client()
    try:
        c.generate(model=model, keep_alive=0)
        return True
    except Exception:  # noqa: BLE001 — embedding-only models reject /api/generate
        try:
            c.embed(model=model, input="", keep_alive=0)
            return True
        except Exception:  # noqa: BLE001 — best-effort fallback
            return False
