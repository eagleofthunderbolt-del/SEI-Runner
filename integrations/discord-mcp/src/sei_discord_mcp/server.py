"""Discord REST MCP server. Run one instance per bot identity/tunnel.

Secrets are read only from the process environment. Never log request headers,
bot tokens, message bodies, or raw Discord API responses.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from mcp.server.fastmcp import FastMCP

API = "https://discord.com/api/v10"
mcp = FastMCP("SEI Discord")


def _csv_env(name: str) -> set[str]:
    return {item.strip() for item in os.getenv(name, "").split(",") if item.strip()}


def _config() -> tuple[str, str, set[str], set[str]]:
    token = os.getenv("DISCORD_BOT_TOKEN", "").strip()
    guild_id = os.getenv("SEI_DISCORD_GUILD_ID", "").strip()
    channels = _csv_env("SEI_ALLOWED_CHANNEL_IDS")
    forums = _csv_env("SEI_ASSIGNMENTS_FORUM_IDS")
    if not token or not guild_id or not channels:
        raise RuntimeError(
            "Discord MCP is not configured. Set DISCORD_BOT_TOKEN, "
            "SEI_DISCORD_GUILD_ID, and SEI_ALLOWED_CHANNEL_IDS."
        )
    return token, guild_id, channels, forums


def _discord(method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
    token, _, _, _ = _config()
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        API + path,
        data=body,
        method=method,
        headers={
            "Authorization": f"Bot {token}",
            "Content-Type": "application/json",
            "User-Agent": "SEI-Discord-MCP/0.1",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        # Do not expose response bodies, which may contain private Discord data.
        raise RuntimeError(f"Discord API request failed (HTTP {exc.code}).") from None
    except urllib.error.URLError:
        raise RuntimeError("Could not reach the Discord API.") from None


def _guild_channels() -> list[dict[str, Any]]:
    _, guild_id, _, _ = _config()
    data = _discord("GET", f"/guilds/{guild_id}/channels")
    if not isinstance(data, list):
        raise RuntimeError("Discord returned an unexpected channel response.")
    return data


def _allowed_channel(channel_id: str, channels: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    _, _, allowed, _ = _config()
    if channel_id not in allowed:
        raise ValueError("That channel is not on the configured allowlist.")
    available = channels if channels is not None else _guild_channels()
    match = next((c for c in available if str(c.get("id")) == channel_id), None)
    if match is None:
        raise ValueError("That channel does not belong to the configured SEI server.")
    return match


@mcp.tool()
def list_channels() -> list[dict[str, str]]:
    """List only allowlisted text, announcement, and forum channels in SEI."""
    _, _, allowed, _ = _config()
    channels = _guild_channels()
    return [
        {"id": str(c["id"]), "name": c.get("name", ""), "type": str(c.get("type", ""))}
        for c in channels
        if str(c.get("id")) in allowed
    ]


@mcp.tool()
def read_recent_messages(channel_id: str, limit: int = 20) -> list[dict[str, str]]:
    """Read recent messages from one allowlisted SEI channel."""
    _allowed_channel(channel_id)
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50.")
    rows = _discord(
        "GET",
        f"/channels/{channel_id}/messages?limit={limit}",
    )
    if not isinstance(rows, list):
        raise RuntimeError("Discord returned an unexpected message response.")
    return [
        {
            "id": str(m.get("id", "")),
            "author": m.get("author", {}).get("username", "unknown"),
            "content": m.get("content", ""),
            "timestamp": m.get("timestamp", ""),
            "thread_id": str(m.get("thread", {}).get("id", "")) if m.get("thread") else "",
        }
        for m in reversed(rows)
    ]


@mcp.tool()
def list_assignment_threads(limit: int = 50) -> list[dict[str, str]]:
    """List active threads belonging to the configured SEI assignment forums."""
    _, guild_id, _, forums = _config()
    if not forums:
        raise RuntimeError("SEI_ASSIGNMENTS_FORUM_IDS is not configured.")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100.")
    result = _discord("GET", f"/guilds/{guild_id}/threads/active")
    threads = result.get("threads", []) if isinstance(result, dict) else []
    selected = [t for t in threads if str(t.get("parent_id")) in forums]
    return [
        {
            "id": str(t.get("id", "")),
            "name": t.get("name", ""),
            "parent_id": str(t.get("parent_id", "")),
            "archived": str(t.get("thread_metadata", {}).get("archived", False)),
        }
        for t in selected[:limit]
    ]


@mcp.tool()
def send_message(channel_id: str, message: str) -> dict[str, str]:
    """Send a message to an allowlisted SEI channel. Mass mentions are disabled."""
    _allowed_channel(channel_id)
    if not message or not message.strip():
        raise ValueError("message cannot be empty.")
    if len(message) > 2000:
        raise ValueError("Discord messages cannot exceed 2,000 characters.")
    result = _discord(
        "POST",
        f"/channels/{channel_id}/messages",
        {"content": message, "allowed_mentions": {"parse": []}},
    )
    return {"message_id": str(result.get("id", "")), "status": "sent"}


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
