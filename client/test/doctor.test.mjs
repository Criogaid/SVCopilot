import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import test from "node:test";

import { apiManifestAvailable } from "../dist/host/protocol/api-catalog.js";
import { collectDirectDoctorReport, summarizeHostProfiles } from "../dist/host/protocol/doctor.js";
import { DIRECT_ENDPOINT } from "../dist/host/direct/transport-http.js";
import { listenFakeDirectHost } from "./helpers/fake-direct-host.mjs";

const cli = fileURLToPath(new URL("../tools/doctor-cli.mjs", import.meta.url));
const run = promisify(execFile);
const identity = {
  pid: 42, imageBase: "0x1234", productVersion: "2.3.0.0",
  hostName: "Fixture SynthV", hostVersion: "2.3.0",
};

function collect(host, available = true) {
  return collectDirectDoctorReport({
    interfaceVersion: "0.11.0", host, manifest: { available }, surface: {}, stores: {},
  });
}

test("doctor reports detached status without treating it as an installation failure", () => {
  const status = { state: "detached", epoch: 4 };
  const host = new Proxy(status, {
    get(target, key) {
      assert.ok(Object.hasOwn(target, key), `unexpected host access: ${String(key)}`);
      return target[key];
    },
  });
  const report = collect(host);
  assert.equal(report.status, "succeeded");
  assert.equal(report.installationHealthy, true);
  assert.deepEqual(report.transport, { type: "http", endpoint: DIRECT_ENDPOINT, hostState: "detached", epoch: 4 });
  assert.deepEqual(report.findings.map(({ code, severity }) => [code, severity]), [["HOST_NOT_ATTACHED", "info"]]);
});

test("doctor reports the attached identity and flags a missing API catalog", () => {
  const host = { state: "attached", epoch: 2, identity };
  const report = collect(host, false);
  assert.equal(report.installationHealthy, false);
  assert.equal(report.transport.hostState, "attached");
  assert.deepEqual(report.host, host);
  assert.deepEqual(report.findings.map(({ code, severity }) => [code, severity]), [["API_MANIFEST_UNAVAILABLE", "error"]]);
});

test("doctor summarizes valid and unreadable host profile files", (t) => {
  const dir = mkdtempSync(join(tmpdir(), "sv-doctor-profiles-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  writeFileSync(join(dir, "profile.json"), JSON.stringify({
    profileId: "fixture", schemaVersion: 2,
    semantics: { x: { status: "confirmed" }, y: { status: "unobserved" }, z: {} },
  }));
  writeFileSync(join(dir, "broken.json"), "{");
  const [broken, profile] = summarizeHostProfiles(dir);
  assert.deepEqual(broken, { file: "broken.json", status: "unreadable" });
  assert.equal(profile.profileId, "fixture");
  assert.deepEqual(profile.semanticStatusCounts, { confirmed: 1, unobserved: 1, unknown: 1 });
  assert.deepEqual(summarizeHostProfiles(join(dir, "missing")), []);
});

async function runCli(endpoint) {
  // 将 CLI 的唯一 HTTP 地址重定向到测试端口，在开发机也能离线验证。
  const preload = `
    import http from "node:http";
    import { syncBuiltinESMExports } from "node:module";
    const request = http.request;
    http.request = (url, options, callback) => {
      if (url.href !== ${JSON.stringify(DIRECT_ENDPOINT)}) throw new Error("Unexpected doctor endpoint");
      return request(new URL(${JSON.stringify(endpoint)}), options, callback);
    };
    syncBuiltinESMExports();
  `;
  const args = ["--import", `data:text/javascript;base64,${Buffer.from(preload).toString("base64")}`, cli, "--json"];
  const result = await run(process.execPath, args, { timeout: 10_000 }).then(
    ({ stdout }) => ({ stdout, code: 0 }),
    (error) => { if (error.code !== 1) throw error; return error; },
  );
  assert.equal(result.code, apiManifestAvailable ? 0 : 1);
  return JSON.parse(result.stdout);
}

function tool(data, luaExecuted) {
  return { result: { content: [{ type: "text", text: JSON.stringify(data) }], isError: false,
    _meta: { "sv-mcp/luaExecuted": luaExecuted } } };
}

test("doctor CLI checks the fixed direct identity program and reports the attached host", async (t) => {
  const { hostName, hostVersion, ...processIdentity } = identity;
  const host = await listenFakeDirectHost([
    tool(processIdentity, false),
    { result: { protocolVersion: "2025-06-18", capabilities: { tools: {} }, serverInfo: { name: "sv-mcp" } } },
    { result: { tools: [{ name: "sv_host_info" }, { name: "sv_eval" }] } },
    tool({ version: 1, program: "hostIdentityV1", kind: "read", data: { hostName, hostVersion },
      project: { fileName: "private-fixture.svp", mainGroups: { $sv: "array", length: 0, entries: [] } } }, true),
  ]);
  t.after(() => host.close());
  const report = await runCli(host.endpoint);
  assert.equal(report.transport.hostState, "attached");
  assert.deepEqual(report.host.identity, identity);
  assert.equal(report.probeCode, undefined);
  assert.equal(report.project, undefined);
  assert.deepEqual(host.requests.map(({ json }) => json.params?.name ?? json.method),
    ["sv_host_info", "initialize", "tools/list", "sv_eval"]);
  assert.match(host.requests.at(-1).json.params.arguments.source, /hostIdentityV1/);
});

test("doctor CLI reports a direct probe error and still reports installation health", async (t) => {
  const host = await listenFakeDirectHost([{ status: 503 }]);
  t.after(() => host.close());
  const report = await runCli(host.endpoint);
  assert.equal(report.transport.hostState, "detached");
  assert.equal(report.probeCode, "HOST_RESPONSE_UNCERTAIN");
  assert.equal(report.installationHealthy, apiManifestAvailable);
  assert.ok(report.findings.some(({ code }) => code === "HOST_NOT_ATTACHED"));
  assert.equal(host.requests.length, 1);
});
