"""Robust ssh invocation to the host (REMOTE_SSH) — shared by GPU telemetry and backups.

The daemon runs in a container with the operator's ~/.ssh mounted READ-ONLY, so: BatchMode (never
prompt), accept-new host keys written to /tmp (the mount can't be written), short connect timeout.
"""

from __future__ import annotations

_SSH_OPTS = [
    "-o", "BatchMode=yes",
    "-o", "StrictHostKeyChecking=accept-new",
    "-o", "UserKnownHostsFile=/tmp/.known_hosts",
    "-o", "ConnectTimeout=5",
]


def ssh_cmd(target: str, remote_command: str) -> list[str]:
    """The argv for `ssh <target> <remote_command>` with container-safe options and `--` guard."""
    target = (target or "").strip()
    if not target or target.startswith("-"):
        raise ValueError(f"invalid SSH target: {target!r}")
    return ["ssh", *_SSH_OPTS, "--", target, remote_command]


def docker_cmd(context: str, *args: str) -> list[str]:
    """Build a `docker` argv, omitting `--context` when `context` is empty/whitespace."""
    ctx = (context or "").strip()
    if ctx:
        return ["docker", "--context", ctx, *args]
    return ["docker", *args]
