import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { createServer } from "node:http";
import { DirectHostSession } from "../server/dist/host/direct/direct-session.js";
import { encodeLuaLiteral } from "../server/dist/host/direct/lua-literal.js";
import { registerMcpDispatch } from "../server/dist/mcp/dispatch.js";
import { createDirectServiceContainer } from "../server/dist/mcp/service-container.js";
import { createSurfacePitchHost, openSurface, QUARTER } from "./helpers/host-baseline-surface.mjs";

const testDir = path.dirname(fileURLToPath(import.meta.url));
const luaBin = process.env.LUA_BIN ? path.resolve(process.env.LUA_BIN)
  : path.resolve(testDir, "../../scripts/SynthVCopilotResearch/unsafe-experiment/lua.exe");
const harness = path.join(testDir, "direct-lua-harness.lua");
const now = () => 1_800_000_000_000;

// 两条路径读取同一 Node 宿主模型的事实。Lua 只负责模拟 SV 对象的访问方式。
async function luaFixture(model) {
  const { handles: h, host } = model;
  async function getters(handle, methods) {
    return Object.fromEntries(await Promise.all(methods.split(" ").map(async (method) =>
      [method, await host.call({ handle, method })])));
  }
  const fixture = {
    track: await getters(h.track, "getName getNumGroups getIndexInParent"),
    refs: await Promise.all([h.reference, h.reference2].map((ref) =>
      getters(ref, "getOnset getEnd isInstrumental isMain getTimeOffset getPitchOffset getVoice getIndexInParent"))),
    target: await getters(h.group, "getName getUUID getScale getNumNotes"),
    notes: await Promise.all(model.notes.map(({ handle }) =>
      getters(handle, "getOnset getDuration getPitch getLyrics getPhonemes getLanguageOverride getDetune getIndexInParent getAttributes"))),
    controls: await Promise.all(model.controls.map(async ({ id, state }) => ({
      ...await getters({ __handle__: id }, `getPosition getPitch ${state.kind === "curve" ? "getPoints" : "isTemporary"}`),
      scriptData: state.scriptData,
    }))),
    mixer: await getters(model.mixer, "getGainDecibel getPan isMuted isSolo"),
    automation: await getters(h.automation, "getType getDefinition getInterpolationMethod getAllPoints"),
    axis: await getters(h.timeAxis, "getAllMeasureMarks getAllTempoMarks"),
    phonemes: await host.call({ handle: h.sv, method: "getPhonemesForGroup" }),
    quarter: QUARTER,
  };
  // 加速的 fixture 时钟固定，完整外壳只需替换各 store 自己铸造的随机标识。
  return "local facts = " + encodeLuaLiteral(fixture) + String.raw`
local function object(fields)
  local result = {}
  for key, value in pairs(fields) do result[key] = function() return value end end
  return result
end
local function json(value)
  local kind = type(value)
  if kind == "string" then
    return '"' .. value:gsub('[%c"\\]', function(c) return string.format("\\u%04x", c:byte()) end) .. '"'
  end
  if kind ~= "table" then return kind == "nil" and "null" or tostring(value) end
  local parts, count = {}, 0
  for _ in pairs(value) do count = count + 1 end
  if count == #value then
    for i = 1, count do parts[i] = json(value[i]) end
    return "[" .. table.concat(parts, ",") .. "]"
  end
  for key, item in pairs(value) do parts[#parts + 1] = json(key) .. ":" .. json(item) end
  return "{" .. table.concat(parts, ",") .. "}"
end
local seen
return {
  newSV = function()
    local notes, refs = {}, {}
    for i, fields in ipairs(facts.notes) do notes[i] = object(fields) end
    local target, track = object(facts.target), object(facts.track)
    target.getNote = function(_, i) return assert(notes[i]) end
    target.getParameter = function() return object(facts.automation) end
    local controls = {}
    for i, fields in ipairs(facts.controls) do
      local control = object(fields)
      control.getScriptDataKeys = function()
        local keys = {}
        for key in pairs(fields.scriptData) do keys[#keys + 1] = key end
        return keys
      end
      control.getScriptData = function(_, key) return fields.scriptData[key] end
      controls[i] = control
    end
    target.getNumPitchControls = function() return #controls end
    target.getPitchControl = function(_, i) return assert(controls[i]) end
    track.getMixer = function() return object(facts.mixer) end
    for i, fields in ipairs(facts.refs) do
      refs[i] = object(fields)
      refs[i].getTarget = function() return target end
    end
    track.getGroupReference = function(_, i) return assert(refs[i]) end
    local project = object({ getFileName = "", getNumTracks = 1 })
    project.getTrack = function(_, i) assert(i == 1); return track end
    project.getTimeAxis = function() return object(facts.axis) end
    local selection = object({ getSelectedNotes = { notes[1] } })
    local editor = object({ getCurrentTrack = track, getCurrentGroup = refs[1], getSelection = selection })
    return {
      QUARTER = facts.quarter,
      getProject = function() return project end,
      getMainEditor = function() return editor end,
      getHostInfo = function() return { hostName = "mock", hostVersion = "2.3.0" } end,
      getPhonemesForGroup = function() return facts.phonemes end,
      getComputedAttributesForGroup = function() return nil end,
      getComputedPitchForGroup = function(_, _, _, _, count)
        local values = {}
        if count > 1 then values[2] = 62.25 end
        if count > 3 then values[4] = 0/0 end
        return values
      end,
    }
  end,
  check = function(value)
    if not seen then io.write(json(value), "\n"); seen = true end
  end,
}
`;
}

async function openDirect(t, fixture) {
  const requests = [];
  const server = createServer(async (req, res) => {
    try {
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      const { id, method, params } = JSON.parse(Buffer.concat(chunks));
      const name = params.name ?? method;
      requests.push(name);
      let result;
      if (name === "initialize") result = { protocolVersion: "2025-06-18", capabilities: { tools: {} }, serverInfo: { name: "sv-mcp" } };
      if (name === "tools/list") result = { tools: ["sv_host_info", "sv_eval"].map((name) => ({ name })) };
      if (name === "sv_host_info") result = toolResult({ pid: 123, imageBase: "0x1000", productVersion: "2.3.0.0" }, false);
      if (name === "sv_eval") {
        const source = params.arguments.source;
        const run = spawnSync(luaBin, [harness], {
          input: Buffer.from(Buffer.byteLength(source) + "\n" + source + fixture),
          encoding: "utf8", windowsHide: true, timeout: 5000,
        });
        assert.ifError(run.error);
        assert.equal(run.status, 0, run.stderr);
        const [json, repetitions] = run.stdout.trim().split(/\r?\n/);
        assert.equal(repetitions, "2");
        result = toolResult(JSON.parse(json), true);
      }
      res.setHeader("Content-Type", "application/json");
      res.end(JSON.stringify({ jsonrpc: "2.0", id, result }));
    } catch (error) {
      res.setHeader("Content-Type", "application/json");
      res.end(JSON.stringify({ jsonrpc: "2.0", id: requests.length,
        result: { ...toolResult(String(error), true), isError: true } }));
    }
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const session = new DirectHostSession({ testEndpoint: `http://127.0.0.1:${server.address().port}/mcp` });
  t.after(async () => {
    await session.close();
    await new Promise((resolve, reject) => server.close((error) => error ? reject(error) : resolve()));
  });
  const container = createDirectServiceContainer(session, { now });
  await session.withExclusive((lease) => lease.read("hostIdentityV1", {}));
  let dispatch;
  registerMcpDispatch({ setRequestHandler: (_schema, handler) => { dispatch = handler; } }, container, () => ({}));
  return { requests, container, callTool: (operation, args) => dispatch({ params: {
    name: "sv_read", arguments: { operation, arguments: args },
  } }) };
}

function toolResult(value, executed) {
  return { content: [{ type: "text", text: JSON.stringify(value) }], isError: false, _meta: { "sv-mcp/luaExecuted": executed } };
}

function comparable(envelope) {
  const serial = JSON.parse(JSON.stringify(envelope));
  const body = serial.structuredContent.data ?? serial.structuredContent;
  const artifactId = body.artifactRef?.artifactId;
  const contextId = body.contextId;
  const normalize = (item) => {
    if (typeof item === "string") {
      if (contextId) item = item.replaceAll(contextId, "<contextId>");
      if (artifactId) item = item.replaceAll(artifactId, "<artifactId>");
      return item;
    }
    if (Array.isArray(item)) return item.map(normalize);
    if (!item || typeof item !== "object") return item;
    return Object.fromEntries(Object.entries(item).map(([key, value]) => [key,
      value !== null && ["contextId", "artifactId", "nextCursor", "detailCursor", "createdAt", "expiresAt", "contextExpiresAt"].includes(key)
        ? `<${key}>` : normalize(value)]));
  };
  return normalize(serial);
}

const rangeArgs = {
  scope: { kind: "range", from: { bar: 1, beat: 1.5 }, to: { bar: 2, beat: { numerator: 3, denominator: 2 } } },
  include: ["notes", "tempoMap", "meterMap", "voiceParameters", "automation", "pitchControls", "processing", "mixer", "attributes"],
  automationParameters: ["pitchDelta"], budgets: { notes: 1, bytes: 16 * 1024 },
};

async function setup(t) {
  const model = createSurfacePitchHost();
  const { host, handles } = model;
  const mixer = { __handle__: 1900, __type__: "TrackMixer" };
  const mixerValues = { getGainDecibel: -2, getPan: 0.25, isMuted: false, isSolo: true };
  const call = host.call;
  host.call = async (request) => {
    if (request.handle?.__handle__ === mixer.__handle__ && Object.hasOwn(mixerValues, request.method)) {
      return mixerValues[request.method];
    }
    if (request.method === "getMixer" && request.handle?.__handle__ === handles.track.__handle__) return mixer;
    if (request.method === "getFxParams" && request.handle?.__handle__ === mixer.__handle__) {
      throw Object.assign(new Error("no such method: getFxParams"), { code: "UNKNOWN_METHOD" });
    }
    if (request.method === "getAttributes") return { tF0Left: 0.1 };
    return call(request);
  };
  model.mixer = mixer;
  for (const kind of ["PitchControlPoint", "PitchControlCurve"]) {
    const handle = await host.call({ method: "create", args: [kind] });
    await host.call({ handle, method: "setPitch", args: [62.25] });
    if (kind === "PitchControlCurve") {
      await host.call({ handle, method: "setPosition", args: [QUARTER] });
      await host.call({ handle, method: "setPoints", args: [[[0, 0.25], [QUARTER, 0.5]]] });
    }
    await host.call({ handle, method: "setScriptData", args: ["svcopilot.owner", "svcopilot"] });
    await host.call({ handle: handles.group, method: "addPitchControl", args: [handle] });
  }
  const direct = await openDirect(t, await luaFixture(model));
  const pipe = await openSurface(model);
  t.after(() => pipe.close());
  pipe.container.snapshotService.now = now;
  pipe.container.rangeSnapshotService.now = now;
  return { direct, pipe };
}

const liveRead = ["sv_host_info", "sv_eval"];
function data(result) {
  assert.equal(result.isError ?? false, false, JSON.stringify(result));
  return { ...result.structuredContent.data, ...result.structuredContent };
}

async function compare(direct, pipe, operation, directArgs, pipeArgs = directArgs, calls = liveRead) {
  const start = direct.requests.length;
  const actual = await direct.callTool(operation, directArgs);
  const expected = await pipe.callTool(operation, pipeArgs);
  assert.deepEqual(direct.requests.slice(start), calls);
  assert.deepEqual(comparable(actual), comparable(expected));
  return [data(actual), data(expected)];
}

test("snapshot selection, group and project pages match pipe dispatch on shared fixtures", async (t) => {
  const { direct, pipe } = await setup(t);
  await compare(direct, pipe, "snapshot", {});
  const [group, expectedGroup] = await compare(direct, pipe, "snapshot", {
    scope: { kind: "group", trackIndex: 0, groupIndex: 1 },
    include: ["notes", "voiceParameters", "processing"], pageSize: 1,
  });
  await compare(direct, pipe, "snapshot", { cursor: group.page.nextCursor, pageSize: 2 },
    { cursor: expectedGroup.page.nextCursor, pageSize: 2 }, []);
  let [a, b] = await compare(direct, pipe, "snapshot", { scope: { kind: "project" }, include: ["notes"], pageSize: 2 });
  while (a.page.nextCursor) {
    [a, b] = await compare(direct, pipe, "snapshot", { cursor: a.page.nextCursor, pageSize: 2 },
      { cursor: b.page.nextCursor, pageSize: 2 });
  }
  const invalid = await direct.callTool("snapshot", { scope: { kind: "group", trackIndex: 0, groupIndex: 4 } });
  assert.equal(invalid.structuredContent.error.code, "GROUP_INDEX_OUT_OF_RANGE");
});

test("snapshot_range shares content tokens, artifact metadata and cached pages with pipe dispatch", async (t) => {
  const { direct, pipe } = await setup(t);
  const [a, b] = await compare(direct, pipe, "snapshot_range", rangeArgs);
  await compare(direct, pipe, "snapshot_range", { cursor: a.page.nextCursor }, { cursor: b.page.nextCursor }, []);
  const [same] = await compare(direct, pipe, "snapshot_range", { ...rangeArgs, sinceToken: a.snapshotToken });
  assert.equal(same.status, "no_change");
  const invalid = await direct.callTool("snapshot_range", { ...rangeArgs, scope: { ...rangeArgs.scope, trackIndices: [3] } });
  assert.equal(invalid.structuredContent.error.code, "TRACK_INDEX_OUT_OF_RANGE");
});

test("processing polls preserve missing and special frames with one eval per observation", async (t) => {
  const { direct } = await setup(t);
  const snapshot = data(await direct.callTool("snapshot", { scope: { kind: "group", trackIndex: 0, groupIndex: 0 } }));
  const start = direct.requests.length;
  const result = data(await direct.callTool("wait_processing", {
    contextId: snapshot.contextId, kind: "computedPitch", startBlick: 0, intervalBlick: 1, frames: 4,
    stablePolls: 2, timeoutMs: 1000, pollIntervalMs: 25, includeValues: true,
  }));
  assert.deepEqual(direct.requests.slice(start), [...liveRead, "sv_eval"]);
  assert.equal(result.status, "succeeded");
  assert.equal(result.attempts, 2);
  assert.equal(result.evidence.returnedFrames, 2);
  assert.equal(result.evidence.observedFrames, 1);
  assert.deepEqual(result.values, [null, 62.25, null, { $sv: "number", value: "nan" }]);
  const nilStart = direct.requests.length;
  const pending = await direct.callTool("wait_processing", {
    contextId: snapshot.contextId, kind: "computedAttributes", timeoutMs: 0, includeValues: true,
  });
  assert.deepEqual(direct.requests.slice(nilStart), liveRead);
  assert.equal(pending.isError, true);
  assert.equal(pending.structuredContent.data.state, "pending");
  assert.equal(pending.structuredContent.data.evidence.computedItems, 0);
  assert.equal(pending.structuredContent.data.values, null);
});
