export const GITHUB_AGENT_IDS: Readonly<Record<string, "orville" | "wilbur">>;
export function resolveAgent(githubUserId: string | number | undefined): "orville" | "wilbur" | null;
export function deterministicQueueId(agent: "orville" | "wilbur", requestId: string): Promise<string>;
