# Secure SEI MCP connector

This directory contains the OAuth 2.1 authorization server and protected MCP resource server for ChatGPT.

## Identity model

GitHub OAuth is used only as the identity proof. The authorization Worker maps immutable GitHub numeric account IDs to fixed SEI principals:
- `243991956` -> `orville`
- `368555799` -> `wilbur`

No role-selection input is accepted. Unlisted GitHub IDs receive no token. OAuth tokens are audience-bound to the MCP resource and contain encrypted agent identity properties. The resource Worker verifies every token through a Cloudflare Service Binding and checks scopes per tool.

## Workers

- Authorization Worker: `sei-mcp-auth`
- Resource Worker: `sei-mcp`
- Resource URL: `https://sei-mcp.sei-command-queue.workers.dev/mcp`
- Issuer: `https://sei-mcp-auth.sei-command-queue.workers.dev`
- GitHub callback: `https://sei-mcp-auth.sei-command-queue.workers.dev/callback`

The resource Worker uses the existing `sei-command-queue` D1 database. It accesses only `agents`, `audit_log`, and `queue`. It never exposes `memory_entries`. The existing Discord Runner and current queue Worker remain untouched.

## Secrets

Set these as secrets on the `sei-mcp-auth` Worker:
- `GITHUB_CLIENT_ID`: the public OAuth application client ID.
- `GITHUB_CLIENT_SECRET`: the GitHub OAuth application secret.

The Client ID is configured as a Worker secret too to keep the environment contract uniform. Never put either value in source control or chat.

## Build and verification

Run `npm install` and `npm run check`. The GitHub Actions workflow type-checks and bundles both Workers, then uploads a short-lived artifact. Deployment is intentionally separate from verification; the existing live queue is not modified by the build workflow.
