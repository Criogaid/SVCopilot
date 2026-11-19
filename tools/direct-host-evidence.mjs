import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { pathToFileURL } from "node:url";
import { DirectHostSession } from "../server/dist/host/direct/direct-session.js";
import { DirectHttpTransport } from "../server/dist/host/direct/transport-http.js";
import { encodeLuaLiteral } from "../server/dist/host/direct/lua-literal.js";
import { observedArrayIndices } from "../server/dist/domains/notes/phoneme-state.js";
import { registerMcpDispatch } from "../server/dist/mcp/dispatch.js";
import { createDirectServiceContainer } from "../server/dist/mcp/service-container.js";

const FIXTURE_NOTES = 373;
const PITCH_BATCH_NOTES = 401;
const PATCH_WARMUP_RUNS = 3;
const PATCH_MEASURED_RUNS = 20;
const EXPECTED_LUA_VERSION = "2.3.0";
const EXPECTED_PRODUCT_VERSION = "2.3.0.0";
const TOOL_TIMEOUT_MS = 10_000;
const execFileAsync = promisify(execFile);

export const PROJECT_GUARD = `
local project = SV:getProject()
local info = SV:getHostInfo()
assert(info.hostVersion == ARGS.version and project:getFileName() == "" and project:getNumTracks() == 1)
local track = project:getTrack(1)
local main = track:getGroupReference(1):getTarget()
assert(main:getUUID() == ARGS.mainUuid and main:getNumNotes() == 0)
`;

const SEED = PROJECT_GUARD + `
assert(track:getNumGroups() == 1)
local previousLibraryCount = project:getNumNoteGroupsInLibrary()
local step = SV.QUARTER // 8
local group = SV:create("NoteGroup")
group:setName("SVCopilot P2 synthetic")
for i = 1, ARGS.noteCount do
  local note = SV:create("Note")
  note:setOnset((i - 1) * step)
  note:setDuration(step)
  note:setPitch(60 + (i - 1) % 8)
  note:setLyrics("la")
  group:addNote(note)
end
local reference = SV:create("NoteGroupReference", group)
reference:setTimeOffset(SV.QUARTER)
reference:setPitchOffset(2)
project:addNoteGroup(group)
track:addGroupReference(reference)
assert(track:getNumGroups() == 2 and project:getNumNoteGroupsInLibrary() == previousLibraryCount + 1)
assert(track:getGroupReference(2):getTarget():getUUID() == group:getUUID())
return { uuid = group:getUUID(), libraryIndex = previousLibraryCount + 1, noteCount = group:getNumNotes() }
`;

const FIXTURE_GUARD = PROJECT_GUARD + `
assert(track:getNumGroups() == 2 and project:getNumNoteGroupsInLibrary() == ARGS.libraryIndex)
local reference = track:getGroupReference(2)
local group = reference:getTarget()
assert(group:getUUID() == ARGS.uuid and project:getNoteGroup(ARGS.libraryIndex):getUUID() == ARGS.uuid
  and group:getNumNotes() == ARGS.noteCount)
`;

const READ_EVIDENCE = FIXTURE_GUARD + `
local axis = project:getTimeAxis()
local quarter = SV.QUARTER
local probes = {}
for i, blick in ipairs({0, quarter // 2, quarter, quarter * 4}) do
  local seconds = axis:getSecondsFromBlick(blick)
  probes[i] = { blick = blick, seconds = seconds, roundTripBlick = axis:getBlickFromSeconds(seconds),
    nativeMeasure = axis:getMeasureAt(blick) }
end
local first, last = group:getNote(1), group:getNote(group:getNumNotes())
return { identity = { hostName = info.hostName, hostVersion = info.hostVersion,
    hostVersionNumber = info.hostVersionNumber, osType = info.osType },
  timeAxis = { quarterBlick = quarter, meterMarks = axis:getAllMeasureMarks(), tempoMarks = axis:getAllTempoMarks(), probes = probes },
  occurrence = { referenceOnsetBlick = reference:getOnset(), referenceEndBlick = reference:getEnd(),
    timeOffsetBlick = reference:getTimeOffset(), pitchOffset = reference:getPitchOffset(),
    targetFirstNoteOnsetBlick = first:getOnset(), targetLastNoteEndBlick = last:getOnset() + last:getDuration(),
    noteCount = group:getNumNotes(), instrumental = reference:isInstrumental() } }
`;

const UNDO = FIXTURE_GUARD + `
local chosen, neighbor = group:getNote(1), group:getNote(2)
local oldPitch, neighborPitch = chosen:getPitch(), neighbor:getPitch()
assert(oldPitch == ARGS.expectedPitch)
local calls = 0
local function boundary()
  project:newUndoRecord()
  calls = calls + 1
end
boundary()
chosen:setPitch(ARGS.newPitch)
if ARGS.mode == 2 then boundary() end
return { boundaryCallsCompleted = calls, beforePitch = oldPitch, afterPitch = chosen:getPitch(),
  neighborUnchanged = neighbor:getPitch() == neighborPitch, mainNoteCount = main:getNumNotes(),
  undoHistoryObservable = false }
`;

const FIXTURE_PITCH = FIXTURE_GUARD + `
local note = group:getNote(ARGS.index + 1)
assert(note:getPitch() == ARGS.before)
note:setPitch(ARGS.after)
return { observed = note:getPitch() }
`;

const CLEANUP = FIXTURE_GUARD + `
track:removeGroupReference(2)
project:removeNoteGroup(ARGS.libraryIndex)
return { groups = track:getNumGroups(), libraryCount = project:getNumNoteGroupsInLibrary(), mainNoteCount = main:getNumNotes() }
`;

function checkedEnvelope(envelope, operation) {
  const result = envelope?.structuredContent;
  if (envelope?.isError || result?.status !== "succeeded") {
    throw Object.assign(new Error(operation), { code: result?.error?.code ?? "EVIDENCE_READ_FAILED" });
  }
  return result.data;
}

function createDispatch(container) {
  let dispatch;
  registerMcpDispatch({ setRequestHandler: (_schema, callback) => { dispatch = callback; } }, container, () => ({}));
  return (operation, args) => dispatch({ params: { name: operation === "patch_notes" ? "sv_edit" : "sv_read", arguments: { operation, arguments: args } } });
}

export async function verifyOwnedProcess(pid, transport, write) {
  if (write) {
    const { stdout } = await execFileAsync("powershell.exe", ["-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
      "$ErrorActionPreference = 'Stop'; Get-CimInstance Win32_Process -Filter \"Name='synthv-studio.exe'\" | Select-Object -ExpandProperty ProcessId"],
    { windowsHide: true, timeout: TOOL_TIMEOUT_MS });
    assert.deepEqual(stdout.trim().split(/\s+/).map(Number), [pid]);
  }
  const processInfo = await transport.callTool("sv_host_info", {}, performance.now() + TOOL_TIMEOUT_MS, "read");
  assert.equal(processInfo.pid, pid);
  assert.equal(processInfo.productVersion, EXPECTED_PRODUCT_VERSION);
}

function classifyValues(values) {
  const observed = Array.isArray(values) ? observedArrayIndices(values) : [];
  const numeric = observed.filter((index) => Number.isFinite(values[index]));
  return {
    luaReturnedNil: values === null,
    decodedLength: Array.isArray(values) ? values.length : 0,
    observedItems: observed.length,
    stringItems: observed.filter((index) => typeof values[index] === "string").length,
    finiteItems: numeric.length,
    firstFiniteIndex: numeric[0] ?? null,
    lastFiniteIndex: numeric.at(-1) ?? null,
    min: numeric.length ? Math.min(...numeric.map((index) => values[index])) : null,
    max: numeric.length ? Math.max(...numeric.map((index) => values[index])) : null,
    nullItems: observed.filter((index) => values[index] === null).length,
    specialNumberItems: observed.filter((index) => values[index]?.$sv === "number").length,
  };
}

export async function captureReadEvidence(fixture, evalFixed, session) {
  const { identity, timeAxis, occurrence } = await evalFixed(READ_EVIDENCE, fixture);
  const processing = {};
  const pitchAttempts = [];
  const frames = 64;
  const intervalBlick = timeAxis.quarterBlick / 32;
  const firstLocalBlick = occurrence.targetFirstNoteOnsetBlick;
  const firstAbsoluteBlick = occurrence.timeOffsetBlick + firstLocalBlick;
  await session.withExclusive(async (lease) => {
    const target = { trackIndex: 0, groupIndex: 1, expectedGroupUuid: fixture.uuid };
    const read = async (input) => {
      try {
        const { data } = await lease.read("observeProcessingV1", { ...target, ...input });
        if (data.error) throw Object.assign(new Error("processing evidence"), { code: data.error.code });
        assert.equal(data.noteCount, fixture.noteCount);
        return data.values;
      } catch (error) {
        console.error(JSON.stringify({ processingInput: input, failureKind: error?.failure?.kind }));
        throw error;
      }
    };
    for (const kind of ["phonemes", "computedAttributes"]) processing[kind] = classifyValues(await read({ kind }));
    const pitch = async (startBlick) => classifyValues(await read({ kind: "computedPitch", frames, startBlick, intervalBlick }));
    for (let i = 0; i < 2; i++) {
      pitchAttempts.push({
        requestedFrames: frames,
        absoluteStartBlick: firstAbsoluteBlick,
        localStartBlick: firstLocalBlick,
        officialAbsolute: await pitch(firstAbsoluteBlick),
        legacySubtractOffset: await pitch(firstLocalBlick),
      });
    }
  });
  return { identity, timeAxis, occurrence, processing: { ...processing, pitchAttempts } };
}

export async function probeUndoBoundary(mode, fixture, evalFixed) {
  const expectedPitch = 59 + mode;
  const result = await evalFixed(UNDO, { ...fixture, expectedPitch, newPitch: expectedPitch + 1, mode }, "write");
  assert.equal(result.boundaryCallsCompleted, mode);
  assert.equal(result.beforePitch, expectedPitch);
  assert.equal(result.afterPitch, expectedPitch + 1);
  assert.equal(result.neighborUnchanged, true);
  assert.equal(result.mainNoteCount, 0);
  return result;
}

function summarizeCalls(calls, wallMs) {
  return {
    httpRequests: calls.length,
    svEval: calls.filter((call) => call.tool === "sv_eval").length,
    requestBytes: calls.reduce((bytes, call) => bytes + call.requestBytes, 0),
    responseBytes: calls.reduce((bytes, call) => bytes + call.responseBytes, 0),
    wallMs: Number(wallMs.toFixed(3)),
  };
}

function percentile(samples, quantile) {
  const sorted = [...samples].sort((a, b) => a - b);
  return sorted[Math.ceil(quantile * sorted.length) - 1];
}

async function runNotePatchEvidence({ guard, evalFixed, session, responses, verifyWrite, setStage }) {
  const dispatch = createDispatch(createDirectServiceContainer(session));
  const run = async (action, args) => {
    const offset = responses.length;
    const startedAt = performance.now();
    const envelope = await dispatch("patch_notes", { action, waitFor: "none", diagnostics: true, ...args });
    const metrics = summarizeCalls(responses.slice(offset), performance.now() - startedAt);
    return { result: envelope.structuredContent, metrics, mcpResultBytes: Buffer.byteLength(JSON.stringify(envelope)) };
  };
  const seed = async (noteCount) => ({ ...guard, ...await evalFixed(SEED, { ...guard, noteCount }, "write") });
  const cleanup = async (fixture) => {
    const observed = await evalFixed(CLEANUP, fixture, "write");
    assert.deepEqual(observed, { groups: 1, libraryCount: fixture.libraryIndex - 1, mainNoteCount: 0 });
    return observed;
  };
  setStage("seed_373");
  const fixture = await seed(FIXTURE_NOTES);
  const { occurrence } = await evalFixed(READ_EVIDENCE, fixture);
  assert.equal(occurrence.noteCount, FIXTURE_NOTES);
  const captureRange = async () => {
    const data = checkedEnvelope(await dispatch("snapshot_range", {
      scope: { kind: "range", from: { bar: 1, beat: 1.5 }, to: { bar: 13, beat: 1 }, trackIndices: [0] },
      include: ["notes"],
    }), "patch_notes fixture snapshot_range");
    const group = data.tracks[0].groups.find((entry) => entry.index === 1);
    assert.equal(group.capturedNotes, FIXTURE_NOTES);
    return { contextId: data.contextId, occurrence: group.occurrence };
  };
  const changeCount = 7;
  const step = Math.floor((FIXTURE_NOTES - 1) / (changeCount - 1));
  const patches = Array.from({ length: changeCount }, (_, i) => ({ note: i * step, set: { detuneCents: 7 } }));
  setStage("scenario_c_dry_run");
  const samples = [];
  for (let i = 0; i < PATCH_WARMUP_RUNS + PATCH_MEASURED_RUNS; i++) {
    const measured = await run("dry_run", { ...await captureRange(), patches });
    assert.equal(measured.result.status, "dry_run", measured.result.error?.code);
    assert.equal(measured.result.undo.boundaryCallsCompleted, 0);
    assert.equal(measured.result.data.plannedChangedNotes, changeCount);
    assert.equal(measured.metrics.httpRequests, 2);
    assert.equal(measured.metrics.svEval, 1);
    if (i >= PATCH_WARMUP_RUNS) samples.push(measured);
  }
  const distribution = (values) => ({ p50: percentile(values, 0.5), p95: percentile(values, 0.95) });
  console.log(JSON.stringify({ scenarioC: {
    warmup: PATCH_WARMUP_RUNS, measured: samples.length,
    ...Object.fromEntries(Object.keys(samples[0].metrics).map((key) => [key, distribution(samples.map(({ metrics }) => metrics[key]))])),
    mcpResultBytes: distribution(samples.map((sample) => sample.mcpResultBytes)),
    preflightReadMs: distribution(samples.map(({ result }) => result.diagnostics.timings.preflightReadMs)),
    planningMs: distribution(samples.map(({ result }) => result.diagnostics.timings.planningMs)),
  } }));
  setStage("scenario_c_commit");
  const commitScope = await captureRange();
  await verifyWrite();
  await evalFixed(READ_EVIDENCE, fixture);
  const commit = await run("commit", { ...commitScope, patches });
  assert.equal(commit.result.status, "succeeded", commit.result.error?.code);
  assert.equal(commit.result.undo.boundaryCallsCompleted, 2);
  assert.equal(commit.result.data.actuallyChangedNotes, changeCount);
  assert.equal(commit.metrics.httpRequests, 3);
  assert.equal(commit.metrics.svEval, 2);
  assert.deepEqual(commit.result.verification.evidence.observed,
    Object.fromEntries(patches.map(({ note }) => [note, { detuneCents: 7 }])));
  console.log(JSON.stringify({ scenarioCCommit: { ...commit.metrics, mcpResultBytes: commit.mcpResultBytes,
    verifiedNotes: changeCount, boundaries: 2, readMs: commit.result.diagnostics.timings.preflightReadMs,
    planningMs: commit.result.diagnostics.timings.planningMs, commitProgramMs: commit.result.diagnostics.timings.writeMs } }));

  setStage("multi_field_commit");
  const fields = { pitch: 67, lyrics: "ra", durationBlick: 100800000, detuneCents: 13 };
  const multiScope = await captureRange();
  await verifyWrite();
  await evalFixed(READ_EVIDENCE, fixture);
  const multi = await run("commit", { ...multiScope, patches: [{ note: 0, set: fields }] });
  assert.equal(multi.result.status, "succeeded", multi.result.error?.code);
  assert.deepEqual(multi.result.verification.evidence.observed[0], fields);
  console.log(JSON.stringify({ multiFieldCommit: { ...multi.metrics,
    observed: { pitch: fields.pitch, durationBlick: fields.durationBlick, detuneCents: fields.detuneCents,
      syntheticLyricMatched: true } } }));

  setStage("separate_fixture_drift");
  const staleScope = await captureRange();
  const changed = await evalFixed(FIXTURE_PITCH, { ...fixture, index: 0, before: fields.pitch, after: fields.pitch + 1 }, "write");
  assert.equal(changed.observed, fields.pitch + 1);
  await verifyWrite();
  const stale = await run("commit", { ...staleScope, patches: [{ note: 0, set: { pitch: 72 } }] });
  assert.equal(stale.result.error.code, "STALE_CONTEXT");
  assert.equal(stale.result.effects, "none");
  assert.equal(stale.metrics.svEval, 1);
  console.log(JSON.stringify({ preflight: { ...stale.metrics, code: stale.result.error.code,
    effects: stale.result.effects } }));
  console.log(JSON.stringify({ cleanup373: await cleanup(fixture) }));

  setStage("pitch_batch_401");
  const batch = await seed(PITCH_BATCH_NOTES);
  await verifyWrite();
  await evalFixed(READ_EVIDENCE, batch);
  const offset = responses.length;
  const startedAt = performance.now();
  const pitchBatch = await session.withExclusive(async (lease) => {
    const path = { trackIndex: 0, groupIndex: 1 };
    const readStart = performance.now();
    const observed = await lease.read("readNoteEditV1", {
      path, expectedUuid: batch.uuid, indices: Array.from({ length: batch.noteCount }, (_, i) => i), attributes: {},
    });
    const readMs = performance.now() - readStart;
    assert.equal(observed.data.error, undefined);
    assert.equal(observed.data.notes.length, batch.noteCount);
    assert.equal(observed.project.mainGroups[0].uuid, batch.mainUuid);
    const planningStart = performance.now();
    const writes = observed.data.notes.map((note) => ({ note: note.indexInGroup, field: "pitch", value: note.pitch + 1 }));
    const planningMs = performance.now() - planningStart;
    const commitStart = performance.now();
    const report = await lease.commit("commitNotePatchV1", { ...observed.data, path, project: observed.project,
      atomic: true, writes, verify: writes });
    const commitProgramMs = performance.now() - commitStart;
    assert.equal(report.status, "verified", report.error?.code);
    assert.equal(report.verification.length, batch.noteCount);
    assert.ok(report.verification.every(({ value }, index) => value === writes[index].value));
    return { notes: batch.noteCount, readMs, planningMs, commitProgramMs, boundaries: report.boundaries };
  });
  console.log(JSON.stringify({ pitchBatch: { ...summarizeCalls(responses.slice(offset), performance.now() - startedAt), ...pitchBatch } }));
  console.log(JSON.stringify({ cleanup401: await cleanup(batch) }));
}

async function runEvidence(pid, dllSha256, notePatchMode) {
  const responses = [];
  const session = new DirectHostSession({ expectedPid: pid, onResponse: (metrics) => responses.push(metrics) });
  const tools = new DirectHttpTransport();
  let stage = "identity";
  const evalFixed = async (source, args, intent = "read") => {
    await verifyOwnedProcess(pid, tools, intent === "write");
    return tools.callTool("sv_eval", { source: `local ARGS = ${encodeLuaLiteral(args)}\n${source}` },
      performance.now() + TOOL_TIMEOUT_MS, intent);
  };
  try {
    const baseline = await session.withExclusive((lease) => lease.read("hostIdentityV1", {}));
    assert.equal(baseline.data.hostVersion, EXPECTED_LUA_VERSION);
    assert.equal(baseline.project.fileName, "");
    assert.equal(baseline.project.mainGroups.length, 1);
    assert.equal(baseline.project.mainGroups[0].trackIndex, 0);
    stage = "seed";
    const guard = { version: baseline.data.hostVersion, mainUuid: baseline.project.mainGroups[0].uuid };
    if (notePatchMode) {
      console.log(JSON.stringify({ hostVersion: baseline.data.hostVersion, productVersion: EXPECTED_PRODUCT_VERSION,
        dllSha256, programs: ["readNoteEditV1", "commitNotePatchV1"], undoHistoryObservable: false }));
      await runNotePatchEvidence({ guard, evalFixed, session, responses,
        verifyWrite: () => verifyOwnedProcess(pid, tools, true), setStage: (value) => { stage = value; } });
      return;
    }
    const seeded = await evalFixed(SEED, { ...guard, noteCount: FIXTURE_NOTES }, "write");
    assert.equal(seeded.noteCount, FIXTURE_NOTES);
    const fixture = { ...guard, ...seeded };
    stage = "public_reads";
    const dispatch = createDispatch(createDirectServiceContainer(session));
    const measurements = {};
    const measure = async (operation, args) => {
      const offset = responses.length;
      const start = performance.now();
      const envelope = await dispatch(operation, args);
      const wallMs = Number((performance.now() - start).toFixed(3));
      const data = checkedEnvelope(envelope, operation);
      const calls = responses.slice(offset);
      measurements[operation] = {
        httpRequests: calls.length,
        svEval: calls.filter((call) => call.tool === "sv_eval").length,
        requestBytes: calls.reduce((bytes, call) => bytes + call.requestBytes, 0),
        responseBytes: calls.reduce((bytes, call) => bytes + call.responseBytes, 0),
        mcpResultBytes: Buffer.byteLength(JSON.stringify(envelope)), wallMs,
      };
      assert.equal(measurements[operation].httpRequests, 2);
      assert.equal(measurements[operation].svEval, 1);
      return data;
    };
    const snapshot = await measure("snapshot", {
      scope: { kind: "group", trackIndex: 0, groupIndex: 1 }, include: ["notes"], pageSize: 32,
    });
    assert.equal(snapshot.page.total, FIXTURE_NOTES);
    const ranged = await measure("snapshot_range", {
      scope: { kind: "range", from: { bar: 1, beat: 1.5 }, to: { bar: 13, beat: 1 }, trackIndices: [0] },
      include: ["notes", "tempoMap", "meterMap"],
    });
    assert.equal(ranged.tracks[0].groups.find((group) => group.index === 1).capturedNotes, FIXTURE_NOTES);
    console.log(JSON.stringify({ measurements }));
    stage = "read_evidence";
    const readEvidence = await captureReadEvidence(fixture, evalFixed, session);
    const observed = await session.withExclusive((lease) => lease.read("hostIdentityV1", {}));
    assert.deepEqual(observed.project, baseline.project);
    assert.equal(observed.epoch, baseline.epoch);
    console.log(JSON.stringify({ readEvidence: { ...readEvidence, mainGroupWitnessStable: true,
      productVersion: EXPECTED_PRODUCT_VERSION, dllSha256, programs: ["hostIdentityV1", "snapshotV1", "rangeV1", "observeProcessingV1"] } }));
    stage = "undo";
    const undo = [await probeUndoBoundary(1, fixture, evalFixed), await probeUndoBoundary(2, fixture, evalFixed)];
    console.log(JSON.stringify({ undo }));
    stage = "cleanup";
    const cleanup = await evalFixed(CLEANUP, fixture, "write");
    assert.deepEqual(cleanup, { groups: 1, libraryCount: seeded.libraryIndex - 1, mainNoteCount: 0 });
    console.log(JSON.stringify({ cleanup }));
  } catch (error) {
    // 失败后不再向工程写入。专用进程由 launcher 收回。
    console.error(JSON.stringify({ stage, code: error?.code ?? "EVIDENCE_FAILED", failureKind: error?.failure?.kind }));
    process.exitCode = 1;
  } finally {
    tools.close();
    await session.close();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const pid = Number(process.env.SVCOPILOT_OWNED_HOST_PID);
  const dllSha256 = process.env.SVCOPILOT_HOST_DLL_SHA256;
  if (!Number.isSafeInteger(pid) || pid <= 0 || !/^[a-f0-9]{64}$/.test(dllSha256 ?? "")) {
    throw new Error("请通过专用宿主 launcher 运行此探针");
  }
  await runEvidence(pid, dllSha256, process.argv.includes("--note-patch"));
}
