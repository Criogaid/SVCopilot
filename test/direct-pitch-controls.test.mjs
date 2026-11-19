import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { planReference } from "../server/dist/artifacts/artifact-store.js";
import { buildPlanArtifact } from "../server/dist/execution/plan-reference.js";
import { DirectHostSession } from "../server/dist/host/direct/direct-session.js";
import { encodeLuaLiteral } from "../server/dist/host/direct/lua-literal.js";
import { registerMcpDispatch } from "../server/dist/mcp/dispatch.js";
import { createDirectServiceContainer } from "../server/dist/mcp/service-container.js";
import { listenFakeDirectHost } from "./helpers/fake-direct-host.mjs";
import { openSurface, QUARTER } from "./helpers/host-baseline-surface.mjs";
import { createPitchHostModel } from "./helpers/pitch-host.mjs";

const luaBin = process.env.LUA_BIN ? resolve(process.env.LUA_BIN)
  : fileURLToPath(new URL("../../scripts/SynthVCopilotResearch/unsafe-experiment/lua.exe", import.meta.url));
const harness = fileURLToPath(new URL("./direct-lua-harness.lua", import.meta.url));
const fixture = readFileSync(new URL("./direct-pitch-fixture.lua", import.meta.url), "utf8").replaceAll("\r\n", "\n");
const Q = QUARTER;
const snapshot = {
  scope: { kind: "range", from: { bar: 1 }, to: { bar: 2 } },
  include: ["notes", "pitchControls", "computedPitch"],
  computedPitchSampling: { startBlick: Q / 4, intervalBlick: Q / 32, frames: 16 },
};
const add = { op: "add", control: { kind: "point", positionBlick: Q / 8, pitchSemitone: 63 } };
const point = (pitch) => ({ kind: "point", position: Q / 8, pitch, scriptData: {} });
const curve = {
  kind: "curve", position: Q / 2, pitch: 64,
  points: [[0, 0.1], [Q / 8, 0.2]], scriptData: { external: { flags: ["a", "b"], label: "合成" } },
};
const initial = [point(60), point(62), curve];
const now = () => 1_800_000_000_000;
const toolResult = (value, executed = true) => ({ content: [{ type: "text", text: JSON.stringify(value) }], isError: false,
  _meta: { "sv-mcp/luaExecuted": executed } });
const callData = ({ structuredContent }) => JSON.parse(JSON.stringify(structuredContent));

function planTarget(op, control) {
  return { op, controlId: control.controlId, expectedFingerprint: control.fingerprint };
}

async function setup(t, controls = initial) {
  const state = { controls: structuredClone(controls), quarter: Q, offset: Q / 4, uuid: "uuid-group-1",
    notePitch: 60, fileName: "", fault: "", sampleShift: 0, shared: false, pending: false };
  const evals = [];
  const errors = [];
  const faults = {};
  const fake = await listenFakeDirectHost(({ json: { method, params } }) => {
    if (method === "initialize") return { result: { protocolVersion: "2025-06-18", capabilities: { tools: {} }, serverInfo: { name: "sv-mcp" } } };
    if (method === "tools/list") return { result: { tools: ["sv_host_info", "sv_eval"].map((name) => ({ name })) } };
    if (params.name === "sv_host_info") return { result: toolResult({ pid: 123, imageBase: "0x1000", productVersion: "2.3.0.0" }, false) };
    const { source } = params.arguments;
    const program = source.includes('program = "commitPitchControlsV1"') ? "commit"
      : source.includes('readResult("readPitchControlsV1"') ? "capture"
      : source.includes('readResult("observeProcessingV1"') ? "processing" : "snapshot";
    if (program === "processing" && faults.processingError) {
      evals.push({ program, mutations: 0, boundaries: 0 });
      return { result: { ...toolResult("processing failed"), isError: true } };
    }
    if (program === "commit") {
      faults.beforeCommit?.(state);
      if (faults.skipCommit) {
        evals.push({ program, mutations: 0, boundaries: 0 });
        return faults.response;
      }
    }
    try {
      const fixtureInput = "local state = " + encodeLuaLiteral({ ...state, fault: program === "commit" ? state.fault : "" }) + "\n" + fixture;
      const run = spawnSync(luaBin, [harness], {
        input: Buffer.from(Buffer.byteLength(source) + "\n" + source + fixtureInput),
        encoding: "utf8", windowsHide: true, timeout: 5000,
      });
      assert.ifError(run.error);
      assert.equal(run.status, 0, run.stderr);
      const observed = JSON.parse(run.stdout);
      evals.push({ program, mutations: observed.mutations, boundaries: observed.boundaries });
      if (program === "commit") {
        state.controls = observed.controls.map((row) => {
          const { points, ...rest } = row;
          return { ...rest, ...(row.kind === "curve" ? { points } : {}),
            scriptData: Object.fromEntries(Object.entries(row.scriptData)) };
        });
        faults.mangle?.(observed.result.data);
      }
      return { result: toolResult(observed.result), ...(program === "commit" ? faults.response : {}) };
    } catch (error) {
      errors.push(error);
      return { result: { ...toolResult(String(error)), isError: true } };
    }
  });
  const session = new DirectHostSession({ testEndpoint: fake.endpoint });
  const container = createDirectServiceContainer(session, { now });
  const { pitchControlPatchService } = container;
  pitchControlPatchService.newControlId = () => "pc_deterministic";
  t.after(async () => {
    await session.close();
    await fake.close();
    assert.deepEqual(errors, []);
  });
  let dispatch;
  registerMcpDispatch({ setRequestHandler: (_schema, handler) => { dispatch = handler; } }, container, () => ({}));
  const direct = (operation, args) => dispatch({ params: {
    name: operation === "snapshot_range" ? "sv_read" : "sv_edit", arguments: { operation, arguments: args },
  } }).then(callData);
  const context = async () => {
    const result = await direct("snapshot_range", snapshot);
    assert.equal(result.status, "succeeded", JSON.stringify(result));
    return result.data;
  };
  const patch = (contextId, operations, args = {}) => direct("patch_pitch_controls", {
    contextId, occurrence: 0, action: "commit", operations, ...args,
  });
  const openPipe = async () => {
    const model = createPitchHostModel({ controls, timeOffsetBlick: state.offset, pitchOffsetSemitone: 2,
      notes: [{ onset: 0, duration: Q, pitch: 60, lyrics: "a" }] });
    const surface = await openSurface(model);
    surface.container.pitchControlPatchService.newControlId = () => "pc_deterministic";
    t.after(() => surface.close());
    return { model, call: (operation, args) => surface.callTool(operation, args).then(callData) };
  };
  return { state, faults, evals, requests: fake.requests, direct, patch, context, openPipe, container, session };
}

function stable(result) {
  return JSON.parse(JSON.stringify(result, (key, value) => ["contextId", "timings", "elapsedMs"].includes(key) ? undefined : value));
}

test("public patch parity binds equal anchors across an earlier reorder and deletion", async (t) => {
  const f = await setup(t);
  const direct = await f.context();
  const pipe = await f.openPipe();
  const pipeSnapshot = await pipe.call("snapshot_range", snapshot);
  assert.equal(pipeSnapshot.status, "succeeded", JSON.stringify(pipeSnapshot));
  assert.deepEqual(direct.pitchControls, pipeSnapshot.data.pitchControls);
  const [first, , moving] = direct.pitchControls;
  const operations = [
    { ...planTarget("update", moving), set: { anchorPositionBlick: Q / 16, anchorPitchSemitone: 65 } },
    planTarget("delete", first),
    add,
  ];
  for (const action of ["dry_run", "commit"]) {
    const start = f.requests.length;
    const actual = await f.patch(direct.contextId, operations, { action });
    const expected = await pipe.call("patch_pitch_controls", {
      contextId: pipeSnapshot.data.contextId, occurrence: 0, operations, action,
    });
    assert.equal(actual.status, action === "commit" ? "succeeded" : action, JSON.stringify(actual));
    assert.deepEqual(stable(actual), stable(expected));
    assert.equal(f.requests.length - start, action === "dry_run" ? 2 : 3);
  }
  assert.deepEqual(f.state.controls.map(({ pitch }) => pitch), [65, 62, 63]);
  assert.deepEqual(f.state.controls[0].scriptData, curve.scriptData);
  assert.deepEqual(f.evals.filter(({ program }) => program !== "snapshot"), [
    { program: "capture", mutations: 0, boundaries: 0 },
    { program: "capture", mutations: 0, boundaries: 0 },
    { program: "commit", mutations: 4, boundaries: 2 },
  ]);
});

test("pitch preflight rejects whole-group fingerprint, shared target, or commit-time drift without Undo", async (t) => {
  const f = await setup(t);
  const context = await f.context();
  const base = context.tracks[0].groups[0].pitchControlGroupFingerprint;
  assert.ok(base);
  f.state.controls[1].pitch = 65;
  const stale = await f.patch(context.contextId, [add], { target: { expectedPitchControlFingerprint: base } });
  assert.equal(stale.status, "conflict");
  assert.equal(stale.effects, "none");
  f.state.controls[1].pitch = 62;
  f.state.shared = true;
  const shared = await f.patch(context.contextId, [add]);
  assert.equal(shared.error.code, "SHARED_TARGET_REQUIRES_CONFIRMATION");
  f.state.shared = false;
  f.faults.beforeCommit = (state) => { state.controls[2].scriptData.external.flags[0] = "changed"; };
  const changed = await f.patch(context.contextId, [add]);
  assert.equal(changed.error.code, "STALE_CONTEXT");
  assert.equal(changed.effects, "none");
  assert.deepEqual(f.evals.filter(({ program }) => program === "commit"), [{ program: "commit", mutations: 0, boundaries: 0 }]);
});

test("empty pitch updates use one capture and retain the Context", async (t) => {
  const f = await setup(t);
  const context = await f.context();
  const start = f.evals.length;
  const result = await f.patch(context.contextId, [{ ...planTarget("update", context.pitchControls[0]), set: { pitchSemitone: 60 } }]);
  assert.equal(result.status, "no_change");
  assert.deepEqual(f.evals.slice(start), [{ program: "capture", mutations: 0, boundaries: 0 }]);
  assert.ok(f.container.snapshotService.getContext(context.contextId, f.session.getStatus().epoch));
});

for (const fault of ["remove-threw", "add-threw"]) {
  test(`rollback restores clone and external scriptData after ${fault}`, async (t) => {
    const f = await setup(t);
    const context = await f.context();
    f.state.fault = fault;
    const result = await f.patch(context.contextId, [planTarget("delete", context.pitchControls[2]), add]);
    assert.equal(result.status, "rolled_back", JSON.stringify(result));
    assert.equal(result.rollback.verified, true);
    assert.deepEqual(f.state.controls, initial);
    assert.equal(f.evals.at(-1).boundaries, 2);
  });
}

for (const [fault, status, restoredPitch] of [
  ["update-threw", "rolled_back", 60], ["restore-ignored", "rollback_failed", 66], ["verify-mismatch", "rolled_back", 60],
]) {
  test(`direct update reports ${status} for ${fault}`, async (t) => {
    const f = await setup(t);
    const context = await f.context();
    f.state.fault = fault;
    const result = await f.patch(context.contextId, [{ ...planTarget("update", context.pitchControls[0]), set: { pitchSemitone: 66 } }]);
    assert.equal(result.status, status, JSON.stringify(result));
    assert.equal(result.rollback.verified, status === "rolled_back");
    assert.equal(f.state.controls[0].pitch, restoredPitch);
  });
}

for (const loss of ["before setter", "after commit", "contradictory report"]) {
  test(`uncertain pitch commit ${loss} invalidates Contexts without replay`, async (t) => {
    const f = await setup(t);
    const context = await f.context();
    const related = await f.context();
    const { artifactStore, serverSessionId, snapshotService } = f.container;
    const epoch = f.session.getStatus().epoch;
    const stored = snapshotService.getContext(context.contextId, epoch);
    const occurrence = stored.context.occurrences[0];
    const plan = buildPlanArtifact({
      targetTool: "sv_patch_pitch_controls",
      mutationRequest: { contextId: context.contextId, occurrence: 0, operations: [add] },
      targetGroupUuid: occurrence.targetGroupUuid, occurrence: 0, capsule: { stored, occurrence },
    });
    const planRef = planReference(artifactStore.seal({ ...plan, sessionId: serverSessionId, schemaVersion: "1" }));
    const apply = (action) => f.direct("patch_pitch_controls", { action, planRef });
    const preview = await apply("dry_run");
    assert.equal(preview.status, "dry_run", JSON.stringify(preview));
    const start = f.requests.length;
    if (loss === "before setter") {
      f.faults.skipCommit = true;
      f.faults.response = { drop: true };
    } else if (loss === "after commit") {
      f.faults.response = { truncate: true };
    } else {
      f.faults.mangle = (data) => { data.verification.controls[data.verification.indices[0] - 1].pitchSemitone = 79; };
    }
    const result = await apply("commit");
    assert.equal(result.status, "outcome_unknown", JSON.stringify(result));
    assert.equal(result.effects, "unknown");
    assert.equal(result.rollback?.attempted ?? false, false);
    assert.equal(f.evals.filter(({ program }) => program === "commit").length, 1);
    for (const id of [context.contextId, related.contextId]) {
      assert.throws(() => snapshotService.getContext(id, epoch));
    }
    assert.equal(f.session.getStatus().state, "detached");
    assert.equal(artifactStore.planLedger.get(planRef).state, "uncertain");
    assert.equal((await apply("commit")).error.code, "PLAN_ALREADY_EXECUTED");
    assert.equal(f.requests.length - start, 3);
    assert.equal(f.evals.filter(({ program }) => program === "commit").length, 1);
  });
}

for (const [source, action, expectedEvals] of [
  ["snapshot", "dry_run", []], ["snapshot", "commit", ["capture", "commit"]],
  ["live", "dry_run", ["capture"]], ["live", "commit", ["capture", "commit"]],
]) {
  test(`public bake parity for ${source} ${action} at a transposed occurrence`, async (t) => {
    const f = await setup(t, []);
    const direct = await f.context();
    const pipe = await f.openPipe();
    const pipeSnapshot = await pipe.call("snapshot_range", snapshot);
    assert.equal(pipeSnapshot.status, "succeeded", JSON.stringify(pipeSnapshot));
    const start = f.evals.length;
    const requests = f.requests.length;
    const args = { action, occurrence: 0, ...(source === "live" ? { sampling: snapshot.computedPitchSampling } : {}) };
    const result = await f.direct("bake_computed_pitch", { ...args, contextId: direct.contextId });
    const old = await pipe.call("bake_computed_pitch", { ...args, contextId: pipeSnapshot.data.contextId });
    assert.equal(result.status, action === "commit" ? "succeeded" : action, JSON.stringify(result));
    assert.deepEqual(stable(result), stable(old));
    assert.deepEqual(f.evals.slice(start).map(({ program }) => program), expectedEvals);
    assert.equal(f.requests.length - requests, expectedEvals.length ? 1 + expectedEvals.length : 0);
    assert.equal(f.state.controls.length, action === "commit" ? 1 : 0);
  });
}

test("live bake rejects sample drift before Undo and leaves controls unchanged", async (t) => {
  const f = await setup(t, []);
  const context = await f.context();
  f.faults.beforeCommit = (state) => { state.sampleShift = 1; };
  const result = await f.direct("bake_computed_pitch", {
    action: "commit", contextId: context.contextId, occurrence: 0, sampling: snapshot.computedPitchSampling,
  });
  assert.equal(result.error.code, "STALE_CONTEXT");
  assert.equal(result.effects, "none");
  assert.deepEqual(f.evals.at(-1), { program: "commit", mutations: 0, boundaries: 0 });
});

test("pitch commit rechecks note anchors after capture", async (t) => {
  const f = await setup(t);
  const context = await f.context();
  const target = { expectedNotes: [{
    indexInGroup: 0, onsetBlick: 0, durationBlick: Q, pitch: 60, lyrics: "a",
    phonemesOverride: "", languageOverride: "", detuneCents: 0,
  }] };
  f.faults.beforeCommit = (state) => { state.notePitch = 61; };
  const result = await f.patch(context.contextId, [add], { target });
  assert.equal(result.error.code, "STALE_CONTEXT");
  assert.equal(result.effects, "none");
  assert.deepEqual(f.evals.at(-1), { program: "commit", mutations: 0, boundaries: 0 });
});

test("all-missing live samples gate bake before any mutation", async (t) => {
  const f = await setup(t, []);
  const context = await f.context();
  f.state.pending = true;
  const start = f.evals.length;
  const result = await f.direct("bake_computed_pitch", {
    action: "commit", contextId: context.contextId, occurrence: 0, sampling: snapshot.computedPitchSampling,
  });
  assert.equal(result.error.code, "INSUFFICIENT_COMPUTED_PITCH");
  assert.deepEqual(f.evals.slice(start), [{ program: "capture", mutations: 0, boundaries: 0 }]);
});

test("verified direct pitch writes remain successful when processing throws", async (t) => {
  const f = await setup(t, []);
  const context = await f.context();
  f.faults.processingError = true;
  const result = await f.patch(context.contextId, [add], { waitFor: "computedPitch" });
  assert.equal(result.status, "succeeded");
  assert.equal(result.effects, "verified");
  assert.equal(result.processing.status, "observation_failed");
  assert.equal(f.state.controls.length, 1);
  assert.deepEqual(f.evals.slice(-2).map(({ program }) => program), ["commit", "processing"]);
});
