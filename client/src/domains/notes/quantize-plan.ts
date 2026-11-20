import { canonicalHashHex } from "../../foundation/canonical-json.js";
import {
  planReference,
  type ArtifactStore,
} from "../../artifacts/artifact-store.js";
import { buildPlanArtifact } from "../../execution/plan-reference.js";

import { MAX_PATCHES } from "./note-patch.js";
import { buildApplyEnvelope, planSealError, sealApplyEnvelope } from "../../execution/plan-envelope.js";
import { REPRESENTATIVE_LIST_MAX_ITEMS } from "../../foundation/response-budget.js";
import {
  selectOccurrenceByOrdinal,
  type RangeOccurrence,
  type ScopeStoreEntry,
} from "../../context/scope-source.js";
import { ServiceTiming } from "../../foundation/service-timing.js";
import {
  unknownContextError,
  type SnapshotEntry,
  type SnapshotStore,
} from "../../context/snapshot.js";
import { codedError, type CodedError } from "../../foundation/coded-error.js";
import { ContinuationIdentityStore } from "../../context/continuation-identity-store.js";
import { assertKnownKeys } from "../../contracts/assert-known-keys.js";
import { isRecord } from "../../contracts/value-shape.js";
import { appendWarningOnce } from "../../foundation/warning-list.js";
import type { MeterMark } from "../../foundation/musical-time.js";

// sv_quantize_notes：无副作用量化规划器（HANDOFF §8.16 "仍未实现"清单项）。
//
// 关键契约：
// - 纯内存只读：只读取 range context 的音符指纹与 meterMarks，不进 ExecutionCoordinator、
//   绝不写宿主。真正落地由 apply 中的 PlanRef 交给现有 sv_patch_notes（expected
//   前置条件封存在 Artifact 内，冲突检查/Undo/读回/补偿全部复用）。
// - 确定性且不重排：同一 context + 同一请求 → 相同 planId；量化保持原音符顺序，两音符
//   落同一格时后者保留原位（QUANTIZE_COLLISION），不自作主张挪半格。
// - 不做 humanize：随机微时移与确定性规划器契约冲突，明确不提供。
// - 网格以小节边界为原点（拍号变化处重锚），swing 只对直分网格有意义（三连音 + swing
//   直接拒绝）。"br" 换气音符照常量化——它有时值位置，不属于"无音高"排除范畴。
export const QUANTIZE_DIVISIONS = Object.freeze(
  ["1/4", "1/8", "1/16", "1/32", "1/8T", "1/16T"] as const
);
export const QUANTIZE_OPTION_POLICY = Object.freeze({
  strength: Object.freeze({ exclusiveMinimum: 0, maximum: 1, default: 1 }),
  swing: Object.freeze({ minimum: 0, maximum: 1, default: 0 }),
  quantizeDurations: Object.freeze({ default: false }),
});

// 每 division 对应的每拍格数（step = quarterBlick * 4 / denominatorUnits）。
// 直接以四分音符为基准：1/4=1 格/拍，1/8T=3 格/拍（三连音）。
const DIVISION_STEPS_PER_QUARTER = Object.freeze({
  "1/4": 1,
  "1/8": 2,
  "1/16": 4,
  "1/32": 8,
  "1/8T": 3,
  "1/16T": 6,
});
const TRIPLET_DIVISIONS = new Set<QuantizeDivision>(["1/8T", "1/16T"]);

const PROVENANCE = Object.freeze({
  planner: "deterministic_grid_quantizer",
  gridOrigin: "bar_boundaries_from_meter_marks",
  humanize: "not_provided_conflicts_with_deterministic_planner_contract",
  breathNotes: "quantized_like_any_timed_note",
  basis: "derived_not_host_fact",
  perception: "human_only",
});

type QuantizeDivision = (typeof QUANTIZE_DIVISIONS)[number];
type ServiceTimings = ReturnType<ServiceTiming["finish"]>;
type Warning = { code: string; message: string; [key: string]: unknown };

interface ContinuationIdentity {
  targetGroupUuid: string;
  contextId: string;
}

interface QuantizeFingerprint extends Record<string, unknown> {
  indexInGroup: number;
  lyrics: unknown;
  onsetBlick: number;
  durationBlick: number;
}

interface QuantizeOccurrence extends RangeOccurrence {
  trackIndex: number;
  groupIndex: number;
  targetGroupUuid?: string;
  groupNoteCount?: number;
  noteFingerprints: QuantizeFingerprint[];
}

interface QuantizeInput {
  contextId: string;
  occurrence?: number;
  notes?: number[];
  grid: { division: QuantizeDivision };
  strength: number;
  swing: number;
  quantizeDurations: boolean;
}

interface QuantizeNote {
  indexInGroup: number;
  lyrics: unknown;
  localOnsetBlick: number;
  absOnsetBlick: number;
  durationBlick: number;
}

interface QuantizeLoaded {
  stored: SnapshotEntry;
  occurrence: QuantizeOccurrence;
  occurrenceOrdinal: number;
  notes: QuantizeNote[];
  allNotes: QuantizeNote[];
  quarterBlick: number;
  meterMarks: MeterMark[];
  timeOffsetBlick: number;
}

interface QuantizePlanned {
  note: QuantizeNote;
  gridIndex: number;
  stepBlick: number;
  plannedAbsOnsetBlick: number;
  plannedDurationBlick: number;
  onsetReverted: boolean;
  revertReason: "collision" | "overlap" | null;
  changedOnset: boolean;
  changedDuration: boolean;
  changed: boolean;
  deltaBlick: number;
}

interface QuantizeServiceOptions {
  store?: SnapshotStore;
  now?: () => number;
  artifactStore?: ArtifactStore | null;
  sessionId?: string | null;
}

interface GridContext {
  barStartBlick: number;
  barLengthBlick: number;
  stepsPerBar(stepsPerQuarter: number): number;
}

export class QuantizePlanService {
  readonly store: SnapshotStore;
  readonly now: () => number;
  readonly artifactStore: ArtifactStore | null;
  readonly sessionId: string | null;
  readonly continuationIdentities: ContinuationIdentityStore<ContinuationIdentity>;

  constructor({
    store,
    now = () => Date.now(),
    artifactStore = null,
    sessionId = null,
  }: QuantizeServiceOptions = {}) {
    if (!store) throw new Error("QuantizePlanService requires the shared SnapshotStore");
    this.store = store;
    this.now = now;
    this.artifactStore = artifactStore;
    this.sessionId = sessionId;
    this.continuationIdentities = new ContinuationIdentityStore<ContinuationIdentity>({ now });
  }

  async plan(request: unknown = {}) {
    const timer = new ServiceTiming({ now: this.now, phaseNames: ["loadMs", "quantizeMs"] });
    const input = normalizeQuantizeRequest(request);
    // 纯内存服务：不进入协调器；coordinatorQueueMs/operationMs 恒 0，如实报告。
    timer.requestCoordinator();
    const warnings: Warning[] = [];
    this.continuationIdentities.prune();
    const loaded = await timer.measure("loadMs", async () =>
      resolveQuantizeSource(this.store, input, warnings, this.continuationIdentities)
    );
    const planned = await timer.measure("quantizeMs", async () =>
      quantizeNotes(loaded, input, warnings)
    );
    const response = buildQuantizeResponse(
      loaded,
      input,
      planned,
      warnings,
      timer.finish(),
      this.artifactStore,
      this.sessionId
    );
    if (response.continuation) {
      rememberContinuationIdentity(this.continuationIdentities, loaded, input, this.now());
    }
    return response;
  }
}

// ---------- 上下文解析 ----------

function resolveQuantizeSource(
  store: SnapshotStore,
  input: QuantizeInput,
  warnings: Warning[],
  continuationIdentities: ContinuationIdentityStore<ContinuationIdentity>
): QuantizeLoaded {
  const stored = store.get(input.contextId);
  if (!stored) {
    throw unknownContextError(store, input.contextId);
  }
  if (stored.context?.kind !== "range") {
    throw codedError(
      "INVALID_CONTEXT",
      'sv_quantize_notes needs a range context from sv_snapshot_range with include ["notes"]'
    );
  }
  const occurrences = stored.context.occurrences as QuantizeOccurrence[];
  const { occurrence, ordinal } = selectOccurrenceByOrdinal<QuantizeOccurrence>(
    occurrences,
    input.occurrence,
    {
      eligible: (item) =>
        Array.isArray(item.noteFingerprints) && item.noteFingerprints.length > 0,
      noneCode: "NOTES_NOT_CAPTURED",
      noneMessage:
        'sv_quantize_notes needs note fingerprints; re-run sv_snapshot_range with include ["notes"]',
      ambiguousMessage:
        "range context has multiple occurrences with notes; pass one occurrence ordinal",
      ineligibleCode: "OCCURRENCE_NOT_CAPTURED",
      ineligibleMessage:
        'the selected occurrence has no note fingerprints; re-run sv_snapshot_range with include ["notes"]',
    }
  );
  const identity = continuationIdentities.get(continuationIdentityKey(occurrence));
  if (identity && identity.contextId !== stored.contextId) {
    if (occurrence.targetGroupUuid !== identity.targetGroupUuid) {
      const error: CodedError & {
        expectedGroupUuid?: string;
        observedGroupUuid?: string;
      } = codedError(
        "STALE_CONTEXT",
        `continuation target changed: expected group UUID ${identity.targetGroupUuid}, observed ${occurrence.targetGroupUuid}; re-snapshot and re-plan`
      );
      error.expectedGroupUuid = identity.targetGroupUuid;
      error.observedGroupUuid = occurrence.targetGroupUuid;
      throw error;
    }
    warnings.push({
      code: "CONTINUATION_IDENTITY_VERIFIED",
      message: `Continuation target was re-captured at occurrence ${ordinal}; target identity still matches.`,
    });
  }
  const quarterBlick = stored.context.quarterBlick;
  if (
    typeof quarterBlick !== "number"
    || !Number.isSafeInteger(quarterBlick)
    || quarterBlick <= 0
  ) {
    throw codedError("INVALID_CONTEXT", "context is missing a usable SV.QUARTER timebase");
  }
  const rawMeterMarks = stored.context.meterMarks;
  if (
    !Array.isArray(rawMeterMarks)
    || rawMeterMarks.length === 0
    || !rawMeterMarks.every(isMeterMark)
  ) {
    throw codedError(
      "INVALID_CONTEXT",
      'sv_quantize_notes needs meter marks; re-run sv_snapshot_range (they are captured automatically)'
    );
  }
  const meterMarks = rawMeterMarks;
  const timeOffset = occurrence.timeOffsetBlick ?? 0;
  const allNotes = [...(occurrence.noteFingerprints ?? [])]
    .map((fingerprint) => ({
      indexInGroup: fingerprint.indexInGroup,
      lyrics: fingerprint.lyrics,
      localOnsetBlick: fingerprint.onsetBlick,
      absOnsetBlick: timeOffset + fingerprint.onsetBlick,
      durationBlick: fingerprint.durationBlick,
    }))
    .sort((left, right) => left.absOnsetBlick - right.absOnsetBlick);
  if (allNotes.length === 0) {
    throw codedError(
      "NOTES_NOT_CAPTURED",
      'the selected occurrence has no note fingerprints; re-run sv_snapshot_range with include ["notes"]'
    );
  }
  let notes = allNotes;
  if (input.notes !== undefined) {
    const wanted = new Set(input.notes);
    notes = allNotes.filter((note) => wanted.has(note.indexInGroup));
    if (notes.length !== wanted.size) {
      const groupNoteCount = occurrence.groupNoteCount ?? allNotes.length;
      const missing = input.notes.find(
        (index) => !allNotes.some((note) => note.indexInGroup === index)
      );
      if (missing === undefined) {
        throw codedError("INVALID_CONTEXT", "captured note indexes are inconsistent");
      }
      if (missing >= groupNoteCount) {
        throw codedError("NOTE_INDEX_OUT_OF_RANGE", `note index ${missing} is outside the note group`, {
          got: missing,
          max: groupNoteCount - 1,
        });
      }
      throw codedError(
        "NOTE_NOT_IN_CONTEXT",
        `note ${missing} exists but was not captured in this occurrence`,
        { got: missing }
      );
    }
  }
  return {
    stored,
    occurrence,
    occurrenceOrdinal: ordinal,
    notes,
    allNotes,
    quarterBlick,
    meterMarks,
    timeOffsetBlick: timeOffset,
  };
}

function continuationIdentityKey(occurrence: QuantizeOccurrence): string {
  return JSON.stringify([occurrence?.trackIndex ?? null, occurrence?.groupIndex ?? null]);
}

// payload 的构造留在本模块：quantize 的续跑身份只需要目标 group UUID。
// 过期清理、写入顺序刷新与容量淘汰由 ContinuationIdentityStore 负责。
function rememberContinuationIdentity(
  identities: ContinuationIdentityStore<ContinuationIdentity>,
  loaded: QuantizeLoaded,
  _input: QuantizeInput,
  _now: number
): void {
  if (typeof loaded.occurrence.targetGroupUuid !== "string") return;
  identities.remember(
    continuationIdentityKey(loaded.occurrence),
    {
      targetGroupUuid: loaded.occurrence.targetGroupUuid,
      contextId: loaded.stored.contextId,
    },
    loaded.stored.expiresAt
  );
}

// ---------- 量化 ----------

function quantizeNotes(
  loaded: QuantizeLoaded,
  input: QuantizeInput,
  warnings: Warning[]
): QuantizePlanned[] {
  const stepsPerQuarter = DIVISION_STEPS_PER_QUARTER[input.grid.division];
  const selected = new Set(loaded.notes.map((note) => note.indexInGroup));
  const perNote: QuantizePlanned[] = loaded.allNotes.map((note) => {
    const shouldQuantize = selected.has(note.indexInGroup);
    const grid = gridContextAt(note.absOnsetBlick, loaded.meterMarks, loaded.quarterBlick);
    const step = grid.barLengthBlick / grid.stepsPerBar(stepsPerQuarter);
    const offset = note.absOnsetBlick - grid.barStartBlick;
    const gridIndex = Math.round(offset / step);
    let target = grid.barStartBlick + gridIndex * step;
    // swing：小节内奇数格后移 swing × 半格（直分网格；三连音在入参校验已拒绝）。
    if (input.swing > 0 && gridIndex % 2 === 1) {
      target += (input.swing * step) / 2;
    }
    // strength：原位置向网格目标线性插值（1 = 完全吸附）。
    const plannedAbs = shouldQuantize
      ? Math.max(0, Math.round(note.absOnsetBlick + input.strength * (target - note.absOnsetBlick)))
      : note.absOnsetBlick;
    let plannedDuration = note.durationBlick;
    if (shouldQuantize && input.quantizeDurations) {
      plannedDuration = Math.max(Math.round(step), Math.round(note.durationBlick / step) * Math.round(step));
    }
    return {
      note,
      gridIndex,
      stepBlick: Math.round(step),
      plannedAbsOnsetBlick: plannedAbs,
      plannedDurationBlick: plannedDuration,
      onsetReverted: false,
      revertReason: null,
      changedOnset: false,
      changedDuration: false,
      changed: false,
      deltaBlick: 0,
    };
  });

  // 碰撞检查：保持原顺序，落到不大于前一音符规划 onset 的目标保留原位。
  let previousOnset = -Infinity;
  for (const item of perNote) {
    if (item.plannedAbsOnsetBlick <= previousOnset) {
      if (item.note.absOnsetBlick > previousOnset) {
        item.plannedAbsOnsetBlick = item.note.absOnsetBlick;
        item.onsetReverted = true;
        item.revertReason = "collision";
        appendWarningOnce(warnings, {
          code: "QUANTIZE_COLLISION",
          message:
            "two or more notes quantize onto the same grid position; later notes keep their original onset instead of being nudged (deterministic, no half-step guessing).",
        });
      }
      // 原位仍然冲突（原本就重叠/同位）：保持现状，不是量化引入的问题。
    }
    previousOnset = Math.max(previousOnset, item.plannedAbsOnsetBlick);
  }

  // onset 回退会改变相邻两侧的关系，因此循环到稳定状态；每轮只会回退尚未回退的
  // onset 或缩短时值，状态单调收敛。快照时已存在的重叠保持不动。
  let overlapAdjusted;
  do {
    overlapAdjusted = false;
    for (let index = 0; index + 1 < perNote.length; index += 1) {
      const current = perNote[index];
      const next = perNote[index + 1];
      const plannedEnd = current.plannedAbsOnsetBlick + current.plannedDurationBlick;
      if (plannedEnd <= next.plannedAbsOnsetBlick) continue;
      const originalEnd = current.note.absOnsetBlick + current.note.durationBlick;
      const preExisting = originalEnd > next.note.absOnsetBlick;
      if (preExisting) continue;
      if (
        input.quantizeDurations &&
        selected.has(current.note.indexInGroup) &&
        next.plannedAbsOnsetBlick > current.plannedAbsOnsetBlick
      ) {
        const trimmedDuration = next.plannedAbsOnsetBlick - current.plannedAbsOnsetBlick;
        if (trimmedDuration !== current.plannedDurationBlick) {
          current.plannedDurationBlick = trimmedDuration;
          overlapAdjusted = true;
        }
        continue;
      }
      // 后音左移优先撤销；若前音同时右移，必须在后音回到原位后重新检查并一并撤销。
      if (next.plannedAbsOnsetBlick < next.note.absOnsetBlick) {
        next.plannedAbsOnsetBlick = next.note.absOnsetBlick;
        next.onsetReverted = true;
        next.revertReason = "overlap";
        overlapAdjusted = true;
      }
      if (
        current.plannedAbsOnsetBlick + current.plannedDurationBlick >
          next.plannedAbsOnsetBlick &&
        current.plannedAbsOnsetBlick > current.note.absOnsetBlick
      ) {
        current.plannedAbsOnsetBlick = current.note.absOnsetBlick;
        current.onsetReverted = true;
        current.revertReason = "overlap";
        overlapAdjusted = true;
      }
      appendWarningOnce(warnings, {
        code: "OVERLAP_AFTER_QUANTIZE",
        message:
          "quantizing would overlap adjacent notes; contributing onset changes were reverted when selected durations could not be trimmed.",
      });
    }
  } while (overlapAdjusted);

  for (const item of perNote) {
    item.changedOnset = item.plannedAbsOnsetBlick !== item.note.absOnsetBlick;
    item.changedDuration = item.plannedDurationBlick !== item.note.durationBlick;
    item.changed = item.changedOnset || item.changedDuration;
    item.deltaBlick = item.plannedAbsOnsetBlick - item.note.absOnsetBlick;
  }
  return perNote.filter((item) => selected.has(item.note.indexInGroup));
}

// 定位包含 absBlick 的小节：拍号变化处网格重锚。
function gridContextAt(
  absBlick: number,
  meterMarks: MeterMark[],
  quarterBlick: number
): GridContext {
  let active = meterMarks[0];
  for (const mark of meterMarks) {
    if (mark.positionBlick <= absBlick) active = mark;
    else break;
  }
  const wholeBlick = quarterBlick * 4;
  const barLengthBlick = (active.numerator * wholeBlick) / active.denominator;
  const barsIntoSegment = Math.floor((absBlick - active.positionBlick) / barLengthBlick);
  return {
    barStartBlick: active.positionBlick + barsIntoSegment * barLengthBlick,
    barLengthBlick,
    // 每小节格数 = 拍数(以四分音符计) × 每拍格数 = numerator*4/denominator × stepsPerQuarter。
    stepsPerBar: (stepsPerQuarter) => Math.max(1, Math.round((active.numerator * 4 * stepsPerQuarter) / active.denominator)),
  };
}

// ---------- 响应组装 ----------

function buildQuantizeResponse(
  loaded: QuantizeLoaded,
  input: QuantizeInput,
  planned: QuantizePlanned[],
  warnings: Warning[],
  timings: ServiceTimings,
  artifactStore: ArtifactStore | null,
  sessionId: string | null
) {
  const changed = planned.filter((item) => item.changed);
  if (changed.length > MAX_PATCHES && (input.strength < 1 || input.swing === 1)) {
    throw codedError(
      "QUANTIZE_NON_IDEMPOTENT_BATCH",
      `quantization with partial strength or maximum swing cannot auto-continue beyond ${MAX_PATCHES} patches; select a smaller note set and apply each selection once`
    );
  }
  const patches = changed.map((item) => ({
    // sv_patch_notes 的身份是组内 index（§3.1）。
    note: item.note.indexInGroup,
    // expected 前置条件用组内本地坐标（sv_patch_notes 的 onsetBlick 语义）。
    expected: {
      onsetBlick: item.note.localOnsetBlick,
      durationBlick: item.note.durationBlick,
    },
    set: {
      ...(item.changedOnset
        ? { onsetBlick: item.plannedAbsOnsetBlick - loaded.timeOffsetBlick }
        : {}),
      ...(item.changedDuration ? { durationBlick: item.plannedDurationBlick } : {}),
    },
  }));
  // 提交会使 Context 失效；只对可安全重复的参数提供重新快照后的续跑。
  const submittable = patches.slice(0, MAX_PATCHES);
  const submitted = new Map(submittable.map((patch) => [patch.note, patch.set]));
  for (let index = 0; index + 1 < loaded.allNotes.length; index += 1) {
    const current = loaded.allNotes[index];
    const next = loaded.allNotes[index + 1];
    if (current.absOnsetBlick + current.durationBlick > next.absOnsetBlick) continue;
    const currentSet = submitted.get(current.indexInGroup);
    const nextSet = submitted.get(next.indexInGroup);
    const submittedEnd =
      (currentSet?.onsetBlick ?? current.localOnsetBlick) +
      (currentSet?.durationBlick ?? current.durationBlick);
    if (submittedEnd > (nextSet?.onsetBlick ?? next.localOnsetBlick)) {
      throw codedError(
        "QUANTIZE_BATCH_OVERLAP",
        "the quantize batch would overlap a deferred neighbour; select a smaller set that keeps dependent adjacent changes in the same transaction"
      );
    }
  }
  const remainingChangedCount = patches.length - submittable.length;
  const patchRequest =
    submittable.length > 0
      ? {
          tool: "sv_patch_notes",
          arguments: {
            contextId: loaded.stored.contextId,
            occurrence: loaded.occurrenceOrdinal,
            patches: submittable,
            action: "dry_run",
            atomic: true,
          },
        }
      : null;
  const continuation =
    remainingChangedCount > 0
      ? {
          reason: "PATCH_CAP",
          patchCapPerCall: MAX_PATCHES,
          remainingChangedCount,
          workflow: [
            "Submit apply.arguments with action dry_run first, then the identical PlanRef with action commit.",
            "A successful commit invalidates this contextId, so re-run sv_snapshot_range over the same range for a fresh context.",
            "Re-run sv_quantize_notes with the same options against the fresh contextId and its current occurrence ordinal. Review the new plan: changed neighbours may unblock previously reverted notes. The short-lived continuation identity verifies the target UUID before planning the next slice.",
            "Repeat until the response carries no continuation (or reports status no_change).",
          ],
        }
      : null;
  if (continuation) {
    warnings.push({
      code: "PLAN_EXCEEDS_PATCH_CAP",
      message: `${patches.length} note patches exceed the ${MAX_PATCHES}-patch per-call cap; the sealed plan carries the first ${submittable.length} and ${remainingChangedCount} remain. Follow continuation.workflow: commit, re-snapshot, re-quantize with identical options. Each round is its own transaction and Undo record.`,
    });
  }
  const planId = `qnt_${canonicalHashHex({
    occurrence: loaded.occurrenceOrdinal,
    grid: input.grid,
    strength: input.strength,
    swing: input.swing,
    quantizeDurations: input.quantizeDurations,
    patches,
  }).slice(0, 16)}`;
  const revertedCount = planned.filter((item) => item.onsetReverted).length;
  // 共享 target 的写入会同时改变所有 occurrence；规划阶段就如实声明。
  const requiresSharedTargetConfirmation =
    (loaded.occurrence.sharedTargetOccurrences ?? []).length > 1;
  const cap = REPRESENTATIVE_LIST_MAX_ITEMS;
  if (planned.length > cap) {
    warnings.push({
      code: "PER_NOTE_TRUNCATED",
      message: `perNote reports the first ${cap} of ${planned.length} notes; summary counts cover all selected notes. The sealed plan contains only this batch's executable patches, not the full per-note review. Select a smaller note set to review omitted notes.`,
    });
  }
  const checklist = [
    "Review perNote deltas; quantization is a deterministic grid snap, not a musical judgment (no humanize is provided).",
    "Apply through apply.arguments (sv_patch_notes) with action dry_run first, then commit; sealed onset/duration preconditions guard against post-snapshot drift.",
  ];
  if (revertedCount > 0) {
    checklist.push(
      `${revertedCount} note(s) kept their original onset (grid collision or introduced overlap); resolve them manually if the grid position matters.`
    );
  }
  if (requiresSharedTargetConfirmation) {
    checklist.push(
      "The target NoteGroup is shared by multiple occurrences: committing changes every one of them and requires allowSharedTargetMutation:true."
    );
  }
  if (continuation) {
    checklist.push(
      `${remainingChangedCount} change(s) do not fit this call (${MAX_PATCHES}-patch cap): after committing, re-snapshot the same range, re-run sv_quantize_notes with identical options, and review the remaining changes.`
    );
  }
  let planArtifactRef = null;
  let planExpiresAt = null;
  if (artifactStore && sessionId && patchRequest) {
    try {
      const { payload } = buildPlanArtifact({
          targetTool: "sv_patch_notes",
          mutationRequest: patchRequest.arguments,
          targetGroupUuid: loaded.occurrence.targetGroupUuid,
          occurrence: loaded.occurrenceOrdinal,
          fingerprints: {},
          capsule: {
            stored: loaded.stored as SnapshotEntry & ScopeStoreEntry,
            occurrence: loaded.occurrence,
            noteIndexes: submittable.map((patch) => patch.note),
          },
      });
      const planArtifact = artifactStore.seal({
        kind: "plan",
        schemaVersion: "1",
        sessionId,
        sourceEpoch: loaded.stored.epoch,
        payload,
      });
      planArtifactRef = planReference(planArtifact);
      planExpiresAt = planArtifact.expiresAt;
    } catch (error) {
      // 有要提交的 patch 却封不进 artifact：不降级成内联（§11 条目 7），如实失败。
      throw planSealError(error);
    }
  }

  const applyEnvelope = buildApplyEnvelope(patchRequest ? [patchRequest] : null, {
    sharedTargetConfirmationRequired: requiresSharedTargetConfirmation,
  });
  const sealedEnvelope = sealApplyEnvelope(applyEnvelope, planArtifactRef, planExpiresAt);

  return {
    ok: true,
    status: patchRequest ? "planned" : "no_change",
    effects: "none",
    planId,
    contextId: loaded.stored.contextId,
    occurrence: {
      occurrence: loaded.occurrenceOrdinal,
      trackIndex: loaded.occurrence.trackIndex,
      groupIndex: loaded.occurrence.groupIndex,
      targetGroupUuid: loaded.occurrence.targetGroupUuid,
    },
    grid: {
      division: input.grid.division,
      strength: input.strength,
      swing: input.swing,
      quantizeDurations: input.quantizeDurations,
      origin: "bar_boundaries",
    },
    summary: {
      noteCount: planned.length,
      changedCount: changed.length,
      changedOnsets: planned.filter((item) => item.changedOnset).length,
      changedDurations: planned.filter((item) => item.changedDuration).length,
      revertedCount,
      maxAbsDeltaBlick: planned.reduce((max, item) => Math.max(max, Math.abs(item.deltaBlick)), 0),
    },
    ...(patchRequest || revertedCount > 0
      ? {
          perNote: planned.slice(0, cap).map((item) => ({
            note: item.note.indexInGroup,
            lyrics: item.note.lyrics,
            originalOnsetBlick: item.note.absOnsetBlick,
            plannedOnsetBlick: item.plannedAbsOnsetBlick,
            deltaBlick: item.deltaBlick,
            ...(input.quantizeDurations
              ? {
                  originalDurationBlick: item.note.durationBlick,
                  plannedDurationBlick: item.plannedDurationBlick,
                }
              : {}),
            gridIndex: item.gridIndex,
            changed: item.changed,
            ...(item.onsetReverted ? { onsetReverted: true, revertReason: item.revertReason } : {}),
          })),
          perNoteTruncated: planned.length > cap,
        }
      : {}),
    apply: sealedEnvelope,
    ...(continuation ? { continuation } : {}),
    review: { requiresHumanReview: revertedCount > 0, requiresSharedTargetConfirmation, checklist },
    provenance: PROVENANCE,
    warnings,
    timings,
  };
}

// ---------- 请求校验 ----------

function normalizeQuantizeRequest(request: unknown): QuantizeInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  assertKnownKeys(
    request,
    ["contextId", "occurrence", "notes", "grid", "strength", "swing", "quantizeDurations"],
    "request"
  );
  if (typeof request.contextId !== "string" || request.contextId.length === 0) {
    throw codedError("INVALID_ARGUMENTS", "contextId must be a non-empty string");
  }
  const occurrence = request.occurrence;
  if (occurrence !== undefined && !isNonNegativeSafeInteger(occurrence)) {
    throw codedError("INVALID_ARGUMENTS", "occurrence must be a non-negative safe integer");
  }
  let notes: number[] | undefined;
  if (request.notes !== undefined) {
    if (
      !Array.isArray(request.notes)
      || request.notes.length === 0
      || request.notes.length > MAX_PATCHES
      || !request.notes.every(isNonNegativeSafeInteger)
      || new Set(request.notes).size !== request.notes.length
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `notes must be 1-${MAX_PATCHES} unique non-negative indexes (a subset within the patch cap never needs continuation)`
      );
    }
    notes = request.notes;
  }
  if (!isRecord(request.grid)) {
    throw codedError("INVALID_ARGUMENTS", "grid must be an object");
  }
  assertKnownKeys(request.grid, ["division"], "grid");
  if (!isQuantizeDivision(request.grid.division)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `grid.division must be one of ${QUANTIZE_DIVISIONS.join(", ")}`
    );
  }
  const division = request.grid.division;
  const strengthPolicy = QUANTIZE_OPTION_POLICY.strength;
  const strength = request.strength ?? strengthPolicy.default;
  if (
    typeof strength !== "number"
    || !Number.isFinite(strength)
    || strength <= strengthPolicy.exclusiveMinimum
    || strength > strengthPolicy.maximum
  ) {
    throw codedError("INVALID_ARGUMENTS", "strength must be a number in (0, 1]");
  }
  const swingPolicy = QUANTIZE_OPTION_POLICY.swing;
  const swing = request.swing ?? swingPolicy.default;
  if (
    typeof swing !== "number"
    || !Number.isFinite(swing)
    || swing < swingPolicy.minimum
    || swing > swingPolicy.maximum
  ) {
    throw codedError("INVALID_ARGUMENTS", "swing must be a number in [0, 1]");
  }
  if (swing > 0 && TRIPLET_DIVISIONS.has(division)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "swing only applies to straight divisions; triplet grids already imply the swung feel"
    );
  }
  if (request.quantizeDurations !== undefined && typeof request.quantizeDurations !== "boolean") {
    throw codedError("INVALID_ARGUMENTS", "quantizeDurations must be a boolean");
  }
  return {
    contextId: request.contextId,
    occurrence,
    notes,
    grid: { division },
    strength,
    swing,
    quantizeDurations:
      request.quantizeDurations ?? QUANTIZE_OPTION_POLICY.quantizeDurations.default,
  };
}

function isQuantizeDivision(value: unknown): value is QuantizeDivision {
  return QUANTIZE_DIVISIONS.some((candidate) => candidate === value);
}

function isNonNegativeSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function isMeterMark(value: unknown): value is MeterMark {
  return isRecord(value)
    && typeof value.positionBlick === "number"
    && typeof value.numerator === "number"
    && typeof value.denominator === "number";
}
