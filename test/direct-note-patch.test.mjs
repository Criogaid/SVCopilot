import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { resolve } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { DirectHostSession } from "../server/dist/host/direct/direct-session.js";
import { encodeLuaLiteral } from "../server/dist/host/direct/lua-literal.js";
import { planReference } from "../server/dist/artifacts/artifact-store.js";
import { buildPlanArtifact } from "../server/dist/execution/plan-reference.js";
import { registerMcpDispatch } from "../server/dist/mcp/dispatch.js";
import { createDirectServiceContainer } from "../server/dist/mcp/service-container.js";
import { listenFakeDirectHost } from "./helpers/fake-direct-host.mjs";
import { createSurfacePitchHost, openSurface, QUARTER } from "./helpers/host-baseline-surface.mjs";

const luaBin = process.env.LUA_BIN ? resolve(process.env.LUA_BIN)
  : fileURLToPath(new URL("../../scripts/SynthVCopilotResearch/unsafe-experiment/lua.exe", import.meta.url));
const harness = fileURLToPath(new URL("./direct-lua-harness.lua", import.meta.url));
const fields = {
  getOnset: "setOnset", getDuration: "setDuration", getPitch: "setPitch", getLyrics: "setLyrics",
  getPhonemes: "setPhonemes", getLanguageOverride: "setLanguageOverride", getDetune: "setDetune", getAttributes: "setAttributes",
};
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
  for key, value in pairs(values) do result[key] = function() return value end end
  return result
end
local trace, setters, boundaries = {}, 0, 0
local function read(key)
  if boundaries == 1 then trace[#trace + 1] = key end
end
local function before()
  setters = setters + 1
  if state.fault == "setter-reject" and setters == 2 then error("rejected") end
end
local function after()
  if state.fault == "lost-after-setter" and setters == 1 then coroutine.yield() end
  if (state.fault == "setter-throws" or state.fault == "restore-noop") and setters == 1 then error("changed then threw") end
end
local function newSV()
  local notes = {}
  for index, row in ipairs(state.rows) do
    local note = {}
    for getter, setter in pairs(state.fields) do
      note[getter] = function()
        read(getter)
        if state.fault == "getter-throws" and setters == 1 and getter == "getPitch" then error("read unavailable") end
        local value = row[getter]
        if type(value) == "table" and value["$sv"] == "nil" then return nil end
        if getter == "getAttributes" then
          local copy = {}
          for key, item in pairs(value) do copy[key] = item end
          if state.factShape then
            copy.vocalModeParams = {}
            copy.sparse = { [1] = 0.25, [3] = 0.75 }
          end
          return copy
        end
        return value
      end
      note[setter] = function(_, value)
        trace[#trace + 1] = setter
        before()
        if state.fault ~= "restore-noop" or setters == 1 then
          if getter == "getAttributes" then
            for key, item in pairs(value) do row[getter][key] = item end
          else
            if state.fault == "float32" and getter == "getDetune" then
              value = string.unpack("f", string.pack("f", value))
            end
            row[getter] = value == nil and { ["$sv"] = "nil" } or value
          end
          if getter == "getOnset" then
            table.sort(notes, function(a, b) return a:getOnset() < b:getOnset() end)
          end
        end
        if state.fault == "unwritten-drift" and setters == 1 then row.getLyrics = "drift" end
        after()
      end
    end
    note.getIndexInParent = function()
      for i, current in ipairs(notes) do if current == note then return i end end
    end
    notes[index] = note
  end
  local group = object({ getUUID = state.uuid, getName = "fixture", getScale = "" })
  group.getNumNotes = function() return #notes end
  group.getNote = function(_, index) return assert(notes[index]) end
  local reference = object({ getTarget = group, isInstrumental = false, isMain = true, getTimeOffset = 0,
    getPitchOffset = 0, getOnset = 0, getEnd = state.quarter * 4, getIndexInParent = 1 })
  local other = object({ getTarget = group, isInstrumental = false, isMain = false, getTimeOffset = state.quarter * 4,
    getPitchOffset = 2, getOnset = state.quarter * 4, getEnd = state.quarter * 8, getIndexInParent = 2 })
  local track = object({ getName = "track", getNumGroups = state.shared and 2 or 1, getIndexInParent = 1 })
  track.getGroupReference = function(_, index) return assert(({reference, other})[index]) end
  local axis = object({ getAllMeasureMarks = {{ positionBlick = 0, position = 0, numerator = 4, denominator = 4 }},
    getAllTempoMarks = {{ position = 0, positionSeconds = 0, bpm = 120 }} })
  local project = object({ getTrack = track, getNumTracks = 1, getFileName = state.fileName or "", getTimeAxis = axis })
  project.newUndoRecord = function()
    if state.fault == "lost-after-verify" and boundaries == 1 then coroutine.yield() end
    boundaries = boundaries + 1
    trace[#trace + 1] = "undo"
    if state.fault == "lost-before-setter" and boundaries == 1 then coroutine.yield() end
  end
  local selection = object({ getSelectedNotes = {notes[1]} })
  local editor = object({ getCurrentTrack = track, getCurrentGroup = reference, getSelection = selection })
  return { QUARTER = state.quarter, getProject = function() return project end, getMainEditor = function() return editor end,
    getHostInfo = function() return { hostName = "fixture", hostVersion = "2.3.0" } end,
    getPhonemesForGroup = function() return {"a", "i", "u"} end }
end
return { newSV = newSV, execute = function(run)
  local thread = coroutine.create(run)
  local ok, result = coroutine.resume(thread)
  assert(ok, result)
  io.write(json({ result = result, rows = state.rows, trace = trace, setters = setters, boundaries = boundaries }))
end }
`;

const now = () => 1_800_000_000_000;
const scope = { scope: { kind: "group", trackIndex: 0, groupIndex: 0 }, include: ["notes"] };
const range = { scope: { kind: "range", from: { bar: 1, beat: 1 }, to: { bar: 2, beat: 1 } }, include: ["notes"] };
const callData = ({ structuredContent }) => JSON.parse(JSON.stringify(structuredContent));
const resultOf = (data, executed, isError = false) => ({
  content: [{ type: "text", text: JSON.stringify(data) }], isError, _meta: { "sv-mcp/luaExecuted": executed },
});

async function setup(t, { initialPhonemes = null } = {}) {
  const model = createSurfacePitchHost();
  const { host, handles } = model;
  const attrs = new Map(model.notes.map(({ handle }) => [handle.__handle__, { tF0Left: 0.1, tF0Right: 0.2 }]));
  const changes = new Map(model.notes.map(({ handle }, index) => [handle.__handle__, index === 0 ? { getPhonemes: initialPhonemes } : index === 1 ? { getPhonemes: "old" } : {}]));
  const orig = host.call;
  const pipeTrace = [];
  let pipeFault = false;
  host.call = async (request) => {
    const { method, handle, args } = request;
    if (method === "getAttributes" && attrs.has(handle?.__handle__)) return attrs.get(handle.__handle__);
    if (method === "setAttributes" && attrs.has(handle?.__handle__)) {
      pipeTrace.push(method);
      attrs.set(handle.__handle__, { ...attrs.get(handle.__handle__), ...args[0] });
      return;
    }
    if (method === "getPhonemesForGroup") return ["a", "i", "u"];
    if (method === "newUndoRecord" || method.startsWith("set")) pipeTrace.push(method);
    const changed = changes.get(handle?.__handle__);
    if (changed) {
      if (Object.hasOwn(changed, method)) return changed[method];
      const getter = Object.keys(fields).find((key) => fields[key] === method);
      if (getter) {
        changed[getter] = args[0];
        if (pipeFault && method === "setPitch") throw new Error("changed then threw");
        return;
      }
    }
    return orig(request);
  };
  const state = {
    shared: false, fault: "", fields, quarter: QUARTER, uuid: await host.call({ handle: handles.group, method: "getUUID" }),
    rows: await Promise.all(model.notes.map(async ({ handle }) => Object.fromEntries(
      await Promise.all(Object.keys(fields).map(async (method) => [method, (await host.call({ handle, method })) ?? null]))
    ))),
  };
  const evals = [];
  const faults = {};
  const failures = [];
  const fake = await listenFakeDirectHost(({ json: { method, params } }) => {
    if (method === "initialize") return { result: { protocolVersion: "2025-06-18", capabilities: { tools: {} }, serverInfo: { name: "sv-mcp" } } };
    if (method === "tools/list") return { result: { tools: ["sv_host_info", "sv_eval"].map((name) => ({ name })) } };
    if (params.name === "sv_host_info") return { result: resultOf({ pid: 123, imageBase: "0x1000", productVersion: "2.3.0.0" }, false) };
    const { source } = params.arguments;
    const id = source.includes('program = "commitNotePatchV1"') ? "commit"
      : source.includes('readResult("readNoteEditV1"') ? "preflight" : "read";
    const observation = { id, setters: 0, boundaries: 0, trace: [] };
    evals.push(observation);
    if (id === "commit") {
      faults.beforeCommit?.(state);
      if (faults.toolError !== undefined) return { result: resultOf({}, faults.toolError, true) };
    }
    try {
      const fixtureSource = "local state = " + encodeLuaLiteral({ ...state, fault: id === "commit" ? state.fault : "" }) + "\n" + fixture;
      const run = spawnSync(luaBin, [harness], {
        input: Buffer.from(Buffer.byteLength(source) + "\n" + source + fixtureSource), encoding: "utf8", windowsHide: true, timeout: 5000,
      });
      assert.ifError(run.error);
      assert.equal(run.status, 0, run.stderr);
      const reported = JSON.parse(run.stdout);
      if (id === "commit") {
        state.rows = reported.rows.map((row) => Object.fromEntries(Object.entries(row)
          .map(([key, value]) => [key, value?.$sv === "nil" ? null : value])));
      }
      Object.assign(observation, reported);
      if (id === "commit") faults.commitReport?.(reported.result.data);
      return { result: resultOf(reported.result ?? {}, true), ...(id === "commit" ? faults.response : {}) };
    } catch (error) {
      failures.push(error);
      return { result: resultOf(String(error), true, true) };
    }
  });
  const session = new DirectHostSession({ testEndpoint: fake.endpoint, timeoutMs: 750 });
  const container = createDirectServiceContainer(session, { now });
  t.after(async () => {
    await session.close();
    await fake.close();
    assert.deepEqual(failures, []);
  });
  let dispatch;
  registerMcpDispatch({ setRequestHandler: (_schema, handler) => { dispatch = handler; } }, container, () => ({}));
  const direct = (operation, args) => dispatch({ params: {
    name: operation === "patch_notes" ? "sv_edit" : operation === "read" ? "sv_artifact" : "sv_read", arguments: { operation, arguments: args },
  } }).then(callData);
  const context = async (operation = "snapshot", args = scope) => {
    const result = await direct(operation, args);
    assert.equal(result.status, "succeeded", JSON.stringify(result));
    return result.data.contextId;
  };
  const patch = (contextId, args) => direct("patch_notes", { contextId, action: "commit", waitFor: "none", ...args });
  const commits = () => evals.filter(({ id }) => id === "commit");
  const openPipe = async () => {
    const pipe = await openSurface(model);
    t.after(() => pipe.close());
    pipe.container.notePatchService.now = now;
    return Object.assign((operation, args) => pipe.callTool(operation, args).then(callData), {
      advanceEpoch: () => pipe.container.bridge.emit("attach", { epoch: pipe.container.hostSession.getStatus().epoch + 1 }),
      requests: pipe.requests,
    });
  };
  const seal = (contextId, patches) => {
    const { artifactStore, serverSessionId, snapshotService } = container;
    const stored = snapshotService.getContext(contextId, session.getStatus().epoch);
    const occurrence = stored.context.occurrences[0];
    const plan = buildPlanArtifact({
      targetTool: "sv_patch_notes", mutationRequest: { contextId, occurrence: 0, patches },
      targetGroupUuid: occurrence.targetGroupUuid, occurrence: 0, capsule: {
        stored, occurrence, noteIndexes: patches.map(({ note }) => note),
      },
    });
    const artifact = artifactStore.seal({ ...plan, sessionId: serverSessionId, schemaVersion: "1" });
    return planReference(artifact);
  };
  return { state, evals, fake, session, container, faults, direct, context, patch, commits, openPipe, pipeTrace, seal,
    pipeThrows: () => { pipeFault = true; }, model };
}

const pitch = (value) => ({ patches: [{ note: 0, set: { pitch: value } }] });

test("public pipe and direct dry run and verified commit agree on a shared note fixture", async (t) => {
  const f = await setup(t);
  const pipe = await f.openPipe();
  const directId = await f.context();
  const pipeId = (await pipe("snapshot", scope)).data.contextId;
  const patches = [{ note: 0, expected: { attributes: { tF0Right: 0.2 } },
    set: { pitch: 65, lyrics: "リ", attributes: { tF0Left: 0.3 } } }];
  for (const action of ["dry_run", "commit"]) {
    const start = f.fake.requests.length;
    const actual = await f.patch(directId, { action, patches });
    const expected = await pipe("patch_notes", { action, contextId: pipeId, waitFor: "none", patches });
    assert.equal(actual.status, action === "dry_run" ? "dry_run" : "succeeded");
    assert.deepEqual(actual, expected);
    assert.equal(f.fake.requests.length - start, action === "dry_run" ? 2 : 3);
  }
  assert.deepEqual(f.commits()[0].trace, [
    "undo", "setPitch", "setLyrics", "setAttributes", "getPitch", "getLyrics", "getAttributes", "undo",
  ]);
});

test("dry run and no change use one capture and preserve the context without setters or Undo", async (t) => {
  const f = await setup(t);
  const id = await f.context();
  const start = f.evals.length;
  assert.equal((await f.patch(id, { action: "dry_run", ...pitch(65) })).status, "dry_run");
  assert.equal((await f.patch(id, pitch(60))).status, "no_change");
  assert.deepEqual(f.evals.slice(start).map(({ id, setters, boundaries }) => [id, setters, boundaries]),
    [["preflight", 0, 0], ["preflight", 0, 0]]);
  assert.ok(f.container.snapshotService.getContext(id, f.session.getStatus().epoch));
});

test("preflight rejects stale target, changed fingerprint, shared target and out-of-range note without Undo", async (t) => {
  const f = await setup(t);
  const id = await f.context();
  const uuid = f.state.uuid;
  const check = async (args, code) => {
    const result = await f.patch(id, args);
    assert.equal(result.error?.code, code);
    assert.equal(result.effects, "none");
  };
  f.state.rows[0].getPitch = 61; await check(pitch(65), "STALE_CONTEXT"); f.state.rows[0].getPitch = 60;
  f.state.shared = true; await check(pitch(65), "SHARED_TARGET_REQUIRES_CONFIRMATION"); f.state.shared = false;
  await check({ patches: [{ note: 3, set: { pitch: 66 } }] }, "NOTE_INDEX_OUT_OF_RANGE");
  f.state.uuid = "other"; await check(pitch(65), "STALE_CONTEXT"); f.state.uuid = uuid;
  assert.equal(f.commits().length, 0);
  assert.ok(f.evals.every(({ setters, boundaries }) => setters === 0 && boundaries === 0));
});

for (const drift of ["fingerprint", "attributes", "shared references"]) {
  test(`the commit rechecks ${drift} before any Undo or setter`, async (t) => {
    const f = await setup(t);
    const id = await f.context();
    const epoch = f.session.getStatus().epoch;
    f.faults.beforeCommit = (state) => {
      if (drift === "fingerprint") state.rows[2].getPitch = 67;
      if (drift === "attributes") state.rows[0].getAttributes.tF0Right = 0.6;
      if (drift === "shared references") state.shared = true;
    };
    const result = await f.patch(id, { patches: [{ note: 0, set: { pitch: 65, attributes: { tF0Left: 0.3 } } }] });
    assert.equal(result.error?.code, "STALE_CONTEXT");
    assert.equal(result.effects, "none");
    assert.deepEqual(f.commits().map(({ setters, boundaries }) => [setters, boundaries]), [[0, 0]]);
    assert.equal(f.session.getStatus().epoch, epoch);
    assert.ok(f.container.snapshotService.getContext(id, epoch));
  });
}

test("direct restores the setter that changed then threw, while the pipe leaves its change", async (t) => {
  const f = await setup(t);
  const pipe = await f.openPipe();
  const pipeId = (await pipe("snapshot", scope)).data.contextId;
  const id = await f.context();
  f.state.fault = "setter-throws";
  f.pipeThrows();
  const direct = await f.patch(id, pitch(65));
  const old = await pipe("patch_notes", { contextId: pipeId, action: "commit", waitFor: "none", ...pitch(65) });
  assert.equal(direct.status, "rolled_back");
  assert.equal(old.status, "rolled_back");
  assert.equal(direct.rollback.verified, true);
  assert.equal(direct.rollback.evidence.restored[0].pitch, 60);
  assert.equal(direct.data.attemptedChangedNotes, 1);
  assert.deepEqual(direct.data.appliedDiff, []);
  assert.equal(f.state.rows[0].getPitch, 60);
  assert.equal(await f.model.host.call({ handle: f.model.notes[0].handle, method: "getPitch" }), 65);
  assert.deepEqual(f.commits()[0].trace, ["undo", "setPitch", "setPitch", "getPitch", "undo"]);
  assert.deepEqual(f.pipeTrace, ["newUndoRecord", "setPitch", "newUndoRecord"]);
});

test("silent restore failure is detected by read-back and returns rollback_failed", async (t) => {
  const f = await setup(t);
  const id = await f.context();
  f.state.fault = "restore-noop";
  const result = await f.patch(id, pitch(65));
  assert.equal(result.status, "rollback_failed");
  assert.equal(result.rollback.verified, false);
  assert.equal(result.rollback.evidence.restored[0].pitch, 65);
  assert.equal(f.state.rows[0].getPitch, 65);
});

test("atomic false keeps completed writes and skips compensation", async (t) => {
  const f = await setup(t);
  const id = await f.context();
  f.state.fault = "setter-reject";
  const result = await f.patch(id, { atomic: false, patches: [
    { note: 0, set: { pitch: 65 } }, { note: 1, set: { lyrics: "re" } },
  ] });
  assert.equal(result.status, "partial");
  assert.equal(result.rollback?.verified, undefined);
  assert.equal(result.data.attemptedChangedNotes, 2);
  assert.deepEqual(result.data.appliedDiff, [{ field: "pitch", indexInGroup: 0, position: 0, from: 60, to: 65 }]);
  assert.equal(result.data.remainingChangedNotes, null);
  assert.equal(f.state.rows[0].getPitch, 65);
  assert.equal(f.state.rows[1].getLyrics, "i");
  assert.deepEqual(f.commits()[0].trace, ["undo", "setPitch", "setLyrics", "undo"]);
});

for (const executed of [false, true]) {
  test(`tool isError with luaExecuted=${executed} classifies write certainty`, async (t) => {
    const f = await setup(t);
    const id = await f.context();
    const epoch = f.session.getStatus().epoch;
    f.faults.toolError = executed;
    const result = await f.patch(id, pitch(65));
    assert.equal(result.status, executed ? "outcome_unknown" : "failed");
    assert.equal(result.effects, executed ? "unknown" : "none");
    assert.equal(f.commits().length, 1);
    assert.equal(f.state.rows[0].getPitch, 60);
    if (executed) assert.throws(() => f.container.snapshotService.getContext(id, epoch));
    else assert.ok(f.container.snapshotService.getContext(id, epoch));
  });
}

for (const [point, response, setters, boundaries] of [
  ["before-setter", { drop: true }, 0, 1],
  ["after-setter", { truncate: true }, 1, 1],
  ["after-verify", { badId: true }, 1, 1],
  ["after-verify", { stall: true }, 1, 1],
]) {
  test(`lost commit ${point} (${Object.keys(response)[0]}) invalidates sibling contexts and permanently gates replay`, async (t) => {
    const f = await setup(t);
    const id = await f.context("snapshot_range", range);
    const related = await f.context();
    const epoch = f.session.getStatus().epoch;
    const planRef = f.seal(id, pitch(65).patches);
    const apply = (action) => f.direct("patch_notes", { action, planRef, executionOptions: { waitFor: "none" } });
    const preview = await apply("dry_run");
    assert.equal(preview.status, "dry_run", JSON.stringify(preview));
    f.state.fault = "lost-" + point;
    f.faults.response = response;
    const countBefore = f.fake.requests.length;
    const result = await apply("commit");
    assert.equal(result.status, "outcome_unknown");
    assert.equal(result.effects, "unknown");
    assert.equal(result.rollback?.attempted ?? false, false);
    assert.equal(f.session.getStatus().state, "detached");
    assert.throws(() => f.container.snapshotService.getContext(id, epoch));
    assert.throws(() => f.container.snapshotService.getContext(related, epoch));
    assert.equal(f.container.artifactStore.planLedger.get(planRef).state, "uncertain");
    assert.equal((await apply("commit")).error?.code, "PLAN_ALREADY_EXECUTED");
    assert.equal(f.fake.requests.length - countBefore, 3);
    assert.deepEqual(f.commits().map((c) => [c.setters, c.boundaries]), [[setters, boundaries]]);
    assert.equal(f.state.rows[0].getPitch, setters ? 65 : 60);
    if (point === "after-verify") assert.deepEqual(f.commits()[0].trace, ["undo", "setPitch", "getPitch"]);
  });
}

test("whole-group lyrics match pipe, preserve null phonemes and clear explicit empty phonemes", async (t) => {
  const f = await setup(t);
  const pipe = await f.openPipe();
  const id = await f.context();
  const pipeId = (await pipe("snapshot", scope)).data.contextId;
  const input = { lyrics: { lyrics: ["an", "in", "un"], phonemes: [null, "", "u n"] }, action: "commit", waitFor: "phonemes" };
  const actual = await f.patch(id, input);
  const expected = await pipe("patch_notes", { ...input, contextId: pipeId });
  assert.equal(actual.status, "succeeded");
  assert.deepEqual(actual, expected);
  assert.deepEqual(f.state.rows.map((row) => row.getPhonemes), [null, "", "u n"]);
});

test("onset reorder keeps bound notes and reads back all explicit fields", async (t) => {
  const f = await setup(t);
  const id = await f.context();
  const result = await f.patch(id, { patches: [
    { note: 0, set: { onsetBlick: QUARTER * 4, pitch: 60, lyrics: "re" } },
    { note: 1, set: { pitch: 67 } },
  ] });
  assert.equal(result.status, "succeeded");
  assert.deepEqual(result.verification.evidence.observed, {
    0: { onsetBlick: QUARTER * 4, pitch: 60, lyrics: "re" }, 1: { pitch: 67 },
  });
});

test("unwritten field drift and getter failure trigger verified journal compensation", async (t) => {
  for (const fault of ["unwritten-drift", "getter-throws"]) {
    const f = await setup(t);
    const id = await f.context();
    f.state.fault = fault;
    const result = await f.patch(id, { patches: [{ note: 0, set: { pitch: 65, lyrics: "a" } }] });
    assert.equal(result.status, "rolled_back");
    assert.equal(result.rollback.verified, true);
    assert.equal(f.state.rows[0].getPitch, 60);
    assert.equal(f.state.rows[0].getLyrics, fault === "unwritten-drift" ? "drift" : "a");
  }
});

test("attribute merge preserves nested empty and sparse observations", async (t) => {
  const f = await setup(t);
  f.state.factShape = true;
  const id = await f.context();
  const result = await f.patch(id, { patches: [{ note: 0, set: { attributes: { tF0Left: 0.3 } } }] });
  assert.equal(result.status, "succeeded", JSON.stringify(result));
  const attributes = result.verification.evidence.observed[0].attributes;
  assert.equal(attributes.tF0Left, 0.3);
  assert.equal(attributes.tF0Right, 0.2);
  assert.deepEqual(attributes.sparse, [0.25, null, 0.75]);
});

test("concurrent commits of the same PlanRef run at most one commit program", async (t) => {
  const f = await setup(t);
  const id = await f.context("snapshot_range", range);
  const planRef = f.seal(id, pitch(65).patches);
  const apply = (action) => f.direct("patch_notes", { action, planRef, executionOptions: { waitFor: "none" } });
  assert.equal((await apply("dry_run")).status, "dry_run");
  const results = await Promise.all([apply("commit"), apply("commit")]);
  assert.deepEqual(results.map(({ status }) => status).sort(), ["failed", "succeeded"]);
  assert.equal(results.find(({ status }) => status === "failed").error.code, "PLAN_ALREADY_EXECUTED");
  assert.deepEqual(f.commits().map(({ setters, boundaries }) => [setters, boundaries]), [[1, 2]]);
});

for (const evidence of ["invalid verify value", "invalid restore value", "unreported restore failure"]) {
  test(`contradictory commit report (${evidence}) is unknown and cannot be replayed`, async (t) => {
    const f = await setup(t);
    const id = await f.context("snapshot_range", range);
    const related = await f.context();
    const epoch = f.session.getStatus().epoch;
    const planRef = f.seal(id, pitch(65).patches);
    const apply = (action) => f.direct("patch_notes", { action, planRef, executionOptions: { waitFor: "none" } });
    assert.equal((await apply("dry_run")).status, "dry_run");
    f.state.fault = evidence === "invalid verify value" ? "" : "setter-throws";
    f.faults.commitReport = (report) => {
      if (evidence === "invalid verify value") report.verification[0].value = 60;
      else report.restored[0].value = 65;
      if (evidence === "unreported restore failure") {
        report.status = "restore_failed";
        report.restored = [];
        report.unrestored = [0];
        // 声称第一项未恢复，但实际回复没有第一项的读回或读回失败证据。
      }
    };
    const start = f.fake.requests.length;
    const result = await apply("commit");
    assert.equal(result.status, "outcome_unknown");
    assert.equal(result.effects, "unknown");
    assert.throws(() => f.container.snapshotService.getContext(related, epoch));
    assert.equal((await apply("commit")).error.code, "PLAN_ALREADY_EXECUTED");
    assert.equal(f.fake.requests.length - start, 3);
    assert.equal(f.commits().length, 1);
    assert.equal(f.commits()[0].setters, evidence === "invalid verify value" ? 1 : 2);
  });
}

test("atomic false counts the throwing setter as attempted with unknown remaining changes", async (t) => {
  const f = await setup(t);
  const id = await f.context();
  f.state.fault = "setter-throws";
  const result = await f.patch(id, { atomic: false, ...pitch(65) });
  assert.equal(result.status, "partial");
  assert.equal(result.effects, "may_remain");
  assert.equal(f.state.rows[0].getPitch, 65);
  assert.equal(result.data.attemptedChangedNotes, 1);
  assert.deepEqual(result.data.appliedDiff, []);
  assert.equal(result.data.remainingChangedNotes, null);
  assert.equal(result.data.actuallyChangedNotes, null);
  assert.deepEqual(f.commits()[0].trace, ["undo", "setPitch", "undo"]);
});

test("switching projects during commit expires old Contexts and PlanRefs even after switching back", async (t) => {
  const f = await setup(t);
  const id = await f.context("snapshot_range", range);
  const other = await f.context();
  const epoch = f.session.getStatus().epoch;
  const planRef = f.seal(id, pitch(65).patches);
  const apply = (action) => f.direct("patch_notes", { action, planRef, executionOptions: { waitFor: "none" } });
  assert.equal((await apply("dry_run")).status, "dry_run");
  f.faults.beforeCommit = (state) => { state.fileName = "another-project"; };
  const result = await apply("commit");
  assert.equal(result.error?.code, "STALE_CONTEXT");
  assert.equal(result.effects, "none");
  delete f.faults.beforeCommit;
  delete f.state.fileName;
  assert.equal((await f.patch(other, pitch(65))).error?.code, "STALE_CONTEXT");
  assert.equal((await apply("commit")).error?.code, "STALE_CONTEXT");
  assert.equal(f.session.getStatus().epoch, epoch + 1);
  assert.deepEqual(f.commits().map(({ setters, boundaries }) => [setters, boundaries]), [[0, 0]]);
  assert.equal((await f.patch(await f.context(), pitch(65))).status, "succeeded");
});

test("cached cursors and artifacts follow PIPE across epoch changes and related writes", async (t) => {
  const f = await setup(t, { initialPhonemes: "a" });
  const pipe = await f.openPipe();
  const capture = async (call) => {
    const group = (await call("snapshot", { ...scope, pageSize: 1 })).data;
    const response = await call("snapshot_range", { ...range, budgets: { notes: 1 } });
    assert.equal(response.status, "succeeded", JSON.stringify(response));
    const ranged = response.data;
    assert.ok(group.page.nextCursor);
    assert.ok(ranged.page.nextCursor);
    assert.ok(ranged.artifactRef, JSON.stringify(response));
    return { group, ranged };
  };
  const checkReads = async (call, { group, ranged }, status) => {
    for (const [operation, cursor] of [["snapshot", group.page.nextCursor], ["snapshot_range", ranged.page.nextCursor]]) {
      const result = await call(operation, { cursor });
      assert.equal(result.status, status);
      if (status === "failed") assert.equal(result.error.code, "EXPIRED_CURSOR");
    }
    assert.equal((await call("read", { artifactId: ranged.artifactRef.artifactId })).status, "succeeded");
  };

  const d = await capture(f.direct);
  const p = await capture(pipe);
  f.state.fileName = "another-project";
  await f.context();
  pipe.advanceEpoch();
  assert.equal((await f.patch(d.group.contextId, pitch(65))).error?.code, "STALE_CONTEXT");
  assert.equal((await pipe("patch_notes", { contextId: p.group.contextId, action: "commit", waitFor: "none", ...pitch(65) })).error?.code, "STALE_CONTEXT");
  const dRequests = f.fake.requests.length;
  const pRequests = pipe.requests.length;
  await checkReads(f.direct, d, "succeeded");
  await checkReads(pipe, p, "succeeded");
  assert.equal(f.fake.requests.length, dRequests);
  assert.equal(pipe.requests.length, pRequests);

  const newD = await capture(f.direct);
  const newP = await capture(pipe);
  assert.equal((await f.patch(newD.group.contextId, pitch(65))).status, "succeeded");
  assert.equal((await pipe("patch_notes", { contextId: newP.group.contextId, action: "commit", waitFor: "none", ...pitch(65) })).status, "succeeded");
  await checkReads(f.direct, newD, "failed");
  await checkReads(pipe, newP, "failed");
});

test("verified detune accepts independently observed float32 rounding", async (t) => {
  const f = await setup(t);
  const id = await f.context();
  f.state.fault = "float32";
  const result = await f.patch(id, { patches: [{ note: 0, set: { detuneCents: 9.1 } }] });
  assert.equal(result.status, "succeeded");
  assert.notEqual(Math.fround(9.1), 9.1);
  assert.equal(result.verification.evidence.observed[0].detuneCents, Math.fround(9.1));
});
