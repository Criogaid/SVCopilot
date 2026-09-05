import { artifactReference, type ArtifactStore } from "../../artifacts/artifact-store.js";
import {
  normalizePhraseGapQuarter,
  segmentPhrases,
} from "./phrase-segmentation.js";
import {
  HARMONIC_INCLUDES,
  HARMONIC_PROVENANCE,
  analyzeCadence,
  analyzeChordCandidates,
  analyzeMetricalRoles,
  analyzeTensionResolution,
} from "../harmony/harmonic-context.js";
import { HARMONY_SCALE_TYPES, SHARP_PITCH_CLASS_NAMES } from "../harmony/harmony-scale.js";
import { REPRESENTATIVE_LIST_MAX_ITEMS } from "../../foundation/response-budget.js";
import { ServiceTiming } from "../../foundation/service-timing.js";
import {
  analyzeVocalEventSequence,
  summarizeExcludedVocalEvents,
} from "../../contracts/vocal-event-semantics.js";
import {
  unknownContextError,
  type SnapshotStore,
} from "../../context/snapshot.js";
import type { MeterMark } from "../../foundation/musical-time.js";
import { selectOccurrenceByOrdinal } from "../../context/scope-source.js";
import { codedError } from "../../foundation/coded-error.js";
import { assertKnownKeys } from "../../contracts/assert-known-keys.js";
import { isRecord } from "../../contracts/value-shape.js";

// sv_analyze_phrase：只读乐理分析（调性候选 / 音级 / 乐句 / 统计）。
//
// 关键契约：
// - 纯内存只读：只读取 range context 的音符指纹，不访问宿主。
// - 调性检测是"排序器"不是"分类器"：时值加权音级直方图与 24 个 Krumhansl-Kessler
//   profile 旋转做皮尔逊相关，返回排序候选 + 与次名的差距（margin）。旋律（尤其
//   单声部短句）在关系大小调间天然歧义，把歧义如实暴露正是正确行为。
// - V2 官方特殊歌词语义由 vocal-event-semantics 统一解释。只有精确小写 "br" 是呼吸事件；
//   无合法前驱的 +/- 与未校准的单独 apostrophe 也不作为高层音乐证据。原始歌词始终保留。
// - 全部结论标 derived/heuristic：乐句、climax、调性都是推断，不是宿主事实；
//   拼写只用升号（不做同音异名判定）；小调音级按自然小调解释。
export const PHRASE_ANALYSIS_INCLUDES = Object.freeze([
  "key",
  "scaleDegrees",
  "phrases",
  "statistics",
  ...HARMONIC_INCLUDES,
]);
export const HARMONIC_WINDOW_SIZES = Object.freeze(["bar", "half_bar"] as const);
export const PHRASE_ANALYSIS_OPTION_POLICY = Object.freeze({
  harmonicWindow: Object.freeze({ default: "bar" }),
  ambiguityThreshold: Object.freeze({ minimum: 0, maximum: 1, default: 0.08 }),
  maxChordCandidates: Object.freeze({ minimum: 2, maximum: 12, default: 4 }),
  maxCadenceCandidates: Object.freeze({ minimum: 2, maximum: 8, default: 3 }),
  suspensionMinQuarter: Object.freeze({ minimum: 0.25, maximum: 8, default: 1 }),
});
// 默认只返回基础四项。P1-A 的和声语境 section 需要显式 include：它们体积更大，
// 而且结论受"只观察到单旋律"的硬约束，不应在调用方没要求时悄悄塞进响应。
const DEFAULT_INCLUDES = Object.freeze(["key", "scaleDegrees", "phrases", "statistics"]);

// Krumhansl-Kessler (1982) 音级权重（music21 analysis/discrete.py 同源）。
const KK_MAJOR = Object.freeze([
  6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88,
]);
const KK_MINOR = Object.freeze([
  6.33, 2.68, 3.52, 5.38, 2.6, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17,
]);
const MAJOR_SCALE = HARMONY_SCALE_TYPES.ionian;
const NATURAL_MINOR_SCALE = HARMONY_SCALE_TYPES.aeolian;
const TOP_CANDIDATES = 5;
const PROVENANCE = Object.freeze({
  keyMethod: "krumhansl_schmuckler_duration_weighted_pearson",
  keyProfiles: "krumhansl_kessler_1982",
  enharmonicSpelling: "sharps_only",
  minorScaleDegrees: "natural_minor",
  phraseSegmentation: "rest_threshold_heuristic",
  breathNotes: "excluded_from_all_musical_statistics_reported_as_breathEvents",
  breathDetection: "official_documented_special_lyric_br",
  specialLyrics: "official_v2_manual_enter_notes",
  melodicEligibility: "shared_vocal_event_sequence_semantics",
  pitchBasis: "sounding_midi_with_occurrence_pitch_offset",
  hostDeclaredScale: "NoteGroup.getScale_metadata_never_overrides_inference",
  basis: "derived_not_host_fact",
  perception: "human_only",
});

type Warning = { code: string; message: string; [key: string]: unknown };
type AnalysisInclude = (typeof PHRASE_ANALYSIS_INCLUDES)[number];
type HarmonicWindow = (typeof HARMONIC_WINDOW_SIZES)[number];
type AnalysisNote = Record<string, unknown> & {
  indexInGroup: number;
  lyrics: unknown;
  pitch: number;
  targetSemitone: number;
  absOnsetBlick: number;
  absEndBlick: number;
  durationBlick: number;
};
type AnalysisInput = {
  contextId: string;
  occurrence?: number;
  include: Set<AnalysisInclude>;
  phraseGapQuarter: number;
  harmonicWindow: HarmonicWindow;
  ambiguityThreshold: number;
  maxChordCandidates: number;
  maxCadenceCandidates: number;
  suspensionMinQuarter: number;
};
type HostDeclaredScale =
  | { status: "observed"; root: string; type: string }
  | { status: "unavailable" | "invalid" | "not_captured" };
type KeyCandidate = {
  tonicPitchClass: number;
  tonic: string;
  mode: "major" | "minor";
  correlation: number;
};
type KeyAnalysis = {
  bestCandidate: KeyCandidate;
  candidates: KeyCandidate[];
  marginFromNext: number;
  confidence: Record<string, unknown>;
  enharmonicSpelling: string;
  hostDeclaredScale?: HostDeclaredScale;
  hostScaleComparison?: Record<string, unknown>;
};
type StatisticsLoaded = { notes: AnalysisNote[]; quarterBlick: number };
type StatisticsResult = {
  register: Record<string, number>;
  intervals: { count: number; histogram: Record<string, number>; stepwiseRatio: number | null };
  rhythm: Record<string, number>;
  rests: { count: number; totalQuarter: number; longestQuarter: number | null };
};
type AnalysisServiceOptions = { store?: SnapshotStore; now?: () => number; artifactStore?: ArtifactStore | null; sessionId?: string | null };
type AnalysisLoaded = ReturnType<typeof resolveAnalysisSource>;

export class PhraseAnalysisService {
  readonly store: SnapshotStore;
  readonly now: () => number;
  readonly artifactStore: ArtifactStore | null;
  readonly sessionId: string | null;
  constructor({ store, now = () => Date.now(), artifactStore = null, sessionId = null }: AnalysisServiceOptions = {}) {
    if (!store) throw new Error("PhraseAnalysisService requires the shared SnapshotStore");
    this.store = store;
    this.now = now;
    this.artifactStore = artifactStore;
    this.sessionId = sessionId;
  }

  async analyze(request: unknown = {}) {
    const timer = new ServiceTiming({ now: this.now, phaseNames: ["loadMs", "analyzeMs"] });
    const input = normalizeAnalyzeRequest(request);
    // 纯内存服务：不进入协调器；coordinatorQueueMs/operationMs 恒 0，如实报告。
    timer.requestCoordinator();
    const warnings: Warning[] = [];
    const loaded = await timer.measure("loadMs", () => resolveAnalysisSource(this.store, input));
    const analysis = await timer.measure("analyzeMs", () => runAnalysis(loaded, input, warnings));
    warnings.push(...loaded.semanticIssues);
    const response = {
      ok: true,
      status: "succeeded",
      contextId: loaded.stored.contextId,
      occurrence: {
        occurrence: loaded.occurrenceOrdinal,
        trackIndex: loaded.occurrence.trackIndex,
        groupIndex: loaded.occurrence.groupIndex,
        targetGroupUuid: loaded.occurrence.targetGroupUuid,
        pitchOffsetSemitone: loaded.occurrence.pitchOffsetSemitone ?? 0,
      },
      inputNoteCount: loaded.inputNoteCount,
      melodicNoteCount: loaded.notes.length,
      // noteCount 保持既有含义：只数进入高层音乐推断的音符。
      noteCount: loaded.notes.length,
      breathCount: loaded.breathNotes.length,
      excludedEvents: buildExcludedEvents(loaded, warnings),
      ...analysis,
      breathEvents: buildBreathEvents(loaded, warnings),
      // 请求了和声语境时，把它的证据边界（尤其 evidenceScope:"melody_only"）并入 provenance。
      provenance: HARMONIC_INCLUDES.some((name) => input.include.has(name))
        ? { ...PROVENANCE, harmonicContext: HARMONIC_PROVENANCE }
        : PROVENANCE,
      warnings,
      timings: timer.finish(),
    };
    const compact: Record<string, unknown> = { ...response };
    let truncated = false;
    for (const name of ["breathEvents", "excludedEvents", "scaleDegrees", "phrases"]) {
      const section = compact[name];
      if (!isRecord(section) || !Array.isArray(section.items) || section.items.length <= REPRESENTATIVE_LIST_MAX_ITEMS) continue;
      truncated = true;
      compact[name] = { ...section, items: section.items.slice(0, REPRESENTATIVE_LIST_MAX_ITEMS), itemsTruncated: true };
    }
    if (truncated) {
      try {
        if (!this.artifactStore || !this.sessionId) throw new Error("Analysis detail storage is not configured");
        compact.artifactRef = artifactReference(this.artifactStore.seal({
          kind: "phrase-analysis", schemaVersion: "1", sessionId: this.sessionId,
          payload: { ...response, warnings: warnings.filter((warning) => !["BREATH_EVENTS_TRUNCATED", "EXCLUDED_EVENTS_TRUNCATED", "SCALE_DEGREES_TRUNCATED", "PHRASES_TRUNCATED"].includes(warning.code)) },
        }));
      } catch {
        warnings.push({ code: "ANALYSIS_DETAIL_UNAVAILABLE", message: "Full phrase item lists could not be retained; only representative items are available. Narrow the captured range for complete evidence." });
      }
    }
    return compact;
  }
}

// ---------- 上下文解析（纯数据，与 plan/compare 同模式） ----------

function resolveAnalysisSource(store: SnapshotStore, input: AnalysisInput) {
  const stored = store.get(input.contextId);
  if (!stored) {
    throw unknownContextError(store, input.contextId);
  }
  if (stored.context.kind !== "range") {
    throw codedError(
      "INVALID_CONTEXT",
      'sv_analyze_phrase needs a range context from sv_snapshot_range with include ["notes"]'
    );
  }
  const occurrences = Array.isArray(stored.context.occurrences)
    ? stored.context.occurrences
    : [];
  const { occurrence, ordinal } = selectOccurrenceByOrdinal(
    occurrences,
    input.occurrence,
    {
      eligible: (item) =>
        isRecord(item)
        && Array.isArray(item.noteFingerprints)
        && item.noteFingerprints.length > 0,
      noneCode: "NOTES_NOT_CAPTURED",
      noneMessage:
        'sv_analyze_phrase needs note fingerprints; re-run sv_snapshot_range with include ["notes"]',
      ambiguousMessage:
        "range context has multiple occurrences with notes; pass one occurrence ordinal",
    }
  );
  if (!isRecord(occurrence)) {
    throw codedError("INVALID_CONTEXT", "selected occurrence must be an object");
  }
  const quarterBlick = stored.context.quarterBlick;
  if (typeof quarterBlick !== "number" || !Number.isSafeInteger(quarterBlick) || quarterBlick <= 0) {
    throw codedError("INVALID_CONTEXT", "context is missing a usable SV.QUARTER timebase");
  }
  const timeOffset = finiteNumberOr(occurrence.timeOffsetBlick, 0);
  const pitchOffset = finiteNumberOr(occurrence.pitchOffsetSemitone, 0);
  if (!Number.isInteger(pitchOffset)) {
    throw codedError(
      "INVALID_CONTEXT",
      "occurrence pitchOffsetSemitone must be an integer for MIDI pitch analysis"
    );
  }
  const fingerprints = Array.isArray(occurrence.noteFingerprints)
    ? occurrence.noteFingerprints
    : [];
  const allNotes = fingerprints
    .map((fingerprint) => normalizeAnalysisFingerprint(fingerprint, timeOffset, pitchOffset))
    .sort((left, right) => left.absOnsetBlick - right.absOnsetBlick);
  if (allNotes.length === 0) {
    throw codedError(
      "NOTES_NOT_CAPTURED",
      'the selected occurrence has no note fingerprints; re-run sv_snapshot_range with include ["notes"]'
    );
  }
  const semantics = analyzeVocalEventSequence(allNotes);
  const notes = semantics.events
    .filter((event) => event.melodicEligible)
    .map((event) => requireAnalysisNote(event.note));
  const breathNotes = semantics.events
    .filter((event) => event.semanticRole === "breath_event")
    .map((event) => requireAnalysisNote(event.note));
  const excludedEvents = summarizeExcludedVocalEvents(semantics.events);
  if (notes.length === 0) {
    const error = codedError(
      "NO_MELODIC_NOTES",
      "every captured note is excluded from high-level musical inference; there is no melodic material to analyze"
    );
    error.details = { excludedEvents };
    throw error;
  }
  // meterMarks 供 metricalRoles/chordCandidates 的小节与强拍分区使用。sv_snapshot_range
  // 默认捕获它；缺失时相关 section 如实降级，而不是假设 4/4。
  const meterMarks = Array.isArray(stored.context.meterMarks)
    && stored.context.meterMarks.every(isMeterMark)
      ? stored.context.meterMarks
      : null;
  return {
    stored,
    occurrence,
    occurrenceOrdinal: ordinal,
    inputNoteCount: allNotes.length,
    notes,
    breathNotes,
    semanticIssues: semantics.issues,
    excludedEvents,
    quarterBlick,
    meterMarks,
    hostDeclaredScale: normalizeStoredHostDeclaredScale(occurrence.hostDeclaredScale),
  };
}

function normalizeAnalysisFingerprint(
  value: unknown,
  timeOffset: number,
  pitchOffset: number
): AnalysisNote {
  if (!isRecord(value)) {
    throw codedError("INVALID_CONTEXT", "captured note fingerprint must be an object");
  }
  const indexInGroup = requiredFiniteNumber(value.indexInGroup, "indexInGroup");
  const pitch = requiredFiniteNumber(value.pitch, "pitch");
  const onsetBlick = requiredFiniteNumber(value.onsetBlick, "onsetBlick");
  const durationBlick = requiredFiniteNumber(value.durationBlick, "durationBlick");
  const detuneCents = finiteNumberOr(value.detuneCents, 0);
  return {
    indexInGroup,
    lyrics: value.lyrics,
    pitch: pitch + pitchOffset,
    targetSemitone: pitch + pitchOffset + detuneCents / 100,
    absOnsetBlick: timeOffset + onsetBlick,
    absEndBlick: timeOffset + onsetBlick + durationBlick,
    durationBlick,
  };
}

function requireAnalysisNote(value: Record<string, unknown>): AnalysisNote {
  if (
    typeof value.indexInGroup !== "number"
    || typeof value.pitch !== "number"
    || typeof value.targetSemitone !== "number"
    || typeof value.absOnsetBlick !== "number"
    || typeof value.absEndBlick !== "number"
    || typeof value.durationBlick !== "number"
  ) {
    throw codedError("INVALID_CONTEXT", "normalized analysis note is incomplete");
  }
  return value as AnalysisNote;
}

function requiredFiniteNumber(value: unknown, field: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw codedError("INVALID_CONTEXT", `captured note fingerprint ${field} must be finite`);
  }
  return value;
}

function finiteNumberOr(value: unknown, fallback: number): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

function isMeterMark(value: unknown): value is MeterMark {
  return isRecord(value)
    && typeof value.positionBlick === "number"
    && typeof value.numerator === "number"
    && typeof value.denominator === "number";
}

// 呼吸事件逐项返回：音高字段标 nominalPitch——宿主要求换气音符也有 pitch，
// 但它不是可唱音高，绝不进入调性/音级/统计。三档响应与其他逐项列表共享同一预算。
function buildBreathEvents(loaded: AnalysisLoaded, warnings: Warning[]) {
  const count = loaded.breathNotes.length;
  const cap = REPRESENTATIVE_LIST_MAX_ITEMS;
  if (count > cap) {
    warnings.push({
      code: "BREATH_EVENTS_TRUNCATED",
      message: `breathEvents.items reports the first ${cap} of ${count} breath events; full items require artifactRef.`,
    });
  }
  return {
    count,
    items: loaded.breathNotes.map((note) => ({
      note: note.indexInGroup,
      lyrics: note.lyrics,
      nominalPitch: note.pitch,
      startBlick: note.absOnsetBlick,
      endBlick: note.absEndBlick,
      durationQuarter: note.durationBlick / loaded.quarterBlick,
    })),
    itemsTruncated: false,
  };
}

function buildExcludedEvents(loaded: AnalysisLoaded, warnings: Warning[]) {
  const { count, byRole, items } = loaded.excludedEvents;
  const cap = REPRESENTATIVE_LIST_MAX_ITEMS;
  if (count > cap) {
    warnings.push({
      code: "EXCLUDED_EVENTS_TRUNCATED",
      message: `excludedEvents.items reports the first ${cap} of ${count} excluded events; full items require artifactRef.`,
    });
  }
  return {
    count,
    byRole: { ...byRole },
    items,
    itemsTruncated: false,
  };
}

// ---------- 分析 ----------

function runAnalysis(loaded: AnalysisLoaded, input: AnalysisInput, warnings: Warning[]) {
  const result: Record<string, unknown> = {};
  let bestKey: KeyCandidate | null = null;
  let keyResult: KeyAnalysis | null = null;
  // 和声语境各 section 都依赖调性；用同一次 K-S 检测结果，避免重复计算或结论不一致。
  const needsKey =
    input.include.has("key") ||
    input.include.has("scaleDegrees") ||
    input.include.has("cadence") ||
    input.include.has("tensionResolution");
  if (needsKey) {
    keyResult = analyzeKey(loaded.notes, warnings);
    if (keyResult) {
      keyResult = {
        ...keyResult,
        hostDeclaredScale: loaded.hostDeclaredScale,
        hostScaleComparison: compareHostDeclaredScale(
          loaded.hostDeclaredScale,
          keyResult.bestCandidate
        ),
      };
    }
    bestKey = keyResult?.bestCandidate ?? null;
    if (input.include.has("key")) result.key = keyResult;
  }
  if (input.include.has("scaleDegrees")) {
    result.scaleDegrees = bestKey
      ? scaleDegreesFor(loaded.notes, bestKey, warnings)
      : null;
  }
  if (input.include.has("phrases")) {
    result.phrases = analyzePhrases(loaded, input.phraseGapQuarter, warnings);
  }
  if (input.include.has("statistics")) {
    result.statistics = analyzeStatistics(loaded);
  }
  // ---- P1-A：和声语境。单旋律无法确定真实和弦，各 section 自带 evidenceScope。----
  const harmonicOptions = {
    phraseGapQuarter: input.phraseGapQuarter,
    harmonicWindow: input.harmonicWindow,
    ambiguityThreshold: input.ambiguityThreshold,
    maxChordCandidates: input.maxChordCandidates,
    maxCadenceCandidates: input.maxCadenceCandidates,
    suspensionMinQuarter: input.suspensionMinQuarter,
  };
  if (input.include.has("metricalRoles")) {
    result.metricalRoles = analyzeMetricalRoles(loaded, warnings);
  }
  // cadence 会引用和弦窗口作为佐证，因此先算 chordCandidates。
  let chordSection = null;
  if (input.include.has("chordCandidates") || input.include.has("cadence")) {
    chordSection = analyzeChordCandidates(loaded, harmonicOptions, warnings);
    if (input.include.has("chordCandidates")) result.chordCandidates = chordSection;
  }
  if (input.include.has("cadence")) {
    result.cadence = analyzeCadence(loaded, keyResult, chordSection, harmonicOptions, warnings);
  }
  if (input.include.has("tensionResolution")) {
    result.tensionResolution = analyzeTensionResolution(loaded, keyResult, harmonicOptions, warnings);
  }
  return result;
}

function normalizeStoredHostDeclaredScale(value: unknown): HostDeclaredScale {
  if (
    isRecord(value)
    && value.status === "observed"
    && typeof value.root === "string"
    && typeof value.type === "string"
  ) {
    return { status: "observed", root: value.root, type: value.type };
  }
  if (isRecord(value) && (value.status === "unavailable" || value.status === "invalid")) {
    return { status: value.status };
  }
  return { status: "not_captured" };
}

function compareHostDeclaredScale(
  hostScale: HostDeclaredScale,
  inferred: KeyCandidate
): Record<string, unknown> {
  if (hostScale.status !== "observed") {
    return { status: "not_comparable", reason: hostScale.status };
  }
  // 这里用 SHARP_PITCH_CLASS_NAMES 解析宿主输入。实机 2.2.1 的 SV.scaleNotes
  // 返回 12 个升号音名，因此当前恒能命中。若宿主改为返回 Db 之类的降号拼写，
  // 等价调性会退化成 unsupported_root；那时应增加同音异名归一，而不是放宽比较。
  // PROVENANCE.enharmonicSpelling 只描述本模块的输出拼写，不覆盖这条输入依赖。
  const tonicPitchClass = SHARP_PITCH_CLASS_NAMES.indexOf(hostScale.root);
  const mode = hostScale.type === "Major"
    ? "major"
    : hostScale.type === "NaturalMinor"
      ? "minor"
      : null;
  if (tonicPitchClass < 0) {
    return { status: "not_comparable", reason: "unsupported_root" };
  }
  if (mode === null) {
    return { status: "not_comparable", reason: "unsupported_mode" };
  }
  return {
    status:
      tonicPitchClass === inferred.tonicPitchClass && mode === inferred.mode
        ? "matched"
        : "different",
    host: { tonicPitchClass, tonic: hostScale.root, mode },
    inferred: {
      tonicPitchClass: inferred.tonicPitchClass,
      tonic: inferred.tonic,
      mode: inferred.mode,
    },
  };
}

// K-K 调性排序器：style-profile 复用（导出）。输入音符需带 pitch/durationBlick。
export function analyzeKey(notes: AnalysisNote[], warnings: Warning[]): KeyAnalysis | null {
  // 时值加权音级直方图：每个音级累计 blick 时长。
  const histogram = new Array(12).fill(0);
  for (const note of notes) {
    histogram[((note.pitch % 12) + 12) % 12] += note.durationBlick;
  }
  // 单一音级无法定调：Pearson 仍可计算但排序毫无意义，如实降级而不是给假候选。
  if (histogram.filter((weight) => weight > 0).length < 2) {
    warnings.push({
      code: "INSUFFICIENT_PITCH_VARIETY",
      message: "fewer than two distinct pitch classes; key detection is not meaningful.",
    });
    return null;
  }
  const candidates: KeyCandidate[] = [];
  const profiles: ReadonlyArray<readonly ["major" | "minor", readonly number[]]> = [
    ["major", KK_MAJOR],
    ["minor", KK_MINOR],
  ];
  for (let tonic = 0; tonic < 12; tonic += 1) {
    for (const [mode, profile] of profiles) {
      const rotated: number[] = new Array(12);
      for (let degree = 0; degree < 12; degree += 1) {
        rotated[(tonic + degree) % 12] = profile[degree];
      }
      candidates.push({
        tonicPitchClass: tonic,
        tonic: SHARP_PITCH_CLASS_NAMES[tonic] ?? String(tonic),
        mode,
        correlation: pearson(histogram, rotated),
      });
    }
  }
  candidates.sort((left, right) => right.correlation - left.correlation);
  const best = candidates[0];
  const marginFromNext = best.correlation - candidates[1].correlation;
  return {
    bestCandidate: best,
    candidates: candidates.slice(0, TOP_CANDIDATES),
    marginFromNext,
    confidence: {
      score: marginFromNext,
      kind: "normalized_margin",
      calibrated: false,
      note: "margin between the top two Pearson correlations; relative major/minor ambiguity is expected on short melodic contexts.",
    },
    enharmonicSpelling: "sharps_only",
  };
}

function scaleDegreesFor(
  notes: AnalysisNote[],
  key: KeyCandidate,
  warnings: Warning[]
) {
  const scale = key.mode === "major" ? MAJOR_SCALE : NATURAL_MINOR_SCALE;
  const degreeByOffset = new Map<number, number>(
    scale.map((offset, index) => [offset, index + 1])
  );
  const items = notes.map((note) => {
    const pitchClass = ((note.pitch % 12) + 12) % 12;
    const offset = (pitchClass - key.tonicPitchClass + 12) % 12;
    const degree = degreeByOffset.get(offset) ?? null;
    return {
      note: note.indexInGroup,
      lyrics: note.lyrics,
      pitch: note.pitch,
      pitchClass: SHARP_PITCH_CLASS_NAMES[pitchClass],
      degree,
      inScale: degree !== null,
    };
  });
  const nonDiatonicNotes = items.filter((item) => !item.inScale).map((item) => item.note);
  // 汇总各模式都返回：时值无关的音级直方图与非调内计数，便于不展开逐音符也能判断调性贴合度。
  const degreeHistogram = Object.create(null);
  for (const item of items) {
    const bucket = item.degree === null ? "chromatic" : String(item.degree);
    degreeHistogram[bucket] = (degreeHistogram[bucket] ?? 0) + 1;
  }
  const base = {
    relativeTo: { tonic: key.tonic, mode: key.mode },
    summary: {
      noteCount: items.length,
      inScaleCount: items.length - nonDiatonicNotes.length,
      nonDiatonicCount: nonDiatonicNotes.length,
      degreeHistogram,
    },
  };
  const cap = REPRESENTATIVE_LIST_MAX_ITEMS;
  if (items.length > cap) {
    warnings.push({
      code: "SCALE_DEGREES_TRUNCATED",
      message: `scaleDegrees.items reports the first ${cap} of ${items.length} notes; full items require artifactRef.`,
    });
  }
  return {
    ...base,
    items,
    itemsTruncated: false,
    nonDiatonicNotes,
  };
}

function analyzePhrases(
  loaded: AnalysisLoaded,
  phraseGapQuarter: number,
  warnings: Warning[]
) {
  const gapBlick = Math.max(1, Math.round(phraseGapQuarter * loaded.quarterBlick));
  const phrases = segmentPhrases(loaded.notes, gapBlick);
  const items = phrases.map((phrase, index) => {
    const first = phrase.notes[0];
    const last = phrase.notes[phrase.notes.length - 1];
    const next = phrases[index + 1]?.notes[0] ?? null;
    const pitches = phrase.notes.map((note) => note.pitch);
    return {
      index,
      noteCount: phrase.notes.length,
      firstNote: first.indexInGroup,
      lastNote: last.indexInGroup,
      startBlick: first.absOnsetBlick,
      endBlick: last.absEndBlick,
      durationQuarter: (last.absEndBlick - first.absOnsetBlick) / loaded.quarterBlick,
      climax: {
        note: phrase.climax.indexInGroup,
        lyrics: phrase.climax.lyrics,
        pitch: phrase.climax.pitch,
      },
      ambitusSemitones: Math.max(...pitches) - Math.min(...pitches),
      restAfterBlick: next ? Math.max(0, next.absOnsetBlick - last.absEndBlick) : null,
    };
  });
  // 各模式共有的聚合摘要：compact 不展开逐乐句 items 时仍能判断切分结果的规模与形状。
  const noteCounts = items.map((item) => item.noteCount);
  const durations = items.map((item) => item.durationQuarter);
  const summary = {
    totalNotes: noteCounts.reduce((sum, value) => sum + value, 0),
    noteCount: { min: Math.min(...noteCounts), max: Math.max(...noteCounts) },
    durationQuarter: { min: Math.min(...durations), max: Math.max(...durations) },
  };
  const cap = REPRESENTATIVE_LIST_MAX_ITEMS;
  if (items.length > cap) {
    warnings.push({
      code: "PHRASES_TRUNCATED",
      message: `phrases.items reports the first ${cap} of ${items.length} phrases; full items require artifactRef.`,
    });
  }
  return {
    phraseGapQuarter,
    count: items.length,
    summary,
    items,
    itemsTruncated: false,
  };
}

// 音域/音程/节奏/休止统计：style-profile 复用（导出）。输入需带 pitch/durationBlick/
// absOnsetBlick/absEndBlick 与 quarterBlick。
export function analyzeStatistics(loaded: StatisticsLoaded): StatisticsResult {
  const pitches = loaded.notes.map((note) => note.pitch).sort((left, right) => left - right);
  const durationsQuarter = loaded.notes
    .map((note) => note.durationBlick / loaded.quarterBlick)
    .sort((left, right) => left - right);
  const intervals = [];
  const rests = [];
  for (let index = 1; index < loaded.notes.length; index += 1) {
    intervals.push(loaded.notes[index].pitch - loaded.notes[index - 1].pitch);
    const gap = loaded.notes[index].absOnsetBlick - loaded.notes[index - 1].absEndBlick;
    if (gap > 0) rests.push(gap);
  }
  const intervalHistogram = Object.create(null);
  for (const interval of intervals) {
    const key = String(Math.max(-24, Math.min(24, interval)));
    intervalHistogram[key] = (intervalHistogram[key] ?? 0) + 1;
  }
  return {
    register: {
      minPitch: pitches[0],
      maxPitch: pitches[pitches.length - 1],
      medianPitch: median(pitches),
      ambitusSemitones: pitches[pitches.length - 1] - pitches[0],
    },
    intervals: {
      count: intervals.length,
      histogram: intervalHistogram,
      stepwiseRatio:
        intervals.length > 0
          ? intervals.filter((interval) => Math.abs(interval) <= 2).length / intervals.length
          : null,
    },
    rhythm: {
      minDurationQuarter: durationsQuarter[0],
      maxDurationQuarter: durationsQuarter[durationsQuarter.length - 1],
      medianDurationQuarter: median(durationsQuarter),
      sustainCount: durationsQuarter.filter((duration) => duration >= 2).length,
    },
    rests: {
      count: rests.length,
      totalQuarter: rests.reduce((sum, rest) => sum + rest, 0) / loaded.quarterBlick,
      longestQuarter: rests.length > 0 ? Math.max(...rests) / loaded.quarterBlick : null,
    },
  };
}

// ---------- 统计小工具 ----------

function pearson(left: readonly number[], right: readonly number[]): number {
  const n = left.length;
  const meanLeft = left.reduce((sum, value) => sum + value, 0) / n;
  const meanRight = right.reduce((sum, value) => sum + value, 0) / n;
  let numerator = 0;
  let leftEnergy = 0;
  let rightEnergy = 0;
  for (let index = 0; index < n; index += 1) {
    const deltaLeft = left[index] - meanLeft;
    const deltaRight = right[index] - meanRight;
    numerator += deltaLeft * deltaRight;
    leftEnergy += deltaLeft ** 2;
    rightEnergy += deltaRight ** 2;
  }
  const denominator = Math.sqrt(leftEnergy * rightEnergy);
  return denominator > 0 ? numerator / denominator : 0;
}

function median(sortedAscending: readonly number[]): number {
  const n = sortedAscending.length;
  return n % 2 === 1
    ? sortedAscending[(n - 1) / 2]
    : (sortedAscending[n / 2 - 1] + sortedAscending[n / 2]) / 2;
}

// ---------- 请求校验 ----------

function isHarmonicWindow(value: unknown): value is HarmonicWindow {
  return HARMONIC_WINDOW_SIZES.some((candidate) => candidate === value);
}

function normalizeAnalyzeRequest(request: unknown): AnalysisInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  assertKnownKeys(
    request,
    [
      "contextId",
      "occurrence",
      "include",
      "phraseGapQuarter",
      "harmonicWindow",
      "ambiguityThreshold",
      "maxChordCandidates",
      "maxCadenceCandidates",
      "suspensionMinQuarter",
    ],
    "request"
  );
  if (typeof request.contextId !== "string" || request.contextId.length === 0) {
    throw codedError("INVALID_ARGUMENTS", "contextId must be a non-empty string");
  }
  const occurrence = request.occurrence;
  if (
    occurrence !== undefined
    && (typeof occurrence !== "number" || !Number.isSafeInteger(occurrence) || occurrence < 0)
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "occurrence must be a non-negative occurrence ordinal when provided"
    );
  }
  let include: Set<AnalysisInclude>;
  if (request.include === undefined) {
    include = new Set(DEFAULT_INCLUDES);
  } else {
    if (
      !Array.isArray(request.include)
      || request.include.length === 0
      || !request.include.every(isAnalysisInclude)
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `include must be a non-empty array from ${PHRASE_ANALYSIS_INCLUDES.join(", ")}`
      );
    }
    include = new Set(request.include);
  }
  const phraseGapQuarter = normalizePhraseGapQuarter(request.phraseGapQuarter);
  const rawHarmonicWindow = request.harmonicWindow;
  if (rawHarmonicWindow !== undefined && !isHarmonicWindow(rawHarmonicWindow)) {
    throw codedError("INVALID_ARGUMENTS", 'harmonicWindow must be "bar" or "half_bar"');
  }
  const harmonicWindow =
    rawHarmonicWindow ?? PHRASE_ANALYSIS_OPTION_POLICY.harmonicWindow.default;
  const ambiguityPolicy = PHRASE_ANALYSIS_OPTION_POLICY.ambiguityThreshold;
  const ambiguityThreshold = request.ambiguityThreshold ?? ambiguityPolicy.default;
  if (
    typeof ambiguityThreshold !== "number"
    || !Number.isFinite(ambiguityThreshold)
    || ambiguityThreshold < ambiguityPolicy.minimum
    || ambiguityThreshold > ambiguityPolicy.maximum
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `ambiguityThreshold must be a number between ${ambiguityPolicy.minimum} and ${ambiguityPolicy.maximum}`
    );
  }
  const chordPolicy = PHRASE_ANALYSIS_OPTION_POLICY.maxChordCandidates;
  const maxChordCandidates = request.maxChordCandidates ?? chordPolicy.default;
  if (
    typeof maxChordCandidates !== "number"
    || !Number.isSafeInteger(maxChordCandidates)
    || maxChordCandidates < chordPolicy.minimum
    || maxChordCandidates > chordPolicy.maximum
  ) {
    // 下限 2：歧义案例必须能返回至少两个候选，不允许把最高分写成唯一事实。
    throw codedError(
      "INVALID_ARGUMENTS",
      `maxChordCandidates must be an integer between ${chordPolicy.minimum} and ${chordPolicy.maximum}`
    );
  }
  const cadencePolicy = PHRASE_ANALYSIS_OPTION_POLICY.maxCadenceCandidates;
  const maxCadenceCandidates = request.maxCadenceCandidates ?? cadencePolicy.default;
  if (
    typeof maxCadenceCandidates !== "number"
    || !Number.isSafeInteger(maxCadenceCandidates)
    || maxCadenceCandidates < cadencePolicy.minimum
    || maxCadenceCandidates > cadencePolicy.maximum
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `maxCadenceCandidates must be an integer between ${cadencePolicy.minimum} and ${cadencePolicy.maximum}`
    );
  }
  const suspensionPolicy = PHRASE_ANALYSIS_OPTION_POLICY.suspensionMinQuarter;
  const suspensionMinQuarter = request.suspensionMinQuarter ?? suspensionPolicy.default;
  if (
    typeof suspensionMinQuarter !== "number"
    || !Number.isFinite(suspensionMinQuarter)
    || suspensionMinQuarter < suspensionPolicy.minimum
    || suspensionMinQuarter > suspensionPolicy.maximum
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `suspensionMinQuarter must be a number between ${suspensionPolicy.minimum} and ${suspensionPolicy.maximum}`
    );
  }
  return {
    contextId: request.contextId,
    occurrence,
    include,
    phraseGapQuarter,
    harmonicWindow,
    ambiguityThreshold,
    maxChordCandidates,
    maxCadenceCandidates,
    suspensionMinQuarter,
  };
}

function isAnalysisInclude(value: unknown): value is AnalysisInclude {
  return typeof value === "string"
    && PHRASE_ANALYSIS_INCLUDES.some((candidate) => candidate === value);
}
