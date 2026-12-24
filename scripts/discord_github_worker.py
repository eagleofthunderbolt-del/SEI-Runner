"""On-demand Discord worker for the private SEI GitHub issue inbox.

This script is checked out by a GitHub Actions workflow in the PRIVATE SEI
repository. It never prints Discord payloads, message content, credentials, or
raw provider responses to Actions logs. All Discord output is returned as a
comment on the private command issue.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

DISCORD_API = "https://discord.com/api/v10"
GITHUB_API = "https://api.github.com"
COMMAND_ISSUE = 15
MAX_COMMENT_CHARS = 55_000
MENTIONS_DISABLED = {"parse": [], "users": [], "roles": [], "replied_user": False}


class SafeError(Exception):
    """An error message safe to return to the private command inbox."""


@dataclass(frozen=True)
class Command:
    action: str
    channel_id: str = ""
    limit: int = 20
    message: str = ""


def parse_command(body: str) -> Command | None:
    """Parse the fixed command grammar. Non-SEI comments are ignored."""
    if not body.startswith("/sei-discord"):
        return None
    lines = body.splitlines()
    first = lines[0].strip()
    if first == "/sei-discord channels":
        if len(lines) != 1:
            raise SafeError("Usage: `/sei-discord channels`")
        return Command("channels")
    if first == "/sei-discord assignments":
        if len(lines) != 1:
            raise SafeError("Usage: `/sei-discord assignments`")
        return Command("assignments")
    match = re.fullmatch(r"/sei-discord read ([0-9]{17,20})(?: ([0-9]{1,2}))?", first)
    if match:
        limit = int(match.group(2) or "20")
        if not 1 <= limit <= 50:
            raise SafeError("Read limit must be between 1 and 50.")
        if len(lines) != 1:
            raise SafeError("Usage: `/sei-discord read CHANNEL_ID [LIMIT]`")
        return Command("read", channel_id=match.group(1), limit=limit)
    match = re.fullmatch(r"/sei-discord send ([0-9]{17,20})", first)
    if match:
        message = "\n".join(lines[1:]).strip()
        if not message:
            raise SafeError("Add the message on the lines below the send command.")
        if len(message) > 2000:
            raise SafeError("Discord messages cannot exceed 2,000 characters.")
        return Command("send", channel_id=match.group(1), message=message)
    raise SafeError(
        "Unknown command. Use: `/sei-discord channels`, "
        "`/sei-discord assignments`, `/sei-discord read CHANNEL_ID [LIMIT]`, "
        "or `/sei-discord send CHANNEL_ID` followed by the message."
    )


def resolve_agent(actor: str, variables: dict[str, str]) -> tuple[str, str] | None:
    """Return (agent label, token); fail closed if logins are missing/ambiguous."""
    actor = actor.strip().casefold()
    orville = variables.get("SEI_ORVILLE_GITHUB_LOGIN", "").strip().casefold()
    wilbur = variables.get("SEI_WILBUR_GITHUB_LOGIN", "").strip().casefold()
    if not actor or not orville or not wilbur or orville == wilbur:
        return None
    if actor == orville:
        token = variables.get("ORVILLE_DISCORD_BOT_TOKEN", "").strip()
        return ("Orville", token) if token else None
    if actor == wilbur:
        token = variables.get("WILBUR_DISCORD_BOT_TOKEN", "").strip()
        return ("Wilbur", token) if token else None
    return None


class Discord:
    def __init__(self, token: str, guild_id: str, channels: set[str], forums: set[str]):
        self.token = token
        self.guild_id = guild_id
        self.allowed_channels = channels
        self.forum_ids = forums

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            DISCORD_API + path,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bot {self.token}",
                "Content-Type": "application/json",
                "User-Agent": "SEI-Runner/1.0",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                raw = response.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            # Never include the response body: it may contain private content.
            if exc.code == 403:
                raise SafeError("Discord denied access. Check the bot's server and channel permissions.") from None
            if exc.code == 404:
                raise SafeError("That Discord channel or thread was not found.") from None
            if exc.code == 429:
                raise SafeError("Discord rate-limited this request. Try again shortly.") from None
            raise SafeError(f"Discord request failed (HTTP {exc.code}).") from None
        except (urllib.error.URLError, TimeoutError):
            raise SafeError("Could not reach Discord. Try again shortly.") from None
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise SafeError("Discord returned an unexpected response.") from None

    def guild_channels(self) -> list[dict[str, Any]]:
        result = self.request("GET", f"/guilds/{self.guild_id}/channels")
        if not isinstance(result, list):
            raise SafeError("Discord returned an unexpected channel list.")
        return result

    def resolve_target(self, channel_id: str) -> dict[str, Any]:
        if channel_id in self.allowed_channels:
            channel = next(
                (item for item in self.guild_channels() if str(item.get("id")) == channel_id),
                None,
            )
            if channel is None:
                raise SafeError("That channel is not available in the configured SEI server.")
            return channel

        if not self.forum_ids:
            raise SafeError("That target is not on the configured channel allowlist.")
        channel = self.request("GET", f"/channels/{channel_id}")
        if not isinstance(channel, dict):
            raise SafeError("Discord returned an unexpected channel response.")
        parent_id = str(channel.get("parent_id") or "")
        guild_id = str(channel.get("guild_id") or "")
        channel_type = channel.get("type")
        if (
            parent_id not in self.forum_ids
            or guild_id != self.guild_id
            or channel_type not in (10, 11, 12)
        ):
            raise SafeError("That thread is not inside an approved SEI assignment forum.")
        return channel

    def list_channels(self) -> list[dict[str, str]]:
        rows = self.guild_channels()
        return [
            {
                "id": str(row.get("id", "")),
                "name": str(row.get("name", "")),
                "type": str(row.get("type", "")),
            }
            for row in rows
            if str(row.get("id")) in self.allowed_channels
        ]

    def list_assignments(self) -> list[dict[str, str]]:
        if not self.forum_ids:
            raise SafeError("Assignment forums have not been configured.")
        result = self.request("GET", f"/guilds/{self.guild_id}/threads/active")
        threads = result.get("threads", []) if isinstance(result, dict) else []
        return [
            {
                "id": str(row.get("id", "")),
                "title": str(row.get("name", "")),
                "forum_id": str(row.get("parent_id", "")),
                "created": str(row.get("thread_metadata", {}).get("create_timestamp", "")),
            }
            for row in threads
            if str(row.get("parent_id")) in self.forum_ids
        ][:50]

    def read_messages(self, channel_id: str, limit: int) -> list[dict[str, str]]:
        self.resolve_target(channel_id)
        rows = self.request("GET", f"/channels/{channel_id}/messages?limit={limit}")
        if not isinstance(rows, list):
            raise SafeError("Discord returned an unexpected message list.")
        return [
            {
                "id": str(row.get("id", "")),
                "author": str(row.get("author", {}).get("username", "unknown")),
                "timestamp": str(row.get("timestamp", "")),
                "content": str(row.get("content", "")),
            }
            for row in reversed(rows)
        ]

    def send_message(self, channel_id: str, message: str) -> str:
        self.resolve_target(channel_id)
        result = self.request(
            "POST",
            f"/channels/{channel_id}/messages",
            {"content": message, "allowed_mentions": MENTIONS_DISABLED},
        )
        if not isinstance(result, dict) or not result.get("id"):
            raise SafeError("Discord did not confirm the message send.")
        return str(result["id"])


def render_result(agent: str, command: Command, discord: Discord) -> str:
    prefix = f"**SEI Discord · {agent}**\n\n"
    if command.action == "channels":
        rows = discord.list_channels()
        body = "\n".join(f"- **#{r['name']}** · `{r['id']}`" for r in rows) or "No configured channels found."
    elif command.action == "assignments":
        rows = discord.list_assignments()
        body = "\n".join(
            f"- **{r['title']}** · thread `{r['id']}` · forum `{r['forum_id']}`"
            for r in rows
        ) or "No active assignment threads found."
    elif command.action == "read":
        rows = discord.read_messages(command.channel_id, command.limit)
        chunks = []
        for row in rows:
            content = row["content"] or "[no text content]"
            chunks.append(
                f"**{row['author']}** · {row['timestamp']} · `{row['id']}`\n{content}"
            )
        body = "\n\n".join(chunks) or "No messages found."
    elif command.action == "send":
        message_id = discord.send_message(command.channel_id, command.message)
        body = f"Message sent successfully. Message ID: `{message_id}`"
    else:
        raise SafeError("Unsupported operation.")
    result = prefix + body
    if len(result) > MAX_COMMENT_CHARS:
        result = result[: MAX_COMMENT_CHARS - 1000] + "\n\n_[Result truncated to fit GitHub's comment limit.]_"
    return result


def post_private_result(repo: str, issue_number: int, body: str, token: str) -> None:
    # Discord text is untrusted; neutralize GitHub @mentions in the private result.\n    body = body.replace("@", "@\\u200b")\n    payload = json.dumps({"body": body}).encode("utf-8")
    request = urllib.request.Request(
        f"{GITHUB_API}/repos/{repo}/issues/{issue_number}/comments",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "SEI-Runner/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
        # Do not log request/response data or tokens.
        raise SafeError("The Discord operation finished, but GitHub could not post the private result.") from None


def main() -> int:
    event_path = os.environ.get("GITHUB_EVENT_PATH", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    github_token = os.environ.get("GITHUB_TOKEN", "")
    if not event_path or not repo or not github_token:
        print("SEI worker configuration error.", file=sys.stderr)
        return 2

    try:
        with open(event_path, "r", encoding="utf-8") as handle:
            event = json.load(handle)
        issue = event.get("issue", {})
        comment = event.get("comment", {})
        if issue.get("pull_request") or issue.get("number") != COMMAND_ISSUE:
            return 0
        if event.get("action") != "created":
            return 0
        user = comment.get("user", {})
        actor = str(user.get("login", ""))
        if user.get("type") == "Bot" or actor.casefold().endswith("[bot]"):
            return 0

        command = parse_command(str(comment.get("body", "")))
        if command is None:
            return 0

        variables = {
            key: os.environ.get(key, "")
            for key in (
                "SEI_ORVILLE_GITHUB_LOGIN",
                "SEI_WILBUR_GITHUB_LOGIN",
                "ORVILLE_DISCORD_BOT_TOKEN",
                "WILBUR_DISCORD_BOT_TOKEN",
            )
        }
        identity = resolve_agent(actor, variables)
        if identity is None:
            # Do not disclose which accounts or credentials are configured.
            return 0
        agent, bot_token = identity

        guild_id = os.environ.get("SEI_DISCORD_GUILD_ID", "").strip()
        channels = {v.strip() for v in os.environ.get("SEI_ALLOWED_CHANNEL_IDS", "").split(",") if v.strip()}
        forums = {v.strip() for v in os.environ.get("SEI_ASSIGNMENTS_FORUM_IDS", "").split(",") if v.strip()}
        if not re.fullmatch(r"[0-9]{17,20}", guild_id) or not channels:
            raise SafeError("The Discord server or channel allowlist is not configured.")
        if any(not re.fullmatch(r"[0-9]{17,20}", value) for value in channels | forums):
            raise SafeError("The configured Discord allowlist contains an invalid ID.")

        discord = Discord(bot_token, guild_id, channels, forums)
        try:
            result = render_result(agent, command, discord)
        except SafeError as exc:
            result = f"**SEI Discord · {agent}**\n\nRequest failed: {exc}"

        post_private_result(repo, int(issue["number"]), result, github_token)
        return 0
    except SafeError as exc:
        # SafeError text contains no provider response bodies or credentials.
        try:
            issue_number = int(issue.get("number", 0))
            post_private_result(
                repo,
                issue_number,
                f"**SEI Discord**\n\nRequest failed: {exc}",
                github_token,
            )
            return 0
        except Exception:
            print("SEI worker failed safely; details withheld.", file=sys.stderr)
            return 1
    except Exception:
        print("SEI worker failed safely; details withheld.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
