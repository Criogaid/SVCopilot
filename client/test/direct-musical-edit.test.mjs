import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { ArtifactStore, planReference } from "../dist/artifacts/artifact-store.js";
import { buildPlanArtifact } from "../dist/execution/plan-reference.js";
import { RangeSnapshotService } from "../dist/context/musical-range.js";
import { SnapshotService } from "../dist/context/snapshot.js";
import { NoteStructureService } from "../dist/domains/notes/note-structure.js";
import { PhraseEditService } from "../dist/domains/notes/phrase-edit.js";
import { DirectHostSession } from "../dist/host/direct/direct-session.js";
import { encodeLuaLiteral } from "../dist/host/direct/lua-literal.js";
import { listenFakeDirectHost } from "./helpers/fake-direct-host.mjs";

const Q = 705_600_000;
const lua = process.env.LUA_BIN ?? "lua";
const harness = fileURLToPath(new URL("./direct-lua-harness.lua", import.meta.url));
const fixture = readFileSync(new URL("./direct-musical-edit-fixture.lua", import.meta.url), "utf8");
const note = (onset, pitch, lyrics) => ({ onset, duration: 100, pitch, lyrics, phonemes: lyrics,
  language: "english", detune: 6.5, attributes: { tF0Left: 0.1 }, hidden: `${lyrics}-hidden` });

async function setup(t, { shared = false } = {}) {
  let state = { uuid: "fixture-group", quarter: Q, shared, fault: "", notes: [note(0, 60, "a"), note(100, 62, "b"),
    note(200, 64, "c"), note(300, 65, "d")], points: [[0, 0], [100, 20], [200, 40], [400, -10]],
    voice: { paramToneShift: 0, vocalModeParams: { Soft: 0.2 } }, otherVoice: { paramToneShift: 0.1 } };
  const evals = [];
  const failures = [];
  const toolResult = (data, executed, isError = false) => ({ content: [{ type: "text", text: JSON.stringify(data) }],
    isError, _meta: { "sv-mcp/luaExecuted": executed } });
  const fake = await listenFakeDirectHost(({ json: { method, params } }) => {
    if (method === "initialize") return { result: { protocolVersion: "2025-06-18", capabilities: { tools: {} }, serverInfo: { name: "sv-mcp" } } };
    if (method === "tools/list") return { result: { tools: ["sv_host_info", "sv_eval"].map((name) => ({ name })) } };
    if (params.name === "sv_host_info") return { result: toolResult({ pid: 123, imageBase: "0x1000", productVersion: "2.3.0.0" }, false) };
    try {
      const { source } = params.arguments;
      const fixtureSource = `local state = ${encodeLuaLiteral(state)}\n${fixture}`;
      const run = spawnSync(lua, [harness], { input: Buffer.from(`${Buffer.byteLength(source)}\n${source}${fixtureSource}`),
        encoding: "utf8", windowsHide: true, timeout: 5000 });
      assert.ifError(run.error);
      assert.equal(run.status, 0, run.stderr);
      const output = JSON.parse(run.stdout);
      evals.push(output);
      state = output.state;
      return { result: toolResult(output.result, true) };
    } catch (error) {
      failures.push(error);
      return { result: toolResult(String(error), true, true) };
    }
  });
  const session = new DirectHostSession({ testEndpoint: fake.endpoint });
  const snapshots = new SnapshotService(session);
  const ranges = new RangeSnapshotService(session, { snapshotService: snapshots });
  const artifactStore = new ArtifactStore();
  const sessionId = "musical-fixture";
  const structure = new NoteStructureService(session, snapshots, { artifactStore, sessionId });
  const phrase = new PhraseEditService(session, snapshots);
  t.after(async () => { await session.close(); await fake.close(); assert.deepEqual(failures, []); });
  async function context(kind = "range", to = { bar: 2, beat: 1 }) {
    const scope = kind === "range" ? { kind, from: { bar: 1, beat: 1 }, to } : { kind, trackIndex: 0, groupIndex: 0 };
    const result = await (kind === "range" ? ranges : snapshots).snapshot({ scope, include: ["notes"] });
    assert.equal(result.status, "succeeded", JSON.stringify(result));
    assert.equal(typeof result.contextId, "string");
    return result.contextId;
  }
  return { context, snapshots, artifactStore, sessionId, structure, phrase, evals,
    state: () => state, fault: (value) => { state.fault = value; } };
}

const structureOps = [
  { op: "split", noteIndex: 2, atBlick: 240, secondLyrics: "tail" },
  { op: "merge", notes: [1, 0], lyricsJoin: "concat" },
  { op: "delete", noteIndex: 3, expected: { pitch: 65 } },
  { op: "insert", note: { onsetBlick: 450, durationBlick: 50, pitch: 68 } },
];

test("Direct note structure plans and applies split, merge, delete and insert against one snapshot", async (t) => {
  const f = await setup(t);
  const contextId = await f.context("group");
  const initial = f.state().notes;
  const request = { contextId, operations: structureOps, waitFor: "none" };
  const dry = await f.structure.restructureNotes({ ...request, action: "dry_run" });
  assert.equal(dry.status, "dry_run", JSON.stringify(dry));
  assert.equal(dry.data.expectedNoteCount, 4);
  assert.deepEqual(f.state().notes, initial);
  const result = await f.structure.restructureNotes({ ...request, action: "commit" });
  assert.equal(result.status, "succeeded", JSON.stringify(result));
  assert.deepEqual(result.data.appliedOperations.map(({ op }) => op), ["split", "merge", "delete", "insert"]);
  assert.deepEqual(f.state().notes.map(({ onset, duration, lyrics }) => [onset, duration, lyrics]),
    [[0, 200, "ab"], [200, 40, "c"], [240, 60, "tail"], [450, 50, "a"]]);
  assert.deepEqual(f.state().notes[2], { ...initial[2], onset: 240, duration: 60, lyrics: "tail" });
  assert.equal(f.evals.at(-1).boundaries, 2);
  const stale = await f.structure.restructureNotes({ ...request, action: "commit" });
  assert.equal(stale.error.code, "UNKNOWN_CONTEXT");
});

test("Direct structure reverses an earlier insert when it breaks live merge adjacency", async (t) => {
  const f = await setup(t);
  const contextId = await f.context("group");
  const initial = f.state().notes;
  const result = await f.structure.restructureNotes({ contextId, waitFor: "none", action: "commit", operations: [
    { op: "insert", note: { onsetBlick: 50, durationBlick: 20, pitch: 70 } },
    { op: "merge", notes: [0, 1] },
  ] });
  assert.equal(result.status, "rolled_back", JSON.stringify(result));
  assert.equal(result.rollback.verified, true);
  assert.deepEqual(f.state().notes, initial);
});

const curve = { parameter: "pitchDelta", mode: "replace", range: { coordinate: "local", fromBlick: 0, toBlick: 200 },
  points: [{ blick: 0, value: 10 }, { blick: 100, value: 20 }, { blick: 200, value: 30 }] };
const phraseRequest = (contextId) => ({ target: { contextId, occurrence: 0 }, action: "commit",
  curves: [curve], notePatches: [{ note: 0, set: { onsetBlick: 330, attributes: { tF0Right: 0.15 } } }],
  structureOperations: [{ op: "split", noteIndex: 1, atBlick: 150, secondLyrics: "tail" }],
  voicePatch: { paramToneShift: 0.25 } });

test("Direct phrase models dry-run and commits curve, reordering patch, deep split and occurrence voice", async (t) => {
  const f = await setup(t, { shared: true });
  const contextId = await f.context();
  const request = phraseRequest(contextId);
  const initial = f.state();
  const dry = await f.phrase.edit({ ...request, action: "dry_run" });
  assert.equal(dry.status, "dry_run", JSON.stringify(dry));
  assert.equal(dry.preflightMode, "live_structural_model");
  assert.deepEqual(f.state(), initial);
  const denied = await f.phrase.edit(request);
  assert.equal(denied.error.code, "SHARED_TARGET_REQUIRES_CONFIRMATION");
  const result = await f.phrase.edit({ ...request, target: { ...request.target, allowSharedTargetMutation: true } });
  assert.equal(result.status, "succeeded", JSON.stringify(result));
  assert.equal(result.target.groupUuid, initial.uuid);
  assert.match(result.target.detachedPlanUuid, /^detached-/);
  assert.equal(result.verification.passed, true);
  const committed = f.evals.filter(({ result }) => result.program === "commitPhraseV1");
  assert.equal(committed.length, 1);
  assert.equal(committed[0].boundaries, 2);
  assert.deepEqual([...new Set(committed[0].trace)], ["curves", "notes", "voice"]);
  assert.deepEqual(f.state().notes.map(({ onset, lyrics }) => [onset, lyrics]), [[100, "b"], [150, "tail"], [200, "c"], [300, "d"], [330, "a"]]);
  assert.deepEqual(f.state().notes[1], { ...initial.notes[1], onset: 150, duration: 50, lyrics: "tail" });
  assert.deepEqual(f.state().notes.at(-1).attributes, { tF0Left: 0.1, tF0Right: 0.15 });
  assert.deepEqual(f.state().points, [[0, 10], [100, 20], [200, 30], [400, -10]]);
  assert.deepEqual(f.state().voice, { ...initial.voice, paramToneShift: 0.25 });
  assert.deepEqual(f.state().otherVoice, initial.otherVoice);
});

test("Direct phrase restores curve and note clone baselines when the final voice setter throws after writing", async (t) => {
  const f = await setup(t);
  const contextId = await f.context();
  f.fault("voice-after-write");
  const before = f.state();
  const result = await f.phrase.edit(phraseRequest(contextId));
  assert.equal(result.status, "rolled_back", JSON.stringify(result));
  assert.equal(result.rollback.verified, true);
  assert.deepEqual(result.rollback.evidence.steps.map(({ kind }) => kind), ["curve:pitchDelta", "notes", "voice"]);
  assert.deepEqual(f.state(), before);
  assert.equal(f.evals.at(-1).boundaries, 2);
});

test("Direct phrase uses a detached preview for host simplification without opening Undo", async (t) => {
  const f = await setup(t);
  const contextId = await f.context();
  const before = f.state();
  const result = await f.phrase.edit({ target: { contextId, occurrence: 0 }, action: "dry_run", curves: [{ ...curve, simplifyThreshold: 1 }] });
  assert.equal(result.status, "dry_run", JSON.stringify(result));
  assert.equal(result.preflightMode, "detached_note_group");
  assert.equal(result.changes.curves[0].verified, true);
  assert.equal(f.evals.at(-1).result.program, "previewPhraseV1");
  assert.equal(f.evals.at(-1).boundaries, 0);
  assert.deepEqual(f.state(), before);
});

test("Direct phrase edits only the selected occurrence voice without cloning its shared group", async (t) => {
  const f = await setup(t, { shared: true });
  const contextId = await f.context("range", { bar: 3, beat: 1 });
  const before = f.state();
  const result = await f.phrase.edit({ target: { contextId, occurrence: 1 }, action: "commit", voicePatch: { paramToneShift: 0.4 } });
  assert.equal(result.status, "succeeded", JSON.stringify(result));
  assert.equal(result.target.targetSemantics, "occurrence_voice_mutated");
  assert.deepEqual(f.state().voice, before.voice);
  assert.deepEqual(f.state().otherVoice, { paramToneShift: 0.4 });
  assert.deepEqual(f.state().notes, before.notes);
  assert.equal(f.evals.at(-1).clones, 0);
});

test("Direct structure respects range occurrence authorization and reports non-atomic partial writes", async (t) => {
  const f = await setup(t, { shared: true });
  const contextId = await f.context();
  const request = { contextId, occurrence: 0, waitFor: "none", action: "commit", atomic: false, operations: [
    { op: "insert", note: { onsetBlick: 50, durationBlick: 20, pitch: 70 } },
    { op: "merge", notes: [0, 1] },
  ] };
  const denied = await f.structure.restructureNotes(request);
  assert.equal(denied.error.code, "SHARED_TARGET_REQUIRES_CONFIRMATION");
  assert.equal(f.evals.at(-1).boundaries, 0);
  const partial = await f.structure.restructureNotes({ ...request, allowSharedTargetMutation: true });
  assert.equal(partial.status, "partial", JSON.stringify(partial));
  assert.equal(partial.rollback.attempted, false);
  assert.deepEqual(f.state().notes.map(({ pitch }) => pitch), [60, 70, 62, 64, 65]);
});

test("Direct structure applies a capsule after the source context is removed and observes default phonemes", async (t) => {
  const f = await setup(t);
  const contextId = await f.context();
  const stored = f.snapshots.store.get(contextId);
  const occurrence = stored.context.occurrences[0];
  const { payload } = buildPlanArtifact({
    targetTool: "sv_restructure_notes",
    mutationRequest: { contextId, occurrence: 0, action: "dry_run", operations: [
      { op: "split", noteIndex: 1, atBlick: 150, secondLyrics: "tail" },
    ] },
    targetGroupUuid: occurrence.targetGroupUuid,
    occurrence: 0,
    capsule: { stored, occurrence },
  });
  const planRef = planReference(f.artifactStore.seal({ kind: "plan", schemaVersion: "1",
    sessionId: f.sessionId, sourceEpoch: stored.epoch, payload }));
  f.snapshots.store.delete(contextId);
  const result = await f.structure.restructureNotes({ action: "commit", planRef });
  assert.equal(result.status, "succeeded", JSON.stringify(result));
  assert.equal(result.data.finalNoteCount, 5);
  assert.equal(result.data.processing.state, "ready");
  assert.equal(f.evals.at(-1).result.program, "observeProcessingV1");
  assert.equal(f.snapshots.store.get(contextId), null);
});
