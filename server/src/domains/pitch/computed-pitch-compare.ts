import { getStoredComputedPitch } from "../../context/musical-range.js";
import type { TempoMark } from "../../foundation/musical-time.js";
import type { RangeOccurrence } from "../../context/scope-source.js";
import type { SnapshotEntry, SnapshotStore } from "../../context/snapshot.js";
import { secondsAtBlick } from "../../foundation/musical-time.js";
import {
  buildUniformSecondsGrid,
  compareUniformSecondsGridAxes,
  type ReadyUniformSecondsGrid,
} from "./techniques/time-grid.js";
import { ServiceTiming } from "../../foundation/service-timing.js";
import { selectOccurrenceByOrdinal } from "../../context/scope-source.js";
import {
  analyzeVocalEventSequence,
  summarizeExcludedVocalEvents,
} from "../../contracts/vocal-event-semantics.js";
import { unknownContextError } from "../../context/snapshot.js";
import { codedError } from "../../foundation/coded-error.js";
import { assertKnownKeys } from "../../contracts/assert-known-keys.js";
import { checkedInteger, checkedNumber } from "../../foundation/request-number.js";
import { isRecord } from "../../contracts/value-shape.js";

// sv_compare_computed_pitch：客观演唱分析（音准 / 颤音 / 转换 / 异常区段）。
//
// 关键契约：
// - 纯内存只读服务。只读取 sv_snapshot_range 已存的 computed-pitch 序列与音符指纹，
//   不进入 ExecutionCoordinator，也绝不访问宿主——"调前"曲线一旦编辑就无法重采样，
//   因此 before/after 都必须来自已存快照。
// - null 帧是一等公民：官方 getComputedPitchForGroup 对无音高处返回 null、处理未完成
//   返回空数组（上游归一化为全 null）。null 不进数值统计，只计入 coverage 证据。
// - 音准与颤音是两个指标族：带颤音的长音以稳态段均值（centerErrorCent）为准；
//   逐帧误差只作诊断，绝不把健康颤音误报成跑调。
// - anomalySegments 默认按 startBlick 时间顺序返回并显式声明 sortBy；
//   sortBy:"severity" 才按峰值降序。无论排序方式，top 恒为最严重段，截断不吞掉它。
// - 低覆盖率必须显式警告：有效帧占比低于 lowCoverageWarnRatio（默认 0.5）时发
//   LOW_COMPUTED_PITCH_COVERAGE，避免把低样本统计误当成可靠结论。
// - 颤音只能从 computed pitch 测量：Note 属性里的 dF0Vbr/fF0Vbr 等是官方标注的
//   version-1-only 字段，v2 工程不可移植，本服务不读取。
// - 所有阈值默认值是工程启发，未经真实宿主校准（HANDOFF §8.10）；响应里如实标注。
export const COMPARE_ANALYSIS_DEFAULTS = Object.freeze({
  minValidFramesPerNote: 8,
  edgeExclusionRatio: 0.15,
  centerMinFrames: 4,
  lowCoverageWarnRatio: 0.5,
  vibrato: Object.freeze({
    minWindowFrames: 24,
    hzRange: Object.freeze([3.5, 8.5]),
    minPeakCorrelation: 0.35,
  }),
  transition: Object.freeze({
    arrivalBandCent: 20,
    settleBandCent: 12,
    holdFrames: 3,
    windowMs: 300,
  }),
  anomalyThresholdCent: 50,
});
export const COMPUTED_PITCH_COMPARE_MODES = Object.freeze([
  "compare_to_target",
  "compare_contexts",
]);
export const COMPUTED_PITCH_COMPARE_REQUEST_POLICY = Object.freeze({
  metrics: Object.freeze({
    perNote: Object.freeze({ default: true }),
    vibrato: Object.freeze({ default: true }),
    transitions: Object.freeze({ default: true }),
    maxTransitions: Object.freeze({ minimum: 1, maximum: 2_000, default: 20 }),
    anomalySegments: Object.freeze({ default: true }),
  }),
  anomalySortBy: Object.freeze({ default: "startBlick" }),
  analysis: Object.freeze({
    minValidFramesPerNote: Object.freeze({ minimum: 1, maximum: 2_000 }),
    edgeExclusionRatio: Object.freeze({ minimum: 0, maximum: 0.4 }),
    centerMinFrames: Object.freeze({ minimum: 1, maximum: 2_000 }),
    lowCoverageWarnRatio: Object.freeze({ minimum: 0, maximum: 1 }),
    anomalyThresholdCent: Object.freeze({ minimum: 1, maximum: 1_200 }),
    vibrato: Object.freeze({
      minWindowFrames: Object.freeze({ minimum: 4, maximum: 2_000 }),
      hzRange: Object.freeze({ length: 2, minimum: 0.5, maximum: 20 }),
      minPeakCorrelation: Object.freeze({ minimum: 0, maximum: 1 }),
    }),
    transition: Object.freeze({
      arrivalBandCent: Object.freeze({ minimum: 1, maximum: 1_200 }),
      settleBandCent: Object.freeze({ minimum: 1, maximum: 1_200 }),
      holdFrames: Object.freeze({ minimum: 1, maximum: 50 }),
      windowMs: Object.freeze({ minimum: 20, maximum: 5_000 }),
    }),
  }),
});
const MAX_ANOMALY_SEGMENTS = 10;
const MAX_PER_NOTE_ITEMS = 200;
const SEMITONE_DELTA_THRESHOLDS = Object.freeze(["0.01", "0.05", "0.10"]);
// 阈值的数值形式紧挨着它的字符串来源：解析结果恒定，没有理由每次统计都重建一遍。
const SEMITONE_DELTA_THRESHOLD_PAIRS = Object.freeze(
  SEMITONE_DELTA_THRESHOLDS.map((key) => [key, Number(key)] as const)
);
export const ANOMALY_SORT_MODES = Object.freeze(["startBlick", "severity"]);
const TIME_GRID_BOUNDARY_EPSILON_SECONDS = 1e-9;

const PROVENANCE = Object.freeze({
  pitchSource: "computedPitch",
  pitchBasis: "observed",
  specialLyrics: "official_v2_manual_enter_notes",
  derivedMetrics: Object.freeze(["summary", "center", "vibrato", "transitions", "anomalySegments"]),
  thresholdBasis: "engineering_heuristic_requires_host_calibration",
  noteVibratoAttributes: "not_used_version1_only_fields",
  timeGrid: "uniform_seconds_linear_within_finite_run",
  perception: "human_only",
});

type Warning = { code: string; message: string; [key: string]: unknown };
type AnomalySortMode = (typeof ANOMALY_SORT_MODES)[number];

interface CompareMetrics {
  perNote: boolean;
  vibrato: boolean;
  transitions: boolean;
  maxTransitions: number;
  anomalySegments: boolean;
}

interface VibratoParams {
  minWindowFrames: number;
  hzRange: [number, number];
  minPeakCorrelation: number;
}

interface TransitionParams {
  arrivalBandCent: number;
  settleBandCent: number;
  holdFrames: number;
  windowMs: number;
}

interface AnalysisParams {
  minValidFramesPerNote: number;
  edgeExclusionRatio: number;
  centerMinFrames: number;
  lowCoverageWarnRatio: number;
  vibrato: VibratoParams;
  transition: TransitionParams;
  anomalyThresholdCent: number;
}

interface CompareSideInput { contextId: string; occurrence?: number }
interface CompareRequestBase {
  metrics: CompareMetrics;
  analysis: AnalysisParams;
  anomalySortBy: AnomalySortMode;
}
interface TargetCompareInput extends CompareRequestBase {
  mode: "compare_to_target";
  contextId: string;
  occurrence?: number;
}
interface ContextsCompareInput extends CompareRequestBase {
  mode: "compare_contexts";
  before: CompareSideInput;
  after: CompareSideInput;
}
type CompareInput = TargetCompareInput | ContextsCompareInput;

interface NoteFingerprint extends Record<string, unknown> {
  indexInGroup: number;
  onsetBlick: number;
  durationBlick: number;
  pitch: number;
  detuneCents?: number;
  lyrics: unknown;
}
interface CompareOccurrence extends RangeOccurrence {
  occurrence: number;
  noteFingerprints?: NoteFingerprint[];
  pitchOffsetSemitone?: number;
}
interface ComputedPitchSeries extends Record<string, unknown> {
  startBlick: number;
  intervalBlick: number;
  frames: number;
  values: Array<number | null>;
  evidence?: { nullFrameIndices?: number[]; observedFrames?: number };
  source?: { finiteFrames?: number };
}
interface CompareContext extends Record<string, unknown> {
  kind: "range";
  quarterBlick: number;
  tempoMarks: TempoMark[];
  occurrences: CompareOccurrence[];
  computedPitchByOccurrence: Record<number, ComputedPitchSeries>;
}
interface CompareStored extends SnapshotEntry {
  observedAt?: unknown;
  snapshotToken?: unknown;
  context: CompareContext;
}
interface CompareSource {
  stored: CompareStored;
  occurrence: CompareOccurrence;
  ordinal: number;
  series: ComputedPitchSeries;
}

interface NoteSpan extends Record<string, unknown> {
  indexInGroup: number;
  lyrics: unknown;
  targetSemitone: number;
  absOnsetBlick: number;
  absEndBlick: number;
  onsetSeconds: number;
  endSeconds: number;
  durationBlick: number;
}
interface PitchFrame {
  frameIndex: number;
  blick: number;
  seconds: number;
  value: number | null;
}
type FinitePitchFrame = PitchFrame & { value: number };
interface FrameCent { blick: number; cents: number }
interface TargetFrameData {
  perSpan: PitchFrame[][];
  frameCents: Array<FrameCent | null>;
  finiteFrames: number;
  excludedFiniteFrameCount: number;
  framesOutsideNotes: number;
  excludedFrameCount: number;
  eligibleFrameCount: number;
}
interface NoteSpanPartition {
  inputNoteCount: number;
  melodicSpans: NoteSpan[];
  excludedSpans: NoteSpan[];
  excludedEvents: ReturnType<typeof summarizeExcludedVocalEvents>;
}
interface NoteAnalysis {
  frameCount: number;
  validFrameCount: number;
  coverage: number;
  status?: "ok" | "insufficient_data";
  framewise?: Record<string, number>;
  center?:
    | {
        status: "ok";
        stableFrameCount: number;
        valueSemitone: number;
        errorCent?: number;
      }
    | {
        status: "insufficient_data";
        stableFrameCount: number;
      };
  vibrato?: ReturnType<typeof detectVibrato>;
}
interface AnomalySegment {
  startFrameIndex: number;
  startBlick: number;
  endFrameIndex?: number;
  endBlick?: number;
  peakAbsCent: number;
  frames: number;
}
interface PartialFrameData { finiteFrames: number; framesOutsideNotes: number }
interface CompareServiceOptions { store?: SnapshotStore; now?: () => number }

export class ComputedPitchCompareService {
  declare readonly store: SnapshotStore;
  declare readonly now: () => number;

  constructor({ store, now = () => Date.now() }: CompareServiceOptions = {}) {
    if (!store) throw new Error("ComputedPitchCompareService requires the shared SnapshotStore");
    this.store = store;
    this.now = now;
  }

  async compare(request: unknown = {}) {
    const timer = new ServiceTiming({
      now: this.now,
      phaseNames: ["loadMs", "statsMs", "detectMs"],
    });
    const input = normalizeCompareRequest(request);
    // 纯内存服务：不进入协调器；coordinatorQueueMs/operationMs 恒为 0，如实报告。
    timer.requestCoordinator();
    const warnings: Warning[] = [];
    const result = input.mode === "compare_to_target"
      ? await runTargetAnalysis(
          await timer.measure("loadMs", async () => loadTargetSource(this.store, input)),
          input,
          warnings,
          timer
        )
      : await runContextsAnalysis(
          await timer.measure("loadMs", async () => loadContextsSources(this.store, input)),
          input,
          warnings,
          timer
        );
    return {
      ...result,
      warnings,
      provenance: PROVENANCE,
      timings: timer.finish(),
    };
  }
}

// ---------- 上下文与 occurrence 解析（纯数据） ----------

function loadTargetSource(store: SnapshotStore, input: TargetCompareInput): CompareSource {
  const source = resolveCompareSource(store, input.contextId, input.occurrence, "request");
  return { ...source };
}

function loadContextsSources(store: SnapshotStore, input: ContextsCompareInput) {
  const before = resolveCompareSource(
    store,
    input.before.contextId,
    input.before.occurrence,
    "before"
  );
  const after = resolveCompareSource(store, input.after.contextId, input.after.occurrence, "after");
  // 两侧必须共享同一采样栅格：过去的曲线无法重采样，栅格不同就不存在诚实的逐帧对齐。
  const grids = [before.series, after.series];
  if (
    grids[0].startBlick !== grids[1].startBlick ||
    grids[0].intervalBlick !== grids[1].intervalBlick ||
    grids[0].frames !== grids[1].frames
  ) {
    const error = codedError(
      "ALIGNMENT_UNSUPPORTED",
      "before/after computed-pitch grids differ; re-snapshot both with identical computedPitchSampling"
    );
    error.details = {
      before: pickGrid(grids[0]),
      after: pickGrid(grids[1]),
    };
    throw error;
  }
  if (before.stored.context.quarterBlick !== after.stored.context.quarterBlick) {
    throw codedError(
      "ALIGNMENT_UNSUPPORTED",
      "before/after contexts use different SV.QUARTER timebases and cannot be compared"
    );
  }
  return { before, after };
}

function resolveCompareSource(
  store: SnapshotStore,
  contextId: string,
  requestedOrdinal: number | undefined,
  label: string
): CompareSource {
  const rawStored = store.get(contextId);
  if (!rawStored) {
    throw unknownContextError(store, contextId, label);
  }
  if (rawStored.context?.kind !== "range") {
    throw codedError(
      "INVALID_CONTEXT",
      `${label} context must come from sv_snapshot_range with include ["computedPitch"]`
    );
  }
  const stored = rawStored as CompareStored;
  const map = stored.context.computedPitchByOccurrence;
  const occurrences = Array.isArray(stored.context.occurrences) ? stored.context.occurrences : [];
  if (!map) {
    throw codedError(
      "COMPUTED_PITCH_NOT_CAPTURED",
      `${label} context has no stored computed pitch; re-run sv_snapshot_range with include ["computedPitch"]`
    );
  }
  // 候选判据是"该 occurrence 捕获了 computed pitch"——与其它分析器的"有音符指纹"
  // 不同，因此判据由调用方给出而不是写进选择器。显式点名一个没有 computed pitch 的
  // occurrence 与越界是两回事：前者存在但这项分析用不了。
  const { occurrence, ordinal } = selectOccurrenceByOrdinal<CompareOccurrence>(
    occurrences,
    requestedOrdinal,
    {
    eligible: (item) => Object.hasOwn(map, item.occurrence),
    noneCode: "COMPUTED_PITCH_NOT_CAPTURED",
    noneMessage: `${label} context captured no computed pitch for any occurrence`,
    ambiguousMessage: `${label} context has multiple occurrences with computed pitch; pass one occurrence ordinal`,
    ineligibleCode: "COMPUTED_PITCH_NOT_CAPTURED",
    ineligibleMessage: `${label} occurrence exists but captured no computed pitch; re-run sv_snapshot_range with include ["computedPitch"]`,
    }
  );
  const series = getStoredComputedPitch(stored, ordinal) as ComputedPitchSeries | null;
  if (!series) {
    throw codedError(
      "COMPUTED_PITCH_NOT_CAPTURED",
      `${label} occurrence has no stored computed pitch; re-run sv_snapshot_range with include ["computedPitch"]`
    );
  }
  return { stored, occurrence, ordinal, series };
}

// ---------- compare_to_target ----------

async function runTargetAnalysis(
  loaded: CompareSource,
  input: TargetCompareInput,
  warnings: Warning[],
  timer: ServiceTiming
) {
  const { stored, occurrence, ordinal, series } = loaded;
  const context = stored.context;
  const grid = buildAnalysisGrid(series, context, "request");
  const partition = buildNoteSpanPartition(occurrence, context);
  if (partition.inputNoteCount === 0) {
    throw codedError(
      "NOTES_NOT_CAPTURED",
      'compare_to_target needs note fingerprints; re-run sv_snapshot_range with include ["notes","computedPitch"]'
    );
  }
  if (partition.melodicSpans.length === 0) {
    throw noMelodicEvidence(partition);
  }
  const spans = partition.melodicSpans;
  const params = input.analysis;
  const sampling = buildSamplingBlock(series, grid, params, warnings);

  const base = await timer.measure("statsMs", async () => {
    const frameData = buildTargetFrameData(grid, spans, partition.excludedSpans);
    const cents = frameData.frameCents
      .filter((frame): frame is FrameCent => frame !== null)
      .map((frame) => frame.cents);
    if (cents.length === 0) {
      throw insufficientComputedPitch(grid, frameData);
    }
    return { frameData, summary: buildTargetSummary(grid, frameData, cents) };
  });
  warnLowCoverage(base.summary.coverage, params, warnings);

  const detail = await timer.measure("detectMs", async () => {
    const anomalies = input.metrics.anomalySegments
      ? collectAnomalySegments(base.frameData.frameCents, params.anomalyThresholdCent)
      : null;
    const perNote = input.metrics.perNote
      ? buildPerNoteItems(spans, base.frameData.perSpan, params, grid, {
          vibrato: input.metrics.vibrato,
          warnings,
        })
      : null;
    const transitions = input.metrics.transitions
      ? buildTransitions(
          spans,
          base.frameData.perSpan,
          params,
          input.metrics.maxTransitions
        )
      : null;
    if (transitions?.truncated) {
      warnings.push({
        code: "TRANSITIONS_TRUNCATED",
        message: `transitions returns ${transitions.returned} of ${transitions.count} items; raise metrics.maxTransitions or narrow the snapshot range for more detail.`,
      });
    }
    return { anomalies, perNote, transitions };
  });

  return {
    ok: true,
    status: "succeeded",
    mode: "compare_to_target",
    contextId: stored.contextId,
    occurrence: publicOccurrence(occurrence, ordinal),
    inputNoteCount: partition.inputNoteCount,
    melodicNoteCount: spans.length,
    excludedEvents: partition.excludedEvents,
    sampling,
    summary: base.summary,
    ...(detail.perNote ? { perNote: detail.perNote } : {}),
    ...(detail.transitions ? { transitions: detail.transitions } : {}),
    analysis: publicAnalysisParams(params),
    ...(detail.anomalies
      ? { anomalySegments: emitAnomalies(detail.anomalies, input.anomalySortBy) }
      : {}),
  };
}

function buildNoteSpans(
  occurrence: CompareOccurrence,
  context: CompareContext
): NoteSpan[] {
  const timeOffset = occurrence.timeOffsetBlick ?? 0;
  const pitchOffset = occurrence.pitchOffsetSemitone ?? 0;
  return (occurrence.noteFingerprints ?? [])
    .map((fingerprint) => {
      const absOnsetBlick = timeOffset + fingerprint.onsetBlick;
      const absEndBlick = absOnsetBlick + fingerprint.durationBlick;
      return {
        indexInGroup: fingerprint.indexInGroup,
        lyrics: fingerprint.lyrics,
        // 目标音高 = note MIDI + detune(cent→半音) + reference pitchOffset（官方 getPitchOffset 语义）。
        targetSemitone:
          fingerprint.pitch + (fingerprint.detuneCents ?? 0) / 100 + pitchOffset,
        absOnsetBlick,
        absEndBlick,
        onsetSeconds: secondsAtBlick(
          context.tempoMarks,
          context.quarterBlick,
          absOnsetBlick
        ) as number,
        endSeconds: secondsAtBlick(
          context.tempoMarks,
          context.quarterBlick,
          absEndBlick
        ) as number,
        durationBlick: fingerprint.durationBlick,
      };
    })
    .sort((left, right) => left.absOnsetBlick - right.absOnsetBlick);
}

function buildNoteSpanPartition(
  occurrence: CompareOccurrence,
  context: CompareContext
): NoteSpanPartition {
  const inputSpans = buildNoteSpans(occurrence, context);
  const sequence = analyzeVocalEventSequence(inputSpans);
  const melodicSpans = sequence.events
    .filter((event) => event.melodicEligible)
    .map((event) => event.note as NoteSpan);
  const excludedSpans = sequence.events
    .filter((event) => !event.melodicEligible)
    .map((event) => event.note as NoteSpan);
  return {
    inputNoteCount: inputSpans.length,
    melodicSpans,
    excludedSpans,
    excludedEvents: summarizeExcludedVocalEvents(sequence.events),
  };
}

function buildExcludedFrameMask(grid: ReadyUniformSecondsGrid, spans: NoteSpan[]) {
  const frameCount = grid.frames;
  const mask = new Uint8Array(frameCount);
  let count = 0;
  for (const span of spans) {
    if (!Number.isFinite(span.onsetSeconds) || !Number.isFinite(span.endSeconds)) continue;
    const start = Math.max(
      0,
      Math.ceil(
        (span.onsetSeconds - grid.timeSeconds[0]) / grid.sampleIntervalSeconds -
          TIME_GRID_BOUNDARY_EPSILON_SECONDS
      )
    );
    const end = Math.min(
      frameCount,
      Math.ceil(
        (span.endSeconds - grid.timeSeconds[0]) / grid.sampleIntervalSeconds -
          TIME_GRID_BOUNDARY_EPSILON_SECONDS
      )
    );
    for (let index = start; index < end; index += 1) {
      if (mask[index] === 1) continue;
      mask[index] = 1;
      count += 1;
    }
  }
  return { mask, count };
}

function buildTargetFrameData(
  grid: ReadyUniformSecondsGrid,
  spans: NoteSpan[],
  excludedSpans: NoteSpan[] = []
): TargetFrameData {
  const perSpan: PitchFrame[][] = spans.map(() => []);
  const frameCents: Array<FrameCent | null> = new Array(grid.values.length).fill(null);
  let finiteFrames = 0;
  let excludedFiniteFrameCount = 0;
  let framesOutsideNotes = 0;
  let excludedFrameCount = 0;
  // 帧与 span 都按时间单调，单指针扫描；组内音符不重叠（官方编辑器语义）。
  let cursor = 0;
  let excludedCursor = 0;
  for (let index = 0; index < grid.values.length; index += 1) {
    const seconds = grid.timeSeconds[index];
    const blick = Math.round(grid.blicks[index]);
    const value = grid.values[index];
    const finite = typeof value === "number" && Number.isFinite(value);
    while (
      excludedCursor < excludedSpans.length &&
      seconds >= excludedSpans[excludedCursor].endSeconds - TIME_GRID_BOUNDARY_EPSILON_SECONDS
    ) {
      excludedCursor += 1;
    }
    if (
      excludedCursor < excludedSpans.length &&
      seconds >= excludedSpans[excludedCursor].onsetSeconds - TIME_GRID_BOUNDARY_EPSILON_SECONDS
    ) {
      excludedFrameCount += 1;
      if (finite) excludedFiniteFrameCount += 1;
      continue;
    }
    if (finite) finiteFrames += 1;
    while (
      cursor < spans.length &&
      seconds >= spans[cursor].endSeconds - TIME_GRID_BOUNDARY_EPSILON_SECONDS
    ) {
      cursor += 1;
    }
    const inSpan =
      cursor < spans.length &&
      seconds >= spans[cursor].onsetSeconds - TIME_GRID_BOUNDARY_EPSILON_SECONDS;
    if (inSpan) {
      perSpan[cursor].push({ frameIndex: index, blick, seconds, value });
      if (finite) {
        frameCents[index] = { blick, cents: (value - spans[cursor].targetSemitone) * 100 };
      }
    } else if (finite) {
      framesOutsideNotes += 1;
    }
  }
  return {
    perSpan,
    frameCents,
    finiteFrames,
    excludedFiniteFrameCount,
    framesOutsideNotes,
    excludedFrameCount,
    eligibleFrameCount: Math.max(0, grid.values.length - excludedFrameCount),
  };
}

function buildTargetSummary(
  grid: ReadyUniformSecondsGrid,
  frameData: TargetFrameData,
  cents: number[]
) {
  return {
    frameCount: grid.values.length,
    eligibleFrameCount: frameData.eligibleFrameCount,
    excludedFrameCount: frameData.excludedFrameCount,
    excludedFiniteFrameCount: frameData.excludedFiniteFrameCount,
    rawFiniteFrameCount: frameData.finiteFrames + frameData.excludedFiniteFrameCount,
    finiteFrameCount: frameData.finiteFrames,
    validFrameCount: cents.length,
    framesOutsideNotes: frameData.framesOutsideNotes,
    coverage:
      frameData.eligibleFrameCount > 0 ? cents.length / frameData.eligibleFrameCount : 0,
    ...summarizeCents(cents),
  };
}

function buildPerNoteItems(
  spans: NoteSpan[],
  perSpan: PitchFrame[][],
  params: AnalysisParams,
  grid: ReadyUniformSecondsGrid,
  { vibrato, warnings }: { vibrato: boolean; warnings: Warning[] }
) {
  const items = [];
  const total = spans.length;
  for (let index = 0; index < spans.length && items.length < MAX_PER_NOTE_ITEMS; index += 1) {
    const span = spans[index];
    items.push({
      note: span.indexInGroup,
      indexInGroup: span.indexInGroup,
      lyrics: span.lyrics,
      targetSemitone: span.targetSemitone,
      ...analyzeNoteSeries(perSpan[index], span.targetSemitone, params, grid.sampleRateHz, {
        vibrato,
      }),
    });
  }
  const truncated = total > items.length;
  if (truncated) {
    warnings.push({
      code: "PER_NOTE_TRUNCATED",
      message: `perNote reports the first ${MAX_PER_NOTE_ITEMS} of ${total} notes; narrow the snapshot range for full per-note detail.`,
    });
  }
  return { count: total, truncated, items };
}

// 单音符分析：音准（稳态段中心）与颤音（去趋势 + 自相关）分族。
// noteFrames 含该音符跨度内全部帧（含 null）；targetSemitone 为 null 时只报中心不报误差。
function analyzeNoteSeries(
  noteFrames: PitchFrame[],
  targetSemitone: number | null,
  params: AnalysisParams,
  fs: number,
  { vibrato }: { vibrato: boolean }
): NoteAnalysis {
  const finite = noteFrames.filter(
    (frame): frame is PitchFrame & { value: number } =>
      typeof frame.value === "number" && Number.isFinite(frame.value)
  );
  const result: NoteAnalysis = {
    frameCount: noteFrames.length,
    validFrameCount: finite.length,
    coverage: noteFrames.length > 0 ? finite.length / noteFrames.length : 0,
  };
  if (finite.length < params.minValidFramesPerNote) {
    result.status = "insufficient_data";
    return result;
  }
  result.status = "ok";
  if (targetSemitone !== null) {
    // 逐帧误差只是诊断：带颤音的长音在此必然波动，不代表跑调。
    result.framewise = summarizeCents(
      finite.map((frame) => (frame.value - targetSemitone) * 100)
    );
  }
  // 稳态段：按帧位置对称去掉 attack/release 边缘，再取均值作为感知音高中心。
  const cut = Math.floor(noteFrames.length * params.edgeExclusionRatio);
  const stable = noteFrames.slice(cut, noteFrames.length - cut);
  const stableFinite = stable.filter(
    (frame): frame is PitchFrame & { value: number } =>
      typeof frame.value === "number" && Number.isFinite(frame.value)
  );
  if (stableFinite.length >= params.centerMinFrames) {
    const center =
      stableFinite.reduce((sum, frame) => sum + frame.value, 0) / stableFinite.length;
    result.center = {
      status: "ok",
      valueSemitone: center,
      stableFrameCount: stableFinite.length,
      ...(targetSemitone !== null ? { errorCent: (center - targetSemitone) * 100 } : {}),
    };
  } else {
    result.center = { status: "insufficient_data", stableFrameCount: stableFinite.length };
  }
  if (vibrato) {
    const run = longestFiniteRun(stable);
    result.vibrato = detectVibrato(
      run.map((frame) => frame.value * 100),
      fs,
      params.vibrato
    );
  }
  return result;
}

function buildTransitions(
  spans: NoteSpan[],
  perSpan: PitchFrame[][],
  params: AnalysisParams,
  limit: number
) {
  const transitions = [];
  const count = Math.max(0, spans.length - 1);
  for (let index = 0; index < count && transitions.length < limit; index += 1) {
    const from = spans[index];
    const to = spans[index + 1];
    const direction = Math.sign(to.targetSemitone - from.targetSemitone);
    const item = {
      fromNote: from.indexInGroup,
      toNote: to.indexInGroup,
      intervalSemitones: to.targetSemitone - from.targetSemitone,
      gapBlick: Math.max(0, to.absOnsetBlick - from.absEndBlick),
    };
    if (direction === 0) {
      transitions.push({ ...item, status: "skipped_same_pitch" });
      continue;
    }
    transitions.push({
      ...item,
      direction: direction > 0 ? "up" : "down",
      ...analyzeTransition(to, perSpan[index + 1], direction, params.transition),
    });
  }
  return {
    count,
    returned: transitions.length,
    truncated: transitions.length < count,
    items: transitions,
  };
}

// 转换分析只看进入新音符后的窗口：overshoot（越过目标的最大有向偏差）、
// arrival（首次进入到达带）与 settling（连续 holdFrames 帧维持在稳定带内）。
function analyzeTransition(
  toSpan: NoteSpan,
  toFrames: PitchFrame[],
  direction: number,
  params: TransitionParams
) {
  const boundarySeconds = toSpan.onsetSeconds;
  if (!Number.isFinite(boundarySeconds)) {
    return { status: "insufficient_data", reason: "tempo_unavailable" };
  }
  const windowSeconds = params.windowMs / 1000;
  const windowFrames: Array<PitchFrame & { offsetMs: number }> = [];
  for (const frame of toFrames) {
    const offsetMs = (frame.seconds - boundarySeconds) * 1000;
    if (frame.seconds - boundarySeconds > windowSeconds) break;
    windowFrames.push({ ...frame, offsetMs });
  }
  const finite = windowFrames.filter(
    (frame): frame is PitchFrame & { offsetMs: number; value: number } =>
      typeof frame.value === "number" && Number.isFinite(frame.value)
  );
  if (finite.length === 0) return { status: "insufficient_data", reason: "no_frames_in_window" };
  let overshootCent = 0;
  let arrivalMs = null;
  let settlingMs = null;
  let holdRun = 0;
  for (const frame of windowFrames) {
    if (typeof frame.value !== "number" || !Number.isFinite(frame.value)) {
      holdRun = 0;
      continue;
    }
    const errorCent = (frame.value - toSpan.targetSemitone) * 100;
    overshootCent = Math.max(overshootCent, direction * errorCent);
    if (arrivalMs === null && Math.abs(errorCent) <= params.arrivalBandCent) {
      arrivalMs = frame.offsetMs;
    }
    if (Math.abs(errorCent) <= params.settleBandCent) {
      holdRun += 1;
      if (holdRun >= params.holdFrames && settlingMs === null) {
        settlingMs = windowFrames[windowFrames.indexOf(frame) - (params.holdFrames - 1)].offsetMs;
      }
    } else {
      holdRun = 0;
    }
  }
  return {
    status: "ok",
    windowFrameCount: finite.length,
    overshootCent,
    arrived: arrivalMs !== null,
    ...(arrivalMs !== null ? { arrivalMs } : {}),
    settled: settlingMs !== null,
    ...(settlingMs !== null ? { settlingMs } : {}),
  };
}

// ---------- compare_contexts ----------

async function runContextsAnalysis(
  loaded: { before: CompareSource; after: CompareSource },
  input: ContextsCompareInput,
  warnings: Warning[],
  timer: ServiceTiming
) {
  const { before, after } = loaded;
  const beforeGrid = buildAnalysisGrid(before.series, before.stored.context, "before");
  const afterGrid = buildAnalysisGrid(after.series, after.stored.context, "after");
  assertCompatibleTimeGrids(beforeGrid, afterGrid);
  const series = afterGrid;
  const params = input.analysis;
  const beforePartition = buildNoteSpanPartition(before.occurrence, before.stored.context);
  const afterPartition = buildNoteSpanPartition(after.occurrence, after.stored.context);
  if (beforePartition.inputNoteCount > 0 && beforePartition.melodicSpans.length === 0) {
    throw noMelodicEvidence(beforePartition, "before");
  }
  if (afterPartition.inputNoteCount > 0 && afterPartition.melodicSpans.length === 0) {
    throw noMelodicEvidence(afterPartition, "after");
  }
  const excludedFrameMask = buildExcludedFrameMask(series, [
    ...beforePartition.excludedSpans,
    ...afterPartition.excludedSpans,
  ]);
  const sampling = {
    ...buildSamplingBlock(after.series, afterGrid, params, warnings),
    nullFrames: {
      before: beforeGrid.values.filter((value) => !Number.isFinite(value)).length,
      after: afterGrid.values.filter((value) => !Number.isFinite(value)).length,
    },
    sourceNullFrames: {
      before: before.series.evidence?.nullFrameIndices?.length ?? null,
      after: after.series.evidence?.nullFrameIndices?.length ?? null,
    },
  };

  const base = await timer.measure("statsMs", async () => {
    const frameCents = new Array(series.frames).fill(null);
    const deltasSemitone = [];
    for (let index = 0; index < series.frames; index += 1) {
      if (excludedFrameMask.mask[index] === 1) continue;
      const beforeValue = beforeGrid.values[index];
      const afterValue = afterGrid.values[index];
      if (
        typeof beforeValue !== "number"
        || !Number.isFinite(beforeValue)
        || typeof afterValue !== "number"
        || !Number.isFinite(afterValue)
      ) continue;
      const delta = afterValue - beforeValue;
      deltasSemitone.push(delta);
      frameCents[index] = {
        blick: Math.round(series.blicks[index]),
        cents: delta * 100,
      };
    }
    if (deltasSemitone.length === 0) {
      throw insufficientComputedPitch(series, {
        finiteFrames: 0,
        framesOutsideNotes: 0,
      });
    }
    return { frameCents, deltasSemitone };
  });

  const detail = await timer.measure("detectMs", async () => {
    const anomalies = input.metrics.anomalySegments
      ? collectAnomalySegments(base.frameCents, params.anomalyThresholdCent)
      : null;
    const perNote = input.metrics.perNote
      ? buildContextsPerNote(
          before,
          after,
          params,
          input.metrics.vibrato,
          warnings,
          afterPartition.melodicSpans,
          beforeGrid,
          afterGrid
        )
      : null;
    return { anomalies, perNote };
  });

  const eligibleFrameCount = Math.max(0, series.frames - excludedFrameMask.count);
  const coverage = eligibleFrameCount > 0 ? base.deltasSemitone.length / eligibleFrameCount : 0;
  warnLowCoverage(coverage, params, warnings);
  return {
    ok: true,
    status: "succeeded",
    mode: "compare_contexts",
    before: publicSide(before),
    after: publicSide(after),
    noteCounts: {
      before: {
        inputNoteCount: beforePartition.inputNoteCount,
        melodicNoteCount: beforePartition.melodicSpans.length,
      },
      after: {
        inputNoteCount: afterPartition.inputNoteCount,
        melodicNoteCount: afterPartition.melodicSpans.length,
      },
    },
    excludedEvents: {
      before: beforePartition.excludedEvents,
      after: afterPartition.excludedEvents,
    },
    sampling,
    summary: {
      frameCount: series.frames,
      eligibleFrameCount,
      excludedFrameCount: excludedFrameMask.count,
      validFrameCount: base.deltasSemitone.length,
      coverage,
      orientation: "after_minus_before",
      ...summarizeCents(base.deltasSemitone.map((delta) => delta * 100)),
    },
    semitoneDelta: buildSemitoneDelta(base.deltasSemitone),
    ...(detail.perNote ? { perNote: detail.perNote } : {}),
    analysis: publicAnalysisParams(params),
    ...(detail.anomalies
      ? { anomalySegments: emitAnomalies(detail.anomalies, input.anomalySortBy) }
      : {}),
  };
}

// §13.8 兼容的半音差值统计（after - before）。
//
// 单遍完成：调用方传进来的是每个被比较帧一个条目，整曲 compare 可达数十万条。
// min/max 曾经靠 `[...deltas].sort()` 取首尾两个值——一次 O(N) 复制加一次
// O(N log N) 排序，只为了读两个数；循环里顺手记录即可。
function buildSemitoneDelta(deltas: number[]) {
  const framesAtLeast: Record<string, number> = Object.create(null);
  for (const [key] of SEMITONE_DELTA_THRESHOLD_PAIRS) framesAtLeast[key] = 0;
  let sum = 0;
  let absoluteSum = 0;
  let absMax = -Infinity;
  let minDelta = Infinity;
  let maxDelta = -Infinity;
  for (const delta of deltas) {
    const absolute = Math.abs(delta);
    sum += delta;
    absoluteSum += absolute;
    if (absolute > absMax) absMax = absolute;
    if (delta < minDelta) minDelta = delta;
    if (delta > maxDelta) maxDelta = delta;
    for (const [key, threshold] of SEMITONE_DELTA_THRESHOLD_PAIRS) {
      if (absolute >= threshold) framesAtLeast[key] += 1;
    }
  }
  return {
    comparedFrames: deltas.length,
    meanDeltaSemitone: sum / deltas.length,
    meanAbsoluteDeltaSemitone: absoluteSum / deltas.length,
    minDeltaSemitone: minDelta,
    maxDeltaSemitone: maxDelta,
    maxAbsoluteDeltaSemitone: absMax,
    framesAtLeast,
  };
}

function buildContextsPerNote(
  before: CompareSource,
  after: CompareSource,
  params: AnalysisParams,
  wantVibrato: boolean,
  warnings: Warning[],
  melodicSpans: NoteSpan[] | null = null,
  beforeGrid: ReadyUniformSecondsGrid,
  afterGrid: ReadyUniformSecondsGrid
) {
  const spans =
    melodicSpans ?? buildNoteSpanPartition(after.occurrence, after.stored.context).melodicSpans;
  if (spans.length === 0) {
    warnings.push({
      code: "NOTES_NOT_CAPTURED",
      message:
        'per-note comparison skipped: the after context has no note fingerprints (snapshot with include ["notes","computedPitch"]).',
    });
    return null;
  }
  // indexInGroup 不是跨快照稳定身份（结构编辑会重排），故不能按它对齐 before/after：
  // 开头插入一个音符会让其后所有 index 错位，把新音符拿去和旧音符比。改按乐谱绝对起点建立 before 索引。
  const beforeOffset = before.occurrence.timeOffsetBlick ?? 0;
  const beforeByOnset = new Map(
    (before.occurrence.noteFingerprints ?? []).map((fingerprint) => [
      beforeOffset + fingerprint.onsetBlick,
      fingerprint,
    ])
  );
  const afterByIndex = new Map(
    (after.occurrence.noteFingerprints ?? []).map((fingerprint) => [
      fingerprint.indexInGroup,
      fingerprint,
    ])
  );
  // onset 集合一致 = 无插入/删除/移动，只可能就地编辑：位置窗口逐一可信，按 onset 对齐即可。
  // onset 集合不同 = 结构变化：位置窗口与音符身份不再一一对应（插入会占用被后移音符的旧 onset），
  // 只对"完全未变"（同 onset 且指纹一致）的音符给 delta，其余标 unmatched 并省略 before/delta，避免误导数值。
  const afterOnsets = spans.map((span) => span.absOnsetBlick);
  const structuralChange =
    beforeByOnset.size !== afterOnsets.length ||
    afterOnsets.some((onset) => !beforeByOnset.has(onset));
  const beforePitchOffset = before.occurrence.pitchOffsetSemitone ?? 0;
  const afterFrames = buildTargetFrameData(afterGrid, spans).perSpan;
  const beforeFrames = spans.map((_, index) =>
    afterFrames[index].map((frame) => ({
      ...frame,
      blick: Math.round(beforeGrid.blicks[frame.frameIndex]),
      value: beforeGrid.values[frame.frameIndex],
    }))
  );
  // 先对全量 span 做廉价的指纹分类：matched/unmatched/edited 与告警必须统计全量，
  // MAX_PER_NOTE_ITEMS 截断只作用于昂贵的逐音符序列分析（items 明细）。
  const classified = spans.map((span) => {
    const afterFingerprint = afterByIndex.get(span.indexInGroup) ?? null;
    const beforeFingerprint = beforeByOnset.get(span.absOnsetBlick) ?? null;
    const changedFields = beforeFingerprint ? diffFingerprints(beforeFingerprint, afterFingerprint) : [];
    // 结构变化下，只有 onset 处存在且指纹完全一致的音符（既没移动也没改动）位置窗口才可信。
    const comparable = Boolean(beforeFingerprint) && (!structuralChange || changedFields.length === 0);
    return { span, beforeFingerprint, changedFields, comparable };
  });
  const matchedTotal = classified.filter((entry) => entry.comparable).length;
  const unmatchedTotal = classified.length - matchedTotal;
  const editedTotal = classified.filter(
    (entry) => entry.comparable && entry.changedFields.length > 0
  ).length;
  const items = [];
  for (let index = 0; index < classified.length && items.length < MAX_PER_NOTE_ITEMS; index += 1) {
    const { span, beforeFingerprint, changedFields, comparable } = classified[index];
    const afterResult = analyzeNoteSeries(
      afterFrames[index],
      span.targetSemitone,
      params,
      afterGrid.sampleRateHz,
      { vibrato: wantVibrato }
    );
    if (!comparable) {
      items.push({
        note: span.indexInGroup,
        indexInGroup: span.indexInGroup,
        lyrics: span.lyrics,
        unmatched: true,
        unmatchedReason: beforeFingerprint ? "structure_changed" : "no_before_note_at_position",
        after: afterResult,
      });
      continue;
    }
    if (!beforeFingerprint) continue;
    const beforeTarget =
      beforeFingerprint.pitch + (beforeFingerprint.detuneCents ?? 0) / 100 + beforePitchOffset;
    const beforeResult = analyzeNoteSeries(
      beforeFrames[index],
      beforeTarget,
      params,
      beforeGrid.sampleRateHz,
      { vibrato: wantVibrato }
    );
    items.push({
      note: span.indexInGroup,
      indexInGroup: span.indexInGroup,
      lyrics: span.lyrics,
      ...(changedFields.length > 0 ? { noteChanged: true, changedFields } : {}),
      before: beforeResult,
      after: afterResult,
      ...(beforeResult.center?.status === "ok" && afterResult.center?.status === "ok"
        ? {
            centerDeltaCent:
              (afterResult.center.valueSemitone - beforeResult.center.valueSemitone) * 100,
          }
        : {}),
    });
  }
  if (editedTotal > 0) {
    warnings.push({
      code: "NOTE_STRUCTURE_CHANGED",
      message: `${editedTotal} matched note(s) had edited fields between snapshots; the per-note delta compares the same score position and is flagged noteChanged.`,
    });
  }
  if (unmatchedTotal > 0) {
    warnings.push({
      code: "PER_NOTE_UNMATCHED",
      message: `${unmatchedTotal} after-note(s) had no unchanged before-note at the same score position (inserted or moved by a structural edit); reported without a before/delta.`,
    });
  }
  const truncated = spans.length > items.length;
  if (truncated) {
    warnings.push({
      code: "PER_NOTE_TRUNCATED",
      message: `perNote reports the first ${MAX_PER_NOTE_ITEMS} of ${spans.length} notes; matched/unmatched still count all ${spans.length}. Narrow the snapshot range for full per-note detail.`,
    });
  }
  // matched/unmatched 是全量计数（与 count 同口径），items 明细才受截断影响。
  return {
    count: spans.length,
    matched: matchedTotal,
    unmatched: unmatchedTotal,
    truncated,
    items,
  };
}

function diffFingerprints(
  before: NoteFingerprint | null,
  after: NoteFingerprint | null
): string[] {
  if (!after) return [];
  if (!before) return ["missing_before"];
  const changed = [];
  for (const field of ["onsetBlick", "durationBlick", "pitch", "detuneCents", "lyrics"]) {
    if (before[field] !== after[field]) changed.push(field);
  }
  return changed;
}

// ---------- 颤音检测（去趋势 + 归一化自相关） ----------

// valuesCents：稳态段内最长连续有限帧（cent 单位）；fs：该音符处的帧率（Hz）。
// 返回值只报实测 rate/depth/regularity，不与任何“规范颤音区间”比较——那是风格判断。
export function detectVibrato(
  valuesCents: number[],
  fs: number,
  params: VibratoParams
) {
  if (!Number.isFinite(fs) || fs <= 0) {
    return { status: "insufficient_data", reason: "frame_rate_unavailable" };
  }
  if (valuesCents.length < params.minWindowFrames) {
    return {
      status: "insufficient_data",
      reason: "window_too_short",
      windowFrames: valuesCents.length,
    };
  }
  const [hzMin, hzMax] = params.hzRange;
  const framesPerCycle = fs / hzMax;
  const samplingAssessment =
    framesPerCycle >= 4 ? "ok" : framesPerCycle >= 2 ? "borderline" : "too_coarse";
  // Nyquist 硬下限是 2 帧/周期；4 帧/周期是稳健估计的工程目标，不是物理红线。
  if (samplingAssessment === "too_coarse") {
    return {
      status: "sampling_too_coarse",
      frameRateHz: fs,
      framesPerCycleAtHzMax: framesPerCycle,
    };
  }
  const kMin = Math.max(2, Math.ceil(fs / hzMax));
  const kMax = Math.min(Math.floor(valuesCents.length / 2), Math.round(fs / hzMin));
  if (kMax < kMin) {
    return {
      status: "sampling_too_coarse",
      frameRateHz: fs,
      framesPerCycleAtHzMax: framesPerCycle,
    };
  }
  // 一阶线性去趋势：把滑音/漂移从周期成分中剥离。
  const residuals = detrendLinear(valuesCents);
  let bestLag = kMin;
  let bestRho = -Infinity;
  for (let lag = kMin; lag <= kMax; lag += 1) {
    const rho = normalizedAutocorrelation(residuals, lag);
    if (rho > bestRho) {
      bestRho = rho;
      bestLag = lag;
    }
  }
  if (!(bestRho >= params.minPeakCorrelation)) {
    return {
      status: "not_detected",
      peakCorrelation: Number.isFinite(bestRho) ? bestRho : null,
      frameRateHz: fs,
      samplingAssessment,
    };
  }
  const sorted = [...residuals].sort((a, b) => a - b);
  const depthCent = (quantileSorted(sorted, 0.95) - quantileSorted(sorted, 0.05)) / 2;
  const windowScore = Math.min(1, valuesCents.length / (2 * params.minWindowFrames));
  const samplingScore = samplingAssessment === "ok" ? 1 : 0.6;
  return {
    status: "ok",
    rateHz: fs / bestLag,
    depthCent,
    regularity: bestRho,
    windowFrames: valuesCents.length,
    frameRateHz: fs,
    samplingAssessment,
    confidence: {
      score: clamp01(bestRho) * windowScore * samplingScore,
      kind: "heuristic_score",
      calibrated: false,
      components: {
        peakCorrelation: bestRho,
        windowFrames: valuesCents.length,
        samplingAssessment,
      },
    },
  };
}

function detrendLinear(values: number[]): number[] {
  const n = values.length;
  const meanX = (n - 1) / 2;
  const meanY = values.reduce((sum, value) => sum + value, 0) / n;
  let numerator = 0;
  let denominator = 0;
  for (let index = 0; index < n; index += 1) {
    numerator += (index - meanX) * (values[index] - meanY);
    denominator += (index - meanX) ** 2;
  }
  const slope = denominator > 0 ? numerator / denominator : 0;
  const intercept = meanY - slope * meanX;
  return values.map((value, index) => value - (intercept + slope * index));
}

function normalizedAutocorrelation(values: number[], lag: number): number {
  const n = values.length - lag;
  if (n <= 1) return 0;
  let numerator = 0;
  let headEnergy = 0;
  let tailEnergy = 0;
  for (let index = 0; index < n; index += 1) {
    numerator += values[index] * values[index + lag];
    headEnergy += values[index] ** 2;
    tailEnergy += values[index + lag] ** 2;
  }
  const denominator = Math.sqrt(headEnergy * tailEnergy);
  return denominator > 0 ? numerator / denominator : 0;
}

function longestFiniteRun(frames: PitchFrame[]): FinitePitchFrame[] {
  let best: FinitePitchFrame[] = [];
  let current: FinitePitchFrame[] = [];
  for (const frame of frames) {
    if (typeof frame.value === "number" && Number.isFinite(frame.value)) {
      current.push({ ...frame, value: frame.value });
      if (current.length > best.length) best = current;
    } else {
      current = [];
    }
  }
  return best;
}

// ---------- 通用统计与时间换算 ----------

function summarizeCents(values: number[]): Record<string, number> {
  const n = values.length;
  if (n === 0) return {};
  const sorted = [...values].sort((a, b) => a - b);
  const absSorted = values.map(Math.abs).sort((a, b) => a - b);
  const sum = values.reduce((total, value) => total + value, 0);
  const sumAbs = absSorted.reduce((total, value) => total + value, 0);
  const sumSquares = values.reduce((total, value) => total + value * value, 0);
  return {
    meanCent: sum / n,
    medianCent: n % 2 === 1 ? sorted[(n - 1) / 2] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2,
    maeCent: sumAbs / n,
    rmseCent: Math.sqrt(sumSquares / n),
    p95AbsCent: quantileSorted(absSorted, 0.95),
    maxAbsCent: absSorted[n - 1],
  };
}

function quantileSorted(sortedAscending: number[], quantile: number): number {
  const n = sortedAscending.length;
  const index = Math.min(n - 1, Math.max(0, Math.ceil(quantile * n) - 1));
  return sortedAscending[index];
}

function collectAnomalySegments(
  frameCents: Array<FrameCent | null>,
  thresholdCent: number
): AnomalySegment[] {
  const segments = [];
  let current: AnomalySegment | null = null;
  for (let index = 0; index < frameCents.length; index += 1) {
    const frame = frameCents[index];
    const qualifies = frame !== null && Math.abs(frame.cents) >= thresholdCent;
    if (qualifies) {
      if (!current) {
        current = {
          startFrameIndex: index,
          startBlick: frame.blick,
          peakAbsCent: 0,
          frames: 0,
        };
      }
      current.endFrameIndex = index;
      current.endBlick = frame.blick;
      current.frames += 1;
      current.peakAbsCent = Math.max(current.peakAbsCent, Math.abs(frame.cents));
    } else if (current) {
      segments.push(current);
      current = null;
    }
  }
  if (current) segments.push(current);
  // 扫描天然按时间顺序产出；排序交给 emitAnomalies 按请求的 sortBy 决定。
  return segments;
}

function emitAnomalies(segments: AnomalySegment[], sortBy: AnomalySortMode) {
  // top 恒为最严重段：无论 sortBy 与截断如何，最严重段绝不被时间序截断吞掉。
  const top = segments.reduce<AnomalySegment | null>(
    (best, segment) => (best === null || segment.peakAbsCent > best.peakAbsCent ? segment : best),
    null
  );
  const sorted =
    sortBy === "severity"
      ? [...segments].sort(
          (left, right) =>
            right.peakAbsCent - left.peakAbsCent || left.startBlick - right.startBlick
        )
      : [...segments].sort((left, right) => left.startBlick - right.startBlick);
  return {
    total: segments.length,
    sortBy,
    truncated: segments.length > MAX_ANOMALY_SEGMENTS,
    top,
    items: sorted.slice(0, MAX_ANOMALY_SEGMENTS),
  };
}

// tempoMarks 换算已提升到 musical-time.js（secondsAtBlick），compare 与 expression-plan 共享。
function buildAnalysisGrid(
  series: ComputedPitchSeries,
  context: CompareContext,
  label: string
): ReadyUniformSecondsGrid {
  const grid = buildUniformSecondsGrid({
    startBlick: series.startBlick,
    intervalBlick: series.intervalBlick,
    values: series.values,
    tempoMarks: context.tempoMarks,
    quarterBlick: context.quarterBlick,
  });
  if (grid.status === "ready") return grid;
  const error = codedError(
    "TIME_GRID_UNAVAILABLE",
    `${label} computed-pitch series cannot be mapped to a verified uniform-seconds grid`
  );
  error.details = { label, reason: grid.reason, source: grid.source };
  throw error;
}

function assertCompatibleTimeGrids(
  before: ReadyUniformSecondsGrid,
  after: ReadyUniformSecondsGrid
): void {
  const comparison = compareUniformSecondsGridAxes(before, after);
  if (comparison.compatible) return;
  const error = codedError(
    "ALIGNMENT_UNSUPPORTED",
    "before/after computed-pitch uniform-seconds grids differ; re-snapshot with identical sampling and tempo maps"
  );
  error.details = {
    reason: comparison.reason,
    ...(comparison.frameIndex === undefined ? {} : { frameIndex: comparison.frameIndex }),
    before: gridAxisSummary(before),
    after: gridAxisSummary(after),
  };
  throw error;
}

function gridAxisSummary(grid: ReadyUniformSecondsGrid) {
  return {
    timeGrid: grid.timeGrid,
    frames: grid.frames,
    sampleIntervalSeconds: grid.sampleIntervalSeconds,
    startSeconds: grid.timeSeconds[0],
    endSeconds: grid.timeSeconds[grid.timeSeconds.length - 1],
  };
}

function buildSamplingBlock(
  sourceSeries: ComputedPitchSeries,
  grid: ReadyUniformSecondsGrid,
  params: AnalysisParams,
  warnings: Warning[]
) {
  const fs = grid.sampleRateHz;
  const hzMax = params.vibrato.hzRange[1];
  const framesPerCycle = fs / hzMax;
  const samplingAssessment =
    framesPerCycle >= 4 ? "ok" : framesPerCycle >= 2 ? "borderline" : "too_coarse";
  if (samplingAssessment === "borderline") {
    warnings.push({
      code: "SAMPLING_BORDERLINE_FOR_VIBRATO",
      message:
        "Computed-pitch frame rate is a borderline sample rate for vibrato parameterization; vibrato confidence is reduced. Re-snapshot with a smaller intervalBlick for robust vibrato metrics.",
    });
  } else if (samplingAssessment === "too_coarse") {
    warnings.push({
      code: "SAMPLING_TOO_COARSE_FOR_VIBRATO",
      message:
        "Computed-pitch frame rate is too coarse to measure vibrato in the requested Hz range; vibrato is skipped. Center/intonation metrics remain valid.",
    });
  }
  return {
    startBlick: sourceSeries.startBlick,
    intervalBlick: sourceSeries.intervalBlick,
    sourceFrames: sourceSeries.frames,
    frames: grid.frames,
    timeGrid: grid.timeGrid,
    sampleRateHz: fs,
    sampleIntervalSeconds: grid.sampleIntervalSeconds,
    frameRateHz: fs,
    framesPerCycleAtHzMax: framesPerCycle,
    samplingAssessment,
    nullFrames: grid.values.filter((value) => !Number.isFinite(value)).length,
    sourceNullFrames: sourceSeries.evidence?.nullFrameIndices?.length ?? null,
    resampling: grid.resampling,
  };
}

// 低覆盖率显式警告：有效帧太少时汇总统计基于小样本，绝不能默默当成可靠结论。
// 覆盖率语义按模式不同（to_target=对齐到音符的有效帧占比；contexts=两侧同帧有限的占比），
// 阈值同一个：低于 lowCoverageWarnRatio 即警告。
function warnLowCoverage(
  coverage: number,
  params: AnalysisParams,
  warnings: Warning[]
): void {
  if (coverage >= params.lowCoverageWarnRatio) return;
  warnings.push({
    code: "LOW_COMPUTED_PITCH_COVERAGE",
    message: `Only ${(coverage * 100).toFixed(1)}% of frames carry usable pitch (threshold ${(params.lowCoverageWarnRatio * 100).toFixed(0)}%); summary statistics rest on a small sample and may not represent the range. Check sv_wait_for_processing, the range bounds, or unvoiced content before trusting them.`,
  });
}

function insufficientComputedPitch(
  series: ComputedPitchSeries | ReadyUniformSecondsGrid,
  frameData: PartialFrameData
) {
  const observed = "evidence" in series
    ? series.evidence?.observedFrames ?? series.source?.finiteFrames ?? frameData.finiteFrames
    : frameData.finiteFrames;
  const error = codedError(
    "INSUFFICIENT_COMPUTED_PITCH",
    observed === 0
      ? "All computed-pitch frames are null: host processing may not have completed at snapshot time, or the range is entirely unvoiced. Re-run sv_wait_for_processing and snapshot again."
      : "No computed-pitch frames usable for comparison (finite frames exist but none align with notes or with the other context)."
  );
  error.details = {
    frameCount: series.values?.length ?? series.frames,
    finiteFrames: frameData.finiteFrames,
    framesOutsideNotes: frameData.framesOutsideNotes,
  };
  return error;
}

function noMelodicEvidence(partition: NoteSpanPartition, side = "request") {
  const error = codedError(
    "NO_MELODIC_EVIDENCE",
    `${side} occurrence contains note fingerprints, but every event is excluded from melodic computed-pitch analysis.`
  );
  error.details = {
    side,
    inputNoteCount: partition.inputNoteCount,
    melodicNoteCount: 0,
    excludedEvents: partition.excludedEvents,
  };
  return error;
}

// ---------- 输出辅助 ----------

function publicOccurrence(occurrence: CompareOccurrence, ordinal: number) {
  return {
    occurrence: ordinal,
    trackIndex: occurrence.trackIndex,
    groupIndex: occurrence.groupIndex,
    targetGroupUuid: occurrence.targetGroupUuid,
    timeOffsetBlick: occurrence.timeOffsetBlick,
    pitchOffsetSemitone: occurrence.pitchOffsetSemitone ?? 0,
  };
}

function publicSide(side: CompareSource) {
  return {
    contextId: side.stored.contextId,
    observedAt: side.stored.observedAt,
    snapshotToken: side.stored.snapshotToken ?? null,
    occurrence: publicOccurrence(side.occurrence, side.ordinal),
  };
}

function publicAnalysisParams(params: AnalysisParams) {
  return {
    ...params,
    vibrato: { ...params.vibrato, hzRange: [...params.vibrato.hzRange] },
    transition: { ...params.transition },
    basis: "engineering_defaults_requires_host_calibration",
  };
}

// ---------- 请求校验 ----------

function normalizeCompareRequest(request: unknown): CompareInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  assertKnownKeys(
    request,
    [
      "mode",
      "contextId",
      "occurrence",
      "before",
      "after",
      "metrics",
      "analysis",
      "anomalySortBy",
    ],
    "request"
  );
  const mode = request.mode;
  if (!isCompareMode(mode)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      'mode must be "compare_to_target" or "compare_contexts"'
    );
  }
  const anomalySortBy =
    request.anomalySortBy ?? COMPUTED_PITCH_COMPARE_REQUEST_POLICY.anomalySortBy.default;
  if (!isAnomalySortMode(anomalySortBy)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `anomalySortBy must be one of ${ANOMALY_SORT_MODES.join(", ")}`
    );
  }
  const metrics = normalizeMetrics(request.metrics);
  const analysis = normalizeAnalysisParams(request.analysis);
  if (mode === "compare_to_target") {
    if (request.before !== undefined || request.after !== undefined) {
      throw codedError("INVALID_ARGUMENTS", "compare_to_target does not accept before/after");
    }
    requireContextId(request.contextId, "contextId");
    requireOptionalOrdinal(request.occurrence, "occurrence");
    return {
      mode,
      contextId: request.contextId,
      occurrence: request.occurrence,
      metrics,
      analysis,
      anomalySortBy,
    };
  }
  if (request.contextId !== undefined || request.occurrence !== undefined) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "compare_contexts takes before/after objects, not a top-level contextId"
    );
  }
  const before = normalizeSide(request.before, "before");
  const after = normalizeSide(request.after, "after");
  return { mode, before, after, metrics, analysis, anomalySortBy };
}

function normalizeSide(value: unknown, label: string): CompareSideInput {
  if (!isRecord(value)) throw codedError("INVALID_ARGUMENTS", `${label} must be an object`);
  assertKnownKeys(value, ["contextId", "occurrence"], label);
  requireContextId(value.contextId, `${label}.contextId`);
  requireOptionalOrdinal(value.occurrence, `${label}.occurrence`);
  return { contextId: value.contextId, occurrence: value.occurrence };
}

function normalizeMetrics(value: unknown): CompareMetrics {
  const policy = COMPUTED_PITCH_COMPARE_REQUEST_POLICY.metrics;
  const defaults: CompareMetrics = {
    perNote: policy.perNote.default,
    vibrato: policy.vibrato.default,
    transitions: policy.transitions.default,
    maxTransitions: policy.maxTransitions.default,
    anomalySegments: policy.anomalySegments.default,
  };
  if (value === undefined) return defaults;
  if (!isRecord(value)) throw codedError("INVALID_ARGUMENTS", "metrics must be an object");
  assertKnownKeys(value, Object.keys(defaults), "metrics");
  const metrics = { ...defaults };
  const booleanKeys = ["perNote", "vibrato", "transitions", "anomalySegments"] as const;
  for (const key of booleanKeys) {
    if (value[key] === undefined) continue;
    if (typeof value[key] !== "boolean") {
      throw codedError("INVALID_ARGUMENTS", `metrics.${key} must be a boolean`);
    }
    metrics[key] = value[key];
  }
  metrics.maxTransitions = checkedInteger(
    value.maxTransitions,
    policy.maxTransitions.minimum,
    policy.maxTransitions.maximum,
    policy.maxTransitions.default,
    "metrics.maxTransitions"
  );
  return metrics;
}

function normalizeAnalysisParams(value: unknown): AnalysisParams {
  const defaults = COMPARE_ANALYSIS_DEFAULTS;
  const policy = COMPUTED_PITCH_COMPARE_REQUEST_POLICY.analysis;
  if (value === undefined) return cloneAnalysisDefaults();
  if (!isRecord(value)) throw codedError("INVALID_ARGUMENTS", "analysis must be an object");
  assertKnownKeys(
    value,
    [
      "minValidFramesPerNote",
      "edgeExclusionRatio",
      "centerMinFrames",
      "lowCoverageWarnRatio",
      "vibrato",
      "transition",
      "anomalyThresholdCent",
    ],
    "analysis"
  );
  const merged = cloneAnalysisDefaults();
  merged.minValidFramesPerNote = checkedInteger(
    value.minValidFramesPerNote,
    policy.minValidFramesPerNote.minimum,
    policy.minValidFramesPerNote.maximum,
    defaults.minValidFramesPerNote,
    "analysis.minValidFramesPerNote"
  );
  merged.edgeExclusionRatio = checkedNumber(
    value.edgeExclusionRatio,
    policy.edgeExclusionRatio.minimum,
    policy.edgeExclusionRatio.maximum,
    defaults.edgeExclusionRatio,
    "analysis.edgeExclusionRatio"
  );
  merged.centerMinFrames = checkedInteger(
    value.centerMinFrames,
    policy.centerMinFrames.minimum,
    policy.centerMinFrames.maximum,
    defaults.centerMinFrames,
    "analysis.centerMinFrames"
  );
  merged.lowCoverageWarnRatio = checkedNumber(
    value.lowCoverageWarnRatio,
    policy.lowCoverageWarnRatio.minimum,
    policy.lowCoverageWarnRatio.maximum,
    defaults.lowCoverageWarnRatio,
    "analysis.lowCoverageWarnRatio"
  );
  merged.anomalyThresholdCent = checkedNumber(
    value.anomalyThresholdCent,
    policy.anomalyThresholdCent.minimum,
    policy.anomalyThresholdCent.maximum,
    defaults.anomalyThresholdCent,
    "analysis.anomalyThresholdCent"
  );
  if (value.vibrato !== undefined) {
    if (!isRecord(value.vibrato)) {
      throw codedError("INVALID_ARGUMENTS", "analysis.vibrato must be an object");
    }
    assertKnownKeys(
      value.vibrato,
      ["minWindowFrames", "hzRange", "minPeakCorrelation"],
      "analysis.vibrato"
    );
    merged.vibrato.minWindowFrames = checkedInteger(
      value.vibrato.minWindowFrames,
      policy.vibrato.minWindowFrames.minimum,
      policy.vibrato.minWindowFrames.maximum,
      defaults.vibrato.minWindowFrames,
      "analysis.vibrato.minWindowFrames"
    );
    merged.vibrato.minPeakCorrelation = checkedNumber(
      value.vibrato.minPeakCorrelation,
      policy.vibrato.minPeakCorrelation.minimum,
      policy.vibrato.minPeakCorrelation.maximum,
      defaults.vibrato.minPeakCorrelation,
      "analysis.vibrato.minPeakCorrelation"
    );
    if (value.vibrato.hzRange !== undefined) {
      const hzRange = value.vibrato.hzRange;
      if (
        !Array.isArray(hzRange) ||
        hzRange.length !== policy.vibrato.hzRange.length ||
        !hzRange.every(
          (item) =>
            Number.isFinite(item) &&
            item >= policy.vibrato.hzRange.minimum &&
            item <= policy.vibrato.hzRange.maximum
        ) ||
        !(hzRange[0] < hzRange[1])
      ) {
        throw codedError(
          "INVALID_ARGUMENTS",
          "analysis.vibrato.hzRange must be an ascending [min, max] within 0.5-20 Hz"
        );
      }
      merged.vibrato.hzRange = [hzRange[0], hzRange[1]];
    }
  }
  if (value.transition !== undefined) {
    if (!isRecord(value.transition)) {
      throw codedError("INVALID_ARGUMENTS", "analysis.transition must be an object");
    }
    assertKnownKeys(
      value.transition,
      ["arrivalBandCent", "settleBandCent", "holdFrames", "windowMs"],
      "analysis.transition"
    );
    merged.transition.arrivalBandCent = checkedNumber(
      value.transition.arrivalBandCent,
      policy.transition.arrivalBandCent.minimum,
      policy.transition.arrivalBandCent.maximum,
      defaults.transition.arrivalBandCent,
      "analysis.transition.arrivalBandCent"
    );
    merged.transition.settleBandCent = checkedNumber(
      value.transition.settleBandCent,
      policy.transition.settleBandCent.minimum,
      policy.transition.settleBandCent.maximum,
      defaults.transition.settleBandCent,
      "analysis.transition.settleBandCent"
    );
    merged.transition.holdFrames = checkedInteger(
      value.transition.holdFrames,
      policy.transition.holdFrames.minimum,
      policy.transition.holdFrames.maximum,
      defaults.transition.holdFrames,
      "analysis.transition.holdFrames"
    );
    merged.transition.windowMs = checkedNumber(
      value.transition.windowMs,
      policy.transition.windowMs.minimum,
      policy.transition.windowMs.maximum,
      defaults.transition.windowMs,
      "analysis.transition.windowMs"
    );
  }
  return merged;
}

function cloneAnalysisDefaults(): AnalysisParams {
  const defaults = COMPARE_ANALYSIS_DEFAULTS;
  return {
    minValidFramesPerNote: defaults.minValidFramesPerNote,
    edgeExclusionRatio: defaults.edgeExclusionRatio,
    centerMinFrames: defaults.centerMinFrames,
    lowCoverageWarnRatio: defaults.lowCoverageWarnRatio,
    vibrato: {
      ...defaults.vibrato,
      hzRange: [defaults.vibrato.hzRange[0], defaults.vibrato.hzRange[1]],
    },
    transition: { ...defaults.transition },
    anomalyThresholdCent: defaults.anomalyThresholdCent,
  };
}

function isCompareMode(value: unknown): value is CompareInput["mode"] {
  return COMPUTED_PITCH_COMPARE_MODES.some((candidate) => candidate === value);
}

function isAnomalySortMode(value: unknown): value is AnomalySortMode {
  return ANOMALY_SORT_MODES.some((candidate) => candidate === value);
}

function requireContextId(value: unknown, label: string): asserts value is string {
  if (typeof value !== "string" || value.length === 0) {
    throw codedError("INVALID_ARGUMENTS", `${label} must be a non-empty string`);
  }
}

function requireOptionalOrdinal(
  value: unknown,
  label: string
): asserts value is number | undefined {
  if (
    value !== undefined
    && (typeof value !== "number" || !Number.isSafeInteger(value) || value < 0)
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${label} must be a non-negative occurrence ordinal when provided`
    );
  }
}

function pickGrid(series: ComputedPitchSeries) {
  return {
    startBlick: series.startBlick,
    intervalBlick: series.intervalBlick,
    frames: series.frames,
  };
}

function clamp01(value: number): number {
  return Math.min(1, Math.max(0, value));
}
