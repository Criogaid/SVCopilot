import { canonicalHashHex } from "../../foundation/canonical-json.js";
import {
  planReference,
  type ArtifactStore,
} from "../../artifacts/artifact-store.js";
import { buildPlanArtifact } from "../../execution/plan-reference.js";

import {
  HARMONY_SCALE_NAMES,
  HARMONY_SCALE_TYPES,
  SHARP_PITCH_CLASS_NAMES,
} from "./harmony-scale.js";
import { MAX_OPERATIONS } from "../notes/note-structure.js";
import { analyzeKey } from "../analysis/phrase-analysis.js";
import { buildApplyEnvelope, planSealError, sealApplyEnvelope } from "../../execution/plan-envelope.js";
import { REPRESENTATIVE_LIST_MAX_ITEMS } from "../../foundation/response-budget.js";
import {
  selectOccurrenceByOrdinal,
  type RangeOccurrence,
} from "../../context/scope-source.js";
import { ServiceTiming } from "../../foundation/service-timing.js";
import { isBreathEventLyrics } from "../../contracts/vocal-event-semantics.js";
import {
  unknownContextError,
  type SnapshotEntry,
  type SnapshotStore,
} from "../../context/snapshot.js";
import { codedError } from "../../foundation/coded-error.js";
import { ContinuationIdentityStore } from "../../context/continuation-identity-store.js";
import { assertKnownKeys } from "../../contracts/assert-known-keys.js";
import { isRecord } from "../../contracts/value-shape.js";
import { appendWarningOnce } from "../../foundation/warning-list.js";

// sv_generate_harmony：调内和声规划器（HANDOFF §8.16 "仍未实现"清单最后一个规划项）。
//
// 关键契约：
// - 纯内存只读：只读取 range context 的音符指纹，不进 ExecutionCoordinator、绝不写宿主。
//   真正落地由调用方把 apply 交给现有 sv_restructure_notes（Undo/读回/补偿
//   全部复用）。目标 occurrence 由调用方先准备（sv_clone_track_from_template 或手动建组
//   后重拍快照，使源与目标在同一 range context 内）——本工具不创建轨道或 NoteGroup。
// - 调内映射是启发式不是编曲：三度/六度 = 自然音阶级 ±2/±5；调外源音按最近调内音的
//   半音差近似平移并标 needs_review；音域越界先尝试八度位移；声部交叉守卫跳过而不是
//   悄悄接受。和声"好不好听"永远 human_only。
// - 收敛与不覆盖：目标已有完全一致的音符视为已应用跳过（continuation 收敛基础）；
//   同跨度不同内容列入 conflicts，绝不覆盖目标既有音符。
export const HARMONY_INTERVALS = Object.freeze([
  "third_below",
  "third_above",
  "sixth_below",
  "sixth_above",
] as const);
export const HARMONY_LYRICS_MODES = Object.freeze(["copy", "sustain"] as const);

export const HARMONY_INTERVAL_DEGREES = Object.freeze([1, 2, 3, 4, 5, 6, 7] as const);
export const HARMONY_INTERVAL_DIRECTIONS = Object.freeze(["above", "below"] as const);
export const HARMONY_REQUEST_POLICY = Object.freeze({
  interval: Object.freeze({
    octaveOffset: Object.freeze({ minimum: -3, maximum: 3, default: 0 }),
  }),
  register: Object.freeze({
    pitch: Object.freeze({ minimum: 0, maximum: 127 }),
  }),
  lyricsMode: Object.freeze({ default: "copy" }),
  notes: Object.freeze({ minItems: 1, maxItems: 2000 }),
});

// 旧命名 interval -> 广义 {degree, direction} 映射。sixth ≡ third 的转位（±5 级）。
const LEGACY_INTERVAL_STEPS = Object.freeze({
  third_below: { degree: 3, direction: "below" },
  third_above: { degree: 3, direction: "above" },
  sixth_below: { degree: 6, direction: "below" },
  sixth_above: { degree: 6, direction: "above" },
} as const);
const MODE_TO_SCALE = Object.freeze({ major: "ionian", minor: "aeolian" } as const);
export const HARMONY_KEY_MODES = Object.freeze(Object.keys(MODE_TO_SCALE));
const MAJOR_SCALE = HARMONY_SCALE_TYPES.ionian;
const NATURAL_MINOR_SCALE = HARMONY_SCALE_TYPES.aeolian;
// K-S margin 低于此值时调性歧义警告（工程默认，未经真机校准）。
const KEY_AMBIGUITY_MARGIN = 0.05;

const PROVENANCE = Object.freeze({
  planner: "diatonic_interval_mapper",
  keyMethod: "krumhansl_schmuckler_duration_weighted_pearson",
  keyAmbiguityMargin: "engineering_default_requires_host_calibration",
  scaleCatalog: "explicit_caller_approved_14_types_ks_detects_major_minor_only",
  intervalModel: "generalized_scale_degree_direction_octave",
  nonDiatonicMapping: "nearest_scale_tone_semitone_offset_needs_review",
  trackAndGroupCreation: "not_provided_use_sv_clone_track_from_template_first",
  breathNotes: "skipped_breaths_need_no_harmony",
  basis: "derived_not_host_fact",
  perception: "human_only",
});

type HarmonyInterval = (typeof HARMONY_INTERVALS)[number];
type HarmonyLyricsMode = (typeof HARMONY_LYRICS_MODES)[number];
type HarmonyIntervalDirection = (typeof HARMONY_INTERVAL_DIRECTIONS)[number];
type HarmonyKeyMode = keyof typeof MODE_TO_SCALE;
type HarmonyScaleName = keyof typeof HARMONY_SCALE_TYPES;
type HarmonyStatus = "planned" | "skipped" | "already_applied" | "conflict";
type Warning = { code: string; message: string; [key: string]: unknown };
type ServiceTimings = ReturnType<ServiceTiming["finish"]>;

interface HarmonyFingerprint extends Record<string, unknown> {
  indexInGroup: number;
  onsetBlick: number;
  durationBlick: number;
  pitch: number;
  lyrics: unknown;
}

interface HarmonyOccurrence extends RangeOccurrence {
  trackIndex: number;
  groupIndex: number;
  targetGroupUuid: string;
  pitchOffsetSemitone?: number;
  noteFingerprints?: HarmonyFingerprint[];
}

interface HarmonyStored extends SnapshotEntry {
  context: SnapshotEntry["context"] & {
    kind: "range";
    quarterBlick: number;
    occurrences: HarmonyOccurrence[];
  };
}

interface IntervalSpec {
  degree: number;
  direction: HarmonyIntervalDirection;
  octaveOffset: number;
  label: string;
}

interface HarmonyKeyInput {
  tonic: string;
  mode: HarmonyKeyMode;
  scale?: HarmonyScaleName;
}

interface HarmonyInput {
  contextId: string;
  sourceOccurrence?: number;
  targetOccurrence: number;
  harmony: { interval: unknown; key?: HarmonyKeyInput };
  intervalSpec: IntervalSpec;
  register?: { minPitch: number; maxPitch: number };
  lyricsMode: HarmonyLyricsMode;
  notes?: number[];
}

interface SourceNote extends Record<string, unknown> {
  indexInGroup: number;
  lyrics: unknown;
  pitch: number;
  targetSemitone: number;
  absOnsetBlick: number;
  absEndBlick: number;
  durationBlick: number;
}

interface TargetNote {
  indexInGroup?: number;
  localOnsetBlick: number;
  durationBlick: number;
  pitch: number;
  lyrics: unknown;
}

interface HarmonyLoaded {
  stored: HarmonyStored;
  source: HarmonyOccurrence;
  sourceOrdinal: number;
  target: HarmonyOccurrence;
  targetOrdinal: number;
  melodicNotes: SourceNote[];
  skippedBreathCount: number;
  targetNotes: TargetNote[];
  targetOffset: number;
  sourcePitchOffset: number;
  targetPitchOffset: number;
  quarterBlick: number;
}

interface PlannedKey {
  tonicPitchClass: number;
  tonic: string;
  mode: HarmonyKeyMode;
  scale: HarmonyScaleName;
  source: "explicit" | "detected";
  marginFromNext?: number;
  runnerUp?: { tonic: string; mode: HarmonyKeyMode; correlation: number };
}

interface HarmonyItem {
  sourceNote: number;
  sourceNoteId?: number;
  sourceLyrics: unknown;
  sourcePitch: number;
  absOnsetBlick: number;
  durationBlick: number;
  status: HarmonyStatus;
  needsReview: boolean;
  octaveShifted: boolean;
  outOfScale?: boolean;
  skipReason?: string;
  harmonyPitch?: number;
  harmonySoundingPitch?: number;
  harmonyLyrics?: unknown;
  localOnsetBlick?: number;
}

interface HarmonyConflict {
  sourceNoteId?: number;
  plannedOnsetBlick: number;
  plannedPitch: number;
  plannedLyrics: unknown;
  existingNote?: number;
  existingPitch: number;
  existingLyrics: unknown;
}

interface HarmonyPlan {
  key: PlannedKey;
  items: HarmonyItem[];
  conflicts: HarmonyConflict[];
}

interface ContinuationIdentity {
  contextId: string;
  targetGroupUuid: string;
}

interface HarmonyServiceOptions {
  store?: SnapshotStore;
  now?: () => number;
  artifactStore?: ArtifactStore | null;
  sessionId?: string | null;
}

interface HarmonyResponseOptions {
  artifactStore?: ArtifactStore | null;
  sessionId?: string | null;
}

export class HarmonyPlanService {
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
  }: HarmonyServiceOptions = {}) {
    if (!store) throw new Error("HarmonyPlanService requires the shared SnapshotStore");
    this.store = store;
    this.now = now;
    this.artifactStore = artifactStore;
    this.sessionId = sessionId;
    this.continuationIdentities = new ContinuationIdentityStore<ContinuationIdentity>({ now });
  }

  async plan(request: unknown = {}) {
    const timer = new ServiceTiming({ now: this.now, phaseNames: ["loadMs", "mapMs"] });
    const input = normalizeHarmonyRequest(request);
    // 纯内存服务：不进入协调器；coordinatorQueueMs/operationMs 恒 0，如实报告。
    timer.requestCoordinator();
    const warnings: Warning[] = [];
    this.continuationIdentities.prune();
    const loaded = await timer.measure("loadMs", async () =>
      resolveHarmonySource(this.store, input, warnings, this.continuationIdentities)
    );
    const planned = await timer.measure("mapMs", async () =>
      mapHarmony(loaded, input, warnings)
    );
    const response = buildHarmonyResponse(loaded, input, planned, warnings, timer.finish(), {
      artifactStore: this.artifactStore,
      sessionId: this.sessionId,
    });
    if (response.continuation) {
      rememberContinuationIdentities(this.continuationIdentities, loaded, input, this.now());
    }
    return response;
  }
}

// ---------- 上下文解析 ----------

function resolveHarmonySource(
  store: SnapshotStore,
  input: HarmonyInput,
  warnings: Warning[],
  continuationIdentities: ContinuationIdentityStore<ContinuationIdentity>
): HarmonyLoaded {
  const snapshot = store.get(input.contextId);
  if (!snapshot) {
    throw unknownContextError(store, input.contextId);
  }
  if (snapshot.context?.kind !== "range") {
    throw codedError(
      "INVALID_CONTEXT",
      'sv_generate_harmony needs a range context from sv_snapshot_range with include ["notes"]'
    );
  }
  const stored = snapshot as HarmonyStored;
  const occurrences = Array.isArray(stored.context.occurrences) ? stored.context.occurrences : [];
  const targetSelection = resolveOccurrenceSelector(
    occurrences,
    input.targetOccurrence,
    "targetOccurrence",
    warnings,
    continuationIdentities,
    { requireNotes: false, contextId: input.contextId }
  );
  const target = targetSelection.occurrence;
  const targetOrdinal = targetSelection.ordinal;
  let source: HarmonyOccurrence;
  let sourceOrdinal: number;
  if (input.sourceOccurrence !== undefined) {
    const sourceSelection = resolveOccurrenceSelector(
      occurrences,
      input.sourceOccurrence,
      "sourceOccurrence",
      warnings,
      continuationIdentities,
      { requireNotes: true, contextId: input.contextId }
    );
    source = sourceSelection.occurrence;
    sourceOrdinal = sourceSelection.ordinal;
  } else {
    // 自动选择：唯一一个"有音符且不是目标"的 occurrence。
    const candidates = occurrences.flatMap((item, ordinal) =>
      item !== target &&
        typeof item.targetGroupUuid === "string" &&
        Array.isArray(item.noteFingerprints) &&
        item.noteFingerprints.length > 0
        ? [{ occurrence: item, ordinal }]
        : []
    );
    if (candidates.length === 1) {
      source = candidates[0].occurrence;
      sourceOrdinal = candidates[0].ordinal;
    } else if (candidates.length === 0) {
      throw codedError(
        "NOTES_NOT_CAPTURED",
        "no melodic source occurrence with notes found besides the target; pass sourceOccurrence"
      );
    } else {
      const error = codedError(
        "AMBIGUOUS_CONTEXT",
        "range context has multiple candidate source occurrences; pass sourceOccurrence"
      ) as ReturnType<typeof codedError> & { candidateOrdinals?: number[] };
      error.details = { candidates: candidates.map((item) => item.ordinal) };
      error.candidateOrdinals = candidates.map((item) => item.ordinal);
      throw error;
    }
  }
  if (sourceOrdinal === targetOrdinal) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "source and target must be different occurrences; harmony inserted into the melody group would collide with it"
    );
  }
  const quarterBlick = stored.context.quarterBlick;
  if (!Number.isSafeInteger(quarterBlick) || quarterBlick <= 0) {
    throw codedError("INVALID_CONTEXT", "context is missing a usable SV.QUARTER timebase");
  }
  const sourceOffset = source.timeOffsetBlick ?? 0;
  const sourcePitchOffset = occurrencePitchOffset(source, "source");
  const targetPitchOffset = occurrencePitchOffset(target, "target");
  const allSourceNotes: SourceNote[] = [...(source.noteFingerprints ?? [])]
    .map((fingerprint) => {
      const pitch = fingerprint.pitch + sourcePitchOffset;
      const absOnsetBlick = sourceOffset + fingerprint.onsetBlick;
      return {
        indexInGroup: fingerprint.indexInGroup,
        lyrics: fingerprint.lyrics,
        pitch,
        targetSemitone: pitch,
        absOnsetBlick,
        absEndBlick: absOnsetBlick + fingerprint.durationBlick,
        durationBlick: fingerprint.durationBlick,
      };
    })
    .sort((left, right) => left.absOnsetBlick - right.absOnsetBlick);
  if (allSourceNotes.length === 0) {
    throw codedError(
      "NOTES_NOT_CAPTURED",
      'the source occurrence has no note fingerprints; re-run sv_snapshot_range with include ["notes"]'
    );
  }
  let selected = allSourceNotes;
  if (input.notes !== undefined) {
    const wanted = new Set(input.notes);
    selected = allSourceNotes.filter((note) => wanted.has(note.indexInGroup));
    if (selected.length !== wanted.size) {
      const missing = input.notes.find(
        (index) => !allSourceNotes.some((note) => note.indexInGroup === index)
      )!;
      const groupNoteCount = source.groupNoteCount ?? allSourceNotes.length;
      if (missing >= groupNoteCount) {
        throw codedError(
          "NOTE_INDEX_OUT_OF_RANGE",
          `note index ${missing} is outside the source note group`,
          { got: missing, max: groupNoteCount - 1 }
        );
      }
      throw codedError(
        "NOTE_NOT_IN_CONTEXT",
        `note ${missing} exists but was not captured in the source occurrence`,
        { got: missing }
      );
    }
  }
  const melodicNotes = selected.filter((note) => !isBreathEventLyrics(note.lyrics));
  if (melodicNotes.length === 0) {
    throw codedError(
      "NO_MELODIC_NOTES",
      "every selected source note is a breath event (lyrics 'br'); breaths need no harmony"
    );
  }
  const targetNotes: TargetNote[] = [...(target.noteFingerprints ?? [])].map((fingerprint) => ({
    localOnsetBlick: fingerprint.onsetBlick,
    durationBlick: fingerprint.durationBlick,
    pitch: fingerprint.pitch,
    lyrics: fingerprint.lyrics,
  }));
  return {
    stored,
    source,
    sourceOrdinal,
    target,
    targetOrdinal,
    melodicNotes,
    skippedBreathCount: selected.length - melodicNotes.length,
    targetNotes,
    targetOffset: target.timeOffsetBlick ?? 0,
    sourcePitchOffset,
    targetPitchOffset,
    quarterBlick,
  };
}

function occurrencePitchOffset(occurrence: HarmonyOccurrence, label: string): number {
  const pitchOffset = occurrence.pitchOffsetSemitone ?? 0;
  if (!Number.isSafeInteger(pitchOffset)) {
    throw codedError(
      "UNSUPPORTED_PITCH_OFFSET",
      `${label} occurrence uses a non-integer pitchOffsetSemitone; sv_generate_harmony cannot produce an integer-MIDI sv_restructure_notes request for it`
    );
  }
  return pitchOffset;
}

// ordinal 选择先遵守完整 occurrences 数组的稳定编号，再用短期 UUID 记录保护续跑。
function resolveOccurrenceSelector(
  occurrences: HarmonyOccurrence[],
  selector: number | undefined,
  label: string,
  warnings: Warning[],
  continuationIdentities: ContinuationIdentityStore<ContinuationIdentity>,
  { requireNotes, contextId }: { requireNotes: boolean; contextId: string }
) {
  const selection = selectOccurrenceByOrdinal<HarmonyOccurrence>(occurrences, selector, {
    eligible: (occurrence) =>
      typeof occurrence?.targetGroupUuid === "string" &&
      (!requireNotes ||
        (Array.isArray(occurrence.noteFingerprints) && occurrence.noteFingerprints.length > 0)),
    noneCode: requireNotes ? "NOTES_NOT_CAPTURED" : "OCCURRENCE_NOT_CAPTURED",
    noneMessage: requireNotes
      ? `${label} requires an occurrence with captured notes`
      : `${label} requires a captured vocal occurrence`,
    ambiguousMessage: `context has multiple candidates for ${label}; pass its 0-based ordinal`,
    ineligibleCode: requireNotes ? "NOTES_NOT_CAPTURED" : "OCCURRENCE_NOT_CAPTURED",
    ineligibleMessage: requireNotes
      ? `${label} does not contain captured notes`
      : `${label} is not a captured vocal occurrence`,
  });
  const key = continuationIdentityKey(label, selection.occurrence);
  const identity = key ? continuationIdentities.get(key) : null;
  if (identity && identity.contextId !== contextId) {
    if (selection.occurrence.targetGroupUuid !== identity.targetGroupUuid) {
      const error = codedError(
        "STALE_CONTEXT",
        `${label} continuation target changed: expected group UUID ${identity.targetGroupUuid}, observed ${selection.occurrence.targetGroupUuid}; re-snapshot and re-plan`
      ) as ReturnType<typeof codedError> & {
        expectedGroupUuid?: string;
        observedGroupUuid?: string;
      };
      error.expectedGroupUuid = identity.targetGroupUuid;
      error.observedGroupUuid = selection.occurrence.targetGroupUuid;
      throw error;
    }
    warnings.push({
      code: "CONTINUATION_IDENTITY_VERIFIED",
      message: `${label} uses a fresh context; verified track/reference position and target group UUID before continuing.`,
    });
  }
  return selection;
}

function continuationIdentityKey(
  label: string,
  occurrence: HarmonyOccurrence
): string | null {
  if (!Number.isSafeInteger(occurrence?.trackIndex) || !Number.isSafeInteger(occurrence?.groupIndex)) {
    return null;
  }
  return `${label}:t:${occurrence.trackIndex}:r:${occurrence.groupIndex}`;
}

// 和声一轮要记两项：source 与 target 各自的续跑身份（两个 occurrence 可能分属不同
// 轨道/引用，任一漂移都必须拦住续跑）。这条"一次记两项"的领域逻辑留在本模块；
// 过期清理、写入顺序刷新与容量淘汰由 ContinuationIdentityStore 负责。
//
// 收敛前是两次插入后统一淘汰一次，现在是每次插入各自淘汰。两者等价：淘汰只从
// 最早写入端删除，而这两次插入都把自己放到末尾，因此无论何时收口，被删的都是
// 同一批最早项（含 maxEntries 极小与两项同 key 的情形）。
function rememberContinuationIdentities(
  identities: ContinuationIdentityStore<ContinuationIdentity>,
  loaded: HarmonyLoaded,
  _input: HarmonyInput,
  _now: number
): void {
  const entries: Array<readonly [string | null, string]> = [
    [continuationIdentityKey("targetOccurrence", loaded.target), loaded.target.targetGroupUuid],
    [continuationIdentityKey("sourceOccurrence", loaded.source), loaded.source.targetGroupUuid],
  ];
  for (const [key, uuid] of entries) {
    if (typeof key !== "string" || typeof uuid !== "string") continue;
    identities.remember(
      key,
      { contextId: loaded.stored.contextId, targetGroupUuid: uuid },
      loaded.stored.expiresAt
    );
  }
}

// ---------- 调性与映射 ----------

function mapHarmony(
  loaded: HarmonyLoaded,
  input: HarmonyInput,
  warnings: Warning[]
): HarmonyPlan {
  let key: PlannedKey;
  if (input.harmony.key) {
    key = {
      tonicPitchClass: SHARP_PITCH_CLASS_NAMES.indexOf(input.harmony.key.tonic),
      tonic: input.harmony.key.tonic,
      mode: input.harmony.key.mode,
      // 显式 scale（七模式/harmonic/melodic minor/pentatonic/blues/whole-tone/chromatic）
      // 优先于 mode 推导；缺省 mode→ionian/aeolian（保持旧行为）。
      scale: input.harmony.key.scale ?? MODE_TO_SCALE[input.harmony.key.mode],
      source: "explicit",
    };
  } else {
    const detected = analyzeKey(loaded.melodicNotes, warnings);
    if (!detected) {
      throw codedError(
        "INSUFFICIENT_PITCH_VARIETY",
        "key detection needs at least two distinct pitch classes; pass harmony.key explicitly"
      );
    }
    key = {
      tonicPitchClass: detected.bestCandidate.tonicPitchClass,
      tonic: detected.bestCandidate.tonic,
      mode: detected.bestCandidate.mode,
      // K-S 只检测 major/minor：scale 沿用 mode 推导，绝不假装检测出扩展调式。
      scale: MODE_TO_SCALE[detected.bestCandidate.mode],
      source: "detected",
      marginFromNext: detected.marginFromNext,
      runnerUp: {
        tonic: detected.candidates[1].tonic,
        mode: detected.candidates[1].mode,
        correlation: detected.candidates[1].correlation,
      },
    };
    if (detected.marginFromNext < KEY_AMBIGUITY_MARGIN) {
      warnings.push({
        code: "KEY_AMBIGUOUS",
        message: `detected key ${key.tonic} ${key.mode} leads the runner-up ${key.runnerUp!.tonic} ${key.runnerUp!.mode} by only ${detected.marginFromNext.toFixed(4)} (< ${KEY_AMBIGUITY_MARGIN} engineering threshold); pass harmony.key explicitly to lock the mapping.`,
      });
    }
  }
  const scale = HARMONY_SCALE_TYPES[key.scale];
  const steps = intervalSteps(input.intervalSpec, scale.length);
  const below = steps < 0;

  const items: HarmonyItem[] = [];
  let firstMelodicLyricsUsed = false;
  for (const note of loaded.melodicNotes) {
    const item: HarmonyItem = {
      sourceNote: note.indexInGroup,
      sourceLyrics: note.lyrics,
      sourcePitch: note.pitch,
      absOnsetBlick: note.absOnsetBlick,
      durationBlick: note.durationBlick,
      status: "planned",
      needsReview: false,
      octaveShifted: false,
    };
    items.push(item);
    const offset = ((note.pitch % 12) - key.tonicPitchClass + 12) % 12;
    const scaleIndex = scale.indexOf(offset);
    let harmonyPitch;
    if (scaleIndex >= 0) {
      // 调内：自然音阶级 ±steps，八度随级数回绕。
      const base = note.pitch - offset;
      const newIndex = scaleIndex + steps;
      const octaveShift = Math.floor(newIndex / scale.length);
      const wrapped = ((newIndex % scale.length) + scale.length) % scale.length;
      harmonyPitch = base + octaveShift * 12 + scale[wrapped];
    } else {
      // 调外：借最近调内音（向下取）的映射半音差近似平移，标 needs_review。
      let nearestOffset = scale[0];
      for (const candidate of scale) {
        if (candidate <= offset) nearestOffset = candidate;
      }
      const nearestPitch = note.pitch - offset + nearestOffset;
      const nearestIndex = scale.indexOf(nearestOffset);
      const newIndex = nearestIndex + steps;
      const octaveShift = Math.floor(newIndex / scale.length);
      const wrapped = ((newIndex % scale.length) + scale.length) % scale.length;
      const mappedNearest = nearestPitch - nearestOffset + octaveShift * 12 + scale[wrapped];
      harmonyPitch = note.pitch + (mappedNearest - nearestPitch);
      item.needsReview = true;
      item.outOfScale = true;
      appendWarningOnce(warnings, {
        code: "NON_DIATONIC_SOURCE_APPROXIMATED",
        message: `one or more source notes are outside ${key.tonic} ${key.scale}; their harmony pitches use the nearest scale tone's semitone offset and are flagged needsReview.`,
      });
    }
    // 音域守卫：越界先尝试一次八度位移。
    if (input.register) {
      if (harmonyPitch < input.register.minPitch) {
        harmonyPitch += 12;
        item.octaveShifted = true;
      } else if (harmonyPitch > input.register.maxPitch) {
        harmonyPitch -= 12;
        item.octaveShifted = true;
      }
      if (harmonyPitch < input.register.minPitch || harmonyPitch > input.register.maxPitch) {
        item.status = "skipped";
        item.skipReason = "register_unreachable";
        appendWarningOnce(warnings, {
          code: "REGISTER_UNREACHABLE",
          message:
            "one or more harmony pitches remain outside the requested register even after an octave shift; those notes were skipped.",
        });
        continue;
      }
    }
    if (harmonyPitch < 0 || harmonyPitch > 127) {
      item.status = "skipped";
      item.skipReason = "midi_range";
      continue;
    }
    // 声部交叉守卫：below 变体必须低于源音，above 必须高于（八度位移可能破坏它）。
    // unison（degree 1）本就是同度/八度 doubling，不会"交叉"——跳过此守卫，否则同度永被误杀。
    if (
      input.intervalSpec.degree !== 1 &&
      ((below && harmonyPitch >= note.pitch) || (!below && harmonyPitch <= note.pitch))
    ) {
      item.status = "skipped";
      item.skipReason = "voice_crossing";
      appendWarningOnce(warnings, {
        code: "VOICE_CROSSING_AVOIDED",
        message: `the ${input.harmony.interval} harmony would cross the source voice on one or more notes (usually after a register octave shift); those notes were skipped.`,
      });
      continue;
    }
    const targetLocalPitch = harmonyPitch - loaded.targetPitchOffset;
    if (targetLocalPitch < 0 || targetLocalPitch > 127) {
      item.status = "skipped";
      item.skipReason = "target_local_midi_range";
      continue;
    }
    item.harmonyPitch = targetLocalPitch;
    item.harmonySoundingPitch = harmonyPitch;
    // 歌词：copy 原样复制；sustain 首个旋律词用源词、其余 "-" 延音。
    if (input.lyricsMode === "copy") {
      item.harmonyLyrics = note.lyrics;
    } else if (!firstMelodicLyricsUsed && note.lyrics !== "-" && note.lyrics !== "+") {
      item.harmonyLyrics = note.lyrics;
      firstMelodicLyricsUsed = true;
    } else {
      item.harmonyLyrics = "-";
    }
    // 目标本地坐标：负 onset 无法插入（音符在目标组时间偏移之前）。
    const localOnset = note.absOnsetBlick - loaded.targetOffset;
    if (localOnset < 0) {
      item.status = "skipped";
      item.skipReason = "before_target_offset";
      appendWarningOnce(warnings, {
        code: "BEFORE_TARGET_OFFSET",
        message:
          "one or more harmony notes start before the target occurrence's time offset and cannot be inserted; move the target reference earlier or narrow the source selection.",
      });
      continue;
    }
    item.localOnsetBlick = localOnset;
  }

  // 目标既有音符对照：完全一致 → 已应用跳过（收敛）；跨度重叠但内容不同 → 冲突不覆盖。
  const conflicts: HarmonyConflict[] = [];
  for (const item of items) {
    if (item.status !== "planned") continue;
    const exact = loaded.targetNotes.find(
      (note) =>
        note.localOnsetBlick === item.localOnsetBlick &&
        note.durationBlick === item.durationBlick &&
        note.pitch === item.harmonyPitch &&
        note.lyrics === item.harmonyLyrics
    );
    if (exact) {
      item.status = "already_applied";
      continue;
    }
    const overlapping = loaded.targetNotes.find(
      (note) =>
        note.localOnsetBlick < item.localOnsetBlick! + item.durationBlick &&
        item.localOnsetBlick! < note.localOnsetBlick + note.durationBlick
    );
    if (overlapping) {
      item.status = "conflict";
      conflicts.push({
        sourceNoteId: item.sourceNoteId,
        plannedOnsetBlick: item.localOnsetBlick!,
        plannedPitch: item.harmonyPitch!,
        plannedLyrics: item.harmonyLyrics,
        existingNote: overlapping.indexInGroup,
        existingPitch: overlapping.pitch,
        existingLyrics: overlapping.lyrics,
      });
    }
  }
  if (conflicts.length > 0) {
    warnings.push({
      code: "TARGET_NOTE_CONFLICT",
      message: `${conflicts.length} planned harmony note(s) overlap existing target notes with different content; they were NOT inserted (this planner never overwrites). Clear or move the conflicting notes first.`,
    });
  }
  return { key, items, conflicts };
}

// ---------- 响应组装 ----------

function buildHarmonyResponse(
  loaded: HarmonyLoaded,
  input: HarmonyInput,
  planned: HarmonyPlan,
  warnings: Warning[],
  timings: ServiceTimings,
  { artifactStore, sessionId }: HarmonyResponseOptions = {}
) {
  const insertable = planned.items.filter((item) => item.status === "planned");
  const operations = insertable
    .sort((left, right) => left.localOnsetBlick! - right.localOnsetBlick!)
    .map((item) => ({
      op: "insert",
      note: {
        onsetBlick: item.localOnsetBlick!,
        durationBlick: item.durationBlick,
        pitch: item.harmonyPitch!,
        lyrics: item.harmonyLyrics,
      },
    }));
  const submittable = operations.slice(0, MAX_OPERATIONS);
  const remainingCount = operations.length - submittable.length;
  const restructureRequest =
    submittable.length > 0
      ? {
          tool: "sv_restructure_notes",
          arguments: {
            contextId: loaded.stored.contextId,
            occurrence: loaded.targetOrdinal,
            operations: submittable,
            action: "dry_run",
            atomic: true,
          },
        }
      : null;
  const continuation =
    remainingCount > 0
      ? {
          reason: "OPERATION_CAP",
          operationCapPerCall: MAX_OPERATIONS,
          remainingCount,
          workflow: [
            "Submit apply.arguments with action dry_run, then commit.",
            "A successful commit invalidates this contextId, so re-run sv_snapshot_range over the same range for a fresh context.",
            "Re-run sv_generate_harmony with the same harmony/register/lyricsMode options and fresh occurrence ordinals: already-inserted harmony notes match exactly and are skipped as already_applied, so the next round plans the remaining inserts. Short-lived continuation identities verify that each track/reference position still targets the same group UUID.",
            "Repeat until the response carries no continuation (or reports status no_change).",
          ],
        }
      : null;
  if (continuation) {
    warnings.push({
      code: "PLAN_EXCEEDS_OPERATION_CAP",
      message: `${operations.length} inserts exceed the ${MAX_OPERATIONS}-operation per-call cap; apply carries the first ${submittable.length} and ${remainingCount} remain. Follow continuation.workflow: commit, re-snapshot, re-plan with identical options. Each round is its own transaction and Undo record.`,
    });
  }
  const sharedTargetOccurrences = loaded.target.sharedTargetOccurrences ?? [];
  const requiresSharedTargetConfirmation = sharedTargetOccurrences.length > 1;
  const planId = `hrm_${canonicalHashHex({
    sourceOccurrence: loaded.sourceOrdinal,
    targetOccurrence: loaded.targetOrdinal,
    harmony: input.harmony,
    ...(input.register !== undefined ? { register: input.register } : {}),
    lyricsMode: input.lyricsMode,
    operations,
  }).slice(0, 16)}`;
  const counts = {
    sourceNotes: loaded.melodicNotes.length,
    skippedBreaths: loaded.skippedBreathCount,
    planned: insertable.length,
    alreadyApplied: planned.items.filter((item) => item.status === "already_applied").length,
    conflicts: planned.conflicts.length,
    skipped: planned.items.filter((item) => item.status === "skipped").length,
    needsReview: planned.items.filter((item) => item.needsReview).length,
    outOfScale: planned.items.filter((item) => item.outOfScale).length,
    octaveShifted: planned.items.filter((item) => item.octaveShifted).length,
  };
  const cap = REPRESENTATIVE_LIST_MAX_ITEMS;
  if (planned.items.length > cap) {
    warnings.push({
      code: "PER_NOTE_TRUNCATED",
      message: `perNote reports the first ${cap} of ${planned.items.length} source notes; read the sealed plan artifact for the full list. Summary counts always cover all notes.`,
    });
  }
  const checklist = [
    "Review perNote harmony pitches; diatonic mapping is a heuristic, not an arrangement — audition the result (human_only).",
    "Apply through the returned apply envelope with action dry_run first, then commit.",
  ];
  if (counts.needsReview > 0) {
    checklist.push(
      `${counts.needsReview} harmony note(s) come from non-diatonic source notes (nearest-scale-tone approximation); review them manually.`
    );
  }
  if (counts.conflicts > 0) {
    checklist.push(
      `${counts.conflicts} planned note(s) conflict with existing target notes and were NOT included; clear or move them first.`
    );
  }
  if (requiresSharedTargetConfirmation) {
    checklist.push(
      "The target NoteGroup is shared by multiple occurrences; committing the inserts requires allowSharedTargetMutation:true and affects every occurrence."
    );
  }
  if (continuation) {
    checklist.push(
      `${remainingCount} insert(s) do not fit this call (${MAX_OPERATIONS}-operation cap): after committing, re-snapshot the same range and re-run sv_generate_harmony with identical options — the loop converges to no_change.`
    );
  }
  let planRef = null;
  let planExpiresAt = null;
  if (artifactStore && sessionId && restructureRequest) {
    try {
      const { payload } = buildPlanArtifact({
        targetTool: "sv_restructure_notes",
        mutationRequest: restructureRequest.arguments,
        targetGroupUuid: loaded.target.targetGroupUuid,
        occurrence: loaded.targetOrdinal,
        capsule: {
          stored: loaded.stored,
          occurrence: loaded.target,
          // insert 也必须封存非空目标组的既有指纹；否则 capsule 看起来像“未捕获”，
          // executor 无法区分它与真正空组，也无法验证目标在规划后是否漂移。
        },
      });
      const planArtifact = artifactStore.seal({
        kind: "plan",
        schemaVersion: "1",
        sessionId,
        sourceEpoch: loaded.stored.epoch,
        payload,
      });
      planRef = planReference(planArtifact);
      planExpiresAt = planArtifact.expiresAt;
    } catch (error) {
      // 有 actionable plan 却封不进 artifact：不降级成内联（§11 条目 7），如实失败。
      throw planSealError(error);
    }
  }
  const apply = buildApplyEnvelope(restructureRequest ? [restructureRequest] : null, {
    sharedTargetConfirmationRequired: requiresSharedTargetConfirmation,
  });
  const sealedEnvelope = sealApplyEnvelope(apply, planRef, planExpiresAt);

  return {
    ok: true,
    status: restructureRequest ? "planned" : "no_change",
    effects: "none",
    planId,
    contextId: loaded.stored.contextId,
    source: {
      occurrence: loaded.sourceOrdinal,
      trackIndex: loaded.source.trackIndex,
      groupIndex: loaded.source.groupIndex,
      targetGroupUuid: loaded.source.targetGroupUuid,
      pitchOffsetSemitone: loaded.sourcePitchOffset,
    },
    target: {
      occurrence: loaded.targetOrdinal,
      trackIndex: loaded.target.trackIndex,
      groupIndex: loaded.target.groupIndex,
      targetGroupUuid: loaded.target.targetGroupUuid,
      timeOffsetBlick: loaded.targetOffset,
      pitchOffsetSemitone: loaded.targetPitchOffset,
      sharedTargetOccurrences,
    },
    key: planned.key,
    harmony: {
      interval: input.harmony.interval,
      intervalSpec: {
        degree: input.intervalSpec.degree,
        direction: input.intervalSpec.direction,
        octaveOffset: input.intervalSpec.octaveOffset,
        scaleSteps: intervalSteps(input.intervalSpec, HARMONY_SCALE_TYPES[planned.key.scale].length),
      },
      scale: planned.key.scale,
      lyricsMode: input.lyricsMode,
      ...(input.register ? { register: input.register } : {}),
    },
    summary: counts,
    perNote: planned.items.slice(0, cap).map((item) => ({
      sourceNoteId: item.sourceNoteId,
      sourceLyrics: item.sourceLyrics,
      sourcePitch: item.sourcePitch,
      status: item.status,
      ...(item.harmonyPitch !== undefined ? { harmonyPitch: item.harmonyPitch } : {}),
      ...(item.harmonySoundingPitch !== undefined
        ? { harmonySoundingPitch: item.harmonySoundingPitch }
        : {}),
      ...(item.harmonyLyrics !== undefined ? { harmonyLyrics: item.harmonyLyrics } : {}),
      ...(item.localOnsetBlick !== undefined
        ? { targetLocalOnsetBlick: item.localOnsetBlick }
        : {}),
      ...(item.skipReason ? { skipReason: item.skipReason } : {}),
      ...(item.needsReview ? { needsReview: true } : {}),
      ...(item.octaveShifted ? { octaveShifted: true } : {}),
    })),
    perNoteTruncated: planned.items.length > cap,
    conflicts: planned.conflicts.slice(0, cap),
    apply: sealedEnvelope,
    ...(continuation ? { continuation } : {}),
    review: {
      requiresHumanAudition: true,
      requiresSharedTargetConfirmation,
      checklist,
    },
    provenance: PROVENANCE,
    warnings,
    timings,
  };
}

// ---------- 请求校验 ----------

function normalizeHarmonyRequest(request: unknown): HarmonyInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  assertKnownKeys(
    request,
    [
      "contextId",
      "sourceOccurrence",
      "targetOccurrence",
      "harmony",
      "register",
      "lyricsMode",
      "notes",
    ],
    "request"
  );
  if (typeof request.contextId !== "string" || request.contextId.length === 0) {
    throw codedError("INVALID_ARGUMENTS", "contextId must be a non-empty string");
  }
  const sourceOccurrence = request.sourceOccurrence;
  if (sourceOccurrence !== undefined && !isNonNegativeSafeInteger(sourceOccurrence)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "sourceOccurrence must be a non-negative safe integer when provided"
    );
  }
  const targetOccurrence = request.targetOccurrence;
  if (!isNonNegativeSafeInteger(targetOccurrence)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "targetOccurrence is required and must be a non-negative safe integer (prepare the destination group first, then re-snapshot so source and target share one range context)"
    );
  }
  if (!isRecord(request.harmony)) {
    throw codedError("INVALID_ARGUMENTS", "harmony must be an object");
  }
  assertKnownKeys(request.harmony, ["interval", "key"], "harmony");
  const interval = request.harmony.interval;
  const intervalSpec = normalizeInterval(interval);
  let key: HarmonyKeyInput | undefined;
  if (request.harmony.key !== undefined) {
    if (!isRecord(request.harmony.key)) {
      throw codedError("INVALID_ARGUMENTS", "harmony.key must be an object");
    }
    assertKnownKeys(request.harmony.key, ["tonic", "mode", "scale"], "harmony.key");
    const tonic = request.harmony.key.tonic;
    if (!isSharpPitchClassName(tonic)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `harmony.key.tonic must be one of ${SHARP_PITCH_CLASS_NAMES.join(", ")} (sharps-only spelling)`
      );
    }
    const mode = request.harmony.key.mode;
    if (!isHarmonyKeyMode(mode)) {
      throw codedError("INVALID_ARGUMENTS", "harmony.key.mode must be major or minor");
    }
    const scale = request.harmony.key.scale;
    if (scale !== undefined && !isHarmonyScaleName(scale)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `harmony.key.scale must be one of ${HARMONY_SCALE_NAMES.join(", ")}`
      );
    }
    key = { tonic, mode, ...(scale ? { scale } : {}) };
  }
  let register: HarmonyInput["register"];
  if (request.register !== undefined) {
    if (!isRecord(request.register)) {
      throw codedError("INVALID_ARGUMENTS", "register must be an object");
    }
    assertKnownKeys(request.register, ["minPitch", "maxPitch"], "register");
    const { minPitch, maxPitch } = request.register;
    const pitchPolicy = HARMONY_REQUEST_POLICY.register.pitch;
    if (
      typeof minPitch !== "number"
      || typeof maxPitch !== "number"
      || !Number.isSafeInteger(minPitch)
      || !Number.isSafeInteger(maxPitch)
      || minPitch < pitchPolicy.minimum
      || maxPitch > pitchPolicy.maximum
      || minPitch >= maxPitch
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `register must satisfy ${pitchPolicy.minimum} <= minPitch < maxPitch <= ${pitchPolicy.maximum}`
      );
    }
    register = { minPitch, maxPitch };
  }
  const rawLyricsMode = request.lyricsMode ?? HARMONY_REQUEST_POLICY.lyricsMode.default;
  if (!isHarmonyLyricsMode(rawLyricsMode)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `lyricsMode must be one of ${HARMONY_LYRICS_MODES.join(", ")}`
    );
  }
  let notes: number[] | undefined;
  if (request.notes !== undefined) {
    const notesPolicy = HARMONY_REQUEST_POLICY.notes;
    if (
      !Array.isArray(request.notes)
      || request.notes.length < notesPolicy.minItems
      || request.notes.length > notesPolicy.maxItems
      || !request.notes.every(isNonNegativeSafeInteger)
      || new Set(request.notes).size !== request.notes.length
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `notes must be ${notesPolicy.minItems}-${notesPolicy.maxItems} unique non-negative indexes`
      );
    }
    notes = request.notes;
  }
  return {
    contextId: request.contextId,
    sourceOccurrence,
    targetOccurrence,
    harmony: { interval, ...(key ? { key } : {}) },
    intervalSpec,
    register,
    lyricsMode: rawLyricsMode,
    notes,
  };
}

// 归一化 interval：旧命名（third_below 等）映射到广义 {degree, direction}；对象形式
// {degree, direction, octaveOffset} 直接表达 1-7 度、above/below、八度位移。
function normalizeInterval(interval: unknown): IntervalSpec {
  if (typeof interval === "string") {
    if (!isHarmonyInterval(interval)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `harmony.interval must be one of ${HARMONY_INTERVALS.join(", ")}, or {degree,direction,octaveOffset?}`
      );
    }
    const legacy = LEGACY_INTERVAL_STEPS[interval];
    return { degree: legacy.degree, direction: legacy.direction, octaveOffset: 0, label: interval };
  }
  if (!isRecord(interval)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "harmony.interval must be a legacy name or {degree,direction,octaveOffset?}"
    );
  }
  assertKnownKeys(interval, ["degree", "direction", "octaveOffset"], "harmony.interval");
  const degree = interval.degree;
  if (!isHarmonyIntervalDegree(degree)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `harmony.interval.degree must be one of ${HARMONY_INTERVAL_DEGREES.join(", ")}`
    );
  }
  const direction = interval.direction;
  if (!isHarmonyIntervalDirection(direction)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `harmony.interval.direction must be ${HARMONY_INTERVAL_DIRECTIONS.join(" or ")}`
    );
  }
  const octaveOffsetPolicy = HARMONY_REQUEST_POLICY.interval.octaveOffset;
  const octaveOffset = interval.octaveOffset ?? octaveOffsetPolicy.default;
  if (
    typeof octaveOffset !== "number"
    || !Number.isSafeInteger(octaveOffset)
    || octaveOffset < octaveOffsetPolicy.minimum
    || octaveOffset > octaveOffsetPolicy.maximum
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `harmony.interval.octaveOffset must be an integer in [${octaveOffsetPolicy.minimum}, ${octaveOffsetPolicy.maximum}]`
    );
  }
  return {
    degree,
    direction,
    octaveOffset,
    label: `${degree}_${direction}${octaveOffset !== 0 ? `_oct${octaveOffset > 0 ? "+" : ""}${octaveOffset}` : ""}`,
  };
}

// 广义音程 -> 自然音阶级步数（含八度位移）。degree N 上方 = +(N-1) 级，下方 = -(N-1) 级；
// octaveOffset 按 scale 度数回绕八度（pentatonic=5、whole-tone=6、heptatonic=7、chromatic=12）。
function isNonNegativeSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function isHarmonyInterval(value: string): value is HarmonyInterval {
  return HARMONY_INTERVALS.some((candidate) => candidate === value);
}

function isHarmonyIntervalDegree(
  value: unknown
): value is (typeof HARMONY_INTERVAL_DEGREES)[number] {
  return HARMONY_INTERVAL_DEGREES.some((candidate) => candidate === value);
}

function isHarmonyIntervalDirection(value: unknown): value is HarmonyIntervalDirection {
  return HARMONY_INTERVAL_DIRECTIONS.some((candidate) => candidate === value);
}

function isHarmonyLyricsMode(value: unknown): value is HarmonyLyricsMode {
  return HARMONY_LYRICS_MODES.some((candidate) => candidate === value);
}

function isHarmonyKeyMode(value: unknown): value is HarmonyKeyMode {
  return typeof value === "string"
    && HARMONY_KEY_MODES.some((candidate) => candidate === value);
}

function isHarmonyScaleName(value: unknown): value is HarmonyScaleName {
  return typeof value === "string" && Object.hasOwn(HARMONY_SCALE_TYPES, value);
}

function isSharpPitchClassName(value: unknown): value is string {
  return typeof value === "string"
    && SHARP_PITCH_CLASS_NAMES.some((candidate) => candidate === value);
}

function intervalSteps(spec: IntervalSpec, scaleLength: number): number {
  const signed = (spec.degree - 1) * (spec.direction === "below" ? -1 : 1);
  return signed + spec.octaveOffset * scaleLength;
}
