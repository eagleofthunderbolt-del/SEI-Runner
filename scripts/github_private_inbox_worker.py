"""Private GitHub inbox bridge backed by the SEI Cloudflare D1 queue."""
from __future__ import annotations
import hashlib, json, os, re, sys, urllib.error, urllib.request
from typing import Any

GITHUB_API = "https://api.github.com"
INBOX_REPO = os.environ.get("SEI_INBOX_REPO", "eagleofthunderbolt-del/SEI")
INBOX_ISSUE = int(os.environ.get("SEI_INBOX_ISSUE", "24"))
QUEUE_URL = os.environ.get("SEI_QUEUE_URL", "https://sei-command-queue.sei-command-queue.workers.dev").rstrip("/")
QUEUE_TOKEN = os.environ.get("SEI_QUEUE_RUNNER_TOKEN", "").strip()
GITHUB_TOKEN = os.environ.get("SEI_GH_TOKEN", "").strip()
MAX_RESULT_CHARS = 58000

class SafeError(Exception):
    pass

def request_json(url: str, token: str, service: str, method: str = "GET", payload: dict[str, Any] | None = None, github: bool = False) -> Any:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"User-Agent": "SEI-Runner/1.0", "Accept": "application/json", "Authorization": f"Bearer {token}"}
    if github:
        headers.update({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            raw = response.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise SafeError(f"{service} denied access (HTTP {exc.code}); verify that the configured credential is active and authorized for this resource.") from None
        if exc.code == 404:
            raise SafeError(f"{service} resource was not found (HTTP 404); verify the configured repository, issue, or queue endpoint.") from None
        if exc.code == 429:
            raise SafeError("A service rate-limited the request; it will be retried on the next poll.") from None
        raise SafeError(f"{service} returned HTTP {exc.code}.") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        raise SafeError("A required service could not be reached or returned invalid data.") from None

def github_api(path: str, method: str = "GET", payload: dict[str, Any] | None = None) -> Any:
    if not GITHUB_TOKEN:
        raise SafeError("The private GitHub inbox credential is not configured.")
    return request_json(GITHUB_API + path, GITHUB_TOKEN, "GitHub private inbox", method, payload, True)

def queue_api(path: str, payload: dict[str, Any]) -> Any:
    if not QUEUE_TOKEN:
        raise SafeError("The Cloudflare queue credential is not configured.")
    return request_json(QUEUE_URL + path, QUEUE_TOKEN, "Cloudflare queue", "POST", payload)

def list_comments() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    page = 1
    while True:
        batch = github_api(f"/repos/{INBOX_REPO}/issues/{INBOX_ISSUE}/comments?per_page=100&page={page}")
        if not isinstance(batch, list):
            raise SafeError("GitHub returned an unexpected private inbox response.")
        rows.extend(batch)
        if len(batch) < 100:
            return rows
        page += 1
        if page > 100:
            raise SafeError("Private inbox pagination exceeded the safety limit.")

def post_private_comment(body: str) -> None:
    body = body.replace("@", "@\u200b")
    if len(body) > MAX_RESULT_CHARS:
        body = body[:MAX_RESULT_CHARS - 200] + "\n\n[Result truncated safely.]"
    github_api(f"/repos/{INBOX_REPO}/issues/{INBOX_ISSUE}/comments", "POST", {"body": body})

def check_github_write() -> None:
    # Read first, then create and immediately delete a hidden marker to verify
    # the Runner PAT can publish private results without leaving test content.
    list_comments()
    marker = "<!-- sei-bridge-permission-check -->"
    response = github_api(
        f"/repos/{INBOX_REPO}/issues/{INBOX_ISSUE}/comments",
        "POST",
        {"body": marker},
    )
    comment_id = str(response.get("id", ""))
    if not comment_id.isdigit():
        raise SafeError("GitHub accepted the write check but did not return a removable comment ID.")
    try:
        github_api(f"/repos/{INBOX_REPO}/issues/comments/{comment_id}", "DELETE")
    except SafeError:
        raise SafeError("GitHub issue write succeeded, but temporary permission-check comment cleanup failed.") from None
    print("GitHub private inbox read/write permission passed; temporary marker removed.")


def resolve_agent(account_id: str) -> str | None:
    actor = str(account_id).strip()
    orville = os.environ.get("SEI_ORVILLE_GITHUB_ID", "").strip()
    wilbur = os.environ.get("SEI_WILBUR_GITHUB_ID", "").strip()
    if not actor or not orville or not wilbur or orville == wilbur:
        return None
    if actor == orville: return "orville"
    if actor == wilbur: return "wilbur"
    return None

def parse_command(body: str) -> tuple[str, dict[str, Any]] | str | None:
    if not body.startswith("/sei-discord"): return None
    lines = body.splitlines()
    first = lines[0].strip()
    if first == "/sei-discord channels" and len(lines) == 1: return ("discord.channels", {})
    if first == "/sei-discord assignments" and len(lines) == 1: return ("discord.assignments", {})
    match = re.fullmatch(r"/sei-discord read ([0-9]{17,20})(?: ([0-9]{1,2}))?", first)
    if match and len(lines) == 1:
        limit = int(match.group(2) or "20")
        if 1 <= limit <= 50: return ("discord.read", {"channel_id": match.group(1), "limit": limit})
        return "Read limit must be between 1 and 50."
    match = re.fullmatch(r"/sei-discord send ([0-9]{17,20})", first)
    if match:
        message = "\n".join(lines[1:]).strip()
        if not message: return "Add the message on the lines below the send command."
        if len(message) > 10000: return "Discord message is too long (maximum 10,000 characters)."
        return ("discord.send", {"channel_id": match.group(1), "content": message})
    return ("Unknown or malformed command. Use /sei-discord channels, /sei-discord assignments, "
            "/sei-discord read CHANNEL_ID [LIMIT], or /sei-discord send CHANNEL_ID followed by the message.")

def ingest(comments: list[dict[str, Any]]) -> int:
    accepted = 0
    known_errors = set()
    for c in comments:
        match = re.search(r"<!-- sei-command-error:([0-9]+) -->", str(c.get("body", "")))
        if match: known_errors.add(match.group(1))
    for comment in comments:
        user = comment.get("user") or {}
        login = str(user.get("login", ""))
        if user.get("type") == "Bot" or login.casefold().endswith("[bot]"): continue
        agent = resolve_agent(str(user.get("id", "")))
        if agent is None: continue
        comment_id = str(comment.get("id", ""))
        parsed = parse_command(str(comment.get("body", "")))
        if parsed is None: continue
        if isinstance(parsed, str):
            if comment_id not in known_errors:
                post_private_comment(f"SEI Discord · {agent.title()}\n\n{parsed}\n\n<!-- sei-command-error:{comment_id} -->")
                known_errors.add(comment_id)
            continue
        operation, payload = parsed
        queue_api("/runner/submit", {"agent_id": agent, "operation": operation, "payload": payload, "request_id": comment_id})
        accepted += 1
    return accepted

def render_result(agent: str, item: dict[str, Any]) -> str:
    payload = item.get("payload") or {}
    status = str(payload.get("status", "unknown"))
    operation = str(payload.get("operation", item.get("operation", "Discord operation")))
    title = f"SEI Discord · {agent.title()} · {operation}"
    if status == "failed": return f"{title}\n\nRequest failed: {payload.get('error', 'The operation failed.')}"
    result = payload.get("result")
    if operation == "discord.send" and isinstance(result, dict):
        detail = "Message sent. Discord message ID(s): " + ", ".join(str(v) for v in result.get("message_ids", []))
    else:
        detail = "Result:\n" + json.dumps(result, ensure_ascii=False, indent=2)
    return f"{title}\n\n{detail}"

def command_queue_id(agent: str, request_id: str) -> str:
    digest = bytearray(hashlib.sha256(f"sei-github-bridge:{agent}:{request_id}".encode("utf-8")).digest()[:16])
    digest[6] = (digest[6] & 15) | 80
    digest[8] = (digest[8] & 63) | 128
    value = digest.hex()
    return f"{value[:8]}-{value[8:12]}-{value[12:16]}-{value[16:20]}-{value[20:]}"


def deliver(comments: list[dict[str, Any]]) -> int:
    # Only deliver D1 results belonging to commands present in this private inbox.
    # This prevents unrelated legacy queue results from appearing after cutover.
    expected = set()
    for comment in comments:
        user = comment.get("user") or {}
        agent = resolve_agent(str(user.get("id", "")))
        parsed = parse_command(str(comment.get("body", "")))
        if agent and isinstance(parsed, tuple):
            expected.add(command_queue_id(agent, str(comment.get("id", ""))))
    existing = set()
    for comment in comments:
        match = re.search(r"<!-- sei-d1-result:([0-9a-f-]{36}) -->", str(comment.get("body", "")))
        if match: existing.add(match.group(1))
    delivered = 0
    for agent in ("orville", "wilbur"):
        response = queue_api("/runner/inbox", {"agent_id": agent, "limit": 20})
        items = response.get("items", []) if isinstance(response, dict) else []
        for item in items:
            payload = item.get("payload") or {}
            queue_id = str(payload.get("queue_id", ""))
            if not re.fullmatch(r"[0-9a-f-]{36}", queue_id) or queue_id not in expected: continue
            if queue_id not in existing:
                post_private_comment(render_result(agent, item) + f"\n\n<!-- sei-d1-result:{queue_id} -->")
                existing.add(queue_id)
            queue_api("/runner/ack-inbox", {"agent_id": agent, "queue_id": queue_id})
            delivered += 1
    return delivered

def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    try:
        comments = list_comments()
        if mode == "check-github":
            print(f"GitHub private inbox authentication passed; read access confirmed for {INBOX_REPO} issue #{INBOX_ISSUE} ({len(comments)} comment(s)).")
        elif mode == "check-github-write":
            check_github_write()
        elif mode == "ingest":
            count = ingest(comments)
            print(f"Private inbox scan completed; {count} command(s) submitted or deduplicated.")
        elif mode == "deliver":
            count = deliver(comments)
            print(f"Private result delivery completed; {count} result(s) acknowledged.")
        elif mode == "all":
            accepted = ingest(comments)
            delivered = deliver(list_comments())
            print(f"Private inbox cycle completed; {accepted} command(s) submitted and {delivered} result(s) acknowledged.")
        else: raise SafeError("Unknown worker mode.")
        return 0
    except SafeError as exc:
        print(f"SEI private inbox worker stopped safely: {exc}", file=sys.stderr)
        return 1
    except Exception:
        print("SEI private inbox worker failed safely; details withheld.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
