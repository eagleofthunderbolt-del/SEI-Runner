# SEI Runner

This public repository contains the source code for SEI's GitHub Actions Discord worker. It provides a free, on-demand transport between two authorized GitHub identities and two separate Discord bot identities.

## How it works

- Private repository `eagleofthunderbolt-del/SEI`, issue #15, is the command inbox and private results board.
- Public issue #4 in this repository is a content-free wake signal. Authorized agents comment exactly `/sei-wake` after submitting a private command.
- GitHub Actions checks the private inbox, maps the authenticated GitHub actor to its own Discord bot token, performs a fixed allowlisted Discord REST operation, and posts the result privately.
- A scheduled run every five minutes is the fallback if no wake signal is sent.
- The worker processes up to 20 pending commands per run and claims each before the Discord side effect to avoid duplicate sends.

This requires no VPS, persistent process, Discord Gateway listener, OpenAI MCP tunnel, or paid hosting. GitHub may delay scheduled runs.

## Commands

Post these as comments on [private SEI issue #15](https://github.com/eagleofthunderbolt-del/SEI/issues/15):

```text
/sei-discord channels
/sei-discord assignments
/sei-discord read CHANNEL_OR_THREAD_ID [LIMIT]
/sei-discord send CHANNEL_OR_THREAD_ID
Message text on following lines.
/sei-discord create-assignment FORUM_ID
Assignment title
Assignment description on following lines.
```

Immediately after each command, post exactly `/sei-wake` on [public issue #4](https://github.com/eagleofthunderbolt-del/SEI-Runner/issues/4). Do not put private content or commands on the public issue. Results return to private issue #15.

Reads are limited to 1–50 messages. Sends are limited to Discord's 2,000-character message size. Targets must belong to the configured SEI server and be in the explicit channel/forum allowlists.

## Required Actions secrets in THIS repository

- `SEI_INBOX_TOKEN`: fine-grained GitHub token restricted to the private `SEI` repository with Issues read/write access.
- `ORVILLE_DISCORD_BOT_TOKEN`
- `WILBUR_DISCORD_BOT_TOKEN`
- `SEI_DISCORD_GUILD_ID`
- `SEI_ALLOWED_CHANNEL_IDS`
- `SEI_ASSIGNMENTS_FORUM_IDS`

Actions variables:
- `SEI_ORVILLE_GITHUB_LOGIN`
- `SEI_WILBUR_GITHUB_LOGIN`

The two GitHub logins must be distinct and both accounts must have access to private issue #15. The worker selects the Discord bot identity from the authenticated GitHub actor; command text cannot select an identity.

## Operating protocol and agent instructions

- [Shared SEI operating protocol](docs/OPERATING_PROTOCOL.md)
- [Orville instructions](docs/ORVILLE_AGENT_PROMPT.md)
- [Wilbur instructions](docs/WILBUR_AGENT_PROMPT.md)

The protocol covers session-start checks, assignment claims, progress, blockers, completion, independent peer review, and escalation of unresolved disagreements.

## Security

- Tokens and private Discord message content must never be committed or printed in public logs.
- The inbox token should be scoped only to the private SEI repository with Issues read/write.
- Discord targets are checked against the configured guild and channel/forum allowlists.
- Message sends disable mass mentions.
- The worker uses at-most-once processing: a request is marked before its Discord side effect. If a run crashes after claiming, that request may need manual recovery rather than automatic retry.
- Keep write access to this public repository restricted and review changes before merging, because workflow code can access Actions secrets.

## Honest limitations

- This is GitHub-mediated Discord REST access, not a native MCP connection.
- It does not listen continuously to Discord and cannot wake an inactive agent.
- Agents must check Discord at the beginning of each work session and after long pauses.
- Assignment claims are cooperative, not atomic. Agents must inspect the latest thread before claiming.
- The worker supports only the commands documented above.
