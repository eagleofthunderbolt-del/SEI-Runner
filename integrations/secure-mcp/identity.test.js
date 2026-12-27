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
