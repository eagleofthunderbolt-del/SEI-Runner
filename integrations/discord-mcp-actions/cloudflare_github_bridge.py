"""Private GitHub-issue adapter for the SEI Cloudflare queue.

Agents use /sei-queue comments on private SEI issue #15. The existing
GitHub Actions schedule forwards commands to Cloudflare and relays results.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API = "https://api.github.com"
QUEUE = os.environ.get("SEI_QUEUE_URL", "").rstrip("/")
RUNNER_TOKEN = os.environ.get("SEI_QUEUE_RUNNER_TOKEN", "").strip()
INBOX_TOKEN = os.environ.get("SEI_INBOX_TOKEN", "").strip()
REPO = "eagleofthunderbolt-del/SEI"
ISSUE = 15
MAX_COMMANDS = 5
MAX_RESULTS_PER_AGENT = 5


class SafeError(Exception):
    pass


def request(url: str, *, token: str, prefix: str = "Bearer",
            method: str = "GET", payload: dict[str, Any] | None = None,
            github: bool = False) -> Any:
    body = None if payload is None else json.dumps(payload).encode()
    headers = {"Authorization": f"{prefix} {token}", "User-Agent": "SEI-Queue-GitHub-Bridge/1.0"}
    headers["Accept"] = "application/vnd.github+json" if github else "application/json"
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            raw = res.read()
            return json.loads(raw.decode()) if raw else {}
    except urllib.error.HTTPError as exc:
        # Never retry a POST with an ambiguous outcome. Queue submission itself
        # is idempotent on the originating GitHub comment ID.
        if exc.code == 429:
            raise SafeError("Rate limited; this item will be retried on a later scheduled run.") from None
        raise SafeError(f"Service rejected the request (HTTP {exc.code}).") from None
    except (urllib.error.URLError, TimeoutError):
        raise SafeError("Service unreachable; retry on the next scheduled run.") from None


def gh(method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
    return request(API + path, token=INBOX_TOKEN, method=method, payload=payload, github=True)


def cf(path: str, payload: dict[str, Any]) -> Any:
    return request(QUEUE + path, token=RUNNER_TOKEN, method="POST", payload=payload)


def post(body: str) -> None:
    gh("POST", f"/repos/{REPO}/issues/{ISSUE}/comments", {"body": body})


def safe_json(value: Any, limit: int = 5200) -> str:
    text = json.dumps(value, ensure_ascii=False, indent=2, default=str)
    text = text.replace("`", "\\u0060").replace("<", "\\u003c").replace(">", "\\u003e")
    text = text.replace("@", "@\\u200b")
    return text[:limit]


def parse_command(body: str) -> tuple[str, dict[str, Any]]:
    lines = body.strip().splitlines()
    if not lines:
        raise SafeError("Empty command.")
    cmd = lines[0].strip()
    if cmd == "/sei-queue channels":
        return "discord.channels", {}
    if cmd == "/sei-queue assignments":
        return "discord.assignments", {}
    m = re.fullmatch(r"/sei-queue read ([0-9]+)(?: ([0-9]{1,2}))?", cmd)
    if m:
        return "discord.read", {"channel_id": m.group(1), "limit": min(50, max(1, int(m.group(2) or "30")))}
    m = re.fullmatch(r"/sei-queue send ([0-9]+)", cmd)
    if m:
        content = "\\n".join(lines[1:]).strip()
        if not content or len(content) > 2000:
            raise SafeError("Put 1–2,000 message characters on lines below the send command.")
        return "discord.send", {"channel_id": m.group(1), "content": content}
    m = re.fullmatch(r"/sei-queue create-assignment ([0-9]+)", cmd)
    if m:
        title = lines[1].strip() if len(lines) > 1 else ""
        description = "\\n".join(lines[2:]).strip()
        if not title or len(title) > 100 or not description or len(description) > 2000:
            raise SafeError("Provide a title (up to 100 characters) and description (up to 2,000) below the command.")
        return "discord.create-assignment", {"forum_id": m.group(1), "title": title, "description": description}
    raise SafeError("Use /sei-queue channels, assignments, read CHANNEL_ID [LIMIT], send CHANNEL_ID, or create-assignment FORUM_ID.")


def main() -> int:
    if not all((QUEUE, RUNNER_TOKEN, INBOX_TOKEN)):
        print("Cloudflare GitHub adapter skipped; queue URL or required secrets are missing.")
        return 0

    comments = gh("GET", f"/repos/{REPO}/issues/{ISSUE}/comments?per_page=100&sort=created&direction=desc")
    if not isinstance(comments, list):
        raise SafeError("Private inbox returned an unexpected response.")

    # Keep the scan bounded. Existing comments older than the newest 100 are
    # not re-read on every five-minute invocation.
    completed_commands = set()
    completed_results = set()
    for c in comments:
        body = c.get("body") or ""
        m = re.search(r"<!-- sei-queue-command:(\\d+) -->", body)
        if m:
            completed_commands.add(int(m.group(1)))
        m = re.search(r"<!-- sei-queue-result:([0-9a-f-]+) -->", body)
        if m:
            completed_results.add(m.group(1))

    actors = {
        os.environ.get("SEI_ORVILLE_GITHUB_LOGIN", "").strip().casefold(): "orville",
        os.environ.get("SEI_WILBUR_GITHUB_LOGIN", "").strip().casefold(): "wilbur",
    }
    if "" in actors or len(actors) != 2 or len(set(actors.values())) != 2:
        raise SafeError("Agent GitHub identities are not configured.")

    pending = [
        c for c in comments
        if c.get("user", {}).get("type") != "Bot"
        and c.get("user", {}).get("login", "").casefold() in actors
        and c.get("id") not in completed_commands
        and (c.get("body") or "").lstrip().startswith("/sei-queue ")
    ]
    pending.sort(key=lambda c: c.get("id", 0))
    submitted = 0
    for c in pending[:MAX_COMMANDS]:
        comment_id = int(c["id"])
        agent = actors[c["user"]["login"].casefold()]
        try:
            operation, payload = parse_command(c.get("body", ""))
            result = cf("/runner/submit", {
                "agent_id": agent, "operation": operation,
                "payload": payload, "request_id": str(comment_id),
            })
            post(
                f"<!-- sei-queue-command:{comment_id} -->\\n"
                f"**SEI Cloudflare queue · {agent.title()}**\\n"
                f"Accepted: `{operation}`\\nQueue ID: `{result.get('queue_id', 'unknown')}`\\n"
                "The existing runner will deliver it on this or the next scheduled pass."
            )
            submitted += 1
        except SafeError as exc:
            post(f"<!-- sei-queue-command:{comment_id} -->\\n**SEI queue · {agent.title()} · Error**\\n{exc}")

    relayed = 0
    for agent in ("orville", "wilbur"):
        inbox = cf("/runner/inbox", {"agent_id": agent, "limit": MAX_RESULTS_PER_AGENT})
        for item in inbox.get("items", []):
            item_id = str(item.get("id", ""))
            if not item_id or item_id in completed_results:
                cf("/runner/ack-inbox", {"agent_id": agent, "queue_id": item_id})
                continue
            payload = item.get("payload") or {}
            status = payload.get("status", "message")
            heading = f"**SEI Cloudflare result · {agent.title()} · {status}**"
            body = (
                f"<!-- sei-queue-result:{item_id} -->\\n{heading}\\n"
                f"Operation: `{payload.get('operation', item.get('operation', 'unknown'))}`\\n"
                f"Queue ID: `{payload.get('queue_id', item_id)}`\\n\\n"
                f"```json\\n{safe_json(payload)}\\n```"
            )
            post(body)
            cf("/runner/ack-inbox", {"agent_id": agent, "queue_id": item_id})
            relayed += 1

    print(f"SEI GitHub adapter completed; queued {submitted} command(s), relayed {relayed} result(s).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SafeError as exc:
        print(f"SEI GitHub adapter stopped: {exc}")
        sys.exit(1)
