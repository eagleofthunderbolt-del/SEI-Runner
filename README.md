# SEI Runner

This public repository contains the source code for SEI's **on-demand Discord worker**. It is not a long-running server.

## Chosen deployment: private GitHub Actions inbox

The workflow lives in the private `eagleofthunderbolt-del/SEI` repository and is triggered by new comments on private issue #15. It checks out this repository's worker code, calls Discord's REST API, and posts the result back to that same private issue.

**This design does not require a Discord MCP server, OpenAI Secure MCP Tunnel, VPS, or a persistent process.** Orville and Wilbur invoke it through the GitHub app/connector in their ChatGPT conversations. That GitHub connection is still required: GitHub Actions does not automatically appear as a GPT tool.

## Security boundary

- Private issue #15 is the command inbox and result channel. Discord message content must never be copied into this public repository, public issues, workflow names, logs, or artifacts.
- The worker accepts only a fixed command grammar and only two configured GitHub actor logins.
- Each actor maps to exactly one separate Discord bot token.
- Guild, channel, and assignment-forum IDs are checked against explicit allowlists.
- Message sends disable all mentions.
- The worker does not print command bodies, Discord responses, secrets, or message content to Actions logs.
- Discord text returned to GitHub has @mentions neutralized to avoid accidental GitHub notifications.
- The public repository contains code only. No credentials or real Discord IDs belong here.

## Commands

Comment on private issue #15:

```text
/sei-discord channels
/sei-discord assignments
/sei-discord read CHANNEL_ID [LIMIT]
/sei-discord send CHANNEL_ID
Your message on the following lines.
```

Reads are limited to 1–50 messages. Sends are limited to Discord's 2,000-character message size. Assignment discovery lists active threads in configured forum channels; read/send operations can target an allowlisted channel or a thread whose parent is an approved assignment forum.

## Required configuration in the PRIVATE SEI repository

Actions secrets:
- `ORVILLE_DISCORD_BOT_TOKEN`
- `WILBUR_DISCORD_BOT_TOKEN`
- `SEI_DISCORD_GUILD_ID`
- `SEI_ALLOWED_CHANNEL_IDS`
- `SEI_ASSIGNMENTS_FORUM_IDS`

Actions variables:
- `SEI_ORVILLE_GITHUB_LOGIN`
- `SEI_WILBUR_GITHUB_LOGIN`
- `SEI_RUNNER_REF` (pinned commit SHA of the reviewed worker code)

The two GitHub logins must be distinct and must belong to the respective agents' GitHub connections. Both accounts need access to the private SEI repository and issue #15. If both agents use the same GitHub login, the workflow cannot reliably distinguish their identities and will fail closed.

## Status

Worker code is a proposal until reviewed and merged. The private workflow is separate and also remains a proposal until reviewed and merged. No credentials are configured and no Discord requests are made by this repository alone.
