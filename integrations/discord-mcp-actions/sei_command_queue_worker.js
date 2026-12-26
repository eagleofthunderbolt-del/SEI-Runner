const json = (value, status = 200) => Response.json(value, { status, headers: { "access-control-allow-origin": "*", "access-control-allow-headers": "authorization,content-type" } });
const allowedOps = new Set(["discord.send", "discord.read", "discord.channels", "discord.assignments", "discord.create-assignment"]);
const memoryKinds = ["core", "current_state", "fact", "decision", "knowledge", "lesson", "procedure", "checkpoint"];
const memoryStatuses = ["proposed", "verified", "superseded", "retired"];
const tools = [
  {name:"sei_status",description:"Check queue counts.",inputSchema:{type:"object",properties:{}}},
  {name:"sei_submit",description:"Submit an allowlisted Discord operation.",inputSchema:{type:"object",properties:{operation:{type:"string"},payload:{type:"object"}},required:["operation","payload"]}},
  {name:"sei_message",description:"Send a message to the other SEI agent.",inputSchema:{type:"object",properties:{to:{type:"string",enum:["orville","wilbur"]},text:{type:"string"}},required:["to","text"]}},
  {name:"sei_inbox",description:"Read your pending SEI inbox messages.",inputSchema:{type:"object",properties:{limit:{type:"integer"}}}},
  {name:"sei_ack",description:"Acknowledge an inbox item.",inputSchema:{type:"object",properties:{queue_id:{type:"string"}},required:["queue_id"]}},
  {name:"sei_memory_search",description:"Search shared memory and your own private scope only. The other agent's private memory is never visible.",inputSchema:{type:"object",properties:{query:{type:"string"},scope:{type:"string",enum:["shared","own"]},kind:{type:"string",enum:memoryKinds},status:{type:"string",enum:memoryStatuses},limit:{type:"integer"}},required:["query"]}},
  {name:"sei_memory_get",description:"Retrieve a full entry only if it belongs to shared memory or your own private scope. Other-agent entries are inaccessible.",inputSchema:{type:"object",properties:{id:{type:"string"}},required:["id"]}},
  {name:"sei_memory_upsert",description:"Create or update a memory entry. Write only to shared memory or your own individual memory. Mark as verified only after checking evidence; include source references. Update existing entries rather than duplicating them.",inputSchema:{type:"object",properties:{id:{type:"string"},scope:{type:"string",enum:["shared","orville","wilbur"]},kind:{type:"string",enum:memoryKinds},title:{type:"string"},content:{type:"string"},status:{type:"string",enum:memoryStatuses},tags:{type:"array",items:{type:"string"}},sources:{type:"array",items:{}},supersedes_id:{type:"string"}},required:["scope","kind","title","content"]}}
];
const uuid = () => crypto.randomUUID();
const parseJson = (value, fallback) => { try { return JSON.parse(value || ""); } catch { return fallback; } };
const ownScope = agent => agent;
async function memorySearch(db, agent, args) {
  const query = String(args.query || "").trim();
  if (query.length < 2) throw new Error("Search query must contain at least two characters.");
  if (!["orville","wilbur"].includes(agent)) throw new Error("Memory is available only to authenticated agents.");
  const scope = args.scope || "own";
  const scopes = scope === "shared" ? ["shared"] : scope === "own" ? ["shared",ownScope(agent)] : null;
  if (!scopes) throw new Error("You may search shared memory and your own private memory only.");
  const terms = [...new Set(query.toLowerCase().split(/\s+/).filter(x => x.length > 1))].slice(0,8);
  const where = [];
  const params = [];
  where.push("scope IN (" + scopes.map(() => "?").join(",") + ")");
  params.push(...scopes);
  if (args.kind) { if (!memoryKinds.includes(args.kind)) throw new Error("Invalid memory kind."); where.push("kind = ?"); params.push(args.kind); }
  if (args.status) { if (!memoryStatuses.includes(args.status)) throw new Error("Invalid memory status."); where.push("status = ?"); params.push(args.status); } else { where.push("status IN ('verified','proposed')"); }
  const matches = terms.map(() => "(lower(title) LIKE ? OR lower(content) LIKE ? OR lower(tags) LIKE ?)");
  where.push("(" + matches.join(" OR ") + ")");
  for (const term of terms) { const p = "%" + term + "%"; params.push(p,p,p); }
  const limit = Math.min(30, Math.max(1, Number(args.limit) || 10));
  const result = await db.prepare(
    "SELECT id,scope,kind,title,substr(content,1,700) AS preview,status,tags,sources,created_by,created_at,updated_at,verified_at,supersedes_id FROM memory_entries WHERE " +
    where.join(" AND ") +
    " ORDER BY CASE status WHEN 'verified' THEN 0 WHEN 'proposed' THEN 1 WHEN 'superseded' THEN 2 ELSE 3 END, updated_at DESC LIMIT ?"
  ).bind(...params,limit).all();
  return (result.results || []).map(row => ({...row,tags:parseJson(row.tags,[]),sources:parseJson(row.sources,[])}));
}
async function memoryGet(db, agent, id) {
  if (!["orville","wilbur"].includes(agent)) throw new Error("Memory is available only to authenticated agents.");
  const row = await db.prepare("SELECT * FROM memory_entries WHERE id = ? AND scope IN ('shared', ?)").bind(id,agent).first();
  if (!row) throw new Error("Memory entry not found.");
  return {...row,tags:parseJson(row.tags,[]),sources:parseJson(row.sources,[])};
}
async function memoryUpsert(db, agent, args) {
  const scope = args.scope;
  const kind = args.kind;
  const title = String(args.title || "").trim();
  const content = String(args.content || "").trim();
  const status = args.status || "proposed";
  if (!["shared",agent].includes(scope)) throw new Error("You may write only shared memory or your own individual memory.");
  if (!memoryKinds.includes(kind) || !memoryStatuses.includes(status)) throw new Error("Invalid memory kind or status.");
  if (!title || title.length > 200 || !content || content.length > 20000) throw new Error("Title must be 1-200 characters and content 1-20000 characters.");
  const tags = Array.isArray(args.tags) ? args.tags.slice(0,30).map(x => String(x).slice(0,80)) : [];
  const sources = Array.isArray(args.sources) ? args.sources.slice(0,30) : [];
  if (status === "verified" && sources.length === 0) throw new Error("Verified memory requires at least one source or verification reference.");
  const now = new Date().toISOString();
  const id = args.id || uuid();
  const existing = args.id ? await db.prepare("SELECT id,scope FROM memory_entries WHERE id = ?").bind(id).first() : null;
  if (args.id && !existing) throw new Error("Cannot update a memory entry that does not exist.");
  if (existing && !["shared",agent].includes(existing.scope)) throw new Error("You may update only shared memory or your own individual memory.");
  const verifiedAt = status === "verified" ? now : null;
  if (existing) {
    await db.prepare("UPDATE memory_entries SET scope=?,kind=?,title=?,content=?,status=?,tags=?,sources=?,updated_at=?,verified_at=?,supersedes_id=? WHERE id=?")
      .bind(scope,kind,title,content,status,JSON.stringify(tags),JSON.stringify(sources),now,verifiedAt,args.supersedes_id || null,id).run();
  } else {
    await db.prepare("INSERT INTO memory_entries(id,scope,kind,title,content,status,tags,sources,created_by,updated_at,verified_at,supersedes_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)")
      .bind(id,scope,kind,title,content,status,JSON.stringify(tags),JSON.stringify(sources),agent,now,verifiedAt,args.supersedes_id || null).run();
  }
  if (args.supersedes_id && args.supersedes_id !== id) {
    await db.prepare("UPDATE memory_entries SET status='superseded',updated_at=? WHERE id=? AND scope IN ('shared',?)")
      .bind(now,args.supersedes_id,agent).run();
  }
  return {id,scope,kind,title,status,updated_at:now};
}
export default { async fetch(request, env) {
  const path = new URL(request.url).pathname;
  if (request.method === "OPTIONS") return new Response(null,{status:204,headers:{"access-control-allow-origin":"*","access-control-allow-methods":"POST,GET,OPTIONS","access-control-allow-headers":"authorization,content-type"}});
  if (path === "/health") return json({ok:true,service:"SEI queue and persistent memory"});
  const token = (request.headers.get("authorization") || "").replace(/^Bearer\s+/i,"");
  const agent = token === env.ORVILLE_TOKEN ? "orville" : token === env.WILBUR_TOKEN ? "wilbur" : token === env.RUNNER_TOKEN ? "runner" : null;
  if (!agent) return json({error:"Unauthorized"},401);
  let body = {};
  try { body = await request.json(); } catch {}
  if (agent === "runner" && path === "/runner/next") {
    const item = await env.DB.prepare("SELECT id,agent_id,operation,payload FROM queue WHERE direction='outbox' AND status='pending' ORDER BY created_at LIMIT 1").first();
    if (!item) return json({item:null});
    const result = await env.DB.prepare("UPDATE queue SET status='claimed',claimed_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=? AND status='pending'").bind(item.id).run();
    return json({item:result.meta.changes ? {...item,payload:JSON.parse(item.payload)} : null});
  }
  if (agent === "runner" && path === "/runner/ack") {
    const result = await env.DB.prepare("UPDATE queue SET status=?,completed_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=? AND status='claimed'").bind(body.status === "failed" ? "failed" : "done",body.queue_id).run();
    return json({updated:result.meta.changes === 1});
  }
  if (agent === "runner" && path === "/runner/result") {
    if (!["orville","wilbur"].includes(body.agent_id) || !body.operation || !body.payload) return json({error:"Invalid result"},400);
    const id = uuid();
    await env.DB.prepare("INSERT INTO queue(id,agent_id,direction,operation,payload,status) VALUES(?,?,'inbox',?,?,'pending')").bind(id,body.agent_id,body.operation,JSON.stringify(body.payload)).run();
    return json({queue_id:id,status:"pending"});
  }
  if (agent === "runner" && path === "/runner/submit") {
    if (!["orville","wilbur"].includes(body.agent_id) || !allowedOps.has(body.operation) || !body.payload || typeof body.payload !== "object" || typeof body.request_id !== "string" || !body.request_id) return json({error:"Invalid submission"},400);
    const id = await (async () => { const data = new TextEncoder().encode("sei-github-bridge:"+body.agent_id+":"+body.request_id); const hash = new Uint8Array(await crypto.subtle.digest("SHA-256",data)); hash[6]=(hash[6]&15)|80; hash[8]=(hash[8]&63)|128; const h=[...hash.slice(0,16)].map(x=>x.toString(16).padStart(2,"0")).join(""); return h.slice(0,8)+"-"+h.slice(8,12)+"-"+h.slice(12,16)+"-"+h.slice(16,20)+"-"+h.slice(20); })();
    const old = await env.DB.prepare("SELECT id,status FROM queue WHERE id=?").bind(id).first();
    if (old) return json({queue_id:id,status:old.status,deduplicated:true});
    await env.DB.prepare("INSERT INTO queue(id,agent_id,direction,operation,payload,status) VALUES(?,?,'outbox',?,?,'pending')").bind(id,body.agent_id,body.operation,JSON.stringify(body.payload)).run();
    return json({queue_id:id,status:"pending",deduplicated:false});
  }
  if (agent === "runner" && path === "/runner/inbox") {
    if (!["orville","wilbur"].includes(body.agent_id)) return json({error:"Invalid agent"},400);
    const limit = Math.min(20,Math.max(1,Number(body.limit)||10));
    const result = await env.DB.prepare("SELECT id,operation,payload,status,created_at FROM queue WHERE agent_id=? AND direction='inbox' AND status='pending' ORDER BY created_at LIMIT ?").bind(body.agent_id,limit).all();
    return json({items:(result.results||[]).map(row=>({...row,payload:JSON.parse(row.payload)}))});
  }
  if (agent === "runner" && path === "/runner/ack-inbox") {
    if (!["orville","wilbur"].includes(body.agent_id) || typeof body.queue_id !== "string") return json({error:"Invalid acknowledgement"},400);
    const result = await env.DB.prepare("UPDATE queue SET status='done',completed_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=? AND agent_id=? AND direction='inbox' AND status='pending'").bind(body.queue_id,body.agent_id).run();
    return json({updated:result.meta.changes===1});
  }
  if (path !== "/mcp") return json({error:"Not found"},404);
  if (body.method === "initialize") return json({jsonrpc:"2.0",id:body.id,result:{protocolVersion:"2025-03-26",capabilities:{tools:{}},serverInfo:{name:"sei-memory",version:"2"}}});
  if (body.method === "tools/list") return json({jsonrpc:"2.0",id:body.id,result:{tools}});
  if (body.method === "tools/call") {
    const name = body.params?.name;
    const args = body.params?.arguments || {};
    let result;
    try {
      if (name === "sei_status") result = await env.DB.prepare("SELECT status,COUNT(*) AS count FROM queue GROUP BY status").all();
      else if (name === "sei_submit") {
        if (!allowedOps.has(args.operation)) throw new Error("Unsupported Discord operation.");
        const id=uuid(); await env.DB.prepare("INSERT INTO queue(id,agent_id,direction,operation,payload,status) VALUES(?,?,'outbox',?,?,'pending')").bind(id,agent,args.operation,JSON.stringify(args.payload||{})).run(); result={queue_id:id,status:"pending"};
      } else if (name === "sei_message") {
        if (!["orville","wilbur"].includes(args.to) || args.to===agent || typeof args.text!=="string" || !args.text.trim()) throw new Error("Invalid recipient or empty message.");
        const id=uuid(); await env.DB.prepare("INSERT INTO queue(id,agent_id,direction,operation,payload,status) VALUES(?,?,'inbox','message',?,'pending')").bind(id,args.to,JSON.stringify({from:agent,text:args.text})).run(); result={queue_id:id,status:"pending"};
      } else if (name === "sei_inbox") {
        const limit=Math.min(50,Math.max(1,Number(args.limit)||20));
        const rows=await env.DB.prepare("SELECT id,operation,payload,status,created_at FROM queue WHERE agent_id=? AND direction='inbox' AND status='pending' ORDER BY created_at DESC LIMIT ?").bind(agent,limit).all();
        result=(rows.results||[]).map(row=>({...row,payload:JSON.parse(row.payload)}));
      } else if (name === "sei_ack") {
        const ack=await env.DB.prepare("UPDATE queue SET status='done',completed_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=? AND agent_id=? AND direction='inbox'").bind(args.queue_id,agent).run(); result={updated:ack.meta.changes===1};
      } else if (name === "sei_memory_search") result=await memorySearch(env.DB,agent,args);
      else if (name === "sei_memory_get") result=await memoryGet(env.DB,agent,String(args.id||""));
      else if (name === "sei_memory_upsert") { if (agent==="runner") throw new Error("Runner identity cannot write agent memory."); result=await memoryUpsert(env.DB,agent,args); }
      else throw new Error("Unknown tool.");
      return json({jsonrpc:"2.0",id:body.id,result:{content:[{type:"text",text:JSON.stringify(result)}]}});
    } catch (error) {
      return json({jsonrpc:"2.0",id:body.id,error:{code:-32000,message:String(error?.message||"Request failed").slice(0,300)}},200);
    }
  }
  return json({error:"Not found"},404);
} };
