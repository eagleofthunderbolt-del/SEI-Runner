import test from "node:test";
import assert from "node:assert/strict";
import { resolveAgent } from "./identity.js";

test("maps the two exact GitHub account IDs to fixed SEI principals", () => {
  assert.equal(resolveAgent(243991956), "orville");
  assert.equal(resolveAgent("368555799"), "wilbur");
});

test("rejects unknown identities and never accepts a caller-selected role", () => {
  assert.equal(resolveAgent(1), null);
  assert.equal(resolveAgent("orville"), null);
  assert.equal(resolveAgent("ORVILLE"), null);
  assert.equal(resolveAgent(undefined), null);
});

test("creates stable, agent-scoped UUIDs for idempotent submissions", async () => {
  const { deterministicQueueId } = await import("./identity.js");
  const first = await deterministicQueueId("orville", "request-123");
  const retry = await deterministicQueueId("orville", "request-123");
  const otherAgent = await deterministicQueueId("wilbur", "request-123");
  const otherRequest = await deterministicQueueId("orville", "request-456");
  assert.match(first, /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/);
  assert.equal(first, retry);
  assert.notEqual(first, otherAgent);
  assert.notEqual(first, otherRequest);
});
