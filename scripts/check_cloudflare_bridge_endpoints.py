"""Read-only smoke checks for the deployed SEI Cloudflare transport endpoints."""
from __future__ import annotations

import json
import urllib.error
import urllib.request


QUEUE = "https://sei-command-queue.sei-command-queue.workers.dev"
RETIRED = (
    "https://sei-mcp.sei-command-queue.workers.dev",
    "https://sei-mcp-auth.sei-command-queue.workers.dev",
)


def request(url: str, method: str = "GET", payload: dict | None = None) -> tuple[int, str]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"User-Agent": "SEI-Runner-SmokeCheck/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, response.read(4096).decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(4096).decode("utf-8", errors="replace")


def main() -> int:
    status, body = request(QUEUE + "/health")
    if status != 200:
        raise SystemExit(f"Active queue health endpoint returned HTTP {status}.")
    try:
        health = json.loads(body)
    except json.JSONDecodeError:
        raise SystemExit("Active queue health endpoint returned invalid JSON.")
    if health.get("ok") is not True or health.get("service") != "SEI command queue":
        raise SystemExit("Active queue health endpoint returned an unexpected response.")

    status, _ = request(QUEUE + "/runner/next", "POST", {})
    if status != 401:
        raise SystemExit(f"Runner queue endpoint without credentials returned HTTP {status}, expected 401.")

    for url in RETIRED:
        status, body = request(url)
        if status != 410 or "retired" not in body.casefold():
            raise SystemExit(f"Retired MCP endpoint {url} returned HTTP {status}, expected 410 retirement response.")

    print("Cloudflare smoke check passed: queue health is available, unauthenticated Runner access is denied, and both legacy MCP Workers return HTTP 410.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
