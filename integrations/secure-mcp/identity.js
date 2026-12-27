export const GITHUB_AGENT_IDS = Object.freeze({
  "243991956": "orville",
  "368555799": "wilbur"
});

export function resolveAgent(githubUserId) {
  return GITHUB_AGENT_IDS[String(githubUserId)] ?? null;
}
