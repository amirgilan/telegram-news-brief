import test from "node:test";
import assert from "node:assert/strict";
import { buildPlan } from "../web/config.mjs";

const sample = {
  topic:"Server hardware", language:"English", keywords:"GPU", channel:"@test_channel",
  owner:"123456789", token:"123456789:fake_test_token_only_1234", gemini:"fake_gemini_key_for_testing_only",
  host:"server.example.org", port:"2222", sshUser:"ubuntu", publicKey:"", notebook:true,
  feeds:"https://example.org/feed.xml\nhttps://example.org/feed.xml", pages:""
};
test("builds a private profile and normalizes sources", () => {
  const plan = buildPlan(sample);
  assert.equal(plan.target, "ubuntu@server.example.org");
  assert.equal(plan.port, 2222);
  assert.deepEqual(plan.config.feeds, ["https://example.org/feed.xml"]);
  assert.equal(plan.config.notebook, true);
  assert.equal(plan.config.token, sample.token);
});
test("rejects command injection, private key material, and unsupported sources", () => {
  for (const patch of [
    {host:"example.org; echo bad"}, {sshUser:"$(date)"}, {port:"65536"},
    {publicKey:"-----BEGIN OPENSSH PRIVATE KEY-----"}, {feeds:"http://example.org/feed"},
    {feeds:"https://name:password@example.org/feed"}, {feeds:""}, {owner:"@owner"}
  ]) assert.throws(() => buildPlan({...sample, ...patch}));
});
