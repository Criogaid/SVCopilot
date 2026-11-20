// 移植自 svcopilot 归档 7a2563cf887c8b54f887be1b42c6faada8eadb9a。
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { planReference } from "../dist/artifacts/artifact-store.js";
import { ParameterCurveService } from "../dist/domains/pitch/parameter-curve.js";
import { buildHostInterpolationPostcondition } from "../dist/domains/pitch/techniques/host-interpolation.js";
import { buildPlanArtifact } from "../dist/execution/plan-reference.js";
import { DirectHostSession } from "../dist/host/direct/direct-session.js";
import { encodeLuaLiteral } from "../dist/host/direct/lua-literal.js";
import { registerMcpDispatch } from "../dist/mcp/dispatch.js";
import { encodeToolResult } from "../dist/mcp/mcp-result-encoder.js";
import { createDirectServiceContainer } from "../dist/mcp/service-container.js";
import { listenFakeDirectHost } from "./helpers/fake-direct-host.mjs";
import { createPitchHostModel } from "./helpers/pitch-host.mjs";

const Q = 705_600_000;

const luaBin = process.env.LUA_BIN ?? "lua";
const harness = fileURLToPath(new URL("./direct-lua-harness.lua", import.meta.url));
const fixture = String.raw`
local function json(value)
  local kind = type(value)
  if kind == "string" then
    return '"' .. value:gsub('[%c"\\]', function(c) return string.format("\\u%04x", c:byte()) end) .. '"'
  end
  if kind == "number" and math.type(value) == "float" then return string.format("%.17g", value) end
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

local function object(values)
  local result = {}
  for key, value in pairs(values) do
    result[key] = function() if type(value) ~= "table" or value["$sv"] ~= "nil" then return value end end
  end
  return result
end

local setters, boundaries, trace = 0, 0, {}
local function event(method, name)
  trace[#trace + 1] = { method, name }
end
local function automation(name)
  if not state.points[name] then return nil end
  local function readPoints()
    local rows = {}
    for i, point in ipairs(state.points[name]) do rows[i] = { point[1], point[2] } end
    return rows
  end
  local function mutate(kind, work)
    setters = setters + 1
    event(kind, name)
    if state.fault ~= "restore-noop" or setters <= 4 then work() end
    if (state.fault == "last-add-throws" or state.fault == "restore-noop") and setters == 4 then
      error("changed then threw")
    end
    if state.fault == "lost-after-setter" and setters == 1 then coroutine.yield() end
  end
  return {
    getType = function() return name end,
    getDefinition = function() return { typeName = name, range = {-1200, 1200}, defaultValue = 0 } end,
    getInterpolationMethod = function() return state.method end,
    getPoints = function(_, low, high)
      event("getPoints", name)
      if state.fault == "verify-getter" and setters > 0 and setters < 4 then error("getter unavailable") end
      local result = {}
      for _, point in ipairs(readPoints()) do
        if point[1] >= low and point[1] < high then result[#result + 1] = point end
      end
      return result
    end,
    getAllPoints = function() event("getAllPoints", name); return readPoints() end,
    remove = function(_, low, high)
      mutate("remove", function()
        local kept = {}
        for _, point in ipairs(readPoints()) do
          if point[1] < low or point[1] >= high then kept[#kept + 1] = point end
        end
        state.points[name] = kept
      end)
    end,
    add = function(_, blick, value)
      mutate("add", function()
        if state.fault == "float32" then value = string.unpack("f", string.pack("f", value)) end
        local points = state.points[name]
        points[#points + 1] = { blick, value }
        table.sort(points, function(a, b) return a[1] < b[1] end)
      end)
    end,
    simplify = function(_, low, high)
      mutate("simplify", function()
        local points = state.points[name]
        for i, point in ipairs(points) do
          if point[1] > low and point[1] < high then table.remove(points, i); break end
        end
      end)
    end,
    get = function(_, blick)
      event("get", name)
      if state.fault == "bad-final" and setters > 0 and setters <= 3 and blick == state.quarter then return 100 end
      if state.fault == "nan-final" and setters > 0 and setters <= 3 and blick == state.quarter then return 0/0 end
      local left
      for _, point in ipairs(state.points[name]) do
        if point[1] == blick then return point[2] end
        if point[1] > blick then
          return left and left[2] + (point[2] - left[2]) * (blick - left[1]) / (point[1] - left[1]) or 0
        end
        left = point
      end
      return 0
    end,
  }
end

local function newSV()
  local group = object({ getUUID = state.uuid, getName = state.groupName, getNumNotes = #state.notes })
  group.getNote = function(_, index) return object(state.notes[index]) end
  group.getParameter = function(_, name) return automation(name) end
  local function reference(offset, isMain)
    return object({ getTarget = group, getTimeOffset = offset, getPitchOffset = 0, isMain = isMain,
      isInstrumental = false, getOnset = offset + state.notes[1].getOnset, getEnd = offset + state.quarter * 4,
      getVoice = { vocalModeParams = state.voice } })
  end
  local refs = { reference(state.offset, true) }
  if state.shared then refs[2] = reference(state.quarter * 4, false) end
  local track = object({ getName = state.trackName, getNumGroups = #refs })
  track.getGroupReference = function(_, index) return assert(refs[index]) end
  local axis = object({ getAllMeasureMarks = state.meters, getAllTempoMarks = state.tempos })
  local project = object({ getFileName = state.fileName, getNumTracks = 1, getTrack = track, getTimeAxis = axis })
  project.newUndoRecord = function()
    boundaries = boundaries + 1
    event("undo", "project")
    if state.fault == "lost-before-setter" or (state.fault == "lost-after-verify" and boundaries == 2) then coroutine.yield() end
  end
  return { QUARTER = state.quarter, getProject = function() return project end,
    getHostInfo = function() return { hostName = "fixture", hostVersion = "2.3.0" } end }
end
return { newSV = newSV, execute = function(run)
  local thread = coroutine.create(run)
  local ok, result = coroutine.resume(thread)
  assert(ok, result)
  io.write(json({ result = result, points = state.points, setters = setters, boundaries = boundaries, trace = trace }))
end }
`;

const now = () => 1_800_000_000_000;
const target = { trackIndex: 0, groupIndex: 0 };
const parameter = "pitchDelta";
const range = { fromBlick: 0, toBlick: Q * 2, coordinate: "local" };
const rangeRequest = { scope: { kind: "range", from: { bar: 1, beat: 1 }, to: { bar: 2, beat: 1 } },
  include: ["notes", "tempoMap", "meterMap", "automation"], automationParameters: [parameter] };
const add = (amount = 3) => ({ parameter, mode: "add", range, amount });
const replace = (points, bounds = range) => ({ parameter, mode: "replace", range: bounds, points });
const resultOf = (data, executed) => ({ isError: false, content: [{ type: "text", text: JSON.stringify(data) }],
  _meta: { "sv-mcp/luaExecuted": executed } });
const body = ({ structuredContent }) => JSON.parse(JSON.stringify(structuredContent));

async function setup(t) {
  const model = createPitchHostModel({
    notes: Array.from({ length: 3 }, (_, index) => ({
      onset: index * Q + Q / 20, duration: Q, pitch: 60 + 2 * index, lyrics: ["a", "i", "u"][index],
    })),
    automationPoints: [[0, 0], [Q, 12], [2 * Q, 0]],
  });
  const { host, handles } = model;
  const read = (handle, method) => host.call({ handle, method });
  const state = {
    notes: await Promise.all(model.notes.map(async ({ handle }) => Object.fromEntries(await Promise.all(
      "getOnset getDuration getPitch getLyrics getPhonemes getLanguageOverride getDetune getIndexInParent".split(" ")
        .map(async (method) => [method, (await read(handle, method)) ?? null]))))),
    uuid: await read(handles.group, "getUUID"), groupName: await read(handles.group, "getName"),
    trackName: await read(handles.track, "getName"),
    points: { pitchDelta: structuredClone(model.automationPoints), vocalMode_Soft: [[0, 1], [Q, 2]] },
    meters: await read(handles.timeAxis, "getAllMeasureMarks"), tempos: await read(handles.timeAxis, "getAllTempoMarks"),
    fileName: "", voice: { Soft: 0.3 }, offset: 0, shared: false, method: "Linear", fault: "", quarter: Q,
  };
  const evals = [];
  const errors = [];
  const fault = {};
  const fake = await listenFakeDirectHost(({ json: { method, params } }) => {
    if (method === "initialize") return { result: { protocolVersion: params.protocolVersion, capabilities: { tools: {} }, serverInfo: { name: "sv-mcp" } } };
    if (method === "tools/list") return { result: { tools: ["sv_host_info", "sv_eval"].map((name) => ({ name })) } };
    if (params.name === "sv_host_info") return { result: resultOf({ pid: 123, imageBase: "0x1000", productVersion: "2.3.0.0" }, false) };
    const { source } = params.arguments;
    const isCommit = source.includes('program = "commitAutomationV1"');
    try {
      if (isCommit) fault.beforeCommit?.(state);
      const input = "local state = " + encodeLuaLiteral({ ...state, fault: isCommit ? state.fault : "" }) + "\n" + fixture;
      const run = spawnSync(luaBin, [harness], {
        input: Buffer.from(Buffer.byteLength(source) + "\n" + source + input), encoding: "utf8", windowsHide: true, timeout: 5000,
      });
      assert.ifError(run.error);
      assert.equal(run.status, 0, run.stderr);
      const output = JSON.parse(run.stdout);
      evals.push({ isCommit, ...output });
      if (isCommit) {
        state.points = output.points;
        fault.report?.(output.result.data);
      }
      return { result: resultOf(output.result ?? {}, true), ...(isCommit ? fault.response : {}) };
    } catch (error) {
      errors.push(error);
      return { result: { ...resultOf(String(error), true), isError: true } };
    }
  });
  const session = new DirectHostSession({ testEndpoint: fake.endpoint, timeoutMs: 1500 });
  const container = createDirectServiceContainer(session, { now });
  t.after(async () => {
    await session.close();
    await fake.close();
    assert.deepEqual(errors, []);
  });
  let dispatch;
  registerMcpDispatch({ setRequestHandler: (_schema, handler) => { dispatch = handler; } }, container, () => ({}));
  const direct = (operation, args) => dispatch({ params: {
    name: operation === "patch_parameter_curves" ? "sv_edit" : "sv_read", arguments: { operation, arguments: args },
  } }).then(body);
  const context = async (request = rangeRequest) => {
    const result = await direct("snapshot_range", request);
    assert.equal(result.status, "succeeded", JSON.stringify(result));
    return result.data.contextId;
  };
  const seal = (contextId, curves) => {
    const { artifactStore, serverSessionId, snapshotService } = container;
    const stored = snapshotService.getContext(contextId, session.getStatus().epoch);
    const occurrence = stored.context.occurrences[0];
    const plan = buildPlanArtifact({
      targetTool: "sv_patch_parameter_curves",
      mutationRequest: { target: { contextId, occurrence: 0, expectedGroupUuid: state.uuid }, curves },
      capsule: { stored, occurrence, noteIndexes: [] },
    });
    return planReference(artifactStore.seal({ ...plan, sessionId: serverSessionId, schemaVersion: "1" }));
  };
  return { model, state, fault, evals, fake, session, container, direct, context, seal,
    writes: () => evals.filter((row) => row.isCommit),
    read: (input = {}) => direct("get_parameter_curve", { target, parameter, range, ...input }),
    patch: (curves, input = {}) => direct("patch_parameter_curves", { action: "commit", target, curves, ...input }) };
}

function assertStatus(result, status, code) {
  assert.equal(result.status, status, JSON.stringify(result));
  if (code) assert.equal(result.error?.code, code);
}

test("public direct Automation agrees with the legacy service on reads, preview and commit", async (t) => {
  const f = await setup(t);
  const legacy = new ParameterCurveService({ withExclusive: (task) => task(f.model.host) }, { now });
  const readRange = { ...range, toBlick: range.toBlick + 1 };
  const args = { target, parameter: "PITCHDELTA", range: readRange, maxPoints: 2 };
  await f.session.withExclusive((lease) => lease.read("hostIdentityV1", {}));
  let start = f.fake.requests.length;
  const actual = await f.read(args);
  assertStatus(actual, "succeeded");
  assert.deepEqual(actual, body(encodeToolResult(await legacy.getCurve(args))));
  assert.equal(actual.data.complete, false);
  assert.equal(actual.data.nextFromBlick, 2 * Q);
  assert.equal(f.fake.requests.length - start, 2);
  assert.deepEqual(f.evals.at(-1).trace, [["getPoints", parameter]]);
  const rest = await f.read({ range: { ...readRange, fromBlick: actual.data.nextFromBlick } });
  assertStatus(rest, "succeeded");
  assert.equal(rest.data.complete, true);
  assert.deepEqual(rest.data.points.map(({ localBlick }) => localBlick), [2 * Q]);
  for (const action of ["dry_run", "commit"]) {
    start = f.fake.requests.length;
    const mutation = { target, action, curves: [add()] };
    const direct = await f.patch(mutation.curves, mutation);
    assertStatus(direct, action === "dry_run" ? "dry_run" : "succeeded");
    assert.deepEqual(direct, body(encodeToolResult(await legacy.patchCurves(mutation))));
    assert.equal(f.fake.requests.length - start, action === "dry_run" ? 2 : 3);
  }
  assert.deepEqual(f.state.points.pitchDelta, f.model.automationPoints);
  assert.deepEqual(f.writes()[0].trace.slice(-2), [["getPoints", parameter], ["undo", "project"]]);
});

test("absolute windows translate by offset and disjoint closed seams preserve their neighboring point", async (t) => {
  const f = await setup(t);
  f.state.offset = Q;
  f.state.points.pitchDelta = [[0, 0], [Q, 10], [Q + 1, 11], [2 * Q, 12], [2 * Q + 1, 13]];
  const absolute = { fromBlick: Q, toBlick: 2 * Q, coordinate: "absolute" };
  const observation = await f.read({ range: absolute });
  assertStatus(observation, "succeeded");
  assert.deepEqual(observation.data.points.map(({ localBlick, absoluteBlick }) => [localBlick, absoluteBlick]), [[0, Q], [Q, 2 * Q]]);
  const adjacent = { fromBlick: Q + 1, toBlick: 2 * Q };
  const result = await f.patch([{ ...add(1), range: absolute }, { ...add(5), range: adjacent }]);
  assertStatus(result, "succeeded");
  assert.deepEqual(f.state.points.pitchDelta, [[0, 1], [Q, 11], [Q + 1, 16], [2 * Q, 17], [2 * Q + 1, 13]]);
  const overlap = await f.patch([{ ...add(1), range: absolute }, { ...add(5), range: { ...adjacent, fromBlick: Q } }]);
  assertStatus(overlap, "failed", "OVERLAPPING_CURVE_RANGES");
  const overflow = await f.patch([{ ...add(), range: { fromBlick: 0, toBlick: Number.MAX_SAFE_INTEGER } }]);
  assertStatus(overflow, "failed", "AUTOMATION_REMOVE_RANGE_OVERFLOW");
  assert.equal(f.writes().length, 1);
});

test("scale and empty replace affect only the addressed Automation window", async (t) => {
  const f = await setup(t);
  f.state.points.pitchDelta = [[0, 2], [Q, 5], [2 * Q, 9], [2 * Q + 1, 11]];
  const bounds = { fromBlick: Q, toBlick: 2 * Q, coordinate: "local" };
  assertStatus(await f.patch([{ parameter, mode: "scale", range: bounds, amount: -2 }]), "succeeded");
  assert.deepEqual(f.state.points.pitchDelta, [[0, 2], [Q, -10], [2 * Q, -18], [2 * Q + 1, 11]]);
  assertStatus(await f.patch([replace([], bounds)]), "succeeded");
  assert.deepEqual(f.state.points.pitchDelta, [[0, 2], [2 * Q + 1, 11]]);
  const empty = await f.read({ range: bounds });
  assertStatus(empty, "succeeded");
  assert.equal(empty.data.complete, true);
  assert.deepEqual(empty.data.points, []);
});

test("range capture retains both cubic supports on either side of closed automation endpoints", async (t) => {
  const f = await setup(t);
  f.state.method = "Cubic";
  f.state.points.pitchDelta = [[0, 0], [1, 1], [Q - 1, 2], [Q, 3], [2 * Q, 4], [2 * Q + 1, 5], [3 * Q, 6], [4 * Q, 7]];
  const contextId = await f.context({ ...rangeRequest, scope: { kind: "range", from: { bar: 1, beat: 2 }, to: { bar: 1, beat: 3 } } });
  const stored = f.container.snapshotService.getContext(contextId, f.session.getStatus().epoch);
  assert.ok(stored.context.occurrences.length > 0);
  const returned = f.evals.at(-1).result.data.tracks.entries[0][1].groups.entries[0][1].target.automation.pitchDelta.getAllPoints;
  assert.deepEqual(returned.entries.map(([, row]) => row.entries.map(([, value]) => value)).sort((a, b) => a[0] - b[0]),
    [[1, 1], [Q - 1, 2], [Q, 3], [2 * Q, 4], [2 * Q + 1, 5], [3 * Q, 6]]);
});

test("direct vocal modes resolve by host name and share checks allow zero-write outcomes", async (t) => {
  const f = await setup(t);
  f.state.shared = true;
  const read = await f.read({ parameter: "VoCaLmOdE_sOfT" });
  assertStatus(read, "succeeded");
  assert.equal(read.data.resolvedParameter, "vocalMode_Soft");
  assertStatus(await f.patch([add(0)]), "no_change");
  assertStatus(await f.patch([add()]), "failed", "SHARED_TARGET_REQUIRES_CONFIRMATION");
  assert.equal(f.writes().length, 0);
  assertStatus(await f.patch([{ ...add(), parameter: "vocalmode_soft" }], {
    target: { ...target, allowSharedTargetMutation: true },
  }), "succeeded");
  assert.deepEqual(f.state.points.vocalMode_Soft, [[0, 4], [Q, 5]]);
});

test("semantic positions use note and gap fingerprints and reject tempo drift", async (t) => {
  const f = await setup(t);
  f.state.notes[0].getDuration = Q / 2;
  const contextId = await f.context();
  const points = [
    { anchor: { note: 0, position: "onset" }, value: 3 },
    { gap: { afterNote: 0, beforeNote: 1, position: "center" }, value: 4 },
    { musicalPosition: { bar: 1, beat: 3 }, value: 5 },
  ];
  const curve = replace(points, { from: { rangeBoundary: "start" }, to: { rangeBoundary: "end" } });
  const request = { target: { contextId, occurrence: 0 }, action: "dry_run" };
  assertStatus(await f.patch([curve], request), "dry_run");
  f.state.tempos[0].bpm = 99;
  assertStatus(await f.patch([curve], { ...request, action: "commit" }), "failed", "STALE_CONTEXT");
  assert.equal(f.writes().length, 0);
});

for (const [name, drift, code] of [
  ["tempo", (state) => { state.tempos[0].bpm = 111; }, "STALE_CONTEXT"],
  ["group offset", (state) => { state.offset += Q; }, "STALE_CONTEXT"],
  ["shared references", (state) => { state.shared = true; }, "STALE_CONTEXT"],
  ["parameter metadata", (state) => { state.method = "Cubic"; }, "INTERPOLATION_CHANGED"],
  ["baseline points", (state) => { state.points.pitchDelta[1][1] += 1; }, "CURVE_BASELINE_CHANGED"],
  ["outside support", (state) => { state.points.pitchDelta.push([3 * Q, 50]); }, "CURVE_BASELINE_CHANGED"],
]) {
  test(`commit rechecks ${name} before Undo or setters`, async (t) => {
    const f = await setup(t);
    const contextId = await f.context();
    const edit = { ...add(), range: { from: { rangeBoundary: "start" }, to: { musicalPosition: { bar: 1, beat: 3 } } } };
    f.fault.beforeCommit = drift;
    assertStatus(await f.patch([edit], { target: { contextId, occurrence: 0 } }), "failed", code);
    assert.deepEqual(f.writes().map(({ setters, boundaries }) => [setters, boundaries]), [[0, 0]]);
    assert.ok(f.container.snapshotService.getContext(contextId, f.session.getStatus().epoch));
  });
}

test("simplify verifies actual host samples and accepts finite float32 rounding", async (t) => {
  const f = await setup(t);
  const points = [0, 1, 2].map((index) => ({ blick: index * Q, value: index * 0.1 }));
  const result = await f.patch([{ ...replace(points), simplifyThreshold: 0.01 }]);
  assertStatus(result, "succeeded");
  assert.deepEqual(f.state.points.pitchDelta, [[0, 0], [2 * Q, 0.2]]);
  assert.ok(f.writes()[0].trace.some(([method]) => method === "get"));
  f.state.fault = "float32";
  assertStatus(await f.patch([replace(points)]), "succeeded");
  assert.equal(f.state.points.pitchDelta[2][1], Math.fround(0.2));
});

function interpolationEdit(contextId) {
  return { ...replace([{ blick: 0, value: 0 }, { blick: 2 * Q, value: 8 }]),
    hostInterpolation: buildHostInterpolationPostcondition({
      interpolationEvidence: { method: "linear", source: "host_getInterpolationMethod", resolvedParameter: parameter,
        capturedAtContextId: contextId },
      baselineSamples: [{ blick: 0, value: 0 }, { blick: Q, value: 12 }, { blick: 2 * Q, value: 0 }],
      mandatorySamples: [{ blick: 0, value: 0 }, { blick: 2 * Q, value: 8 }],
      adaptiveMidpoints: [{ blick: Q, leftBlick: 0, rightBlick: 2 * Q, value: 4 }],
    }) };
}

for (const fault of ["bad-final", "nan-final", "verify-getter"]) {
  test(`actual host verification failure (${fault}) compensates before replying`, async (t) => {
    const f = await setup(t);
    const contextId = await f.context();
    const original = structuredClone(f.state.points);
    const planRef = f.seal(contextId, [interpolationEdit(contextId)]);
    assertStatus(await f.direct("patch_parameter_curves", { planRef, action: "dry_run" }), "dry_run");
    f.state.fault = fault;
    assertStatus(await f.direct("patch_parameter_curves", { planRef, action: "commit" }), "rolled_back");
    assert.deepEqual(f.state.points, original);
    assert.equal(f.writes()[0].boundaries, 2);
  });
}

for (const [fault, atomic, expected] of [["last-add-throws", true, "rolled_back"],
  ["last-add-throws", false, "partial"], ["restore-noop", true, "rollback_failed"]]) {
  test(`last batch curve that mutates and throws reports ${expected}`, async (t) => {
    const f = await setup(t);
    f.state.fault = fault;
    const before = structuredClone(f.state.points);
    const curves = [replace([{ blick: 0, value: 5 }]), {
      ...replace([{ blick: 0, value: 7 }]), parameter: "vocalMode_Soft",
    }];
    const result = await f.patch(curves, { atomic });
    assertStatus(result, expected);
    const host = f.writes()[0];
    assert.equal(host.boundaries, 2);
    if (expected === "rolled_back") {
      assert.deepEqual(f.state.points, before);
      assert.deepEqual(host.trace.filter(([method]) => method === "remove").map(([, name]) => name),
        ["pitchDelta", "vocalMode_Soft", "vocalMode_Soft", "pitchDelta"]);
    } else {
      assert.notDeepEqual(f.state.points, before);
    }
  });
}

for (const stage of ["before-setter", "after-setter", "after-verify", "contradictory-report"]) {
  test(`${stage} cannot authorize replay of a public Automation PlanRef`, async (t) => {
    const f = await setup(t);
    const contextId = await f.context();
    const secondContext = await f.context();
    const planRef = f.seal(contextId, [add()]);
    assertStatus(await f.direct("patch_parameter_curves", { planRef, action: "dry_run" }), "dry_run");
    if (stage === "contradictory-report") {
      f.fault.report = (report) => { report.verification[0].points.entries[0][1].value = 100; };
    } else {
      f.state.fault = `lost-${stage}`;
      f.fault.response = { drop: true };
    }
    const result = await f.direct("patch_parameter_curves", { planRef, action: "commit" });
    assertStatus(result, "outcome_unknown");
    assert.equal(result.effects, "unknown");
    const commits = f.writes();
    assert.equal(commits.length, 1);
    if (stage === "before-setter") assert.equal(commits[0].setters, 0);
    if (stage === "after-setter") assert.equal(commits[0].setters, 1);
    if (stage === "after-verify") assert.ok(commits[0].trace.some(([method]) => method === "getPoints"));
    for (const id of [contextId, secondContext]) assert.equal(f.container.snapshotService.store.get(id), null);
    const start = f.fake.requests.length;
    const replay = await f.direct("patch_parameter_curves", { planRef, action: "commit" });
    assert.ok(replay.error);
    assert.equal(f.fake.requests.length, start);
  });
}
