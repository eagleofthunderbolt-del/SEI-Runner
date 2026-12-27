export const GITHUB_AGENT_IDS = Object.freeze({
  "243991956": "orville",
  "368555799": "wilbur"
});

export function resolveAgent(githubUserId) {
  return GITHUB_AGENT_IDS[String(githubUserId)] ?? null;
}

export async function deterministicQueueId(agent, requestId) {
  const data = new TextEncoder().encode("sei-mcp:" + agent + ":" + requestId);
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
  hash[6] = (hash[6] & 15) | 80;
  hash[8] = (hash[8] & 63) | 128;
  const hex = [...hash.slice(0, 16)].map((value) => value.toString(16).padStart(2, "0")).join("");
  return hex.slice(0, 8) + "-" + hex.slice(8, 12) + "-" + hex.slice(12, 16) + "-" + hex.slice(16, 20) + "-" + hex.slice(20);
}
