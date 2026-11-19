import assert from "node:assert/strict";
import test from "node:test";
import baseline from "./fixtures/host-migration-baseline.json" with { type: "json" };
import { jsonContentHash } from "../server/dist/contracts/schema-identity.js";
import { COMPACT_MAX_BYTES, ERROR_MAX_BYTES } from "../server/dist/foundation/response-budget.js";
import { MAX_DESCRIBE_BYTES, MAX_DESCRIBE_OPERATIONS } from "../server/dist/mcp/compact-facade.js";
import { createAuditionModel } from "./helpers/audition-host.mjs";
import { createVoiceModel } from "./helpers/voice-profile-host.mjs";
import { createPhraseModel, fullRequest } from "./helpers/phrase-edit-host.mjs";
import { createStructureModel } from "./helpers/note-structure-host.mjs";
import { createBenchHost } from "./helpers/bulk-bench-host.mjs";
import { createStoredRange } from "./helpers/stored-range-fixture.mjs";
import { createSurfacePitchHost, openSurface, QUARTER as Q } from "./helpers/host-baseline-surface.mjs";
import { jsonBytes } from "./helpers/host-request-trace.mjs";
import { MAX_PATCHES } from "../server/dist/domains/notes/note-patch.js";
import { MAX_SNAPSHOT_NOTES } from "../server/dist/context/snapshot.js";
import { MAX_PIPE_FRAME_BYTES } from "../server/dist/host/protocol/pipe-frame.js";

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

// 每个 case 都通过 MCP SDK 和生产 dispatcher。fixture 只替换其下的宿主 I/O。
async function runSurfaceCases(dispatcher, fixtures) {
  for (const [fixtureName, makeHost, scenario] of fixtures) {
    const model = makeHost();
    const surface = await openSurface(model.model ?? model);
    const caseOf = (operation, args = {}, variant = "default") => dispatcher(surface, fixtureName, operation, args, variant);
    try {
      await scenario(caseOf, model, surface);
    } finally {
      await surface.close();
    }
  }
}

const fixtures = [
  ["read-plan", createSurfacePitchHost, async (caseOf, model, surface) => {
    assert.equal((await caseOf("ping")).result, "pong");
    await caseOf("doctor");
    const roots = await caseOf("root");
    assert.equal((await caseOf("call", { handle: roots.project, method: "getNumTracks" })).result, 1);
    assert.equal((await caseOf("index", { field: "QUARTER" })).result, Q);
    assert.equal((await caseOf("free", { handle: roots.project })).result, true);
    await caseOf("search_api", { query: "getPitch", limit: 4 });
    await caseOf("describe_api", { class: "Note", method: "getPitch" });
    await caseOf("sv_describe", { operations: ["patch_notes"] });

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
    await caseOf("wait_processing", { group: model.handles.group, kind: "phonemes", expectedNotes: 3 }, "raw-group");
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
    const stored = surface.container.snapshotService.store.get(contextId);
    const harmony = createStoredRange(surface.container.snapshotService.store, {
      uuid: "harmony-source", quarterBlick: Q, noteFingerprints: stored.context.occurrences[0].noteFingerprints,
    });
    harmony.context.occurrences.push({
      occurrence: 1, trackIndex: 1, groupIndex: 0, targetGroupUuid: "harmony-target",
      timeOffsetBlick: 0, pitchOffsetSemitone: 0, sharedTargetOccurrences: [1], noteFingerprints: [],
    });
    await caseOf("generate_harmony", {
      contextId: harmony.contextId, targetOccurrence: 1, harmony: { interval: "third_below", key: { tonic: "C", mode: "major" } },
    });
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
    await caseOf("restore", { recovery });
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

test("public tool discovery, operation schemas and budgets match the baseline", async () => {
  const surface = await openSurface(createSurfacePitchHost());
  try {
    const { tools } = await surface.client.listTools();
    const names = tools.map((tool) => tool.name);
    const resource = async (name) => JSON.parse((await surface.client.readResource({ uri: `svcopilot://${name}` })).contents[0].text);
    const catalog = await resource("operations");
    const operations = catalog.facades.flatMap(({ facade, operations }) => operations.map(({ operation, schemaHash }) => [facade, operation, schemaHash]));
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
    const budgets = {
      ...limits, artifacts: artifactLimits,
      artifactPage: interfaces.artifact.pageBytes,
      artifactRead: interfaces.artifact.directReadMaxBytes,
      compact: COMPACT_MAX_BYTES, error: ERROR_MAX_BYTES,
      describeBytes: MAX_DESCRIBE_BYTES, describeBatch: MAX_DESCRIBE_OPERATIONS,
    };
    assert.deepEqual({
      names, budgets,
      toolSchemasHash: jsonContentHash(tools.map(({ name, inputSchema }) => [name, inputSchema])),
      operationsHash: jsonContentHash(operations),
    }, baseline.contract);
    const covered = new Set(Object.keys(baseline.cases).map((key) => key.split("/")[1]));
    assert.deepEqual(covered, new Set([...operations.map(([, operation]) => operation), "sv_describe"]));
    assert.equal(surface.requests.length, 0);
  } finally {
    await surface.close();
  }
});

test("all public operations run through the baseline fixtures", async () => {
  const visited = new Set();
  await runSurfaceCases(async (surface, fixture, operation, args, variant) => {
    const key = `${fixture}/${operation}/${variant}`;
    const expected = baseline.cases[key];
    assert.ok(expected && !visited.has(key), key);
    visited.add(key);
    const start = surface.requests.length;
    const response = await surface.callTool(operation, args);
    const result = response.structuredContent;
    const trace = surface.requests.slice(start);
    const sum = (prop) => trace.reduce((bytes, entry) => bytes + entry[prop], 0);
    const lease = result.diagnostics?.hostCalls?.total;
    assert.deepEqual({
      result: [result.status ?? null, result.effects ?? null, result.error?.code ?? null, response.isError === true],
      host: [trace.length, sum("requestBytes"), sum("responseBytes")],
      traceHash: trace.length ? jsonContentHash(trace.map(({ op, method, category, failed }) => [op, method ?? null, category, failed])) : null,
      ...(lease === undefined ? {} : { lease }),
    }, expected, key);
    if (lease !== undefined) {
      const { byMethod } = result.diagnostics.hostCalls;
      const identities = trace.filter((entry) => entry.method === "getHostInfo").length;
      assert.equal(trace.length, lease + identities, key);
      assert.equal(byMethod.$roots?.count, identities, key);
      assert.equal(byMethod.$free?.count, trace.filter((entry) => entry.op === "free").length, key);
    }
    for (const entry of trace) {
      assert.ok(Math.max(entry.requestBytes, entry.responseBytes) <= MAX_PIPE_FRAME_BYTES, key);
    }
    const budget = response.isError ? ERROR_MAX_BYTES : COMPACT_MAX_BYTES;
    assert.ok(jsonBytes(response) <= budget, key);
    return { ...result, ...result.data };
  }, fixtures);
  assert.deepEqual(visited, new Set(Object.keys(baseline.cases)));
});
