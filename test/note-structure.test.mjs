import assert from "node:assert/strict";
import test from "node:test";

import { ArtifactStore, planReference } from "../server/dist/artifacts/artifact-store.js";
import { HarmonyPlanService } from "../server/dist/domains/harmony/harmony-plan.js";
import { NoteStructureService } from "../server/dist/domains/notes/note-structure.js";
import { buildPlanArtifact } from "../server/dist/execution/plan-reference.js";
import { SnapshotService, SnapshotStore } from "../server/dist/context/snapshot.js";

import { createStructureModel } from "./helpers/note-structure-host.mjs";

const Q = 705600;

async function createFixture() {
  const model = createStructureModel();
  const session = { withExclusive: (task) => task(model.host) };
  const snapshots = new SnapshotService(session, {
    store: new SnapshotStore({ now: () => 1000 }),
    now: () => 1000,
  });
  const service = new NoteStructureService(session, snapshots, {
    sleepFn: async () => {},
    now: () => 1000,
  });
  const snapshot = await snapshots.snapshot({ scope: { kind: "selection" } });
  return { model, snapshots, service, snapshot };
}

// 身份就是组内 index（§3.1）；保留 helper 让测试改动最小、意图仍可读。
const nid = (_snapshot, index) => index;

test("sv_restructure_notes dryRun plans without side effects", async () => {
  const { model, service, snapshot } = await createFixture();
  const result = await service.restructureNotes({
    contextId: snapshot.contextId,
    action: "dry_run",
    operations: [
      { op: "insert", note: { onsetBlick: 3 * Q, durationBlick: Q, pitch: 65, lyrics: "e" } },
      { op: "delete", noteIndex: nid(snapshot, 0) },
    ],
  });
  assert.equal(result.status, "dry_run");
  assert.equal(result.data.initialNoteCount, 3);
  assert.equal(result.data.expectedNoteCount, 3);
  assert.equal(model.undoCount, 0);
  assert.equal(model.groupNotes.length, 3);
});

test("sv_restructure_notes inserts a note at the sorted position", async () => {
  const { model, service, snapshot } = await createFixture();
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    waitFor: "none",
    operations: [
      { op: "insert", note: { onsetBlick: Q + Q / 2, durationBlick: Q / 2, pitch: 63, lyrics: "ya" } },
    ],
  });
  assert.equal(result.ok, true);
  assert.equal(result.status, "succeeded");
  assert.equal(result.effects, "verified");
  assert.equal(result.data.finalNoteCount, 4);
  assert.deepEqual(model.groupLyrics(), ["a", "i", "ya", "u"]);
  assert.equal(result.data.appliedOperations[0].indexInGroup, 2);
  assert.equal(model.undoCount, 2);
});

test("an invalid addNote index triggers verified compensation after insertion", async () => {
  const { model, service, snapshot } = await createFixture();
  model.addNoteHostIndexOverride = 0;
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    waitFor: "none",
    operations: [
      { op: "insert", note: { onsetBlick: 3 * Q, durationBlick: Q, pitch: 65, lyrics: "e" } },
    ],
  });

  assert.equal(result.ok, false);
  assert.equal(result.status, "rolled_back");
  assert.equal(result.effects, "reverted");
  assert.equal(result.error.code, "HOST_CALL_FAILED");
  assert.equal(
    result.error.message,
    "NoteGroup.addNote returned an invalid native 1-based index: 0"
  );
  assert.deepEqual(result.data.appliedOperations, []);
  assert.equal(result.rollback.attempted, true);
  assert.equal(result.rollback.verified, true);
  assert.equal(model.groupNotes.length, 3);
  assert.equal(model.undoCount, 2);
});

test("sv_restructure_notes delete honors expected preconditions", async () => {
  const { model, service, snapshot } = await createFixture();
  const mismatch = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    operations: [{ op: "delete", noteIndex: nid(snapshot, 1), expected: { lyrics: "wrong" } }],
  });
  assert.equal(mismatch.ok, false);
  assert.equal(mismatch.error.code, "EXPECTED_MISMATCH");
  assert.equal(model.groupNotes.length, 3);

  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    waitFor: "none",
    operations: [{ op: "delete", noteIndex: nid(snapshot, 1), expected: { lyrics: "i" } }],
  });
  assert.equal(result.ok, true);
  assert.deepEqual(model.groupLyrics(), ["a", "u"]);
});

test("sv_restructure_notes splits a note with an extender second half", async () => {
  const { model, service, snapshot } = await createFixture();
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    waitFor: "none",
    operations: [{ op: "split", noteIndex: nid(snapshot, 0), atBlick: Q / 4 }],
  });
  assert.equal(result.ok, true);
  assert.equal(model.groupNotes.length, 4);
  const [first, second] = model.groupNotes.map((id) => model.states.get(id));
  assert.equal(first.duration, Q / 4);
  assert.equal(second.onset, Q / 4);
  assert.equal(second.duration, (3 * Q) / 4);
  assert.equal(second.lyrics, "-");
  assert.equal(second.pitch, first.pitch);
});

test("sv_restructure_notes merges consecutive notes and can concat lyrics", async () => {
  const { model, service, snapshot } = await createFixture();
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    waitFor: "none",
    operations: [
      { op: "merge", notes: [nid(snapshot, 0), nid(snapshot, 1)], lyricsJoin: "concat" },
    ],
  });
  assert.equal(result.ok, true);
  assert.deepEqual(model.groupLyrics(), ["ai", "u"]);
  const merged = model.states.get(model.groupNotes[0]);
  assert.equal(merged.duration, 2 * Q);
});

test("historical contract: sv_restructure_notes rejects an unknown lyricsJoin", async () => {
  const { service, snapshot } = await createFixture();
  await assert.rejects(
    service.restructureNotes({
      action: "dry_run",
      contextId: snapshot.contextId,
      operations: [{ op: "merge", notes: [0, 1], lyricsJoin: "typo" }],
    }),
    {
      code: "INVALID_ARGUMENTS",
      message: 'operations[0].lyricsJoin must be "first" or "concat"',
    }
  );
});

test("sv_restructure_notes rejects non-consecutive merges before writing", async () => {
  const { model, service, snapshot } = await createFixture();
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    operations: [{ op: "merge", notes: [nid(snapshot, 0), nid(snapshot, 2)] }],
  });
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "INVALID_ARGUMENTS");
  assert.equal(model.undoCount, 0);
  assert.equal(model.groupNotes.length, 3);
});

test("sv_restructure_notes atomic mode restores structure on mid-apply failure", async () => {
  const { model, service, snapshot } = await createFixture();
  // 第一个 addNote（insert）成功；第二个 addNote（split 的第二个音符）失败。
  model.failures.push({ method: "addNote", remainingSkips: 1, code: "ARGUMENT_MISMATCH" });
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    operations: [
      { op: "insert", note: { onsetBlick: 5 * Q, durationBlick: Q, pitch: 65, lyrics: "e" } },
      { op: "delete", noteIndex: nid(snapshot, 1) },
      { op: "split", noteIndex: nid(snapshot, 2), atBlick: 2 * Q + Q / 2 },
    ],
  });

  assert.equal(result.ok, false);
  assert.equal(result.status, "rolled_back");
  assert.equal(result.rollback.verified, true);
  assert.equal(result.effects, "reverted");
  assert.equal(model.groupNotes.length, 3);
  assert.deepEqual(model.groupLyrics(), ["a", "i", "u"]);
  // split 原音符的时长被恢复。
  assert.equal(model.states.get(model.groupNotes[2]).duration, Q);
});

test("sv_restructure_notes invalidates the context after a successful write", async () => {
  const { snapshots, service, snapshot } = await createFixture();
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    waitFor: "none",
    operations: [{ op: "delete", noteIndex: nid(snapshot, 0) }],
  });
  assert.equal(result.ok, true);
  assert.equal(snapshots.store.get(snapshot.contextId), null);
});

test("sv_restructure_notes detects silently ignored setters via field read-back", async () => {
  const { model, service, snapshot } = await createFixture();
  // 宿主静默忽略 setDuration：merge 后 first 时长不变，仅数量验证会漏掉。
  model.ignoreSetters.add("setDuration");
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    waitFor: "none",
    operations: [{ op: "merge", notes: [nid(snapshot, 0), nid(snapshot, 1)] }],
  });

  assert.equal(result.ok, false);
  assert.equal(result.error.code, "POSTCONDITION_FAILED");
  assert.ok(result.verification.evidence.fieldMismatches.some((entry) => entry.getter === "getDuration"));
  // setter 从未生效，补偿读回等于旧值 → rolled_back。
  assert.equal(result.status, "rolled_back");
  assert.equal(model.groupNotes.length, 3);
  assert.deepEqual(model.groupLyrics(), ["a", "i", "u"]);
});

test("sv_restructure_notes rolls back when the verification getter throws", async () => {
  const { model, service, snapshot } = await createFixture();
  // 注入点：快照后 getNumNotes 依次是 initialNoteCount(1) → verify(2)。
  model.failures.push({ method: "getNumNotes", remainingSkips: 1, code: "UNKNOWN_HANDLE" });
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    operations: [{ op: "delete", noteIndex: nid(snapshot, 0) }],
  });

  assert.equal(result.ok, false);
  assert.equal(result.status, "rolled_back");
  assert.equal(result.error.code, "UNKNOWN_HANDLE");
  assert.equal(result.rollback.verified, true);
  assert.equal(model.groupNotes.length, 3);
  assert.equal(model.undoCount, 2);
});

test("sv_restructure_notes verifies inserted phoneme and language overrides", async () => {
  const { model, service, snapshot } = await createFixture();
  model.ignoreSetters.add("setPhonemes");
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    waitFor: "none",
    operations: [
      {
        op: "insert",
        note: {
          onsetBlick: 5 * Q,
          durationBlick: Q,
          pitch: 65,
          lyrics: "e",
          phonemesOverride: "e h",
          languageOverride: "japanese",
        },
      },
    ],
  });

  assert.equal(result.ok, false);
  assert.equal(result.error.code, "POSTCONDITION_FAILED");
  assert.ok(
    result.verification.evidence.fieldMismatches.some((entry) => entry.getter === "getPhonemes")
  );
  assert.equal(result.status, "rolled_back");
  assert.equal(model.groupNotes.length, 3);
});

// range context fixture：结构与 sv_snapshot_range prepareStoredRange 存储的 occurrence 一致。
function createRangeFixture({
  shared = false,
  extraOccurrence = false,
  artifactStore = null,
  sessionId = null,
} = {}) {
  const model = createStructureModel();
  const session = { withExclusive: (task) => task(model.host) };
  const snapshots = new SnapshotService(session, {
    store: new SnapshotStore({ now: () => 1000 }),
    now: () => 1000,
  });
  const service = new NoteStructureService(session, snapshots, {
    sleepFn: async () => {},
    now: () => 1000,
    artifactStore,
    sessionId,
  });
  const entry = snapshots.store.create({
    epoch: 1,
    scope: { kind: "range" },
    observedAt: new Date(1000).toISOString(),
    context: { kind: "range", occurrences: [] },
  });
  const noteFingerprints = model.groupNotes.map((id, index) => {
    const state = model.states.get(id);
    return {
      indexInGroup: index,
      onsetBlick: state.onset,
      durationBlick: state.duration,
      pitch: state.pitch,
      lyrics: state.lyrics,
      phonemesOverride: state.phonemes,
      languageOverride: state.language,
      detuneCents: state.detune,
    };
  });
  entry.context.occurrences.push({
    occurrence: 0,
    trackIndex: 0,
    groupIndex: 0,
    targetGroupUuid: "group-1",
    timeOffsetBlick: 0,
    sharedTargetOccurrences: shared ? [0, 1] : [0],
    noteFingerprints,
  });
  if (extraOccurrence) {
    entry.context.occurrences.push({
      occurrence: 1,
      trackIndex: 1,
      groupIndex: 0,
      targetGroupUuid: "group-1",
      timeOffsetBlick: 0,
      sharedTargetOccurrences: [],
      noteFingerprints: [],
    });
  }
  return { model, snapshots, service, entry, contextId: entry.contextId };
}

test("sv_restructure_notes expands a planRef through its capsule without touching the store", async () => {
  const sessionId = "sess_structure_plan";
  const artifactStore = new ArtifactStore({ now: () => 1000 });
  const { model, snapshots, service, entry, contextId } = createRangeFixture({
    artifactStore,
    sessionId,
  });
  const occurrence = entry.context.occurrences[0];
  const { payload } = buildPlanArtifact({
    targetTool: "sv_restructure_notes",
    mutationRequest: {
      contextId,
      occurrence: 0,
      operations: [
        {
          op: "insert",
          note: { onsetBlick: 3 * Q, durationBlick: Q, pitch: 67, lyrics: "go" },
        },
      ],
      action: "dry_run",
      atomic: true,
    },
    targetGroupUuid: occurrence.targetGroupUuid,
    occurrence: 0,
    capsule: { stored: entry, occurrence },
  });
  const reference = planReference(
    artifactStore.seal({
      kind: "plan",
      schemaVersion: "1",
      sessionId,
      sourceEpoch: 1,
      payload,
    })
  );
  snapshots.store.delete(contextId);
  snapshots.getContext = () => {
    throw new Error("PlanRef mutation must not consult SnapshotService.getContext");
  };

  const result = await service.restructureNotes({
    planRef: reference,
    action: "dry_run",
  });
  assert.equal(result.status, "dry_run");
  assert.equal(result.data.expectedNoteCount, 4);
  assert.equal(model.groupNotes.length, 3);
  // capsule 是只读证据，绝不写回 store：写回会让它被别人查到、被 LRU 淘汰，
  // 并与真实快照混淆（§4.3.2）。
  assert.equal(snapshots.store.get(contextId), null);

  await assert.rejects(
    service.restructureNotes({
      planRef: reference,
      action: "dry_run",
      executionOptions: { waitFor: "computedPitch" },
    }),
    (error) =>
      error.code === "INVALID_ARGUMENTS" &&
      error.message === "waitFor must be none, phonemes, or computedAttributes"
  );
  assert.equal(model.undoCount, 0);
});

test("sv_generate_harmony seals enough target evidence for its restructure PlanRef", async () => {
  const sessionId = "sess_harmony_restructure";
  const artifactStore = new ArtifactStore({ now: () => 1000 });
  const { model, snapshots, service, entry, contextId } = createRangeFixture({
    artifactStore,
    sessionId,
  });
  entry.context.quarterBlick = Q;
  entry.context.occurrences.push({
    occurrence: 1,
    trackIndex: 1,
    groupIndex: 0,
    targetGroupUuid: "source-group",
    timeOffsetBlick: 0,
    groupNoteCount: 3,
    sharedTargetOccurrences: [1],
    noteFingerprints: [60, 62, 64].map((pitch, index) => ({
      indexInGroup: index,
      onsetBlick: (index + 4) * Q,
      durationBlick: Q,
      pitch,
      lyrics: `source-${index}`,
      phonemesOverride: "",
      languageOverride: "english",
      detuneCents: 0,
    })),
  });
  const planner = new HarmonyPlanService({
    store: snapshots.store,
    artifactStore,
    sessionId,
    now: () => 1000,
  });
  const planned = await planner.plan({
    contextId,
    sourceOccurrence: 1,
    targetOccurrence: 0,
    harmony: { interval: "third_below", key: { tonic: "C", mode: "major" } },
  });

  assert.equal(planned.status, "planned");
  assert.equal(planned.summary.planned, 3);
  const result = await service.restructureNotes({
    planRef: planned.apply.arguments.planRef,
    action: "dry_run",
  });
  assert.equal(result.ok, true, JSON.stringify(result));
  assert.equal(result.status, "dry_run");
  assert.equal(result.data.initialNoteCount, 3);
  assert.equal(result.data.expectedNoteCount, 6);
  assert.equal(model.groupNotes.length, 3);
  assert.equal(model.undoCount, 0);
});

test("sv_restructure_notes accepts a range context and resolves notes by group index", async () => {
  const { model, snapshots, service, contextId } = createRangeFixture();
  const result = await service.restructureNotes({
    action: "commit",
    contextId,
    operations: [
      { op: "split", noteIndex: 1, atBlick: Q + Q / 2 },
      { op: "delete", noteIndex: 2 },
    ],
    waitFor: "none",
  });

  assert.equal(result.ok, true);
  assert.equal(result.effects, "verified");
  // split +1、delete -1：数量不变，但第二个音符被拆为两半。
  assert.equal(result.data.finalNoteCount, 3);
  assert.deepEqual(model.groupLyrics(), ["a", "i", "-"]);
  assert.equal(model.undoCount, 2);
  assert.equal(snapshots.store.get(contextId), null);
});

test("sv_restructure_notes insert-only on a multi-occurrence range needs an occurrence ordinal", async () => {
  const { model, service, contextId } = createRangeFixture({
    extraOccurrence: true,
  });
  const ambiguous = await service.restructureNotes({
    action: "commit",
    contextId,
    operations: [{ op: "insert", note: { onsetBlick: 3 * Q, durationBlick: Q, pitch: 67 } }],
    waitFor: "none",
  });
  assert.equal(ambiguous.ok, false);
  assert.equal(ambiguous.error.code, "AMBIGUOUS_CONTEXT");
  assert.deepEqual(ambiguous.error.details.candidates, [0, 1]);
  assert.equal(model.groupNotes.length, 3);

  const explicit = await service.restructureNotes({
    action: "commit",
    contextId,
    occurrence: 0,
    operations: [{ op: "insert", note: { onsetBlick: 3 * Q, durationBlick: Q, pitch: 67, lyrics: "go" } }],
    allowSharedTargetMutation: true,
    waitFor: "none",
  });
  assert.equal(explicit.ok, true);
  assert.equal(model.groupNotes.length, 4);
});

test("sv_restructure_notes range context enforces shared-target confirmation", async () => {
  const { model, service, contextId } = createRangeFixture({ shared: true });
  const refused = await service.restructureNotes({
    action: "commit",
    contextId,
    operations: [{ op: "delete", noteIndex: 0 }],
    waitFor: "none",
  });
  assert.equal(refused.ok, false);
  assert.equal(refused.error.code, "SHARED_TARGET_REQUIRES_CONFIRMATION");
  assert.ok(Array.isArray(refused.error.details.projectTargetOccurrences));
  assert.equal(model.groupNotes.length, 3);
  assert.equal(model.undoCount, 0);

  const confirmed = await service.restructureNotes({
    action: "commit",
    contextId,
    operations: [{ op: "delete", noteIndex: 0 }],
    allowSharedTargetMutation: true,
    waitFor: "none",
  });
  assert.equal(confirmed.ok, true);
  assert.deepEqual(model.groupLyrics(), ["i", "u"]);
});

test("sv_restructure_notes rejects a merge whose notes stopped being adjacent after an earlier insert", async () => {
  const { model, service, snapshot } = await createFixture();
  // 同请求先 insert 一个落在 n0/n1 之间的音符：计划期指纹判定 n0/n1 相邻，
  // 执行期活动 index 已变为 1 和 3。旧实现会把新音符静默埋进合并时值并报 succeeded。
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    waitFor: "none",
    operations: [
      { op: "insert", note: { onsetBlick: Q / 2, durationBlick: Q / 4, pitch: 61, lyrics: "n" } },
      { op: "merge", notes: [nid(snapshot, 0), nid(snapshot, 1)] },
    ],
  });

  assert.equal(result.ok, false);
  assert.equal(result.status, "rolled_back");
  assert.equal(result.error.code, "INVALID_ARGUMENTS");
  assert.match(result.error.message, /no longer consecutive at execution time/);
  assert.equal(result.rollback.verified, true);
  // 组恢复原状：3 个原始音符，时值/歌词未被合并破坏。
  assert.equal(model.groupNotes.length, 3);
  assert.deepEqual(model.groupLyrics(), ["a", "i", "u"]);
  assert.equal(model.states.get(model.groupNotes[0]).duration, Q);
  assert.equal(model.undoCount, 2);
});

test("sv_restructure_notes keeps verified success when post-commit processing observation fails", async () => {
  const { model, service, snapshot } = await createFixture();
  // 结构写入与读回验证完成、Undo 边界关闭后，处理观测失败只降级 processing 子结果。
  model.failures.push({
    method: "getPhonemesForGroup",
    remainingSkips: 0,
    code: "HOST_TIMEOUT",
    message: "Timeout waiting for SynthV bridge",
  });
  const result = await service.restructureNotes({
    action: "commit",
    contextId: snapshot.contextId,
    waitFor: "phonemes",
    timeoutMs: 100,
    pollIntervalMs: 20,
    operations: [
      { op: "split", noteIndex: nid(snapshot, 0), atBlick: Q / 2, secondLyrics: "-" },
    ],
  });

  assert.equal(result.ok, true);
  assert.equal(result.status, "succeeded");
  assert.equal(result.effects, "verified");
  assert.equal(result.verification.passed, true);
  assert.equal(result.data.processing.status, "observation_failed");
  assert.equal(result.data.processing.state, "unknown");
  assert.equal(result.data.processing.error.code, "HOST_TIMEOUT");
  assert.ok(result.warnings.some((warning) => warning.code === "PROCESSING_OBSERVATION_FAILED"));
  // 拆分已提交且验证通过：4 个音符、一步干净 Undo。
  assert.equal(model.groupNotes.length, 4);
  assert.equal(model.undoCount, 2);
});
