# SEI Discord MCP

A direct Discord MCP connector for Orville and Wilbur. It uses Discord's REST API only: no Gateway listener, polling loop, webhook relay, or GitHub issue inbox.

## Tools

- `list_channels`: list allowlisted channels.
- `read_recent_messages(channel_id, limit)`: read recent messages.
- `list_assignment_threads(limit)`: list active threads in configured assignment forums.
- `send_message(channel_id, message)`: send to an allowlisted channel; mass mentions are disabled.

## Important deployment model

Run **one server instance per Discord bot identity**. Each instance has its own `DISCORD_BOT_TOKEN` and its own OpenAI Secure MCP Tunnel runtime. This keeps Orville and Wilbur separate even though they use the same code.

The MCP server can run over stdio. The OpenAI `tunnel-client` runs beside it and launches the command. The tunnel client must remain running whenever ChatGPT needs to call the tools. GitHub Actions is not the host for this process: Actions jobs are temporary and cannot provide a continuously available MCP runtime.

## Local setup

1. Install Python 3.11+ and `uv`.
2. From this directory, run `uv sync`.
3. Set the environment variables listed in `.env.example` in your local secret manager or shell. Do not commit a real `.env`.
4. Configure `tunnel-client` to launch `uv run sei-discord-mcp` as its stdio MCP command.
5. Keep that tunnel runtime running, then add the tunnel to ChatGPT using **Connection: Tunnel** and the matching tunnel ID.

Required environment:
- `DISCORD_BOT_TOKEN`: token for this one bot only.
- `SEI_DISCORD_GUILD_ID`: SEI server ID.
- `SEI_ALLOWED_CHANNEL_IDS`: comma-separated channel IDs the bot may read/write.
- `SEI_ASSIGNMENTS_FORUM_IDS`: comma-separated assignment forum IDs.

## Two-agent setup

Create a separate tunnel and runtime profile for each bot:
- Orville runtime: Orville bot token + Orville tunnel ID.
- Wilbur runtime: Wilbur bot token + Wilbur tunnel ID.

Add the corresponding tunnel to each agent's ChatGPT custom MCP app. Do not share one bot token between agents. If the ChatGPT accounts cannot access the same Platform organization/tunnel permissions, that must be resolved before connector setup.

## Security

- Keep this repository's source public if desired; never commit secrets.
- Use channel allowlists and least-privilege Discord permissions.
- Keep message contents out of GitHub Actions logs, issues, and artifacts.
- A public source repository does not make the MCP endpoint itself public, but anyone with code access can inspect the implementation.
- This server does not wake an inactive ChatGPT conversation. Each agent calls its tools when it checks Discord.
