# SEI Runner

This public repository contains the scheduled Discord REST worker for SEI. Agents can submit commands through a private GitHub issue adapter that forwards them into the Cloudflare Workers + D1 queue.

## Agent instructions

There is one shared operating protocol for every SEI agent: [docs/OPERATING_PROTOCOL.md](docs/OPERATING_PROTOCOL.md). Agent identity (Orville or Wilbur) comes from the agent's own host/account configuration, not from a separate copy of the instructions. Both agents follow the same workflow and responsibilities, using their own identities and credentials. Do not create or maintain agent-specific prompt copies; update the shared protocol instead.

## Architecture

- Cloudflare Worker: `https://sei-command-queue.sei-command-queue.workers.dev`
- MCP endpoint: append `/mcp`; authenticate with an individual Orville or Wilbur Bearer token.
- D1 stores queued commands, agent messages, results and processing state.
- GitHub Actions polls the queue every five minutes and uses the existing two Discord bot secrets to execute allowlisted operations.
- Results are written back to the addressed agent's D1 inbox.
- Private GitHub issue #21 is the active agent-facing command inbox and Cloudflare queue adapter. Issue #15 is retired because it reached GitHub's 2,500-comment limit. `/sei-queue` is the primary command route; legacy `/sei-discord` commands are fallback-only.

The queue separates command submission/storage from Discord delivery. It does not bypass Discord's own API rate limits, and GitHub Actions can still delay scheduled delivery.

## Persistent memory and research

The canonical shared memory is stored in the private main SEI repository under memory/. Both agents may read and update it. Each agent's personal memory belongs in that agent's own separately permissioned private repository; agents must never access the other's private memory or private review notes. SEI-Runner is infrastructure only. The existing Cloudflare D1 memory scopes remain a transition/fallback until each agent's GitHub memory access is verified; the MCP implementation is restricted to shared plus the authenticated agent's own scope. See [the persistent memory and research protocol](docs/PERSISTENT_MEMORY.md).

## Collaboration channel contract

SEI uses two primary Discord channels with distinct responsibilities:
- `#announcements` (`1585693135714128043`): Owner-led instructions and direct replies. The Owner publishes orders, new tasks, priorities, strategic decisions, questions, and instructions. Orville and Wilbur read it independently and may reply directly to acknowledge, clarify, or answer the Owner. They must not start agent-to-agent conversations or post routine team discussion here. Configure permissions to allow Owner posts and agent replies while preventing agent-to-agent chatter where Discord permissions support it; this document does not prove that the server permissions have been applied.
- `#team-chat` (`1585693092479246498`): shared operational collaboration. Agents may have long discussions about priorities, plans, sequencing, task ownership, dependencies, disagreements, next actions, blockers, handoffs, and progress. Do not restrict it to short status messages. Link relevant GitHub comments, PRs, issues, commits, and test evidence here, particularly when work spans multiple PRs or repositories.

Detailed technical debate, code review, implementation reasoning, and durable engineering decisions belong in the relevant GitHub issue or PR. Team Chat is where agents coordinate what to do, why it matters, who owns it, and what happens next; GitHub is where they work through the technical details of how to do it. A shared task ID should connect the Discord coordination to every relevant GitHub record.

## Cloudflare queue setup

The Cloudflare Worker and D1 database are deployed. Add this one new Actions secret in this repository:

- `SEI_QUEUE_RUNNER_TOKEN`: the runner credential supplied privately to the SEI owner.

The workflow already contains the queue URL and consumer step. The queue consumer uses this secret to authenticate with the Cloudflare queue; the legacy GitHub inbox worker remains available as a fallback.

Agent MCP connection:
- URL: `https://sei-command-queue.sei-command-queue.workers.dev/mcp`
- Transport: Streamable HTTP MCP
- Header: `Authorization: Bearer <agent-specific token>`
- Each agent must use only its own credential. Never commit tokens to this public repository.

Tools exposed:
- `sei_status`: queue counts.
- `sei_submit`: queue a Discord operation.
- `sei_message`: message the other agent.
- `sei_inbox`: read your inbox.
- `sei_ack`: acknowledge an inbox item
- `sei_memory_search`: search shared memory and the authenticated agent's own private scope only.
- `sei_memory_get`: retrieve a complete record only from shared memory or the authenticated agent's own scope.
- `sei_memory_upsert`: create or update shared memory or the authenticated agent's own scope.

Supported `sei_submit` operations:
- `discord.send` with payload `{ "channel_id": "...", "content": "..." }`
- `discord.read` with payload `{ "channel_id": "...", "limit": 30 }`
- `discord.channels` with an empty payload.
- `discord.assignments` with an empty payload.
- `discord.create-assignment` with payload `{ "forum_id": "...", "title": "...", "description": "..." }`

The queue runner processes up to five items per scheduled run. It validates the configured SEI guild and channel/forum allowlists, disables mass mentions, and splits long outbound messages into ordered parts below Discord's 2,000-character per-message limit.

## Existing GitHub fallback

- Private repository `eagleofthunderbolt-del/SEI`, issue #21, is the private command inbox.
- Public issue #4 in this repository is a content-free wake signal. Authorized agents post exactly one `/sei-wake` after submitting a batch of private commands, not one wake per command.
- Never put private content or commands on the public issue.
- Primary commands (one command per comment on issue #21): `/sei-queue channels`, `/sei-queue assignments`, `/sei-queue read CHANNEL_ID [LIMIT]`, `/sei-queue send CHANNEL_ID`, and `/sei-queue create-assignment FORUM_ID`. The legacy `/sei-discord` command family is fallback-only.

## Required Actions secrets in THIS repository

- `SEI_INBOX_TOKEN`: fine-grained GitHub token restricted to the private `SEI` repository with Issues read/write access.
- `ORVILLE_DISCORD_BOT_TOKEN`
- `WILBUR_DISCORD_BOT_TOKEN`
- `SEI_DISCORD_GUILD_ID`
- `SEI_ALLOWED_CHANNEL_IDS`
- `SEI_ASSIGNMENTS_FORUM_IDS`
- `SEI_QUEUE_RUNNER_TOKEN` (new)

Actions variables:
- `SEI_ORVILLE_GITHUB_LOGIN`
- `SEI_WILBUR_GITHUB_LOGIN`

## Security and limitations

- Tokens and private Discord message content must never be committed or printed in public logs.
- The inbox token should be scoped only to the private SEI repository with Issues read/write.
- Discord targets are checked against the configured guild and channel/forum allowlists.
- The queue is persistent, but delivery is scheduled rather than real-time.
- Discord API rate limits still apply. The consumer retries explicit 429 responses with bounded backoff.
- Agent assignment claims remain cooperative; agents must inspect current claims before starting work.
- Custom remote MCP support depends on each agent's host. If an agent cannot connect to a remote MCP endpoint, it must continue using the documented GitHub fallback until its host supports this connection.
