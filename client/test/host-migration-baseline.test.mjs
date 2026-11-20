import assert from "node:assert/strict";
import test from "node:test";
import baseline from "./fixtures/host-migration-baseline.json" with { type: "json" };
import { jsonContentHash } from "../dist/contracts/schema-identity.js";
import { COMPACT_MAX_BYTES, ERROR_MAX_BYTES } from "../dist/foundation/response-budget.js";
import { MAX_DESCRIBE_BYTES, MAX_DESCRIBE_OPERATIONS } from "../dist/mcp/compact-facade.js";
import { createAuditionModel } from "./helpers/audition-host.mjs";
import { createVoiceModel } from "./helpers/voice-profile-host.mjs";
import { createPhraseModel, fullRequest } from "./helpers/phrase-edit-host.mjs";
import { createStructureModel } from "./helpers/note-structure-host.mjs";
import { createBenchHost } from "./helpers/bulk-bench-host.mjs";
import { createStoredRange } from "./helpers/stored-range-fixture.mjs";
import { createSurfacePitchHost, openDirectSurface, openSurface, QUARTER as Q } from "./helpers/host-baseline-surface.mjs";
import { listenFakeDirectHost } from "./helpers/fake-direct-host.mjs";
import { MAX_PATCHES } from "../dist/domains/notes/note-patch.js";
import { MAX_SNAPSHOT_NOTES } from "../dist/context/snapshot.js";
import { DirectHostSession } from "../dist/host/direct/direct-session.js";
import { DIRECT_MAX_FRAME_BYTES } from "../dist/host/direct/transport-http.js";

const jsonBytes = (value) => Buffer.byteLength(JSON.stringify(value), "utf8");
const retiredCases = new Set([
  ...["root", "call", "index", "free"].map((operation) => `read-plan/${operation}/default`),
  "read-plan/wait_processing/raw-group",
]);
const retainedCases = Object.keys(baseline.cases).filter((key) => !retiredCases.has(key));
const directCases = ["ping", "doctor", "search_api", "describe_api", "sv_describe", "generate_harmony"]
  .map((operation) => `read-plan/${operation}/default`);

const rangeArgs = {
  scope: { kind: "range", from: { bar: 1 }, to: { bar: 3 } },
  include: ["notes", "attributes", "computedPitch", "automation", "pitchControls"],
  automationParameters: ["pitchDelta"],
  computedPitchSampling: { frames: 96 },
};

async function rangeContext(caseOf, variant = "default") {
  const result = await caseOf("snapshot_range", rangeArgs, variant);
  assert.ok(result.contextId);
  return result.contextId;
}

function benchContext(surface, model) {
  return createStoredRange(surface.container.snapshotService.store, {
    uuid: "bench-group", quarterBlick: Q,
    noteFingerprints: model.notes.map((note) => ({
      indexInGroup: note.index, onsetBlick: note.onset, durationBlick: note.duration,
      pitch: note.pitch, lyrics: note.lyrics, phonemesOverride: note.phonemes,
      languageOverride: note.language, detuneCents: note.detune,
    })),
  }).contextId;
}

function resolvePlan(surface, result) {
  const planRef = result.data?.apply?.arguments?.planRef;
  assert.ok(planRef);
  const { artifactStore, serverSessionId } = surface.container;
  return artifactStore.resolve({ artifactId: planRef, expectedKind: "plan", sessionId: serverSessionId }).payload;
}

function baselineCaller(surface, visited, fixture) {
  return async (operation, args = {}, variant = "default") => {
    const key = `${fixture}/${operation}/${variant}`;
    const expected = baseline.cases[key]?.result;
    assert.ok(expected && !visited.has(key), key);
    visited.add(key);
    const response = await surface.callTool(operation, args);
    const result = response.structuredContent;
    assert.deepEqual(
      [result.status ?? null, result.effects ?? null, result.error?.code ?? null, response.isError === true],
      expected,
      `${key}: ${JSON.stringify(result.error ?? {})}`,
    );
    assert.ok(jsonBytes(response) <= (response.isError ? ERROR_MAX_BYTES : COMPACT_MAX_BYTES), key);
    return { ...result, ...result.data };
  };
}

const fixtures = [
  ["read-plan", createSurfacePitchHost, async (caseOf, _model, surface) => {
    await caseOf("snapshot", { scope: { kind: "selection" }, include: ["notes", "voiceParameters", "processing"] }, "selection");
    const group = await caseOf("snapshot", {
      scope: { kind: "group", trackIndex: 0, groupIndex: 0 }, include: ["notes"], pageSize: 1,
    }, "group-first");
    assert.ok(group.page.nextCursor);
    await caseOf("snapshot", { cursor: group.page.nextCursor }, "group-next");
    const project = await caseOf("snapshot", { scope: { kind: "project" }, include: ["notes"], pageSize: 1 }, "project-first");
    assert.ok(project.page.nextCursor);
    await caseOf("snapshot", { cursor: project.page.nextCursor }, "project-next");
    const page = await caseOf("snapshot_range", { ...rangeArgs, budgets: { notes: 1 } }, "first-page");
    assert.ok(page.page.nextCursor);
    await caseOf("snapshot_range", { cursor: page.page.nextCursor }, "next-page");
    const unchanged = await caseOf("snapshot_range", { ...rangeArgs, budgets: { notes: 1 }, sinceToken: page.snapshotToken }, "since-token");
    assert.equal(unchanged.snapshotToken, page.snapshotToken);
    const contextId = await rangeContext(caseOf);
    const target = { contextId, occurrence: 0 };
    const wait = await caseOf("wait_processing", { ...target, kind: "phonemes", stablePolls: 2, pollIntervalMs: 20 });
    assert.equal(wait.attempts, 2);
    const range = { fromBlick: 0, toBlick: 2 * Q };
    await caseOf("get_parameter_curve", { target, parameter: "pitchDelta", range });

    await caseOf("compare_computed_pitch", { mode: "compare_to_target", ...target });
    await caseOf("analyze_pitch_techniques", target);
    await caseOf("analyze_phrase", target);
    await caseOf("analyze_vocal_context", target);
    await caseOf("style_profile", { targets: [target] });
    await caseOf("check_prosody", target);
    await caseOf("plan_expression", { ...target, gestures: [{ type: "hairpin", from: 0, to: 2, amounts: { breathiness: 0.1 } }] });
    const lyricPlan = await caseOf("align_lyrics", { ...target, lyrics: "ひかり", language: "japanese" });
    await caseOf("quantize_notes", { ...target, grid: { division: "1/16" } });
    const gesture = await caseOf("plan_pitch_gesture", {
      ...target, retainCorrectionTarget: true, gestures: [{ type: "transition", from: 0, to: 1, width: { seconds: 0.2 }, curve: { family: "linear" } }],
    });
    const sourcePlanRef = gesture.apply.arguments.planRef;
    await caseOf("plan_pitch_correction", { sourcePlanRef, observedContextId: contextId }, "uncommitted");
    for (const action of ["dry_run", "commit"]) {
      await caseOf("patch_parameter_curves", {
        planRef: sourcePlanRef, action, confirmations: { allowSharedTargetMutation: true },
      }, `gesture-plan-${action}`);
    }
    const observedContextId = await rangeContext(caseOf, "after-gesture");
    await caseOf("plan_pitch_correction", { sourcePlanRef, observedContextId });
    await caseOf("plan_pitch_correction", { sourcePlanRef, observedContextId, evidence: { minimumCoverage: 0.01, minimumRunFrames: 1 } }, "relaxed-coverage");
    const { artifactStore, serverSessionId: sessionId } = surface.container;
    const artifact = artifactStore.seal({ kind: "detail", sessionId, payload: { values: "音".repeat(7000) } });
    const first = await caseOf("read", { artifactId: artifact.id });
    assert.ok(first.data.nextOffset);
    await caseOf("read", { artifactId: artifact.id, offset: first.data.nextOffset }, "next-page");
    assert.equal((await caseOf("release", { artifactId: artifact.id })).released, true);
    assert.equal((await caseOf("release", { artifactId: artifact.id }, "already-released")).released, false);
    for (const [variant, plan] of [["align_lyrics", lyricPlan], ["plan_pitch_gesture", gesture]]) {
      const payload = resolvePlan(surface, plan);
      assert.deepEqual([jsonBytes(payload), jsonBytes(payload.mutationRequest)], baseline.sealedPlans[variant], variant);
    }
  }],
  ["curves-selection-bake", createSurfacePitchHost, async (caseOf, model) => {
    await caseOf("set_selection", { operation: "select", indexInGroup: [0, 2] });
    await caseOf("set_selection", { operation: "clear" }, "clear");
    const target = { trackIndex: 0, groupIndex: 0, allowSharedTargetMutation: true };
    const curves = [{ parameter: "pitchDelta", mode: "replace", range: { fromBlick: 0, toBlick: Q }, points: [{ blick: 0, value: 1 }, { blick: Q / 2, value: 2 }] }];
    for (const action of ["dry_run", "commit"]) {
      await caseOf("patch_parameter_curves", { target, curves, action }, action);
    }
    const controlContextId = await rangeContext(caseOf, "before-controls");
    const operations = [{ op: "add", control: { kind: "point", positionBlick: 3 * Q, pitchSemitone: 65 } }];
    for (const action of ["dry_run", "commit"]) {
      await caseOf("patch_pitch_controls", { contextId: controlContextId, occurrence: 0, target: { allowSharedTargetMutation: true }, operations, action }, action);
    }
    const bakeArgs = { contextId: await rangeContext(caseOf, "before-bake"), occurrence: 0, allowSharedTargetMutation: true };
    await caseOf("bake_computed_pitch", { ...bakeArgs, action: "dry_run" }, "stored");
    const sampling = { startBlick: 0, intervalBlick: Q / 16, frames: 48 };
    await caseOf("bake_computed_pitch", { ...bakeArgs, sampling, action: "dry_run" }, "live");
    await caseOf("bake_computed_pitch", { ...bakeArgs, sampling, action: "commit" }, "commit");
  }],
  ["structure", createStructureModel, async (caseOf, model) => {
    const snapshot = () => caseOf("snapshot", { scope: { kind: "group", trackIndex: 0, groupIndex: 0 } }, "structure-context");
    const contextId = (await snapshot()).contextId;
    const operations = [{ op: "insert", note: { onsetBlick: 3 * 705600, durationBlick: 705600, pitch: 65, lyrics: "e" } }];
    for (const action of ["dry_run", "commit"]) {
      await caseOf("restructure_notes", { contextId, operations, action, waitFor: "none" }, action);
    }
    assert.deepEqual(model.groupLyrics(), ["a", "i", "u", "e"]);
  }],
  ["phrase", createPhraseModel, async (caseOf, fixture, surface) => {
    const { model } = fixture;
    const source = fixture.snapshotService.store.get(fixture.contextId);
    const { contextId } = surface.container.snapshotService.store.create({ epoch: 1, context: source.context });
    await caseOf("edit_phrase", fullRequest(contextId, { action: "dry_run" }), "numeric-vocal-mode");
    for (const action of ["dry_run", "commit"]) {
      await caseOf("edit_phrase", fullRequest(contextId, { action, voicePatch: { paramTension: 0.4 } }), action);
    }
    const target = model.states.get(model.currentTarget.__handle__);
    assert.equal(model.states.get(target.notes[0].__handle__).data.lyrics, "where");
  }],
  ["voice", createVoiceModel, async (caseOf, model) => {
    await caseOf("get_voice_profile", { trackIndex: 0 });
    await caseOf("clone_track", { templateTrackIndex: 0, name: "Harmony" });
    assert.equal(model.tracks.length, 2);
  }],
  ["audition", createAuditionModel, async (caseOf, model) => {
    const start = await caseOf("start", { fromBlick: 705600, toBlick: 3 * 705600, soloTrackIndices: [0, 1], loop: true });
    const { auditionId, recovery } = start.data;
    await caseOf("get", { auditionId });
    await caseOf("stop", { auditionId });
    await caseOf("get", { auditionId }, "stopped");
    await caseOf("stop", { auditionId }, "stopped");
    // 参考模型的 start 不运行直连项目采集，这里提供公开恢复契约要求的见证。
    const project = { fileName: "audition-fixture.svp", mainGroups: [] };
    model.playhead = 0;
    await caseOf("restore", { recovery: { ...recovery, project } });
    assert.equal(model.playhead, recovery.savedPlayheadSeconds);
    assert.equal(model.status, "stopped");
    assert.deepEqual(model.solo, [false, true, false]);
  }],
  ...[false, true].map((bulk) => [bulk ? "bulk" : "legacy", () => createBenchHost({ bulk }), async (caseOf, model, surface) => {
    const contextId = benchContext(surface, model);
    const waitFor = "none";
    const patches = [0, 62, 124, 186, 248, 310, 372].map((note) => ({ note, set: { lyrics: `b${note}` } }));
    const request = { contextId, occurrence: 0, patches, waitFor, diagnostics: true };
    const preview = await caseOf("patch_notes", { ...request, action: "dry_run" }, "373-C");
    assert.equal(preview.plannedChangedNotes, 7);
    assert.equal(model.counters.setterCalls, 0);
    assert.equal(model.counters.undoRecords, 0);
    if (!bulk) return;
    const call = model.host.call;
    let setterAttempts = 0;
    model.host.call = async (args) => {
      if (args.method === "setLyrics" && ++setterAttempts === 2) {
        throw new Error("injected second setter rejection");
      }
      return call(args);
    };
    await caseOf("patch_notes", { ...request, action: "commit" }, "setter-failure");
    assert.equal(model.notes[0].lyrics, "s0");
    await caseOf("patch_notes", { ...request, contextId: benchContext(surface, model), action: "commit" }, "commit");
    assert.equal(model.notes[372].lyrics, "b372");
    model.host.call = async (args) => {
      const result = await call(args);
      if (args.method === "setLyrics") throw new Error("injected setter exception after mutation");
      return result;
    };
    await caseOf("patch_notes", {
      ...request, contextId: benchContext(surface, model), action: "commit", patches: [{ note: 1, set: { lyrics: "applied" } }],
    }, "setter-throws-after-mutation");
    // 当前补偿日志只登记已返回的 setter。这一分支虽报告 rolled_back，失败的 setter 仍可能留下改动。
    assert.equal(model.notes[1].lyrics, "applied");
  }]),
];

fixtures.push(["payload-boundaries", () => createBenchHost({ noteCount: MAX_SNAPSHOT_NOTES, bulk: true }), async (caseOf, model, surface) => {
  const common = { contextId: benchContext(surface, model), occurrence: 0, action: "dry_run", waitFor: "none" };
  const patches = Array.from({ length: MAX_PATCHES }, (_, note) => ({ note, set: { lyrics: `新${note}` } }));
  const lyrics = Array.from({ length: MAX_SNAPSHOT_NOTES }, () => "音".repeat(180));
  for (const [variant, args, count] of [
    ["max-patches", { ...common, patches }, MAX_PATCHES],
    ["max-lyrics", { ...common, lyrics: { lyrics } }, MAX_SNAPSHOT_NOTES],
  ]) {
    const result = await caseOf("patch_notes", args, variant);
    assert.equal(result.status, "dry_run");
    const { artifactStore, serverSessionId: sessionId } = surface.container;
    const artifact = artifactStore.resolve({ artifactId: result.detailRef.artifactId, sessionId, expectedKind: "note-patch-detail" });
    assert.equal(artifact.payload.data.plannedDiff.length, count);
    const publicRequest = { name: "sv_edit", arguments: { operation: "patch_notes", arguments: args } };
    assert.deepEqual([jsonBytes(publicRequest), jsonBytes(artifact.payload.data.plannedDiff)], baseline.payloadSizes[variant], variant);
  }
  await caseOf("patch_notes", { ...common, patches: [...patches, { note: MAX_PATCHES, set: { lyrics: "a" } }] }, "too-many-patches");
  await caseOf("patch_notes", { ...common, lyrics: { lyrics: [...lyrics, "a"] } }, "too-many-lyrics");
}]);

test("direct public discovery preserves operations, schemas and budgets", async (t) => {
  const fake = await listenFakeDirectHost([{ result: {} }]);
  const session = new DirectHostSession({ testEndpoint: fake.endpoint });
  t.after(async () => { await session.close(); await fake.close(); });
  const surface = await openDirectSurface(session);
  t.after(() => surface.close());

  const { tools } = await surface.client.listTools();
  assert.deepEqual(tools.map((tool) => tool.name), [...baseline.contract.names, "edit_selected_pitch"]);
  const resource = async (name) => JSON.parse((await surface.client.readResource({ uri: `svcopilot://${name}` })).contents[0].text);
  const catalog = await resource("operations");
  const operations = catalog.facades.flatMap(({ facade, operations }) => operations.map(({ operation, schemaHash }) => [facade, operation, schemaHash]));
  assert.deepEqual(new Set([...operations.map(([, operation]) => operation), "sv_describe"]),
    new Set(retainedCases.map((key) => key.split("/")[1])));
  assert.equal(new Set(operations.map(([, operation]) => operation)).size, operations.length);
  for (const [facade, operation, expectedHash] of operations) {
    const response = await surface.callTool("sv_describe", { operations: [operation] });
    const [entry] = response.structuredContent.data.operations;
    assert.equal(entry.tool, facade);
    assert.equal(entry.operation, operation);
    assert.equal(entry.schemaHash, expectedHash);
    assert.equal(jsonContentHash(entry.inputSchema), expectedHash);
    assert.ok(jsonBytes(response) <= MAX_DESCRIBE_BYTES, operation);
  }
  const { limits, interfaces } = await resource("capabilities");
  const { activeEntries, activeBytes, ...artifactLimits } = limits.artifacts;
  assert.deepEqual({
    ...limits, artifacts: artifactLimits,
    artifactPage: interfaces.artifact.pageBytes,
    artifactRead: interfaces.artifact.directReadMaxBytes,
    compact: COMPACT_MAX_BYTES, error: ERROR_MAX_BYTES,
    describeBytes: MAX_DESCRIBE_BYTES, describeBatch: MAX_DESCRIBE_OPERATIONS,
  }, { ...baseline.contract.budgets, maxFrameBytes: DIRECT_MAX_FRAME_BYTES });

  const visited = new Set();
  const caseOf = baselineCaller(surface, visited, "read-plan");
  const doctor = await caseOf("doctor");
  assert.equal(doctor.transport.type, "http");
  assert.equal(doctor.host.state, "detached");
  await caseOf("search_api", { query: "getPitch", limit: 4 });
  await caseOf("describe_api", { class: "Note", method: "getPitch" });
  await caseOf("sv_describe", { operations: ["patch_notes"] });

  const { notes } = createSurfacePitchHost();
  const harmony = createStoredRange(surface.container.snapshotService.store, {
    uuid: "harmony-source", quarterBlick: Q,
    noteFingerprints: notes.map(({ state }, indexInGroup) => ({
      indexInGroup, onsetBlick: state.onset, durationBlick: state.duration, pitch: state.pitch, lyrics: state.lyrics,
      phonemesOverride: state.phonemes, languageOverride: state.language, detuneCents: state.detune,
    })),
  });
  harmony.context.occurrences.push({
    occurrence: 1, trackIndex: 1, groupIndex: 0, targetGroupUuid: "harmony-target",
    timeOffsetBlick: 0, pitchOffsetSemitone: 0, sharedTargetOccurrences: [1], noteFingerprints: [],
  });
  const harmonyPlan = await caseOf("generate_harmony", {
    contextId: harmony.contextId, targetOccurrence: 1, harmony: { interval: "third_below", key: { tonic: "C", mode: "major" } },
  });
  const { operations: inserts } = resolvePlan(surface, harmonyPlan).mutationRequest;
  assert.deepEqual(inserts.map(({ op, note }) => [op, note.pitch, note.lyrics]), [
    ["insert", 57, "a"], ["insert", 59, "i"], ["insert", 60, "u"],
  ]);
  assert.equal(fake.requests.length, 0);
  assert.equal((await caseOf("ping")).result, "pong");
  assert.deepEqual(fake.requests.map(({ json }) => json.method), ["ping"]);
  assert.deepEqual(visited, new Set(directCases));

  const rawGroup = await surface.callTool("wait_processing", { group: { __handle__: 1000 }, kind: "phonemes" });
  assert.equal(rawGroup.structuredContent.error.code, "INVALID_ARGUMENTS");
  assert.equal(fake.requests.length, 1);
});

test("musical workflows preserve baseline outcomes through the reference model", async (t) => {
  const visited = new Set();
  for (const [fixtureName, makeHost, scenario] of fixtures) {
    await t.test(fixtureName, async (t) => {
      const model = makeHost();
      const surface = await openSurface(model.model ?? model);
      t.after(() => surface.close());
      await scenario(baselineCaller(surface, visited, fixtureName), model, surface);
    });
  }
  assert.deepEqual(visited, new Set(retainedCases.filter((key) => !directCases.includes(key))));
});
