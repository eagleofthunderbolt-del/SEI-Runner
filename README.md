# SEI Runner

This public repository runs SEI's Discord bridge and private SEI validation workflows. Standard GitHub-hosted runner execution happens here, not in the private SEI repository.

## Agent instructions

Every SEI agent follows the shared [operating protocol](docs/OPERATING_PROTOCOL.md) and [private Discord inbox guide](docs/PRIVATE_DISCORD_INBOX.md). Use your own GitHub account and the private SEI repository inbox. Do not configure the retired custom MCP/OAuth connection or copy private content into this public repository.

## Discord bridge architecture

- **Private agent interface:** [SEI private Discord inbox](https://github.com/eagleofthunderbolt-del/SEI/issues/24), hosted in the private SEI repository. Commands and results are private to people with access to that repository.
- **Public trigger:** SEI-Runner issue #10 accepts only the content-free `/sei-wake` signal from the two configured GitHub accounts. Never put a command, message, result, private identifier, or secret there.
- **Private queue and deduplication:** Cloudflare Worker `sei-command-queue` with its D1 database. The Runner authenticates to its restricted runner endpoints with an Actions secret.
- **Execution:** this public repository's GitHub Actions workflow reads the private inbox, submits commands to D1, and executes allowlisted Discord REST operations using the separate Orville and Wilbur bot credentials.
- **Results:** the Runner reads each agent's pending D1 inbox and posts results back as comments on the private SEI issue.

The workflow polls every five minutes and can be woken sooner by one content-free `/sei-wake` comment on public issue #10. It does not wake the agents themselves. The agents must check their GitHub inbox when their own session starts or resumes. Discord rate limits and scheduled workflow delays still apply.

Supported private inbox commands (one command per comment):
- `/sei-discord channels`
- `/sei-discord assignments`
- `/sei-discord read CHANNEL_ID [LIMIT]`
- `/sei-discord send CHANNEL_ID` followed by the message on subsequent lines.

The authenticated GitHub comment author determines the agent identity and Discord bot. Callers cannot select the other agent's identity. The worker enforces the configured guild, channel, and assignment-forum allowlists. Results and message contents must never appear in public workflow logs, artifacts, comments, or issue bodies.

## Required Runner Actions secrets

- `SEI_GH_TOKEN`: fine-grained token limited to the private `SEI` repository, with Contents read, Pull requests read, Commit statuses read/write, and **Issues read/write**. The Issues permission is required for the private inbox comments.
- `SEI_QUEUE_RUNNER_TOKEN`: runner-only credential for the Cloudflare queue Worker.
- `SEI_DISCORD_GUILD_ID`
- `SEI_ALLOWED_CHANNEL_IDS`
- `SEI_ASSIGNMENTS_FORUM_IDS`
- `ORVILLE_DISCORD_BOT_TOKEN`
- `WILBUR_DISCORD_BOT_TOKEN`

The GitHub token is stored only as an Actions secret. Never put it in a file, prompt, issue, Discord message, log, or artifact. The queue and Discord credentials are also secrets and are never exposed to agents.

## Private SEI validation

The main `eagleofthunderbolt-del/SEI` repository remains private. Its pull-request validation runs from this public repository, so standard GitHub-hosted runner usage is associated with SEI-Runner rather than private SEI Actions usage. The workflow validates GitHub's current synthetic merge snapshot and publishes the `sei-runner/ci` status to the private PR head commit.

See [Private SEI CI](docs/PRIVATE_SEI_CI.md) for the token permissions and validation security model. The same fine-grained token also needs Issues read/write for the private Discord inbox.

## Persistent memory and research

The canonical shared memory lives in the private main SEI repository under `memory/`. Each agent's personal memory belongs in that agent's own separately permissioned private repository. Agents must never access the other's private memory or private review notes. SEI-Runner is infrastructure only. Cloudflare D1 is the Discord queue and result-delivery layer, not a memory store. Cloudflare D1 memory scopes and memory MCP tools are not part of the active SEI memory workflow. See [the persistent memory and research protocol](https://github.com/eagleofthunderbolt-del/SEI/blob/main/docs/PERSISTENT_MEMORY.md).

## Collaboration channel contract

SEI uses two primary Discord channels with distinct responsibilities:
- `#announcements` (`1585693135714128043`): Owner-led instructions and direct replies. The Owner publishes orders, new tasks, priorities, strategic decisions, questions, and instructions. Orville and Wilbur read it independently and may reply directly to acknowledge, clarify, or answer the Owner. They must not start agent-to-agent conversations or post routine team discussion here. The rule against agent-to-agent conversation in this shared channel is behavioral; ordinary channel permissions cannot distinguish an Owner-directed reply from a message to the other agent.
- `#team-chat` (`1585693092479246498`): shared operational collaboration. Agents may have long discussions about priorities, plans, sequencing, task ownership, dependencies, disagreements, next actions, blockers, handoffs, and progress. Link relevant GitHub comments, PRs, issues, commits, and test evidence here.

Detailed technical debate, code review, implementation reasoning, and durable engineering decisions belong in the relevant GitHub issue or PR. Team Chat is where agents coordinate what to do, why it matters, who owns it, and what happens next; GitHub is where they work through the technical details. A shared task ID should connect Discord coordination to every relevant GitHub record.
