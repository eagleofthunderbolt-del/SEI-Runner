"""Discord REST MCP server. Run one instance per bot identity/tunnel.

Secrets are read only from the process environment. Never log request headers,
bot tokens, message bodies, or raw Discord API responses.
"""
from __future__ import annotations

import json
import os
import urllib.error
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
            "User-Agent": "SEI-Discord-MCP/0.2",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        # Never expose Discord response bodies: they can contain private data.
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


def _allowed_forum(forum_id: str) -> None:
    _, _, _, forums = _config()
    if forum_id not in forums:
        raise ValueError("That forum is not on the configured assignments allowlist.")
    channel = _allowed_channel(forum_id)
    if channel.get("type") != 15:  # Discord ChannelType.GuildForum
        raise ValueError("Configured assignment channel is not a forum.")


def _message_rows(rows: Any) -> list[dict[str, str]]:
    if not isinstance(rows, list):
        raise RuntimeError("Discord returned an unexpected message response.")
    return [
        {
            "id": str(m.get("id", "")),
            "author": m.get("author", {}).get("username", "unknown"),
            "content": m.get("content", ""),
            "timestamp": m.get("timestamp", ""),
        }
        for m in reversed(rows)
    ]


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
    rows = _discord("GET", f"/channels/{channel_id}/messages?limit={limit}")
    return _message_rows(rows)


@mcp.tool()
def list_assignment_threads(limit: int = 50) -> list[dict[str, str]]:
    """List active and archived posts from the configured SEI assignment forums."""
    _, _, _, forums = _config()
    if not forums:
        raise RuntimeError("SEI_ASSIGNMENTS_FORUM_IDS is not configured.")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100.")

    found: dict[str, dict[str, str]] = {}
    for forum_id in sorted(forums):
        _allowed_forum(forum_id)
        active = _discord("GET", f"/channels/{forum_id}/threads/active")
        active_threads = active.get("threads", []) if isinstance(active, dict) else []
        archived = _discord("GET", f"/channels/{forum_id}/threads/archived/public?limit=100")
        archived_threads = archived.get("threads", []) if isinstance(archived, dict) else []
        for thread in active_threads + archived_threads:
            thread_id = str(thread.get("id", ""))
            found[thread_id] = {
                "id": thread_id,
                "name": thread.get("name", ""),
                "parent_id": str(thread.get("parent_id", "")),
                "archived": str(thread.get("thread_metadata", {}).get("archived", False)),
            }
    return list(found.values())[:limit]


@mcp.tool()
def read_assignment_thread(thread_id: str, limit: int = 50) -> list[dict[str, str]]:
    """Read the opening post and replies in a configured SEI assignment thread."""
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100.")
    _, _, _, forums = _config()
    thread = _discord("GET", f"/channels/{thread_id}")
    if not isinstance(thread, dict) or str(thread.get("parent_id", "")) not in forums:
        raise ValueError("That thread does not belong to a configured assignment forum.")
    rows = _discord("GET", f"/channels/{thread_id}/messages?limit={limit}")
    return _message_rows(rows)


@mcp.tool()
def create_assignment(forum_id: str, title: str, description: str) -> dict[str, str]:
    """Create a post in an allowlisted SEI assignments forum."""
    _allowed_forum(forum_id)
    if not title or not title.strip() or len(title) > 100:
        raise ValueError("title must contain 1 to 100 characters.")
    if not description or not description.strip() or len(description) > 2000:
        raise ValueError("description must contain 1 to 2,000 characters.")
    result = _discord(
        "POST",
        f"/channels/{forum_id}/threads",
        {
            "name": title.strip(),
            "message": {"content": description, "allowed_mentions": {"parse": []}},
            "auto_archive_duration": 10080,
        },
    )
    return {"thread_id": str(result.get("id", "")), "status": "created"}


@mcp.tool()
def send_message(channel_id: str, message: str) -> dict[str, str]:
    """Send a message to an allowlisted text channel. Mass mentions are disabled."""
    channel = _allowed_channel(channel_id)
    if channel.get("type") == 15:
        raise ValueError("Use create_assignment to post in a forum.")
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
