import assert from "node:assert/strict";
import test from "node:test";

import { QuantizePlanService } from "../server/dist/domains/notes/quantize-plan.js";
import { SnapshotStore } from "../server/dist/context/snapshot.js";
import { createStoredRange } from "./helpers/stored-range-fixture.mjs";
import {
  createPlannerService,
  sealedPlannerRequest as sealedRequest,
} from "./helpers/planner-artifact-fixture.mjs";

const Q = 705600000;
const BAR_4_4 = 4 * Q;

function createStore() {
  return new SnapshotStore({ now: () => 1000 });
}

function createStoredContext(store, options = {}) {
  const {
    notes = [],
    meterMarks = [{ position: 0, positionBlick: 0, numerator: 4, denominator: 4 }],
    timeOffsetBlick = 0,
    extraOccurrenceWithNotes = false,
    uuid = "uuid-quantize-test",
  } = options;
  const noteFingerprints = notes.map((note, index) => ({
    indexInGroup: index,
    onsetBlick: note.onsetBlick,
    durationBlick: note.durationBlick,
    pitch: note.pitch ?? 60,
    lyrics: note.lyrics ?? `n${index}`,
    phonemesOverride: "",
    languageOverride: "",
    detuneCents: 0,
  }));
  const stored = createStoredRange(store, {
    noteFingerprints, uuid, quarterBlick: Q, meterMarks, timeOffsetBlick, extraOccurrenceWithNotes,
  });
  return { stored };
}

function createService(store, artifactStore = null) {
  return createPlannerService(QuantizePlanService, { store, artifactStore });
}

test("full-strength 1/8 quantization snaps offsets and emits expected preconditions", async () => {
  const store = createStore();
  const { stored } = createStoredContext(store, {
    notes: [
      { onsetBlick: Q / 8, durationBlick: Q }, // → 0
      { onsetBlick: Q + Q / 5, durationBlick: Q }, // → Q
      { onsetBlick: 2.4 * Q, durationBlick: Q }, // → 2.5Q（1/8 网格）
      { onsetBlick: 3 * Q, durationBlick: Q }, // 已在格上：no change
    ],
  });
  const result = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/8" },
  });
  assert.equal(result.ok, true);
  assert.equal(result.status, "planned");
  assert.equal(result.effects, "none");
  assert.equal(result.summary.noteCount, 4);
  assert.equal(result.summary.changedCount, 3);
  assert.deepEqual(
    result.perNote.map((item) => item.plannedOnsetBlick),
    [0, Q, 2.5 * Q, 3 * Q]
  );
  const patch = sealedRequest(result);
  assert.equal(patch.tool, "sv_patch_notes");
  assert.equal(patch.arguments.contextId, stored.contextId);
  assert.equal(patch.arguments.occurrence, 0);
  assert.equal(patch.arguments.patches.length, 3);
  const first = patch.arguments.patches[0];
  assert.equal(first.note, 0);
  assert.deepEqual(first.expected, { onsetBlick: Q / 8, durationBlick: Q });
  assert.deepEqual(first.set, { onsetBlick: 0 });
  assert.equal(result.provenance.humanize, "not_provided_conflicts_with_deterministic_planner_contract");

  const explicitDefaults = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/8" },
    strength: 1,
    swing: 0,
    quantizeDurations: false,
  });
  assert.deepEqual(sealedRequest(explicitDefaults), sealedRequest(result));
});

test("historical contract: quantize options keep exact open and closed bounds", async () => {
  const store = createStore();
  const { stored } = createStoredContext(store, {
    notes: [{ onsetBlick: Q / 8, durationBlick: Q }],
  });
  const service = createService(store);
  const base = { contextId: stored.contextId, grid: { division: "1/8" } };

  for (const options of [
    { strength: Number.EPSILON },
    { strength: 1 },
    { swing: 0 },
    { swing: 1 },
    { quantizeDurations: false },
    { quantizeDurations: true },
  ]) {
    const result = await service.plan({ ...base, ...options });
    assert.equal(result.ok, true, JSON.stringify(options));
  }

  for (const [options, message] of [
    [{ strength: 0 }, "strength must be a number in (0, 1]"],
    [{ strength: 1.01 }, "strength must be a number in (0, 1]"],
    [{ swing: -0.01 }, "swing must be a number in [0, 1]"],
    [{ swing: 1.01 }, "swing must be a number in [0, 1]"],
    [{ quantizeDurations: "false" }, "quantizeDurations must be a boolean"],
  ]) {
    await assert.rejects(
      service.plan({ ...base, ...options }),
      { code: "INVALID_ARGUMENTS", message }
    );
  }
});

test("strength interpolates linearly toward the grid target", async () => {
  const store = createStore();
  const { stored } = createStoredContext(store, {
    notes: [{ onsetBlick: Q + Q / 2, durationBlick: Q }], // 1/4 网格目标可为 Q 或 2Q（round 取偶入 2Q）
  });
  const result = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/4" },
    strength: 0.5,
  });
  // 目标 2Q，delta = Q/2，strength 0.5 → 移动 Q/4。
  assert.equal(result.perNote[0].plannedOnsetBlick, 1.5 * Q + Q / 4);
});

test("triplet grids quantize to third-of-beat positions", async () => {
  const store = createStore();
  const { stored } = createStoredContext(store, {
    notes: [{ onsetBlick: Math.round(Q / 3) + 1000, durationBlick: Q / 4 }],
  });
  const result = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/8T" },
  });
  // 1/8T = 3 格/拍：目标是 barLength/12 的整数倍 = Q/3 处。
  assert.equal(result.perNote[0].plannedOnsetBlick, Math.round((BAR_4_4 / 12) * 1));
});

test("swing shifts odd grid slots late by swing×half-step", async () => {
  const store = createStore();
  const { stored } = createStoredContext(store, {
    notes: [
      { onsetBlick: 0, durationBlick: Q / 4 }, // 偶数格：不动
      { onsetBlick: Q / 2, durationBlick: Q / 4 }, // 奇数格（1/8 网格 index 1）
    ],
  });
  const result = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/8" },
    swing: 0.5,
  });
  assert.equal(result.perNote[0].plannedOnsetBlick, 0);
  // step = Q/2，swing 0.5 → 后移 0.5*step/2 = Q/8。
  assert.equal(result.perNote[1].plannedOnsetBlick, Q / 2 + Q / 8);
  // swing + 三连音直接拒绝。
  await assert.rejects(
    createService(store).plan({
      contextId: stored.contextId,
      grid: { division: "1/8T" },
      swing: 0.3,
    }),
    (error) => error.code === "INVALID_ARGUMENTS"
  );
});

test("the grid re-anchors at meter changes", async () => {
  const store = createStore();
  // 小节 0 为 4/4，小节 1 起 3/4。3/4 段第 2 拍附近的音符必须按 3/4 小节起点对齐。
  const { stored } = createStoredContext(store, {
    meterMarks: [
      { position: 0, positionBlick: 0, numerator: 4, denominator: 4 },
      { position: 1, positionBlick: BAR_4_4, numerator: 3, denominator: 4 },
    ],
    notes: [{ onsetBlick: BAR_4_4 + Q + Q / 8, durationBlick: Q / 2 }],
  });
  const result = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/4" },
  });
  assert.equal(result.perNote[0].plannedOnsetBlick, BAR_4_4 + Q);
});

test("colliding notes keep their original onset with a warning", async () => {
  const store = createStore();
  const { stored } = createStoredContext(store, {
    notes: [
      { onsetBlick: Q - Q / 8, durationBlick: Q / 8 }, // → Q
      { onsetBlick: Q + Q / 8, durationBlick: Q / 2 }, // → Q 碰撞 → 保留原位
    ],
  });
  const result = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/4" },
  });
  assert.equal(result.perNote[0].plannedOnsetBlick, Q);
  assert.equal(result.perNote[1].plannedOnsetBlick, Q + Q / 8);
  assert.equal(result.perNote[1].onsetReverted, true);
  assert.equal(result.perNote[1].revertReason, "collision");
  assert.ok(result.warnings.some((warning) => warning.code === "QUANTIZE_COLLISION"));
  assert.equal(result.summary.revertedCount, 1);
  assert.equal(result.review.requiresHumanReview, true);
});

test("onset changes that introduce overlaps are reverted unless durations are quantized", async () => {
  const store = createStore();
  const notes = [
    { onsetBlick: 0, durationBlick: 2 * Q + Q / 8 }, // 到 2.125Q（略过网格线）
    { onsetBlick: 2 * Q + Q / 3, durationBlick: Q }, // 1/4 网格 → 2Q，会左移进前音
  ];
  const first = createStoredContext(store, { notes });
  const reverted = await createService(store).plan({
    contextId: first.stored.contextId,
    grid: { division: "1/4" },
  });
  // 后音左移引入重叠（原本 2.125Q < 2.333Q 不重叠）→ 撤销后音。
  assert.equal(reverted.perNote[1].plannedOnsetBlick, 2 * Q + Q / 3);
  assert.equal(reverted.perNote[1].revertReason, "overlap");
  assert.ok(reverted.warnings.some((warning) => warning.code === "OVERLAP_AFTER_QUANTIZE"));

  const second = createStoredContext(store, { notes });
  const trimmed = await createService(store).plan({
    contextId: second.stored.contextId,
    grid: { division: "1/4" },
    quantizeDurations: true,
  });
  // quantizeDurations：后音吸到 2Q，前音时值吸到 2Q（恰好消除重叠）。
  assert.equal(trimmed.perNote[1].plannedOnsetBlick, 2 * Q);
  assert.equal(trimmed.perNote[0].plannedDurationBlick, 2 * Q);
  assert.ok(!trimmed.warnings.some((warning) => warning.code === "OVERLAP_AFTER_QUANTIZE"));
});

test("overlap repair rechecks the pair after both adjacent notes moved", async () => {
  const store = createStore();
  const firstOnset = Math.round(Q * (30 / 96));
  const secondOnset = Math.round(Q * (100 / 96));
  const firstDuration = Math.round(Q * (60 / 96));
  const { stored } = createStoredContext(store, {
    notes: [
      { onsetBlick: firstOnset, durationBlick: firstDuration },
      { onsetBlick: secondOnset, durationBlick: Math.round(Q * (20 / 96)) },
    ],
  });
  const result = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/8" },
  });

  // 两音原本不重叠；前音右移且后音左移时，两个移动都必须撤销。
  assert.equal(result.perNote[0].plannedOnsetBlick, firstOnset);
  assert.equal(result.perNote[1].plannedOnsetBlick, secondOnset);
  assert.ok(
    result.perNote[0].plannedOnsetBlick + firstDuration <=
      result.perNote[1].plannedOnsetBlick
  );
  assert.equal(result.perNote[0].revertReason, "overlap");
  assert.equal(result.perNote[1].revertReason, "overlap");
});

test("set.onsetBlick is written in group-local coordinates when the occurrence has a time offset", async () => {
  const store = createStore();
  const offset = 2 * BAR_4_4;
  const { stored } = createStoredContext(store, {
    timeOffsetBlick: offset,
    // 组内本地 onset Q/8 → 绝对 offset+Q/8 → 吸附到绝对 offset（恰在小节边界）→ 本地 0。
    notes: [{ onsetBlick: Q / 8, durationBlick: Q }],
  });
  const result = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/4" },
  });
  assert.equal(result.perNote[0].originalOnsetBlick, offset + Q / 8);
  assert.equal(result.perNote[0].plannedOnsetBlick, offset);
  const patch = sealedRequest(result).arguments.patches[0];
  assert.deepEqual(patch.expected, { onsetBlick: Q / 8, durationBlick: Q });
  assert.deepEqual(patch.set, { onsetBlick: 0 });
});

test("already-quantized ranges report no_change without an actionable apply envelope", async () => {
  const store = createStore();
  const { stored } = createStoredContext(store, {
    notes: Array.from({ length: 20 }, (_, index) => ({
      onsetBlick: index * Q,
      durationBlick: Q,
    })),
  });
  const result = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/4" },
  });
  assert.equal(result.status, "no_change");
  assert.equal(result.apply, null);
  assert.equal(result.continuation, undefined);
  assert.equal(result.perNote, undefined);
  assert.equal(result.perNoteTruncated, undefined);
  assert.deepEqual(result.summary, {
    noteCount: 20,
    changedCount: 0,
    changedOnsets: 0,
    changedDurations: 0,
    revertedCount: 0,
    maxAbsDeltaBlick: 0,
  });
  assert.ok(Buffer.byteLength(JSON.stringify(result), "utf8") < 2 * 1024);
});

test("plans above the patch cap return the first 200 plus a continuation workflow", async () => {
  const store = createStore();
  const count = 201;
  const notes = Array.from({ length: count }, (_, index) => ({
    onsetBlick: index * Q + Q / 8, // 全部偏移 1/8 拍
    durationBlick: Q / 2,
  }));
  const { stored } = createStoredContext(store, { notes });
  const result = await createService(store).plan({
    contextId: stored.contextId,
    grid: { division: "1/4" },
  });
  assert.equal(result.summary.changedCount, count);
  assert.equal(sealedRequest(result).arguments.patches.length, 200);
  assert.equal(result.continuation.reason, "PATCH_CAP");
  assert.equal(result.continuation.remainingChangedCount, 1);
  assert.ok(result.warnings.some((warning) => warning.code === "PLAN_EXCEEDS_PATCH_CAP"));
});

test("the continuation loop converges across simulated commit/re-snapshot rounds", async () => {
  const store = createStore();
  const count = 201;
  const buildNotes = (applied) =>
    Array.from({ length: count }, (_, index) => ({
      onsetBlick: index * Q + (index < applied ? 0 : Q / 8),
      durationBlick: Q / 2,
    }));
  const service = createService(store);
  const options = { grid: { division: "1/4" } };

  const round1 = createStoredContext(store, { notes: buildNotes(0) });
  const first = await service.plan({
    contextId: round1.stored.contextId,
    occurrence: 0,
    ...options,
  });
  assert.equal(sealedRequest(first).arguments.patches.length, 200);
  assert.equal(first.continuation.remainingChangedCount, 1);

  // 模拟提交：前 200 项已应用，context 失效，重拍快照产生新 contextId。
  store.delete(round1.stored.contextId);
  const round2 = createStoredContext(store, { notes: buildNotes(200) });
  // 同参重跑：短期身份记录证明 fresh context 的同一位置仍指向原 target UUID。
  const second = await service.plan({
    contextId: round2.stored.contextId,
    occurrence: 0,
    ...options,
  });
  assert.ok(second.warnings.some((warning) => warning.code === "CONTINUATION_IDENTITY_VERIFIED"));
  assert.equal(sealedRequest(second).arguments.patches.length, 1);
  // 续轮 patch 落在新 occurrence 的组内 index 上（预烤批次不可能提前知道）。
  assert.ok(
    Number.isSafeInteger(sealedRequest(second).arguments.patches[0].note)
  );
  assert.equal(second.continuation, undefined);

  store.delete(round2.stored.contextId);
  const round3 = createStoredContext(store, { notes: buildNotes(201) });
  const third = await service.plan({
    contextId: round3.stored.contextId,
    occurrence: 0,
    ...options,
  });
  assert.equal(third.status, "no_change");
});

test("a reanchored selector is rejected when the target group UUID changed", async () => {
  const store = createStore();
  const count = 201;
  const notes = Array.from({ length: count }, (_, index) => ({
    onsetBlick: index * Q + Q / 8,
    durationBlick: Q / 2,
  }));
  const service = createService(store);
  const round1 = createStoredContext(store, { notes, uuid: "uuid-original" });
  await service.plan({
    contextId: round1.stored.contextId,
    occurrence: 0,
    grid: { division: "1/4" },
  });
  store.delete(round1.stored.contextId);
  const round2 = createStoredContext(store, { notes, uuid: "uuid-different" });
  await assert.rejects(
    service.plan({
      contextId: round2.stored.contextId,
      occurrence: 0,
      grid: { division: "1/4" },
    }),
    (error) => error.code === "STALE_CONTEXT"
  );
  // ordinal 越界与 target 身份变化是不同错误，便于调用方选择补救动作。
  await assert.rejects(
    service.plan({
      contextId: round2.stored.contextId,
      occurrence: 9,
      grid: { division: "1/4" },
    }),
    (error) => error.code === "OCCURRENCE_INDEX_OUT_OF_RANGE"
  );
});

test("notes select a subset and perNote is capped at one size", async () => {
  const store = createStore();
  const count = 130;
  const notes = Array.from({ length: count }, (_, index) => ({
    onsetBlick: index * Q + Q / 8,
    durationBlick: Q / 2,
  }));
  const { stored } = createStoredContext(store, { notes });
  const service = createService(store);
  const subset = await service.plan({
    contextId: stored.contextId,
    notes: [3, 7],
    grid: { division: "1/4" },
  });
  assert.equal(subset.summary.noteCount, 2);
  assert.equal(sealedRequest(subset).arguments.patches.length, 2);

  // 唯一形状：perNote 恒定返回、按 MAX_LIST_ITEMS 截断并给出截断警告；
  // summary 始终覆盖全部音符，因此截断不会让计数失真。
  const full = await service.plan({ contextId: stored.contextId, grid: { division: "1/4" } });
  assert.equal(full.perNote.length, 100);
  assert.equal(full.perNoteTruncated, true);
  assert.ok(full.warnings.some((warning) => warning.code === "PER_NOTE_TRUNCATED"));
  assert.equal(full.summary.noteCount, count);
});

test("identical requests produce identical planIds (determinism)", async () => {
  const store = createStore();
  const { stored } = createStoredContext(store, {
    notes: [{ onsetBlick: Q / 8, durationBlick: Q }],
  });
  const service = createService(store);
  const request = { contextId: stored.contextId, grid: { division: "1/8" }, strength: 0.75 };
  const first = await service.plan(request);
  const second = await service.plan(request);
  assert.equal(first.planId, second.planId);
});

test("quantize resolves contexts honestly across error paths", async () => {
  const store = createStore();
  const service = createService(store);
  await assert.rejects(
    service.plan({ contextId: "ctx_missing", grid: { division: "1/8" } }),
    (error) => error.code === "UNKNOWN_CONTEXT"
  );
  const empty = createStoredContext(store, { notes: [] });
  await assert.rejects(
    service.plan({ contextId: empty.stored.contextId, grid: { division: "1/8" } }),
    (error) => error.code === "NOTES_NOT_CAPTURED"
  );
  const ambiguous = createStoredContext(store, {
    notes: [{ onsetBlick: 0, durationBlick: Q }],
    extraOccurrenceWithNotes: true,
  });
  await assert.rejects(
    service.plan({ contextId: ambiguous.stored.contextId, grid: { division: "1/8" } }),
    (error) => error.code === "AMBIGUOUS_CONTEXT"
  );
  const known = createStoredContext(store, { notes: [{ onsetBlick: 0, durationBlick: Q }] });
  await assert.rejects(
    service.plan({
      contextId: known.stored.contextId,
      notes: [9],
      grid: { division: "1/8" },
    }),
    (error) => error.code === "NOTE_INDEX_OUT_OF_RANGE"
  );
});

test("quantize rejects malformed requests before touching the store", async () => {
  const store = createStore();
  const service = createService(store);
  for (const request of [
    {},
    { contextId: "ctx" },
    { contextId: "ctx", grid: {} },
    { contextId: "ctx", grid: { division: "1/6" } },
    { contextId: "ctx", grid: { division: "1/8" }, strength: 0 },
    { contextId: "ctx", grid: { division: "1/8" }, strength: 1.5 },
    { contextId: "ctx", grid: { division: "1/8" }, swing: -0.1 },
    { contextId: "ctx", grid: { division: "1/8" }, quantizeDurations: "yes" },
    { contextId: "ctx", grid: { division: "1/8" }, notes: [] },
    { contextId: "ctx", grid: { division: "1/8" }, notes: [0, 0] },
    { contextId: "ctx", grid: { division: "1/8" }, responseMode: "compact" },
    { contextId: "ctx", grid: { division: "1/8" }, bogus: true },
  ]) {
    await assert.rejects(service.plan(request), (error) => error.code === "INVALID_ARGUMENTS");
  }
});

test("subset quantization preserves unselected neighbours even when durations are quantized", async () => {
  for (const quantizeDurations of [false, true]) {
    for (const selected of [0, 1]) {
      const store = createStore();
      const notes = [
        { onsetBlick: 0.3 * Q, durationBlick: 0.15 * Q },
        { onsetBlick: 0.45 * Q, durationBlick: 0.2 * Q },
      ];
      const { stored } = createStoredContext(store, { notes });
      const result = await createService(store).plan({
        contextId: stored.contextId, notes: [selected], grid: { division: "1/8" }, quantizeDurations,
      });
      const patches = result.apply ? sealedRequest(result).arguments.patches : [];
      const actual = notes.map((note) => ({ ...note }));
      for (const patch of patches) {
        assert.equal(patch.note, selected);
        Object.assign(actual[patch.note], patch.set);
      }
      assert.deepEqual(actual[1 - selected], notes[1 - selected]);
      assert.ok(actual[0].onsetBlick + actual[0].durationBlick <= actual[1].onsetBlick);
    }
  }
});

test("quantization rejects a batch that would overlap a deferred neighbour", async () => {
  const store = createStore();
  const notes = Array.from({ length: 199 }, (_, index) => ({
    onsetBlick: index * Q + Q / 8, durationBlick: Q / 8,
  }));
  notes.push(
    { onsetBlick: 199.3 * Q, durationBlick: 0.4 * Q },
    { onsetBlick: 199.8 * Q, durationBlick: 0.1 * Q },
  );
  const { stored } = createStoredContext(store, { notes });
  await assert.rejects(
    createService(store).plan({ contextId: stored.contextId, grid: { division: "1/8" } }),
    { code: "QUANTIZE_BATCH_OVERLAP" },
  );
});

test("non-idempotent quantization requires explicit selection before exceeding the patch cap", async () => {
  const store = createStore();
  const notes = Array.from({ length: 201 }, (_, index) => ({
    onsetBlick: index * Q + Q / 8, durationBlick: Q / 8,
  }));
  const { stored } = createStoredContext(store, { notes });
  const service = createService(store);
  for (const options of [{ strength: 0.5 }, { swing: 1 }]) {
    const request = { contextId: stored.contextId, grid: { division: "1/4" }, ...options };
    await assert.rejects(service.plan(request), { code: "QUANTIZE_NON_IDEMPOTENT_BATCH" });
    const selected = await service.plan({ ...request, notes: [0, 1] });
    assert.equal(selected.status, "planned");
    assert.equal(selected.continuation, undefined);
    assert.deepEqual(sealedRequest(selected).arguments.patches.map((patch) => patch.note), [0, 1]);
  }
});
