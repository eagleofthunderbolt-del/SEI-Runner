const json = (value, status = 200) => Response.json(value, { status, headers: { "access-control-allow-origin": "*", "access-control-allow-headers": "authorization,content-type" } });
const allowedOps = new Set(["discord.send", "discord.read", "discord.channels", "discord.assignments", "discord.create-assignment"]);
const tools = [
  {name:"sei_status",description:"Check queue counts.",inputSchema:{type:"object",properties:{}}},
  {name:"sei_submit",description:"Submit an allowlisted Discord operation.",inputSchema:{type:"object",properties:{operation:{type:"string"},payload:{type:"object"}},required:["operation","payload"]}},
  {name:"sei_message",description:"Send a message to the other SEI agent.",inputSchema:{type:"object",properties:{to:{type:"string",enum:["orville","wilbur"]},text:{type:"string"}},required:["to","text"]}},
  {name:"sei_inbox",description:"Read your pending SEI inbox messages.",inputSchema:{type:"object",properties:{limit:{type:"integer"}}}},
  {name:"sei_ack",description:"Acknowledge an inbox item.",inputSchema:{type:"object",properties:{queue_id:{type:"string"}},required:["queue_id"]}},
];
const uuid = () => crypto.randomUUID();
const parseJson = (value, fallback) => { try { return JSON.parse(value || ""); } catch { return fallback; } };
export default { async fetch(request, env) {
  const path = new URL(request.url).pathname;
  if (request.method === "OPTIONS") return new Response(null,{status:204,headers:{"access-control-allow-origin":"*","access-control-allow-methods":"POST,GET,OPTIONS","access-control-allow-headers":"authorization,content-type"}});
  if (path === "/health") return json({ok:true,service:"SEI command queue"});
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
  if (body.method === "initialize") return json({jsonrpc:"2.0",id:body.id,result:{protocolVersion:"2025-03-26",capabilities:{tools:{}},serverInfo:{name:"sei-command-queue",version:"3"}}});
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
      } else throw new Error("Unknown tool.");
      return json({jsonrpc:"2.0",id:body.id,result:{content:[{type:"text",text:JSON.stringify(result)}]}});
    } catch (error) {
      return json({jsonrpc:"2.0",id:body.id,error:{code:-32000,message:String(error?.message||"Request failed").slice(0,300)}},200);
    }
  }
  return json({error:"Not found"},404);
} };
