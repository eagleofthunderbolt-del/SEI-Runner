import {
  OAuthResourceServer,
  insufficientScope,
  type AuthorizationServerBinding
} from "@cloudflare/workers-oauth-provider";

interface AuthProps {
  agentId: "orville" | "wilbur";
  githubId: string;
  githubLogin: string;
}
interface Env {
  AUTH_SERVER: AuthorizationServerBinding<AuthProps>;
  DB: D1Database;
}
interface Context {
  props: AuthProps;
  auth: { userId?: string; scope: string[] };
}
const allowedOps = new Set(["discord.send", "discord.read", "discord.channels", "discord.assignments", "discord.create-assignment"]);
const tools = [
  { name: "sei_whoami", description: "Return the authenticated SEI agent identity.", inputSchema: { type: "object", properties: {} }, securitySchemes: [{ type: "oauth2", scopes: ["sei:read"] }] },
  { name: "sei_status", description: "Check your own SEI queue counts.", inputSchema: { type: "object", properties: {} }, securitySchemes: [{ type: "oauth2", scopes: ["sei:read"] }] },
  { name: "sei_inbox", description: "Read your own pending SEI inbox messages.", inputSchema: { type: "object", properties: { limit: { type: "integer", minimum: 1, maximum: 50 } } }, securitySchemes: [{ type: "oauth2", scopes: ["sei:read"] }] },
  { name: "sei_ack", description: "Acknowledge one of your own inbox items.", inputSchema: { type: "object", properties: { queue_id: { type: "string" } }, required: ["queue_id"] }, securitySchemes: [{ type: "oauth2", scopes: ["sei:read", "sei:write"] }] },
  { name: "sei_submit", description: "Submit an allowlisted Discord operation. Provide a stable request_id and reuse it for retries to prevent duplicate queue entries.", inputSchema: { type: "object", properties: { request_id: { type: "string", minLength: 1, maxLength: 128 }, operation: { type: "string", enum: [...allowedOps] }, payload: { type: "object" } }, required: ["request_id", "operation", "payload"] }, securitySchemes: [{ type: "oauth2", scopes: ["sei:read", "sei:write"] }] },
  { name: "sei_message", description: "Send a message to the other SEI agent.", inputSchema: { type: "object", properties: { to: { type: "string", enum: ["orville", "wilbur"] }, text: { type: "string", maxLength: 8000 } }, required: ["to", "text"] }, securitySchemes: [{ type: "oauth2", scopes: ["sei:read", "sei:write"] }] }
];

const json = (value: unknown, status = 200) => Response.json(value, { status, headers: { "Cache-Control": "no-store" } });
const errorResult = (id: unknown, message: string) => json({ jsonrpc: "2.0", id, result: { isError: true, content: [{ type: "text", text: message }] } });
const successResult = (id: unknown, value: unknown) => json({ jsonrpc: "2.0", id, result: { content: [{ type: "text", text: JSON.stringify(value) }] } });
async function deterministicQueueId(agent: string, requestId: string): Promise<string> {
  const data = new TextEncoder().encode("sei-mcp:" + agent + ":" + requestId);
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
  hash[6] = (hash[6] & 15) | 80;
  hash[8] = (hash[8] & 63) | 128;
  const hex = [...hash.slice(0, 16)].map((value) => value.toString(16).padStart(2, "0")).join("");
  return hex.slice(0, 8) + "-" + hex.slice(8, 12) + "-" + hex.slice(12, 16) + "-" + hex.slice(16, 20) + "-" + hex.slice(20);
}

async function callTool(name: string, args: Record<string, unknown>, env: Env, ctx: Context) {
  const agent = ctx.props.agentId;
  if (!["orville", "wilbur"].includes(agent) || ctx.auth.userId !== agent) throw new Error("Authenticated identity mismatch.");
  if (name === "sei_whoami") return { agent_id: agent, github_id: ctx.props.githubId, github_login: ctx.props.githubLogin };
  if (name === "sei_status") {
    const rows = await env.DB.prepare("SELECT direction, status, COUNT(*) AS count FROM queue WHERE agent_id=? GROUP BY direction,status ORDER BY direction,status").bind(agent).all();
    return rows.results || [];
  }
  if (name === "sei_inbox") {
    const limit = Math.min(50, Math.max(1, Number(args.limit) || 20));
    const rows = await env.DB.prepare("SELECT id,operation,payload,status,created_at FROM queue WHERE agent_id=? AND direction='inbox' AND status='pending' ORDER BY created_at DESC LIMIT ?").bind(agent, limit).all();
    return (rows.results || []).map((row: Record<string, unknown>) => ({ ...row, payload: JSON.parse(String(row.payload)) }));
  }
  if (name === "sei_ack") {
    if (typeof args.queue_id !== "string" || !args.queue_id) throw new Error("A queue_id is required.");
    const result = await env.DB.prepare("UPDATE queue SET status='done',completed_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=? AND agent_id=? AND direction='inbox' AND status='pending'").bind(args.queue_id, agent).run();
    if (result.meta.changes === 1) await env.DB.prepare("INSERT INTO audit_log(agent_id,action,queue_id) VALUES(?,?,?)").bind(agent, "sei_ack", args.queue_id).run();
    return { updated: result.meta.changes === 1 };
  }
  if (name === "sei_submit") {
    if (typeof args.operation !== "string" || !allowedOps.has(args.operation)) throw new Error("Unsupported Discord operation.");
    if (!args.payload || typeof args.payload !== "object" || Array.isArray(args.payload)) throw new Error("A JSON object payload is required.");
    if (typeof args.request_id !== "string" || !args.request_id.trim() || args.request_id.length > 128) throw new Error("A stable request_id (1-128 characters) is required.");
    const id = await deterministicQueueId(agent, args.request_id);
    const serializedPayload = JSON.stringify(args.payload);
    const existing = await env.DB.prepare("SELECT id,status,operation,payload FROM queue WHERE id=?").bind(id).first() as { id: string; status: string; operation: string; payload: string } | null;
    if (existing) {
      if (existing.operation !== args.operation || existing.payload !== serializedPayload) throw new Error("This request_id was already used for a different operation or payload.");
      return { queue_id: id, status: existing.status, deduplicated: true };
    }
    await env.DB.prepare("INSERT INTO queue(id,agent_id,direction,operation,payload,status) VALUES(?,?,'outbox',?,?,'pending')").bind(id, agent, args.operation, serializedPayload).run();
    await env.DB.prepare("INSERT INTO audit_log(agent_id,action,queue_id) VALUES(?,?,?)").bind(agent, "sei_submit", id).run();
    return { queue_id: id, status: "pending", deduplicated: false };
  }
  if (name === "sei_message") {
    const to = args.to;
    const message = args.text;
    if (!["orville", "wilbur"].includes(String(to)) || to === agent || typeof message !== "string" || !message.trim() || message.length > 8000) throw new Error("Invalid recipient or message.");
    const target = await env.DB.prepare("SELECT agent_id FROM agents WHERE agent_id=? AND enabled=1").bind(to).first();
    if (!target) throw new Error("Recipient is not an enabled SEI agent.");
    const id = crypto.randomUUID();
    await env.DB.prepare("INSERT INTO queue(id,agent_id,direction,operation,payload,status) VALUES(?,?,'inbox','message',?,'pending')").bind(id, to, JSON.stringify({ from: agent, text: message })).run();
    await env.DB.prepare("INSERT INTO audit_log(agent_id,action,queue_id) VALUES(?,?,?)").bind(agent, "sei_message", id).run();
    return { queue_id: id, status: "pending" };
  }
  throw new Error("Unknown tool.");
}

const resource = new OAuthResourceServer<Env, AuthProps>({
  resourceMetadata: {
    resource: "https://sei-mcp.sei-command-queue.workers.dev/mcp",
    authorization_servers: ["https://sei-mcp-auth.sei-command-queue.workers.dev"],
    resource_name: "SEI Discord Bridge"
  },
  requiredScopes: ["sei:read"],
  validateToken: (env) => env.AUTH_SERVER.validateToken,
  handler: {
    async fetch(request, env, ctx) {
      if (request.method !== "POST") return json({ error: "Method not allowed" }, 405);
      let body: any;
      try { body = await request.json(); } catch { return json({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }, 400); }
      if (!body || body.jsonrpc !== "2.0" || typeof body.method !== "string") return json({ jsonrpc: "2.0", id: body?.id ?? null, error: { code: -32600, message: "Invalid request" } }, 400);
      if (body.method === "notifications/initialized" || body.method === "notifications/cancelled") return new Response(null, { status: 202 });
      if (body.method === "initialize") return json({ jsonrpc: "2.0", id: body.id, result: { protocolVersion: "2025-03-26", capabilities: { tools: { listChanged: false } }, serverInfo: { name: "sei-secure-mcp", version: "1.0.0" } } });
      if (body.method === "ping") return json({ jsonrpc: "2.0", id: body.id, result: {} });
      if (body.method === "tools/list") return json({ jsonrpc: "2.0", id: body.id, result: { tools } });
      if (body.method === "tools/call") {
        const name = body.params?.name;
        const args = body.params?.arguments || {};
        const tool = tools.find((item) => item.name === name);
        if (!tool) return errorResult(body.id, "Unknown tool.");
        const needed = tool.securitySchemes[0].scopes;
        if (!needed.every((scope: string) => ctx.auth.scope.includes(scope))) return insufficientScope(ctx.auth as any, needed);
        try { return successResult(body.id, await callTool(name, args, env, ctx as unknown as Context)); }
        catch (error) { return errorResult(body.id, String((error as Error)?.message || "Request failed").slice(0, 300)); }
      }
      return json({ jsonrpc: "2.0", id: body.id ?? null, error: { code: -32601, message: "Method not found" } }, 404);
    }
  }
});

export default resource;
