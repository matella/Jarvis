# MAP — module index

Look here to find where something lives before scanning the tree. Entry points are the
file you open first when working in that module; they are aspirational until the module's
milestone (right column) is built. A module gets its own nested `CLAUDE.md` only once it
has rules worth lazy-loading — created with the module, not in advance.

| Module (`jarvis/…`) | Purpose | Entry point | Built in |
|---|---|---|---|
| `intents/` | Intent + Execution contracts (Pydantic, schema-versioned, causal ids) + approval/mode gate | `models.py`, `service.py` | M1, M4 |
| `incidents/` | Correlated-alert incident contract + repository (alert correlation output) | `models.py` | P2 |
| `playbooks/` | Operator-authored procedural memory (pgvector); grounds agent proposals | `repository.py` | P5 |
| `state/` | Postgres state models + the event→state **projector**, snapshots; **time-travel** (point-in-time reconstruction + diffs, #5) | `projector.py`, `timetravel.py` | M2, #5 |
| `migrations/` (repo root) | Alembic versioned schema migrations (runner-only, raw SQL) | `versions/0001_initial_schema.py` | M1 |
| `memory/` | `MemoryStore` (pgvector) + **governance** (list/forget/consolidate) | `store.py`, `governance.py` | M1, X-D |
| `events/` | Redis Streams producers/consumers, event schemas, DLQ handling | `consumer.py` | M2 |
| `ingest/` | Docker events (M2); metrics (P2); topology (P2); code indexer (P3); predict (P5); Prometheus/Loki (X-C); **anomaly** (#3); **KB ingest** (#7); **container reconciliation** (`reconcile.py`); **Storm Codex match bridge** (`hots_matches.py`) | `docker_events.py`, `reconcile.py`, `hots_matches.py` | M2–P5, Jalon 5 |
| `routines/` | Scheduled proactive briefings (cron-ish over existing capabilities) | `scheduler.py` | X-A |
| `eval/` | Replay-based regression harness (re-run stored contexts, flag decision drift) | `harness.py` | X-B |
| `feedback.py` | Operator 👍/👎 → feedback rows + events (adaptive-attention signal) | `feedback.py` | X-B |
| `verify/` | Outcome verification — did an action actually work? (deterministic check → verdict) | `runner.py`, `checks.py` | backlog #1 |
| `plugins/` | Plugin SDK — register external capability-scoped HTTP tools from YAML manifests | `loader.py` | backlog #10 |
| `cli/` | Terminal client + introspection (`tail`, `inspect`, `trace`, `explain`, `replay`) | `main.py` | M2, M4 |
| `models/` | Ollama client, router policy, semaphore + timing; **GPU scheduler** (P11); **embedding cache** (#8); **GPU/VRAM occupancy** (`gpu.py`); **multi-backend Claude** (`backends/`) | `router.py`, `scheduler.py`, `gpu.py`, `cache.py` | M3, P11, #8 |
| `core/` | Orchestrator: assembly (M3), context store (M4), supervisor + reactor + modes (P5); **planner/plan_executor/policies** (P7); **governance** (freeze/preview/nudge #9); **degrade** (graceful degradation #6) | `reactor.py`, `modes.py`, `planner.py`, `governance.py`, `degrade.py` | M3–P7, #6, #9 |
| `agents/` | One-shot reasoning endpoints (summarizer, infra agent, correlator, coder); **conversation agent** (P6a); **postmortem** (auto-postmortems #2) | `conversation.py`, `postmortem.py` | M3–P6, #2 |
| `tools/` | Deterministic, capability-scoped executors (the tool contract; `preview`/`revert` added P7) | `registry.py` | M4, P7 |
| `notify/` | Contextual notifications: rules-based notifier consumer, webhook/ntfy channel (`channel.py`), inbox triage (`triage.py`), post-game HotS brief (`hots_brief.py`) | `notifier.py`, `channel.py`, `hots_brief.py` | Phase 4, Jalon 5 |
| `gateway/` | FastAPI + WebSocket API: chat `/ws` (+ voice audio), REST reads, presence feed, inbound webhooks, auth | `app.py`, `webhooks.py` | P6a, P8, P10 |
| `conversation/` | Chat session/turn store (memory window) for the gateway | `store.py` | P6a |
| `security/` | Secrets provider, egress allowlist, sanitize + untrusted framing (kill switch) | `egress.py`, `sanitize.py`, `secrets.py` | P5.5c |
| `orchestration/` | Plan + PlanStep records + repository (multi-step goals; executor lives in `core/`) | `models.py` | P7 |
| `connectors/` | External read connectors (feeds, mail, calendar, qBittorrent, HotS, HotS Overlay, Orpheus, Pi-hole, Sonarr/Radarr, Actual, GitHub MCP) + gated act-Tools (`mail.send`, `ha.set_state`, `jellyseerr.*`) | `base.py`, `pihole.py`, `arr.py`, `github.py` | P8, Connectors |
| `news/` | Jarvis-native World News engine: RSS scrape, `snowflake-arctic-embed2` pooling, tier-A/B synthesis, FR translation, standalone DB publisher | `worker.py`, `reactor.py`, `synthesis.py`, `publish.py` | News arc |
| `mcp/` | Jarvis-as-MCP-server (FastMCP streamable-http, read-only tools: news/state/events/recall/ask) | `server.py` | MCP arc |
| `present/` | Universal auto-artifact builder for conversation presenter views | `__init__.py` | POS arc |
| `weather/` | Open-Meteo live weather & 5-day forecast presenter | `__init__.py`, `provider.py` | POS arc |
| `capabilities.py` | Config-driven registry of what Jarvis can currently do + remedies | `capabilities.py` | Wave 0 |
| `reminders.py` | Scheduled one-shot operator reminders → notifier push | `reminders.py` | POS arc |
| `search/` | SearchProvider (SearXNG) + web RAG + Playwright capture; egress-guarded, sanitized | `searxng.py`, `rag.py` | P9 |
| `voice/` | STT (`faster-whisper`), pluggable TTS (Piper local / ElevenLabs opt-in), wake gate + OpenWakeWord (`wakeword.py`) | `stt.py`, `tts.py`, `wake.py`, `wakeword.py` | P10, Session D |
| `ops/` | Durability (backups + DR drill) + self-observability (`jarvis self`/health) | `backup.py`, `health.py` | P5.5a/b |
| `audit/` | Append-only audit log (who did what) | `log.py` | P5.5b |
| `web/` (repo root) | React + Vite console: presence orb (WebGL) + HUD, artifact renderers, voice/audio-reactive orb | `web/src/App.tsx` | P6b, P10 |
| `modules/` | Personal-OS framework: `grading` (auto-run vs gated), `awareness` (notice events), `search` (module pgvector hook), `builtin_tools` (registers module tools) | `search.py`, `grading.py` | POS arc |
| `tasks/` `notes/` `documents/` `recipes/` | User-document modules (CRUD table = truth; graded tools; awareness; search) | `models.py`, `repository.py`, `tools.py` | POS arc |
| `mail/` | Inbox cache (mirror) + triage + compose-draft + search (extends `connectors/mail.py`) | `repository.py`, `triage.py` | POS arc |
| `calendar/` | Local editable events (truth) + Google read-mirror sync | `repository.py`, `google.py` | POS arc |
| `research/` | Deep-research harness (plan→search→synthesize, bounded) + gated `research.run` | `harness.py` | POS arc |
| `cookbook/` | Per-action backend picker + presets (`backend_for_action` feeds the router) | `api.py`, `repository.py` | POS arc |
| `code/` | OpenCode in a sandboxed worktree → diff artifact → gated apply (allowlist-only) | `harness.py`, `tools.py` | POS arc |
| `gateway/sessions.py` | Session login (scrypt passphrase, opaque token = sha256 hash) | `sessions.py` | POS arc |

## Where the truth lives
- **What to build next:** `docs/STATUS.md`
- **Build order + acceptance tests:** `docs/PLAN.md`
- **Rules that must never bend + record/contract invariants:** `CLAUDE.md`
- **Why a choice was made (before reopening it):** `docs/DECISIONS.md`
- **Full architecture rationale + long-term phases:** `docs/ARCHITECTURE.md`
