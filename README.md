# SEI Runner

This public repository hosts the execution code for SEI's on-demand Discord integration.

The main `SEI` repository remains private. The runner must never publish Discord message content, command payloads, bot identities, or execution results in this repository's issues, logs, artifacts, summaries, or workflow names.

## Intended design

- A scheduled GitHub Actions workflow runs on GitHub-hosted public-repository runners.
- It reads pending commands from the private `eagleofthunderbolt-del/SEI` command inbox.
- It accepts commands only from the two explicitly configured GitHub account logins for Orville and Wilbur.
- It selects the corresponding, separate Discord bot token based on the authenticated private-issue comment author.
- It validates the target guild, channel, and forum against explicit allowlists before any Discord operation.
- It sends results only to the private SEI command inbox or approved private Discord channels.
- It writes only generic success/failure status to public Actions logs. Never print environment variables, request bodies, Discord responses, message content, or secrets.

## Security rules

1. Never commit tokens, private keys, runtime credentials, guild IDs, channel IDs, or private message content.
2. Store credentials only as GitHub Actions secrets in this repository.
3. Keep the workflow on the protected default branch. Do not execute code from pull-request branches with secrets.
4. Use least-privilege GitHub permissions and separate Orville/Wilbur Discord bot tokens.
5. Keep the main SEI repository private.
6. Do not enable the runner until its authorization, allowlists, and output handling have been reviewed.

## Status

Scaffolding only. No credentials are configured, no workflow is enabled, and no Discord requests are made yet.
