import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { registerMcpDispatch } from "../server/dist/mcp/dispatch.js";
import { createDirectServiceContainer } from "../server/dist/mcp/service-container.js";
import { DirectHostSession } from "../server/dist/host/direct/direct-session.js";
import { DirectHttpTransport } from "../server/dist/host/direct/transport-http.js";
import { encodeLuaLiteral } from "../server/dist/host/direct/lua-literal.js";
import { PROJECT_GUARD, verifyOwnedProcess } from "./direct-host-evidence.mjs";

const SEED = PROJECT_GUARD + `
assert(track:getNumGroups() == 1)
assert(project:getNumNoteGroupsInLibrary() == 0)
local group = SV:create("NoteGroup")
group:setName("SVCopilot P5 synthetic")
local note = SV:create("Note")
note:setOnset(0)
note:setDuration(SV.QUARTER)
note:setPitch(60)
note:setLyrics("la")
group:addNote(note)
local reference = SV:create("NoteGroupReference", group)
reference:setTimeOffset(SV.QUARTER)
reference:setPitchOffset(2)
project:addNoteGroup(group)
track:addGroupReference(reference)
assert(track:getNumGroups() == 2 and project:getNumNoteGroupsInLibrary() == 1)
assert(track:getGroupReference(2):getTarget():getUUID() == group:getUUID())
return { uuid = group:getUUID(), libraryIndex = 1 }
`;
const GUARD = PROJECT_GUARD + `
assert(track:getNumGroups() == 2 and project:getNumNoteGroupsInLibrary() == ARGS.libraryIndex)
local reference = track:getGroupReference(2)
local group = reference:getTarget()
assert(group:getUUID() == ARGS.uuid and project:getNoteGroup(ARGS.libraryIndex):getUUID() == ARGS.uuid and group:getNumNotes() == 1)
`;
const PROBE = GUARD + `
assert(group:getNumPitchControls() == 0)
local function point(position, pitch)
  local p = SV:create("PitchControlPoint")
  p:setPosition(position)
  p:setPitch(pitch)
  return p
end
local function order()
  local result = {}
  for i = 1, group:getNumPitchControls() do
    local p = group:getPitchControl(i)
    result[i] = { position = p:getPosition(), pitch = p:getPitch(), index = p:getIndexInParent() }
  end
  return result
end
local a, b, c = point(2000000, 60), point(1000000, 61), point(1000000, 62)
local indices = { group:addPitchControl(a), group:addPitchControl(b), group:addPitchControl(c) }
local inserted = order()
a:setPosition(500000)
local moved = order()
local curve = SV:create("PitchControlCurve")
curve:setPosition(3000000)
curve:setPitch(64)
curve:setPoints({{-1000, -0.5}, {1000, 0.5}})
curve:setScriptData("probe.key", "probe-value")
local curveIndex = group:addPitchControl(curve)
local clone = curve:clone()
local cloneParentRead, cloneParent = pcall(function() return clone:getParent() end)
local cloneValueRead, cloneValue = pcall(function() return clone:getScriptData("probe.key") end)
local cloneBefore = { points = clone:getPoints(),
  scriptDataRead = cloneValueRead, scriptData = cloneValueRead and cloneValue or nil,
  parentRead = cloneParentRead, detached = cloneParentRead and cloneParent == nil }
clone:setPoints({{-1000, -0.25}, {1000, 0.25}})
clone:setScriptData("probe.key", "changed")
local cloneAfter = { sourcePoints = curve:getPoints(), sourceScriptData = curve:getScriptData("probe.key"), points = clone:getPoints(), scriptData = clone:getScriptData("probe.key") }
local floats = {}
for i, value in ipairs({0.1, 0.2, 0.3, 60.1, -1.7}) do
  a:setPitch(value)
  floats[i] = { written = value, read = a:getPitch() }
end
local removedIndex = c:getIndexInParent()
group:removePitchControl(removedIndex)
local readIndex, indexAfterRemove = pcall(function() return c:getIndexInParent() end)
local readParent, parentAfterRemove = pcall(function() return c:getParent() end)
local samplesOk, samples = pcall(function()
  return SV:getComputedPitchForGroup(reference, reference:getTimeOffset(), SV.QUARTER // 16, 16)
end)
local finiteSamples = 0
if samplesOk and type(samples) == "table" then
  for i = 1, 16 do
    local value = samples[i]
    if type(value) == "number" and value == value and math.abs(value) < math.huge then finiteSamples = finiteSamples + 1 end
  end
end
local result = { insertionIndices = indices, inserted = inserted, afterMove = moved, curveIndex = curveIndex,
  curve = { position = curve:getPosition(), pitch = curve:getPitch(), points = curve:getPoints(), valueAt = curve:getValueAt(1000), scriptDataKeys = curve:getScriptDataKeys() },
  cloneBefore = cloneBefore, cloneAfter = cloneAfter, floats = floats,
  removal = { indexBefore = removedIndex, indexRead = readIndex, indexAfter = readIndex and indexAfterRemove or nil,
    parentRead = readParent, detached = readParent and parentAfterRemove == nil, controlsAfter = group:getNumPitchControls() },
  sampled = { callReturned = samplesOk, requested = 16, finite = finiteSamples },
  occurrence = { timeOffset = reference:getTimeOffset(), pitchOffset = reference:getPitchOffset() } }
return result
`;
const CLEANUP = GUARD + `
track:removeGroupReference(2)
project:removeNoteGroup(ARGS.libraryIndex)
return { groups = track:getNumGroups(), libraryCount = project:getNumNoteGroupsInLibrary(), mainNoteCount = main:getNumNotes() }
`;

const pid = Number(process.env.SVCOPILOT_OWNED_HOST_PID);
const hash = process.env.SVCOPILOT_HOST_DLL_SHA256;
if (!Number.isSafeInteger(pid) || pid <= 0 || !/^[a-f0-9]{64}$/.test(hash ?? "")) throw new Error("Run through the owned host launcher");
const responses = [];
const session = new DirectHostSession({ expectedPid: pid, onResponse: (metrics) => responses.push(metrics) });
const transport = new DirectHttpTransport();
let stage = "identity";
const evaluate = async (source, args) => {
  await verifyOwnedProcess(pid, transport, true);
  return transport.callTool("sv_eval", { source: `local ARGS = ${encodeLuaLiteral(args)}\n${source}` }, performance.now() + 10_000, "write");
};
try {
  const baseline = await session.withExclusive((lease) => lease.read("hostIdentityV1", {}));
  assert.equal(baseline.data.hostVersion, "2.3.0");
  assert.equal(baseline.project.fileName, "");
  assert.equal(baseline.project.mainGroups.length, 1);
  assert.equal(baseline.project.mainGroups[0].trackIndex, 0);
  const guard = { version: baseline.data.hostVersion, mainUuid: baseline.project.mainGroups[0].uuid };
  stage = "seed";
  const seeded = await evaluate(SEED, guard);
  const fixture = { ...guard, ...seeded };
  stage = "probe";
  const evidence = await evaluate(PROBE, fixture);
  stage = "public_pitch_patch";
  let dispatch;
  registerMcpDispatch({ setRequestHandler: (_schema, handler) => { dispatch = handler; } },
    createDirectServiceContainer(session), () => ({}));
  const call = async (name, operation, args) => (await dispatch({
    params: { name, arguments: { operation, arguments: args } },
  })).structuredContent;
  const snapshot = async () => {
    const result = await call("sv_read", "snapshot_range", {
      scope: { kind: "range", from: { bar: 1 }, to: { bar: 2 } },
      include: ["pitchControls"],
    });
    assert.equal(result.status, "succeeded");
    return result.data;
  };
  const before = await snapshot();
  const control = before.pitchControls.find((row) => row.kind === "curve");
  assert.equal(control.anchor.groupRelativeSemitone, 64);
  const group = before.tracks[0].groups.find((row) => row.index === 1);
  const request = { contextId: before.contextId, occurrence: control.occurrence,
    target: { expectedGroupUuid: seeded.uuid, expectedPitchControlFingerprint: group.pitchControlGroupFingerprint },
    operations: [{ op: "update", controlId: control.controlId, expectedFingerprint: control.fingerprint,
      set: { anchorPitchSemitone: 64.125 } }],
  };
  const measured = async (action) => {
    const start = responses.length;
    const started = performance.now();
    const result = await call("sv_edit", "patch_pitch_controls", { ...request, action });
    const observed = responses.slice(start);
    return { result, measurements: { http: observed.length,
      evals: observed.filter((entry) => entry.tool === "sv_eval").length,
      requestBytes: observed.reduce((sum, entry) => sum + entry.requestBytes, 0),
      responseBytes: observed.reduce((sum, entry) => sum + entry.responseBytes, 0),
      elapsedMs: performance.now() - started } };
  };
  const preview = await measured("dry_run");
  assert.equal(preview.result.status, "dry_run");
  assert.equal(preview.result.undo.boundaryCallsCompleted, 0);
  assert.equal(preview.measurements.http, 2);
  assert.equal(preview.measurements.evals, 1);
  await verifyOwnedProcess(pid, transport, true);
  const commit = await measured("commit");
  assert.equal(commit.result.status, "succeeded");
  assert.equal(commit.result.verification.passed, true);
  assert.equal(commit.result.undo.boundaryCallsCompleted, 2);
  assert.equal(commit.measurements.http, 3);
  assert.equal(commit.measurements.evals, 2);
  const after = await snapshot();
  const readBack = after.pitchControls.find((row) => row.kind === "curve");
  assert.equal(readBack.anchor.groupRelativeSemitone, 64.125);
  assert.deepEqual(readBack.points, control.points);
  const proof = { preview: preview.measurements, commit: commit.measurements,
    boundaryCalls: commit.result.undo.boundaryCallsCompleted, beforePitch: 64, afterPitch: readBack.anchor.groupRelativeSemitone };

  stage = "cleanup";
  const cleanup = await evaluate(CLEANUP, fixture);
  assert.deepEqual(cleanup, { groups: 1, libraryCount: seeded.libraryIndex - 1, mainNoteCount: 0 });
  console.log(JSON.stringify({
    case: "owned-p5-pitch-controls",
    capturedAt: new Date().toISOString(),
    hostName: baseline.data.hostName, hostVersion: baseline.data.hostVersion, productVersion: "2.3.0.0", dllSha256: hash,
    programs: { readPitchControlsV1: 1, commitPitchControlsV1: 1, rangeV1: 1 },
    probeSha256: createHash("sha256").update(SEED + PROBE + CLEANUP).digest("hex"),
    evidence, proof, cleanup,
  }));
} catch (error) {
  console.error(JSON.stringify({ stage, code: error?.code ?? "EVIDENCE_FAILED", failureKind: error?.failure?.kind }));
  process.exitCode = 1;
} finally {
  transport.close();
  await session.close();
}
