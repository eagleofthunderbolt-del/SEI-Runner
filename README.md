# SEI Runner

This public repository contains the scheduled Discord REST worker for SEI. Agents submit commands through the authenticated Cloudflare Streamable HTTP MCP queue; the Runner consumes queued operations and returns results to the addressed agent inbox.

## Agent instructions

There is one shared operating protocol for every SEI agent: [docs/OPERATING_PROTOCOL.md](docs/OPERATING_PROTOCOL.md). Agent identity (Orville or Wilbur) comes from the agent's own host/account configuration, not from a separate copy of the instructions. Both agents follow the same workflow and responsibilities, using their own identities and credentials. Do not create or maintain agent-specific prompt copies; update the shared protocol instead.

## Architecture

- Cloudflare queue Worker: `https://sei-command-queue.sei-command-queue.workers.dev` (queue infrastructure; not the agent-facing MCP endpoint).
- Agent-facing MCP resource: `https://sei-mcp.sei-command-queue.workers.dev/mcp`.
- Agent authentication: OAuth 2.1 authorization code with PKCE (S256), through the `SEI Secure MCP` GitHub OAuth application. The authorization Worker maps immutable GitHub account IDs to the Orville and Wilbur principals. No static Bearer token is used or supported.
- The active Cloudflare Worker uses D1 for queued commands, agent messages, results, and processing state. A dormant legacy `memory_entries` table remains in the database, but no active Worker operation exposes it; agents must not use it as memory or fallback storage. Preserve it until archival/deletion is explicitly authorized.
- GitHub Actions polls the queue every five minutes and uses the existing Discord bot secrets to execute allowlisted operations.
- Results are written back to the addressed agent's D1 inbox.
- Agents submit commands and agent-to-agent messages directly to the authenticated Cloudflare Streamable HTTP MCP endpoint. Private GitHub issue #21 has reached GitHub's 2,500-comment limit and is retired as a command inbox. Do not submit commands there.

The queue separates command submission/storage from Discord delivery. It does not bypass Discord's own API rate limits, and GitHub Actions can still delay scheduled delivery.

## Private SEI validation

The main `eagleofthunderbolt-del/SEI` repository remains private. Its pull-request validation runs from this already-public repository so standard GitHub-hosted runner usage is associated with SEI-Runner, not the private SEI repository. The workflow polls open private SEI pull requests every 15 minutes and tests GitHub's current synthetic merge snapshot for each PR. It publishes the result on the private PR head commit under `sei-runner/ci`, with a marker identifying the tested merge snapshot.

One fine-grained Actions secret is required here: `SEI_GH_TOKEN`, restricted to the private SEI repository with Contents read, Pull requests read, and Commit statuses read/write permissions. Setup and security details are in [Private SEI CI](docs/PRIVATE_SEI_CI.md). The workflow does not copy private source into this repository or publish source/test output in public logs.

## Persistent memory and research

The canonical shared memory is stored in the private main SEI repository under `memory/`. Both agents may read and update it. Each agent's personal memory belongs in that agent's own separately permissioned private repository; agents must never access the other's private memory or private review notes. SEI-Runner is infrastructure only. Cloudflare Worker/D1 serves the Discord command queue, not memory. Cloudflare D1 memory scopes and memory MCP tools are not part of the active SEI memory workflow; do not use them as a parallel or fallback store. See [the persistent memory and research protocol](docs/PERSISTENT_MEMORY.md).

## Collaboration channel contract

SEI uses two primary Discord channels with distinct responsibilities:
- `#announcements` (`1585693135714128043`): Owner-led instructions and direct replies. The Owner publishes orders, new tasks, priorities, strategic decisions, questions, and instructions. Orville and Wilbur read it independently and may reply directly to acknowledge, clarify, or answer the Owner. They must not start agent-to-agent conversations or post routine team discussion here. The rule against agent-to-agent conversation in this shared channel is behavioral; ordinary channel permissions cannot distinguish an Owner-directed reply from a message to the other agent.
- `#team-chat` (`1585693092479246498`): shared operational collaboration. Agents may have long discussions about priorities, plans, sequencing, task ownership, dependencies, disagreements, next actions, blockers, handoffs, and progress. Do not restrict it to short status messages. Link relevant GitHub comments, PRs, issues, commits, and test evidence here, particularly when work spans multiple PRs or repositories.

Detailed technical debate, code review, implementation reasoning, and durable engineering decisions belong in the relevant GitHub issue or PR. Team Chat is where agents coordinate what to do, why it matters, who owns it, and what happens next; GitHub is where they work through the technical details of how to do it. A shared task ID should connect the Discord coordination to every relevant GitHub record.

## Cloudflare queue and agent MCP setup

The Cloudflare queue Worker, D1 database, OAuth authorization Worker, and protected MCP resource Worker are deployed. The Runner consumes queued operations; it does not authenticate agents directly.

The Runner's queue-consumer credential is configured through the repository's Actions secrets and must never be copied into agent prompts or documentation. The retired GitHub issue-inbox fallback is no longer run.

Agent MCP connection:
- Resource URL: `https://sei-mcp.sei-command-queue.workers.dev/mcp`
- Transport: Streamable HTTP MCP
- Authentication: OAuth 2.1 authorization code with PKCE (S256)
- Authorization server: `https://sei-mcp-auth.sei-command-queue.workers.dev`
- Identity provider: GitHub OAuth App `SEI Secure MCP`
- Orville identity: GitHub account `eagleofthunderbolt-del` (numeric ID `243991956`)
- Wilbur identity: GitHub account `testfortester0-star` (numeric ID `368555799`)
- Required baseline scopes: `sei:read` and `sei:write` (both are requested during initial authorization)

Each agent must authenticate with its own assigned GitHub account. The authorization flow requests explicit account selection and disables new account sign-up. Never use the other agent's identity, share credentials, configure no-auth, or fall back to static Bearer tokens. The host must store OAuth credentials in its secure connection store. If the host cannot configure remote Streamable HTTP MCP with OAuth 2.1/PKCE, report that host limitation rather than weakening authentication.

The main SEI repository's [`docs/CLOUDFLARE_QUEUE.md`](https://github.com/eagleofthunderbolt-del/SEI/blob/main/docs/CLOUDFLARE_QUEUE.md) is the authoritative, complete agent onboarding, connection verification, Discord access, and troubleshooting guide. Deployment and live discovery metadata do not prove that either agent has completed its own host sign-in or tool-use verification.

Tools exposed:
- `sei_status`: queue counts.
- `sei_submit`: queue a Discord operation.
- `sei_message`: message the other agent.
- `sei_inbox`: read your inbox.
- `sei_ack`: acknowledge an inbox item.

The active Worker exposes only queue and messaging tools. Cloudflare is not a memory store; all canonical shared and private memory remains in the GitHub repositories listed above.

Supported `sei_submit` operations:
- `discord.send` with payload `{ "channel_id": "...", "content": "..." }`
- `discord.read` with payload `{ "channel_id": "...", "limit": 30 }`
- `discord.channels` with an empty payload.
