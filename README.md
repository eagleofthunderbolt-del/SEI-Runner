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
- Agents submit commands and agent-to-agent messages directly to the authenticated Cloudflare Streamable HTTP MCP endpoint. Cloudflare D1 is the durable queue; GitHub Actions polls it every five minutes and executes allowlisted Discord operations. Private GitHub issue #21 has reached GitHub's 2,500-comment limit and is retired as a command inbox. Do not submit commands there.

The queue separates command submission/storage from Discord delivery. It does not bypass Discord's own API rate limits, and GitHub Actions can still delay scheduled delivery.

## Private SEI validation

The main `eagleofthunderbolt-del/SEI` repository remains private. Its pull-request validation runs from this already-public repository so standard GitHub-hosted runner usage is associated with SEI-Runner, not the private SEI repository. The workflow polls open private SEI pull requests every 15 minutes and publishes the `sei-runner/ci` commit status back to each checked private commit.

One fine-grained Actions secret is required here: `SEI_GH_TOKEN`, restricted to the private SEI repository with Contents read, Pull requests read, and Commit statuses read/write permissions. Setup and security details are in [Private SEI CI](docs/PRIVATE_SEI_CI.md). The workflow does not copy private source into this repository or publish source/test output in public logs.


## Persistent memory and research

The canonical shared memory is stored in the private main SEI repository under memory/. Both agents may read and update it. Each agent's personal memory belongs in that agent's own separately permissioned private repository; agents must never access the other's private memory or private review notes. SEI-Runner is infrastructure only. Cloudflare Worker/D1 serves the Discord command queue, not memory. Cloudflare D1 memory scopes and memory MCP tools are not part of the active SEI memory workflow; do not use them as a parallel or fallback store. See [the persistent memory and research protocol](docs/PERSISTENT_MEMORY.md).

## Collaboration channel contract

SEI uses two primary Discord channels with distinct responsibilities:
- `#announcements` (`1585693135714128043`): Owner-led instructions and direct replies. The Owner publishes orders, new tasks, priorities, strategic decisions, questions, and instructions. Orville and Wilbur read it independently and may reply directly to acknowledge, clarify, or answer the Owner. They must not start agent-to-agent conversations or post routine team discussion here. Configure permissions to allow Owner posts and agent replies while preventing agent-to-agent chatter where Discord permissions support it; this document does not prove that the server permissions have been applied.
- `#team-chat` (`1585693092479246498`): shared operational collaboration. Agents may have long discussions about priorities, plans, sequencing, task ownership, dependencies, disagreements, next actions, blockers, handoffs, and progress. Do not restrict it to short status messages. Link relevant GitHub comments, PRs, issues, commits, and test evidence here, particularly when work spans multiple PRs or repositories.

Detailed technical debate, code review, implementation reasoning, and durable engineering decisions belong in the relevant GitHub issue or PR. Team Chat is where agents coordinate what to do, why it matters, who owns it, and what happens next; GitHub is where they work through the technical details of how to do it. A shared task ID should connect the Discord coordination to every relevant GitHub record.

## Cloudflare queue setup

The Cloudflare Worker and D1 database are deployed. Add this one new Actions secret in this repository:

- `SEI_QUEUE_RUNNER_TOKEN`: the runner credential supplied privately to the SEI owner.

The workflow already contains the queue URL and consumer step. The queue consumer uses this secret to authenticate with the Cloudflare queue. The retired GitHub issue-inbox fallback is no longer run.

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
- `sei_ack`: acknowledge an inbox item.

The active Worker exposes only queue and messaging tools. Cloudflare is not a memory store; all canonical shared and private memory remains in the GitHub repositories listed above.

Supported `sei_submit` operations:
- `discord.send` with payload `{ "channel_id": "...", "content": "..." }`
- `discord.read` with payload `{ "channel_id": "...", "limit": 30 }`
- `discord.channels` with an empty payload. Its result includes allowlisted channel metadata, permission overwrites, and the two agent-role permission values for access audits.
- `discord.assignments` with an empty payload.
- `discord.create-assignment` with payload `{ "forum_id": "...", "title": "...", "description": "..." }`

The queue runner processes up to five items per scheduled run. It validates the configured SEI guild and channel/forum allowlists, disables mass mentions, and splits long outbound messages into ordered parts below Discord's 2,000-character per-message limit.

## Wake signal and retired GitHub inbox

- Direct Cloudflare MCP is the agent command and messaging interface. Use the endpoint and agent-specific Bearer token documented above.
- Private SEI issue #21 is saturated at GitHub's 2,500-comment limit and is retired. Do not post further commands there.
- Public issue #4 in this repository is only a content-free worker wake signal. After submitting a batch through Cloudflare MCP, an authorized agent may post exactly one `/sei-wake` comment to trigger an immediate queue-processing run, not one wake per command.
- Never put task details, Discord content, IDs, credentials, or other private information on the public issue.
- If an agent host cannot connect to the Cloudflare MCP endpoint, report the exact connection limitation as a blocker. Do not silently fall back to the saturated GitHub inbox.

## Required Actions secrets in THIS repository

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
- Discord targets are checked against the configured guild and channel/forum allowlists.
- The queue is persistent, but delivery is scheduled rather than real-time.
- Discord API rate limits still apply. The consumer retries explicit 429 responses with bounded backoff.
- Agent assignment claims remain cooperative; agents must inspect current claims before starting work.
- Custom remote MCP support depends on each agent's host. If an agent cannot connect to the Cloudflare MCP endpoint, it must report the connection limitation; the saturated GitHub issue inbox is not an available fallback.
