import assert from "node:assert/strict";
import test from "node:test";
import { DirectHostSession } from "../server/dist/host/direct/direct-session.js";
import { DirectHttpTransport } from "../server/dist/host/direct/transport-http.js";
import { classifyDirectFailure, isUnknownHostOutcomeError } from "../server/dist/host/protocol/host-outcome.js";
import { listenFakeDirectHost } from "./helpers/fake-direct-host.mjs";

const LUA_EXECUTED = "sv-mcp/luaExecuted";
const DEADLINE_MS = 5000;
const HOST = { pid: 42, imageBase: "0x1234", productVersion: "2.3.0.0" };
const LUA_HOST = { hostName: "Synthesizer V Studio Pro", hostVersion: "2.3.0" };
const INIT = { result: { protocolVersion: "2025-06-18", capabilities: { tools: {} }, serverInfo: { name: "sv-mcp" } } };
const TOOLS = { result: { tools: [{ name: "sv_eval" }, { name: "sv_host_info" }] } };
const PROGRAM = {
  version: 1, program: "hostIdentityV1", kind: "read",
  project: { fileName: "", mainGroups: { $sv: "array", length: 0, entries: [] } },
  data: LUA_HOST,
};

function tool(text, luaExecuted, isError = false) {
  return { result: { content: [{ type: "text", text }], isError, _meta: { [LUA_EXECUTED]: luaExecuted } } };
}
const info = (identity = HOST) => tool(JSON.stringify(identity), false);
const read = (program = PROGRAM) => tool(JSON.stringify(program), true);
const attach = (identity) => [info(identity), INIT, TOOLS, read()];
const readIdentity = (session) => session.withExclusive((lease) => lease.read("hostIdentityV1", {}));
const deadline = () => performance.now() + DEADLINE_MS;
const operations = (host) => host.requests.map(({ json }) => json.params?.name ?? json.method);

async function serverFor(t, steps) {
  const host = await listenFakeDirectHost(steps);
  t.after(() => host.close());
  return host;
}

function expectFailure(code, uncertain) {
  return (error) => error.code === code && isUnknownHostOutcomeError(error) === uncertain;
}

test("cold read handshakes once and each stable read sends one identity POST and one eval POST", async (t) => {
  const host = await serverFor(t, [...attach(), info(), read(), { result: {} }]);
  const session = new DirectHostSession({ testEndpoint: host.endpoint });
  t.after(() => session.close());
  assert.equal(session.getStatus().state, "detached");
  assert.equal(host.requests.length, 0);
  const cold = await readIdentity(session);
  assert.deepEqual(cold, { epoch: session.getStatus().epoch, project: { fileName: "", mainGroups: [] }, data: LUA_HOST });
  assert.deepEqual(session.getStatus().identity, { ...HOST, ...LUA_HOST });
  assert.deepEqual(operations(host), ["sv_host_info", "initialize", "tools/list", "sv_eval"]);
  assert.deepEqual(await readIdentity(session), cold);
  assert.deepEqual(operations(host).slice(4), ["sv_host_info", "sv_eval"]);
  assert.equal(await session.ping(), "pong");
  assert.equal(operations(host).at(-1), "ping");
  assert.ok(host.requests.every(({ method, url }) => method === "POST" && url === "/mcp"));
  assert.equal(new Set(host.requests.map(({ socket }) => socket)).size, host.requests.length);
  assert.equal(new Set(host.requests.map(({ json }) => json.id)).size, host.requests.length);
});

test("observed detach and process replacement invalidate the epoch and renegotiate", async (t) => {
  const replacement = { ...HOST, imageBase: "0x5678" };
  const host = await serverFor(t, [...attach(), info(), { drop: true }, ...attach(), ...attach(replacement)]);
  const session = new DirectHostSession({ testEndpoint: host.endpoint });
  t.after(() => session.close());
  const initial = (await readIdentity(session)).epoch;
  await assert.rejects(readIdentity(session), expectFailure("HOST_DETACHED", false));
  assert.equal(session.getStatus().state, "detached");
  assert.equal(session.getStatus().epoch, initial + 1);
  assert.deepEqual(operations(host).slice(4), ["sv_host_info", "sv_eval"]);
  assert.equal((await readIdentity(session)).epoch, initial + 1);
  assert.equal((await readIdentity(session)).epoch, initial + 2);
  assert.deepEqual(operations(host).slice(6), [...operations(host).slice(0, 4), ...operations(host).slice(0, 4)]);
});

test("a different project witness advances the epoch without renegotiation", async (t) => {
  const project = { fileName: "", mainGroups: { $sv: "array", length: 1, entries: [[0, { trackIndex: 2, uuid: "synthetic" }]] } };
  const host = await serverFor(t, [...attach(), info(), read({ ...PROGRAM, project })]);
  const session = new DirectHostSession({ testEndpoint: host.endpoint });
  t.after(() => session.close());
  const initial = (await readIdentity(session)).epoch;
  const observed = await readIdentity(session);
  assert.equal(observed.epoch, initial + 1);
  assert.deepEqual(observed.project.mainGroups, [{ trackIndex: 2, uuid: "synthetic" }]);
  assert.deepEqual(operations(host).slice(4), ["sv_host_info", "sv_eval"]);
});

test("lease scopes are FIFO and an escaped lease cannot contact the host", async (t) => {
  const host = await serverFor(t, [...attach(), info(), read()]);
  const session = new DirectHostSession({ testEndpoint: host.endpoint });
  t.after(() => session.close());
  let release;
  let entered;
  const enteredFirst = new Promise((resolve) => { entered = resolve; });
  const hold = new Promise((resolve) => { release = resolve; });
  const first = session.withExclusive(async (lease) => {
    entered();
    await hold;
    await lease.read("hostIdentityV1", {});
    return lease;
  });
  const second = readIdentity(session);
  await enteredFirst;
  try {
    assert.equal(host.requests.length, 4);
  } finally {
    release();
  }
  const expired = await first;
  await second;
  await assert.rejects(expired.read("hostIdentityV1", {}), expectFailure("STALE_CONTEXT", false));
  assert.equal(host.requests.length, 6);
});

test("failed PID, handshake or tool guards never dispatch Lua", async (t) => {
  const cases = [
    { options: { expectedPid: 7 }, steps: [info()], code: "STALE_CONTEXT" },
    { steps: [info(), { result: {} }], code: "UNSUPPORTED_HOST_CAPABILITY" },
    { steps: [info(), INIT, { result: { tools: [] } }], code: "UNSUPPORTED_HOST_CAPABILITY" },
  ];
  for (const { steps, options, code } of cases) {
    const host = await serverFor(t, steps);
    const session = new DirectHostSession({ testEndpoint: host.endpoint, ...options });
    t.after(() => session.close());
    await assert.rejects(readIdentity(session), expectFailure(code, false));
    assert.equal(host.requests.length, steps.length);
    assert.ok(!operations(host).includes("sv_eval"));
  }
});

test("invalid program version, kind, identity data and project entries fail closed", async (t) => {
  const malformed = [
    { ...PROGRAM, version: 0 },
    { ...PROGRAM, kind: "commit" },
    { ...PROGRAM, program: "otherV1" },
    { ...PROGRAM, data: { ...LUA_HOST, hostName: 42 } },
    { ...PROGRAM, project: { ...PROGRAM.project, mainGroups: { $sv: "array", length: 1, entries: [[2, {}]] } } },
  ];
  const host = await serverFor(t, malformed.flatMap((reply) => [info(), INIT, TOOLS, read(reply)]));
  const session = new DirectHostSession({ testEndpoint: host.endpoint });
  t.after(() => session.close());
  for (const reply of malformed) {
    await assert.rejects(readIdentity(session), expectFailure("HOST_RESPONSE_UNCERTAIN", false));
    assert.equal(session.getStatus().state, "detached");
  }
  assert.equal(host.requests.length, malformed.length * 4);
});

test("expired deadline and refused dial are certain failures even for write intent", async (t) => {
  const host = await serverFor(t, []);
  await host.close();
  const transport = new DirectHttpTransport({ testEndpoint: host.endpoint });
  t.after(() => transport.close());
  for (const time of [performance.now() - 1, deadline()]) {
    await assert.rejects(transport.callTool("sv_eval", {}, time, "write"), expectFailure("HOST_UNAVAILABLE", false));
  }
  assert.equal(host.requests.length, 0);
});

test("deadline covers a stalled response body and the request is never repeated", async (t) => {
  const host = await serverFor(t, [{ ...read(), stall: true }]);
  const transport = new DirectHttpTransport({ testEndpoint: host.endpoint });
  t.after(() => transport.close());
  await assert.rejects(transport.callTool("sv_eval", {}, performance.now() + 500, "write"), expectFailure("HOST_TIMEOUT", true));
  assert.equal(host.requests.length, 1);
});

test("transport sends one POST per loss or malformed reply and never follows redirects", async (t) => {
  const cases = [
    [{ drop: true }, "HOST_DETACHED"],
    [{ ...read(), truncate: true }, "HOST_DETACHED"],
    [{ ...read(), badId: true }, "HOST_RESPONSE_UNCERTAIN"],
    [{ status: 307, headers: { Location: "/mcp" } }, "HOST_RESPONSE_UNCERTAIN"],
    [{ body: "not JSON" }, "HOST_RESPONSE_UNCERTAIN"],
    [{ result: {}, error: { code: -32602, message: "invalid" } }, "HOST_RESPONSE_UNCERTAIN"],
    [{ status: 413, body: "invalid" }, "HOST_RESPONSE_UNCERTAIN"],
    [tool("not JSON", true), "HOST_RESPONSE_UNCERTAIN"],
    [tool("{}", undefined, true), "HOST_RESPONSE_UNCERTAIN"],
    [{ result: { ...read().result, content: [...read().result.content, ...read().result.content] } }, "HOST_RESPONSE_UNCERTAIN"],
    [{ ...read(), headers: { "Content-Type": "text/event-stream" } }, "HOST_RESPONSE_UNCERTAIN"],
    [{ ...read(), headers: { "Content-Length": String(17 * 1024 * 1024) } }, "HOST_RESPONSE_UNCERTAIN"],
  ];
  const host = await serverFor(t, cases.map(([step]) => step));
  const transport = new DirectHttpTransport({ testEndpoint: host.endpoint });
  t.after(() => transport.close());
  for (const [index, [, code]] of cases.entries()) {
    await assert.rejects(transport.callTool("sv_eval", {}, deadline(), "write"), expectFailure(code, true));
    assert.equal(host.requests.length, index + 1);
  }
});

test("tool execution evidence and documented pre-dispatch rejects decide write certainty", async (t) => {
  const cases = [
    [tool("rejected", false, true), "write", "HOST_CALL_FAILED", false],
    [tool("rejected", true, true), "write", "HOST_RESPONSE_UNCERTAIN", true],
    [tool("rejected", true, true), "read", "HOST_CALL_FAILED", false],
    [{ status: 413, body: "" }, "write", "FRAME_TOO_LARGE", false],
    [{ error: { code: -32602, message: "unknown tool" } }, "write", "UNSUPPORTED_HOST_CAPABILITY", false],
    [{ error: { code: -32603, message: "server error" } }, "write", "HOST_RESPONSE_UNCERTAIN", true],
  ];
  const host = await serverFor(t, cases.map(([step]) => step));
  const transport = new DirectHttpTransport({ testEndpoint: host.endpoint });
  t.after(() => transport.close());
  for (const [, intent, code, uncertain] of cases) {
    await assert.rejects(transport.callTool("sv_eval", {}, deadline(), intent), expectFailure(code, uncertain));
  }
  assert.equal(host.requests.length, cases.length);
  const buildFailure = classifyDirectFailure({ kind: "local", code: "HOST_BUILD_UNSUPPORTED", detail: "" }, "write");
  assert.ok(expectFailure("HOST_BUILD_UNSUPPORTED", false)(buildFailure));
});

test("request preflight uses UTF-8 bytes and supports bodies above the old 1 MiB limit", async (t) => {
  const host = await serverFor(t, [read()]);
  const transport = new DirectHttpTransport({ testEndpoint: host.endpoint });
  t.after(() => transport.close());
  const text = "中".repeat(400_000);
  assert.deepEqual(await transport.callTool("sv_eval", { source: text }, deadline(), "read"), PROGRAM);
  assert.equal(host.requests[0].json.params.arguments.source, text);
  await assert.rejects(transport.callTool("sv_eval", { source: "中".repeat(6_000_000) }, deadline(), "write"),
    expectFailure("FRAME_TOO_LARGE", false));
  assert.equal(host.requests.length, 1);
});

test("session close aborts the active local request and prevents queued work", async (t) => {
  const host = await serverFor(t, [info(), INIT, TOOLS, { ...read(), stall: true }]);
  const session = new DirectHostSession({ testEndpoint: host.endpoint });
  t.after(() => session.close());
  const active = assert.rejects(readIdentity(session), expectFailure("HOST_DETACHED", false));
  const queued = assert.rejects(readIdentity(session), expectFailure("HOST_UNAVAILABLE", false));
  const waitUntil = deadline();
  while (host.requests.length < 4 && performance.now() < waitUntil) {
    await new Promise((resolve) => setTimeout(resolve, 10));
  }
  assert.equal(host.requests.length, 4);
  await session.close();
  await Promise.all([active, queued]);
  assert.equal(session.getStatus().state, "closed");
  assert.equal(host.requests.length, 4);
});
