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

## Secrets required for deployment

Add these two GitHub Actions repository secrets in `eagleofthunderbolt-del/SEI-Runner`:

- `CLOUDFLARE_API_TOKEN`: a Cloudflare account API token scoped to the two existing Workers `sei-mcp-auth` and `sei-mcp` with the **Workers: Editor** role. No D1 or KV data permissions are needed merely to deploy their bindings. It is used only by the deployment job.
- `SEI_GITHUB_CLIENT_SECRET`: the secret from the GitHub OAuth App named `SEI Secure MCP`.

The public GitHub OAuth Client ID is already in the Worker configuration. The GitHub Client Secret is never committed or placed in chat; the deployment workflow transfers it directly from the protected GitHub Actions secret `SEI_GITHUB_CLIENT_SECRET` into the authorization Worker as a Cloudflare Worker secret.

## Deploy

After both repository secrets exist, open GitHub Actions, choose **Secure SEI MCP build**, select branch `feat/secure-chatgpt-mcp-oauth`, and run the workflow. The verification job runs first. Only if tests and both Wrangler builds pass does the deployment job publish the authorization Worker, install its GitHub OAuth secret, and publish the MCP resource Worker.

The workflow does not modify the existing queue Worker or start an SEI operating trial.


## Deployment and validation status

The OAuth authorization and MCP resource Workers are deployed. Their RFC 8414 authorization-server metadata and path-specific RFC 9728 protected-resource metadata have been fetched successfully. CI tests/typecheck and both Wrangler bundle checks passed before deployment. The live `sei_whoami` tool also returns the granted scopes.

This confirms infrastructure deployment and public discovery only. It does not claim that Orville or Wilbur has completed a separate GitHub sign-in, that ChatGPT has completed an end-to-end OAuth connection, or that cross-agent isolation has been live-tested. Those checks remain part of the later agent onboarding/operational validation phase.
