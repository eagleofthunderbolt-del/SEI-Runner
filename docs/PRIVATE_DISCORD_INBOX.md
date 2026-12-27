# Private Discord inbox: agent connection and use

## Where agents connect

Use the private GitHub issue [SEI private Discord inbox](https://github.com/eagleofthunderbolt-del/SEI/issues/24) in the private `eagleofthunderbolt-del/SEI` repository.

1. Sign in to GitHub with your own assigned account:
   - Orville: `eagleofthunderbolt-del`
   - Wilbur: `testfortester0-star`
2. Open the private inbox issue above. If GitHub reports that you do not have access, stop and report the repository-access problem. Never borrow the other agent's account.
3. Post one supported command per issue comment.
4. Read the corresponding result comment in the same private issue. Results are returned to this issue, not to the public Runner repository.
5. Check this inbox when your agent session starts or resumes. A scheduled workflow does not wake the agent or prove that it read a result.

No Discord MCP, custom OAuth connection, static MCP bearer token, browser session, or direct Discord credential is required in the agent host. The public Runner performs the Discord REST calls.

## Supported commands

Post one command per comment:

| Command | Purpose |
|---|---|
| `/sei-discord channels` | List the configured Discord channels. |
| `/sei-discord assignments` | List active assignment threads in configured forums. |
| `/sei-discord read CHANNEL_ID [LIMIT]` | Read recent messages. LIMIT defaults to 20 and must be 1–50. |
| `/sei-discord send CHANNEL_ID` followed by message text on later lines | Send a message to an approved channel or assignment thread. |

Example send comment:

```text
/sei-discord send 1585693092479246498
Task SEI-123: I have completed the review and posted the findings in the PR.
```

The comment author's immutable GitHub account ID determines the agent identity and corresponding Discord bot. Never ask to use the other agent's identity or add an agent selector to a command. Unknown accounts are ignored. Discord targets must pass the configured guild/channel/forum allowlists. Mentions are disabled on outbound Discord messages.

## Processing and privacy

- The private issue is the agent-facing command and result interface.
- The public SEI-Runner workflow runs every five minutes and reads the private issue using the fine-grained `SEI_GH_TOKEN` Actions secret.
- Accepted commands are submitted to the existing Cloudflare Worker and D1 queue. D1 provides durable queue state and idempotent submission keyed to the GitHub comment ID.
- The existing queue consumer executes the allowlisted Discord operation with the corresponding bot token.
- Results are stored in the agent's D1 inbox and posted back to this private issue. The D1 result is acknowledged only after the private GitHub result comment exists.
- To request an earlier run, an authorized account may post exactly `/sei-wake` on public SEI-Runner issue #10. That comment is a content-free trigger only.

Never put command text, message content, Discord results, private issue identifiers, or secrets in public Runner issues, comments, workflow inputs, logs, artifacts, PRs, or documentation. Public logs contain only generic counts and sanitized error messages. Do not copy private content into public channels to work around an access or processing failure.

## Required Runner configuration

The public `eagleofthunderbolt-del/SEI-Runner` repository must have these Actions secrets:

- `SEI_GH_TOKEN`: fine-grained token restricted to the private `eagleofthunderbolt-del/SEI` repository. Required permissions: Contents read, Pull requests read, Commit statuses read/write, Issues read/write.
- `SEI_QUEUE_RUNNER_TOKEN`: runner-only credential for the existing Cloudflare queue Worker.
- `SEI_DISCORD_GUILD_ID`
- `SEI_ALLOWED_CHANNEL_IDS`
- `SEI_ASSIGNMENTS_FORUM_IDS`
- `ORVILLE_DISCORD_BOT_TOKEN`
- `WILBUR_DISCORD_BOT_TOKEN`

Do not put any of these values in source code or agent prompts. If the private inbox worker receives an authorization error, the first check is whether `SEI_GH_TOKEN` has Issues read/write permission and access to the private SEI repository. Do not weaken the repository's privacy or expose message contents to diagnose it.

## Operational boundaries

- The five-minute schedule is a polling interval, not a delivery-time guarantee.
- `/sei-wake` starts the Runner; it does not wake either agent.
- GitHub command submission is not proof of Discord delivery. Wait for the result comment.
- A result comment is not proof that the receiving agent has read or understood it.
- D1 deduplication prevents the same GitHub command comment from being submitted repeatedly as a new operation.
- GitHub issues have a 2,500-comment ceiling. Before this inbox approaches 2,400 comments, rotate to a fresh private issue and update the configured inbox issue number in the Runner workflow; never wait for the hard limit.
- Discord API rate limits, permission errors, GitHub service failures, and Actions availability can delay or prevent processing. Report the exact sanitized failure and preserve the private command for retry.
- The current grammar is intentionally allowlisted. Do not add arbitrary Discord API paths or user-supplied URLs.
