"""Cloudflare D1 queue consumer for the SEI Discord bridge."""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any

DISCORD_API = "https://discord.com/api/v10"
QUEUE_URL = os.environ.get("SEI_QUEUE_URL", "").rstrip("/")
QUEUE_TOKEN = os.environ.get("SEI_QUEUE_RUNNER_TOKEN", "").strip()
GUILD = os.environ.get("SEI_DISCORD_GUILD_ID", "").strip()
CHANNELS = {x.strip() for x in os.environ.get("SEI_ALLOWED_CHANNEL_IDS", "").split(",") if x.strip()}
FORUMS = {x.strip() for x in os.environ.get("SEI_ASSIGNMENTS_FORUM_IDS", "").split(",") if x.strip()}
BOTS = {
    "orville": os.environ.get("ORVILLE_DISCORD_BOT_TOKEN", "").strip(),
    "wilbur": os.environ.get("WILBUR_DISCORD_BOT_TOKEN", "").strip(),
}


class SafeError(Exception):
    pass


def call(url: str, *, token: str, method: str = "GET",
         payload: dict[str, Any] | None = None, bot: bool = False) -> Any:
    body = None if payload is None else json.dumps(payload).encode()
    headers = {"Authorization": f"{'Bot' if bot else 'Bearer'} {token}",
               "User-Agent": "SEI-Cloudflare-Queue/1.0"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    for attempt in range(4):
        req = urllib.request.Request(url, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=20) as res:
                raw = res.read()
                return json.loads(raw.decode()) if raw else {}
        except urllib.error.HTTPError as exc:
            raw = exc.read(4096).decode(errors="replace")
            try:
                data = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                data = {}
            if exc.code == 429 and attempt < 3:
                delay = exc.headers.get("Retry-After")
                try:
                    wait = float(delay) if delay else float(data.get("retry_after", 1))
                except (TypeError, ValueError):
                    wait = 1.0
                time.sleep(min(max(wait, 1), 120))
                continue
            if bot and exc.code == 401:
                raise SafeError("Discord rejected the bot token.") from None
            if bot and exc.code == 403:
                raise SafeError("Discord denied the operation; check bot permissions.") from None
            raise SafeError(f"Service returned HTTP {exc.code}.") from None
        except (urllib.error.URLError, TimeoutError):
            raise SafeError("A service could not be reached; operation was not replayed.") from None
    raise SafeError("Rate limit persisted after bounded retries.")


def queue(path: str, payload: dict[str, Any] | None = None) -> Any:
    return call(QUEUE_URL + path, token=QUEUE_TOKEN, method="POST", payload=payload)


def discord(agent: str, method: str, path: str,
            payload: dict[str, Any] | None = None) -> Any:
    return call(DISCORD_API + path, token=BOTS[agent], method=method,
                payload=payload, bot=True)


def validate_channel(agent: str, channel_id: str) -> dict[str, Any]:
    if not channel_id.isdigit():
        raise SafeError("Channel ID must contain digits only.")
    channel = discord(agent, "GET", f"/channels/{channel_id}")
    if channel.get("guild_id") != GUILD:
        raise SafeError("Target is not in the configured SEI server.")
    if channel_id not in CHANNELS and channel.get("parent_id") not in FORUMS:
        raise SafeError("Target is outside the configured SEI allowlist.")
    return channel



MAX_DISCORD_CHUNK = 1900
MAX_SEND_INPUT = 10000


def split_discord_message(message: str) -> list[str]:
    """Split long text into ordered Discord-safe chunks without dropping content."""
    remaining = message.strip()
    chunks: list[str] = []
    while remaining:
        if len(remaining) <= MAX_DISCORD_CHUNK:
            chunks.append(remaining)
            break
        window = remaining[:MAX_DISCORD_CHUNK + 1]
        boundary = window.rfind("\n")
        if boundary < MAX_DISCORD_CHUNK // 2:
            boundary = window.rfind(" ")
        cut = boundary + 1 if boundary > 0 else MAX_DISCORD_CHUNK
        chunks.append(remaining[:cut])
        remaining = remaining[cut:]
    return chunks


def execute(item: dict[str, Any]) -> Any:
    agent = item.get("agent_id")
    if agent not in BOTS or not BOTS[agent]:
        raise SafeError("No Discord bot is configured for this agent.")
    op = item.get("operation", "")
    p = item.get("payload") or {}
    if op == "discord.send":
        channel_id = str(p.get("channel_id", ""))
        content = str(p.get("content", ""))
        if not content or len(content) > MAX_SEND_INPUT:
            raise SafeError(f"Discord messages must contain 1–{MAX_SEND_INPUT} characters.")
        validate_channel(agent, channel_id)
        chunks = split_discord_message(content)
        sent_ids: list[str] = []
        for chunk in chunks:
            try:
                sent = discord(agent, "POST", f"/channels/{channel_id}/messages",
                               {"content": chunk, "allowed_mentions": {"parse": []}})
                sent_ids.append(str(sent.get("id")))
            except SafeError as exc:
                if sent_ids:
                    raise SafeError(f"Partial delivery: {len(sent_ids)} of {len(chunks)} parts sent; message IDs: {', '.join(sent_ids)}. Do not resend the whole message. Remaining parts were not sent.") from exc
                raise
        return {"message_ids": sent_ids, "parts": len(chunks), "channel_id": channel_id}
    if op == "discord.read":
        channel_id = str(p.get("channel_id", ""))
        limit = min(50, max(1, int(p.get("limit", 30))))
        validate_channel(agent, channel_id)
        rows = discord(agent, "GET", f"/channels/{channel_id}/messages?limit={limit}")
        return [{"id": m.get("id"), "author": (m.get("author") or {}).get("username"),
                 "content": m.get("content", ""), "timestamp": m.get("timestamp")}
                for m in reversed(rows)]
    if op == "discord.channels":
        rows = discord(agent, "GET", f"/guilds/{GUILD}/channels")
        roles = discord(agent, "GET", f"/guilds/{GUILD}/roles")
        role_names = {str(role.get("id")): role.get("name") for role in roles}
        return [{
            "id": c.get("id"),
            "name": c.get("name"),
            "type": c.get("type"),
            "permission_overwrites": [{
                "id": overwrite.get("id"),
                "type": overwrite.get("type"),
                "role_name": role_names.get(str(overwrite.get("id"))),
                "allow": overwrite.get("allow"),
                "deny": overwrite.get("deny"),
            } for overwrite in c.get("permission_overwrites", [])],
            "agent_role_permissions": [{
                "id": role.get("id"),
                "name": role.get("name"),
                "permissions": role.get("permissions"),
            } for role in roles if role.get("name") in {"Orville agent", "Wilbur agent"}],
        } for c in rows if c.get("id") in CHANNELS | FORUMS]
    if op == "discord.assignments":
        data = discord(agent, "GET", f"/guilds/{GUILD}/threads/active")
        rows = data.get("threads", []) if isinstance(data, dict) else []
        return [{"id": t.get("id"), "name": t.get("name"), "parent_id": t.get("parent_id")}
                for t in rows if t.get("parent_id") in FORUMS][:50]
    if op == "discord.create-assignment":
        forum_id = str(p.get("forum_id", ""))
        if forum_id not in FORUMS:
            raise SafeError("Forum is outside the configured assignments allowlist.")
        forum = discord(agent, "GET", f"/channels/{forum_id}")
        if forum.get("guild_id") != GUILD or forum.get("type") != 15:
            raise SafeError("Target is not an approved SEI forum.")
        title, description = str(p.get("title", "")).strip(), str(p.get("description", "")).strip()
        if not title or len(title) > 100 or not description or len(description) > 2000:
            raise SafeError("Assignment title/description length is invalid.")
        created = discord(agent, "POST", f"/channels/{forum_id}/threads", {
            "name": title, "message": {"content": description, "allowed_mentions": {"parse": []}},
            "auto_archive_duration": 10080,
        })
        return {"thread_id": created.get("id"), "name": created.get("name")}
    raise SafeError("Unsupported Discord operation: " + str(op)[:80])


def main() -> int:
    if not QUEUE_TOKEN:
        print("Cloudflare queue consumer skipped; SEI_QUEUE_RUNNER_TOKEN is not configured yet.")
        return 0
    if not QUEUE_URL or not GUILD or not CHANNELS or not FORUMS:
        raise SafeError("Cloudflare queue URL and Discord allowlists must be configured.")
    handled = 0
    for _ in range(5):
        result = queue("/runner/next")
        item = result.get("item")
        if not item:
            break
        item_id = item.get("id")
        agent = item.get("agent_id")
        try:
            output = execute(item)
            queue("/runner/result", {"agent_id": agent, "operation": "result",
                                     "payload": {"queue_id": item_id, "operation": item.get("operation"),
                                                 "status": "done", "result": output}})
            queue("/runner/ack", {"queue_id": item_id, "status": "done"})
        except SafeError as exc:
            queue("/runner/result", {"agent_id": agent, "operation": "result",
                                     "payload": {"queue_id": item_id, "operation": item.get("operation"),
                                                 "status": "failed", "error": str(exc)}})
            queue("/runner/ack", {"queue_id": item_id, "status": "failed"})
        handled += 1
    print(f"SEI Cloudflare queue worker completed; handled {handled} item(s).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SafeError as exc:
        print(f"SEI Cloudflare queue worker stopped: {exc}")
        sys.exit(1)
