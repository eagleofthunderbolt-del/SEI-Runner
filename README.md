# SEI Runner

This public repository contains source code for SEI's **on-demand Discord worker**. It is not a long-running server.

## Architecture: public Actions worker + private inbox

- The private `eagleofthunderbolt-del/SEI` repository's issue #15 is the command inbox and private result channel.
- This public repository runs a scheduled GitHub Actions job every five minutes.
- The worker reads new comments from private issue #15, accepts only the two configured GitHub actors, calls Discord REST using the matching bot token, and posts results back to that same private issue.
- A hidden comment marker makes each accepted request at-most-once, avoiding accidental duplicate sends if a job is retried.
- Public Actions logs contain only a generic count/status. Discord content and command text stay in the private repository.

**This design does not require a Discord MCP server, OpenAI Secure MCP Tunnel, VPS, or persistent process.** GitHub Actions is the temporary worker. Each agent still needs its own GitHub identity with access to the private SEI issue to submit commands and read results.

## Commands

Comment on [private SEI issue #15](https://github.com/eagleofthunderbolt-del/SEI/issues/15):

```text
/sei-discord channels
/sei-discord assignments
/sei-discord create-assignment FORUM_ID
Assignment title
Assignment description on following lines
/sei-discord read CHANNEL_ID [LIMIT]
/sei-discord send CHANNEL_ID
Your message on the following lines.
```

Reads are limited to 1–50 messages. Sends are limited to Discord's 2,000-character message size. Targets must belong to the configured SEI server and be in the explicit channel/forum allowlists.

## Required configuration in THIS repository's Actions secrets

- `SEI_INBOX_TOKEN`: fine-grained GitHub token restricted to the private `SEI` repository with Issues read/write access. It is used only to read issue #15 and post private replies.
- `ORVILLE_DISCORD_BOT_TOKEN`
- `WILBUR_DISCORD_BOT_TOKEN`
- `SEI_DISCORD_GUILD_ID`
- `SEI_ALLOWED_CHANNEL_IDS`
- `SEI_ASSIGNMENTS_FORUM_IDS`

Actions variables:
- `SEI_ORVILLE_GITHUB_LOGIN`
- `SEI_WILBUR_GITHUB_LOGIN`

The two GitHub logins must be distinct and must belong to the agents' separate GitHub identities. Both accounts need access to the private SEI repository and issue #15. If both agents use the same GitHub login, the worker fails closed rather than allowing a caller to select a bot identity.

## Security

- Never commit tokens, private keys, guild IDs, channel IDs, or private Discord message content.
- Keep the private inbox token scoped to the one private repository and Issues read/write.
- Discord bot tokens are separate and selected only by authenticated GitHub actor.
- The worker accepts a fixed command grammar, validates guild and channel/forum allowlists, and disables mass mentions on sends.
- It claims a command in the private inbox before executing it. This prevents duplicate side effects, but a job crash after claiming may require manual recovery of that request.
- Do not expose command bodies, Discord responses, secrets, or message content in public workflow logs or artifacts.
- Public repository collaborators who can alter the default branch can change worker code. Keep write access restricted and review changes before merging.

## Limitations and status

- This is not MCP: the agents submit a GitHub comment and receive a private GitHub reply.
- Scheduled GitHub Actions runs no more often than every five minutes and can be delayed by GitHub.
- The worker is a draft and has not been tested against live Discord or configured with credentials.
- No secrets or real Discord IDs are stored in this repository.
