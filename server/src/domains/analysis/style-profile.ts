import { analyzeStatistics } from "./phrase-analysis.js";
import {
  normalizePhraseGapQuarter,
  segmentPhrases,
} from "./phrase-segmentation.js";
import { REPRESENTATIVE_LIST_MAX_ITEMS } from "../../foundation/response-budget.js";
import { ServiceTiming } from "../../foundation/service-timing.js";
import { isBreathEventLyrics } from "../../contracts/vocal-event-semantics.js";
import { getVocalModeNames } from "../voice/voice-parameters.js";
import {
  unknownContextError,
  type SnapshotStore,
} from "../../context/snapshot.js";
import { selectOccurrenceByOrdinal } from "../../context/scope-source.js";
import { codedError } from "../../foundation/coded-error.js";
import { assertKnownKeys } from "../../contracts/assert-known-keys.js";
import { isRecord } from "../../contracts/value-shape.js";

// sv_style_profile：工程级风格统计聚合（HANDOFF §7 P2 / 研究提示 Layer B）。
//
// 关键契约：
// - 纯内存只读：只读取 range context 已存的纯数据（音符指纹、automationByOccurrence、
//   voiceParameters），不进 ExecutionCoordinator、不访问宿主。
// - section 标签来自调用方：服务不推断 verse/chorus——没有和声标注与音频时任何段落
//   推断都是编造证据；caller-provided label 是唯一诚实来源，provenance 显式声明。
// - 缺数据诚实：target 的 context 未 include automation/voiceParameters 时，对应剖面
//   返回 status:"not_captured" + 警告，不报 0 冒充实测。
// - 参数统计的对象是 Automation 控制点，不是宿主插值后的连续可闻曲线（与 §8.9 M2
//   取舍一致），provenance 显式声明。
// - "br" 是呼吸事件（v0.6.2 契约）：从旋律统计剥离，单独计数。
export const STYLE_PROFILE_INCLUDES = Object.freeze([
  "register",
  "intervals",
  "rhythm",
  "phrases",
  "parameters",
  "vocalModes",
  "languages",
  "breaths",
]);

export const MAX_STYLE_PROFILE_TARGETS = 8;
export const STYLE_PROFILE_LABEL_POLICY = Object.freeze({ minLength: 1, maxLength: 64 });

const PROVENANCE = Object.freeze({
  basis: "derived_not_host_fact",
  sectionLabels: "caller_provided_not_inferred",
  parameterStatistics: "automation_control_points_not_rendered_curve",
  phraseSegmentation: "rest_threshold_heuristic",
  breathDetection: "official_documented_special_lyric_br",
  singerIdentity: "unobservable",
  perception: "human_only",
});

type Warning = { code: string; message: string; [key: string]: unknown };
type StyleInclude = (typeof STYLE_PROFILE_INCLUDES)[number];
type ProfileTargetInput = { contextId: string; occurrence?: number; label?: string };
type ProfileInput = {
  targets: ProfileTargetInput[];
  include: Set<StyleInclude>;
  phraseGapQuarter: number;
};
type ProfileNote = Record<string, unknown> & {
  indexInGroup: number;
  lyrics: unknown;
  pitch: number;
  targetSemitone: number;
  languageOverride: string;
  absOnsetBlick: number;
  absEndBlick: number;
  durationBlick: number;
};
type PhrasePoolItem = {
  noteCount: number;
  durationQuarter: number;
  startBlick: number;
  endBlick: number;
};
type RestPool = { count: number; totalQuarter: number; longestQuarter: number | null };
type ProfilePools = {
  pitches: number[];
  durationsQuarter: number[];
  intervalHistogram: Record<string, number>;
  intervalCount: number;
  rests: RestPool;
  phrases: PhrasePoolItem[];
  breathTotalQuarter: number;
  languageHistogram: Record<string, number>;
};
type AutomationPoint = { absoluteBlick: number; value: number };
type AutomationCurve = {
  resolvedParameter: string;
  points: AutomationPoint[];
  definition?: { defaultValue?: unknown };
};
type ParameterCurveSummary = {
  parameter: string;
  pointCount: number;
  min: number | null;
  max: number | null;
  mean: number | null;
  [key: string]: unknown;
};
type AggregateParameter = {
  parameter: string;
  pointCount: number;
  min: number | null;
  max: number | null;
  weightedMeanNumerator: number;
};
type ParameterSection =
  | { status: "not_captured" }
  | { status: "captured"; curves: ParameterCurveSummary[] };
type VocalModeSection =
  | { status: "not_captured" }
  | { status: "captured"; vocalModeNames: string[]; [key: string]: unknown };
type ProfileSections = Record<string, unknown> & {
  parameters?: ParameterSection;
  vocalModes?: VocalModeSection;
};
type TargetProfile = {
  index: number;
  label: string | null;
  contextId: string;
  occurrence: Record<string, unknown>;
  noteCount: number;
  breathCount: number;
  quarterBlick: number;
  sections: ProfileSections;
  pools: ProfilePools;
};
type StyleServiceOptions = { store?: SnapshotStore; now?: () => number };
type ProfileLoaded = ReturnType<typeof resolveProfileTarget>;

export class StyleProfileService {
  readonly store: SnapshotStore;
  readonly now: () => number;
  constructor({ store, now = () => Date.now() }: StyleServiceOptions = {}) {
    if (!store) throw new Error("StyleProfileService requires the shared SnapshotStore");
    this.store = store;
    this.now = now;
  }

  async profile(request: unknown = {}) {
    const timer = new ServiceTiming({
      now: this.now,
      phaseNames: ["loadMs", "analyzeMs", "aggregateMs"],
    });
    const input = normalizeProfileRequest(request);
    // 纯内存服务：不进入协调器；coordinatorQueueMs/operationMs 恒 0，如实报告。
    timer.requestCoordinator();
    const warnings: Warning[] = [];
    const loadedTargets = await timer.measure("loadMs", () =>
      input.targets.map((target, index) => resolveProfileTarget(this.store, target, index))
    );
    const profiles = await timer.measure("analyzeMs", () =>
      loadedTargets.map((loaded) => buildTargetProfile(loaded, input, warnings))
    );
    if (profiles.every((profile) => profile.noteCount === 0)) {
      throw codedError(
        "NO_MELODIC_NOTES",
        "every captured note across all targets is a breath event (lyrics 'br'); there is no melodic material to profile"
      );
    }
    const aggregate = await timer.measure("aggregateMs", () => buildAggregate(profiles, input));
    return {
      ok: true,
      status: "succeeded",
      targetCount: profiles.length,
      targets: profiles.map((profile) => publicTargetProfile(profile)),
      aggregate,
      provenance: PROVENANCE,
      warnings,
      timings: timer.finish(),
    };
  }
}

// ---------- 上下文解析（与 phrase-analysis 同模式，错误信息标注 target 序号） ----------

function resolveProfileTarget(
  store: SnapshotStore,
  target: ProfileTargetInput,
  index: number
) {
  const label = `targets[${index}]`;
  const stored = store.get(target.contextId);
  if (!stored) {
    throw unknownContextError(store, target.contextId, label);
  }
  if (stored.context.kind !== "range") {
    throw codedError(
      "INVALID_CONTEXT",
      `${label}: sv_style_profile needs a range context from sv_snapshot_range with include ["notes"]`
    );
  }
  const occurrences = Array.isArray(stored.context.occurrences)
    ? stored.context.occurrences
    : [];
  const { occurrence, ordinal } = selectOccurrenceByOrdinal(
    occurrences,
    target.occurrence,
    {
      eligible: (item) =>
        isRecord(item)
        && Array.isArray(item.noteFingerprints)
        && item.noteFingerprints.length > 0,
      noneCode: "NOTES_NOT_CAPTURED",
      noneMessage: `${label}: sv_style_profile needs note fingerprints; re-run sv_snapshot_range with include ["notes"]`,
      ambiguousMessage: `${label}: range context has multiple occurrences with notes; pass one occurrence ordinal`,
    }
  );
  if (!isRecord(occurrence)) {
    throw codedError("INVALID_CONTEXT", `${label}: selected occurrence must be an object`);
  }
  const quarterBlick = stored.context.quarterBlick;
  if (typeof quarterBlick !== "number" || !Number.isSafeInteger(quarterBlick) || quarterBlick <= 0) {
    throw codedError("INVALID_CONTEXT", `${label}: context is missing a usable SV.QUARTER timebase`);
  }
  const timeOffset = optionalFiniteNumber(occurrence.timeOffsetBlick, 0);
  const fingerprints = Array.isArray(occurrence.noteFingerprints)
    ? occurrence.noteFingerprints
    : [];
  const allNotes = fingerprints
    .map((fingerprint) => normalizeProfileFingerprint(fingerprint, timeOffset))
    .sort((left, right) => left.absOnsetBlick - right.absOnsetBlick);
  const notes = allNotes.filter((note) => !isBreathEventLyrics(note.lyrics));
  const breathNotes = allNotes.filter((note) => isBreathEventLyrics(note.lyrics));
  return {
    index,
    label: target.label ?? null,
    stored,
    occurrence,
    occurrenceOrdinal: ordinal,
    notes,
    breathNotes,
    quarterBlick,
  };
}

function normalizeProfileFingerprint(value: unknown, timeOffset: number): ProfileNote {
  if (!isRecord(value)) {
    throw codedError("INVALID_CONTEXT", "captured note fingerprint must be an object");
  }
  const indexInGroup = requiredFingerprintNumber(value.indexInGroup, "indexInGroup");
  const pitch = requiredFingerprintNumber(value.pitch, "pitch");
  const onsetBlick = requiredFingerprintNumber(value.onsetBlick, "onsetBlick");
  const durationBlick = requiredFingerprintNumber(value.durationBlick, "durationBlick");
  const detuneCents = optionalFiniteNumber(value.detuneCents, 0);
  return {
    indexInGroup,
    lyrics: value.lyrics,
    pitch,
    targetSemitone: pitch + detuneCents / 100,
    languageOverride: typeof value.languageOverride === "string" ? value.languageOverride : "",
    absOnsetBlick: timeOffset + onsetBlick,
    absEndBlick: timeOffset + onsetBlick + durationBlick,
    durationBlick,
  };
}

function requiredFingerprintNumber(value: unknown, field: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw codedError("INVALID_CONTEXT", `captured note fingerprint ${field} must be finite`);
  }
  return value;
}

function optionalFiniteNumber(value: unknown, fallback: number): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

// ---------- 逐 target 剖面 ----------

function buildTargetProfile(
  loaded: ProfileLoaded,
  input: ProfileInput,
  warnings: Warning[]
): TargetProfile {
  const targetLabel = loaded.label
    ? `targets[${loaded.index}] (${loaded.label})`
    : `targets[${loaded.index}]`;
  const sections: ProfileSections = {};
  const pools: ProfilePools = {
    pitches: loaded.notes.map((note) => note.pitch),
    durationsQuarter: loaded.notes.map(
      (note) => note.durationBlick / loaded.quarterBlick
    ),
    intervalHistogram: Object.create(null) as Record<string, number>,
    intervalCount: 0,
    rests: { count: 0, totalQuarter: 0, longestQuarter: null },
    phrases: [],
    breathTotalQuarter: loaded.breathNotes.reduce(
      (sum, note) => sum + note.durationBlick / loaded.quarterBlick,
      0
    ),
    languageHistogram: Object.create(null) as Record<string, number>,
  };
  const profile: TargetProfile = {
    index: loaded.index,
    label: loaded.label,
    contextId: loaded.stored.contextId,
    occurrence: {
      occurrence: loaded.occurrenceOrdinal,
      trackIndex: loaded.occurrence.trackIndex,
      groupIndex: loaded.occurrence.groupIndex,
      targetGroupUuid: loaded.occurrence.targetGroupUuid,
    },
    noteCount: loaded.notes.length,
    breathCount: loaded.breathNotes.length,
    quarterBlick: loaded.quarterBlick,
    sections,
    // 聚合层用的原始池（不进响应）：跨 target 中位数必须用合并样本重算，不能平均中位数。
    pools,
  };
  if (loaded.notes.length === 0) {
    warnings.push({
      code: "TARGET_NO_MELODIC_NOTES",
      message: `${targetLabel}: every captured note is a breath event; melodic sections are null for this target.`,
    });
  }
  const hasMelody = loaded.notes.length > 0;
  const stats = hasMelody
    ? analyzeStatistics({ notes: loaded.notes, quarterBlick: loaded.quarterBlick })
    : null;
  if (stats) {
    profile.pools.intervalHistogram = { ...stats.intervals.histogram };
    profile.pools.intervalCount = stats.intervals.count;
    profile.pools.rests = { ...stats.rests, longestQuarter: stats.rests.longestQuarter };
  }
  if (input.include.has("register")) {
    profile.sections.register = stats ? stats.register : null;
  }
  if (input.include.has("intervals")) {
    profile.sections.intervals = stats ? stats.intervals : null;
  }
  if (input.include.has("rhythm")) {
    profile.sections.rhythm = stats ? { ...stats.rhythm, rests: stats.rests } : null;
  }
  if (input.include.has("phrases")) {
    profile.sections.phrases = hasMelody
      ? buildPhraseSection(loaded, input, profile.pools)
      : null;
  }
  if (input.include.has("breaths")) {
    profile.sections.breaths = {
      count: loaded.breathNotes.length,
      totalQuarter: profile.pools.breathTotalQuarter,
      // 呼吸密度以旋律跨度为分母；无旋律时 null。
      perQuarter:
        hasMelody && loaded.notes.length > 0
          ? loaded.breathNotes.length /
            Math.max(
              1e-9,
              (loaded.notes[loaded.notes.length - 1].absEndBlick - loaded.notes[0].absOnsetBlick) /
                loaded.quarterBlick
            )
          : null,
    };
  }
  if (input.include.has("languages")) {
    profile.sections.languages = buildLanguageSection(loaded, profile.pools);
  }
  if (input.include.has("parameters")) {
    profile.sections.parameters = buildParameterSection(loaded, input, warnings, targetLabel, profile);
  }
  if (input.include.has("vocalModes")) {
    profile.sections.vocalModes = buildVocalModeSection(loaded, warnings, targetLabel);
  }
  return profile;
}

function buildPhraseSection(
  loaded: ProfileLoaded,
  input: ProfileInput,
  pools: ProfilePools
) {
  const gapBlick = Math.max(1, Math.round(input.phraseGapQuarter * loaded.quarterBlick));
  const phrases = segmentPhrases(loaded.notes, gapBlick);
  const items = phrases.map((phrase) => {
    const first = phrase.notes[0];
    const last = phrase.notes[phrase.notes.length - 1];
    return {
      noteCount: phrase.notes.length,
      durationQuarter: (last.absEndBlick - first.absOnsetBlick) / loaded.quarterBlick,
      startBlick: first.absOnsetBlick,
      endBlick: last.absEndBlick,
    };
  });
  pools.phrases = items;
  const noteCounts = items.map((item) => item.noteCount);
  const durations = items.map((item) => item.durationQuarter);
  return {
    phraseGapQuarter: input.phraseGapQuarter,
    count: items.length,
    noteCount: { min: Math.min(...noteCounts), max: Math.max(...noteCounts) },
    durationQuarter: {
      min: Math.min(...durations),
      max: Math.max(...durations),
      median: median([...durations].sort((left, right) => left - right)),
    },
  };
}

function buildLanguageSection(loaded: ProfileLoaded, pools: ProfilePools) {
  const histogram: Record<string, number> = Object.create(null);
  for (const note of loaded.notes) {
    const key = note.languageOverride === "" ? "none" : note.languageOverride;
    histogram[key] = (histogram[key] ?? 0) + 1;
  }
  pools.languageHistogram = { ...histogram };
  const overrides = Object.keys(histogram).filter((key) => key !== "none");
  return {
    overrideHistogram: histogram,
    distinctOverrides: overrides,
    mixedLanguages: overrides.length >= 2,
    noOverrideCount: histogram.none ?? 0,
  };
}

function buildParameterSection(
  loaded: ProfileLoaded,
  input: ProfileInput,
  warnings: Warning[],
  targetLabel: string,
  profile: TargetProfile
): ParameterSection {
  // automationCaptured 区分"context 没 include automation"与"确实无曲线"。
  if (loaded.stored.context.automationCaptured !== true) {
    warnings.push({
      code: "AUTOMATION_NOT_CAPTURED",
      message: `${targetLabel}: the range context was captured without include ["automation"]; parameter statistics are unavailable — re-snapshot with automation included.`,
    });
    return { status: "not_captured" };
  }
  const curves = readAutomationCurves(loaded);
  const phraseSpans = (profile.pools.phrases ?? []).map((phrase) => ({
    startBlick: phrase.startBlick,
    endBlick: phrase.endBlick,
  }));
  const items = curves.map((curve) => {
    const values = curve.points.map((point) => point.value);
    const rawDefaultValue = curve.definition?.defaultValue;
    const defaultValue =
      typeof rawDefaultValue === "number" && Number.isFinite(rawDefaultValue)
        ? rawDefaultValue
        : null;
    const nonDefaultCount = defaultValue !== null
      ? values.filter((value) => value !== defaultValue).length
      : null;
    const perPhrase =
      phraseSpans.length > 0
        ? phraseSpans.slice(0, REPRESENTATIVE_LIST_MAX_ITEMS).map((span) => {
            const inSpan = curve.points
              .filter(
                (point) => point.absoluteBlick >= span.startBlick && point.absoluteBlick <= span.endBlick
              )
              .map((point) => point.value);
            return inSpan.length > 0
              ? { pointCount: inSpan.length, min: Math.min(...inSpan), max: Math.max(...inSpan) }
              : { pointCount: 0, min: null, max: null };
          })
        : [];
    return {
      parameter: curve.resolvedParameter,
      pointCount: values.length,
      ...(values.length > 0
        ? {
            min: Math.min(...values),
            max: Math.max(...values),
            mean: values.reduce((sum, value) => sum + value, 0) / values.length,
          }
        : { min: null, max: null, mean: null }),
      defaultValue,
      nonDefaultRatio:
        nonDefaultCount !== null && values.length > 0 ? nonDefaultCount / values.length : null,
      ...(perPhrase.length > 0 ? { perPhrase } : {}),
    };
  });
  return { status: "captured", curves: items };
}

function readAutomationCurves(loaded: ProfileLoaded): AutomationCurve[] {
  const map = loaded.stored.context.automationByOccurrence;
  if (!isRecord(map)) return [];
  const value = map[String(loaded.occurrenceOrdinal)];
  return Array.isArray(value) ? value.filter(isAutomationCurve) : [];
}

function isAutomationCurve(value: unknown): value is AutomationCurve {
  return isRecord(value)
    && typeof value.resolvedParameter === "string"
    && Array.isArray(value.points)
    && value.points.every(isAutomationPoint)
    && (value.definition === undefined || isRecord(value.definition));
}

function isAutomationPoint(value: unknown): value is AutomationPoint {
  return isRecord(value)
    && typeof value.absoluteBlick === "number"
    && Number.isFinite(value.absoluteBlick)
    && typeof value.value === "number"
    && Number.isFinite(value.value);
}

function buildVocalModeSection(
  loaded: ProfileLoaded,
  warnings: Warning[],
  targetLabel: string
): VocalModeSection {
  const voice = loaded.occurrence.voiceParameters;
  if (voice === undefined) {
    warnings.push({
      code: "VOICE_NOT_CAPTURED",
      message: `${targetLabel}: the range context was captured without include ["voiceParameters"]; vocal mode data is unavailable — re-snapshot with voiceParameters included.`,
    });
    return { status: "not_captured" };
  }
  const vocalModeNames = getVocalModeNames(voice);
  const voiceRecord = isRecord(voice) ? voice : {};
  const staticParameters: Record<string, unknown> = Object.create(null);
  for (const [key, value] of Object.entries(voiceRecord)) {
    if (key === "vocalModeParams") continue;
    staticParameters[key] = value;
  }
  return {
    status: "captured",
    vocalModeNames,
    vocalModeParams: voiceRecord.vocalModeParams ?? {},
    staticParameters,
    singerIdentity: "unobservable",
  };
}

// ---------- 聚合层 ----------

function buildAggregate(profiles: TargetProfile[], input: ProfileInput) {
  const overall = aggregateGroup(profiles, input);
  const labeled = profiles.filter(
    (profile): profile is TargetProfile & { label: string } => profile.label !== null
  );
  const byLabel: Record<string, unknown> = Object.create(null);
  for (const label of [...new Set(labeled.map((profile) => profile.label))]) {
    byLabel[label] = aggregateGroup(
      labeled.filter((profile) => profile.label === label),
      input
    );
  }
  return {
    overall,
    ...(Object.keys(byLabel).length > 0 ? { byLabel } : {}),
  };
}

function aggregateGroup(profiles: TargetProfile[], input: ProfileInput) {
  const breathCount = profiles.reduce((sum, profile) => sum + profile.breathCount, 0);
  const group: Record<string, unknown> = {
    targetCount: profiles.length,
    targetIndices: profiles.map((profile) => profile.index),
    noteCount: profiles.reduce((sum, profile) => sum + profile.noteCount, 0),
    breathCount,
  };
  const pooledPitches = profiles
    .flatMap((profile) => profile.pools.pitches)
    .sort((left, right) => left - right);
  const pooledDurations = profiles
    .flatMap((profile) => profile.pools.durationsQuarter)
    .sort((left, right) => left - right);
  if (input.include.has("register")) {
    group.register =
      pooledPitches.length > 0
        ? {
            minPitch: pooledPitches[0],
            maxPitch: pooledPitches[pooledPitches.length - 1],
            medianPitch: median(pooledPitches),
            ambitusSemitones: pooledPitches[pooledPitches.length - 1] - pooledPitches[0],
          }
        : null;
  }
  if (input.include.has("intervals")) {
    // 音程只在各 target 内部成立（跨 target 边界的"音程"没有音乐意义），聚合是直方图求和。
    const histogram: Record<string, number> = Object.create(null);
    let count = 0;
    for (const profile of profiles) {
      count += profile.pools.intervalCount;
      for (const [key, value] of Object.entries(profile.pools.intervalHistogram)) {
        histogram[key] = (histogram[key] ?? 0) + value;
      }
    }
    const stepwise = Object.entries(histogram)
      .filter(([key]) => Math.abs(Number(key)) <= 2)
      .reduce((sum, [, value]) => sum + value, 0);
    group.intervals =
      count > 0 ? { count, histogram, stepwiseRatio: stepwise / count } : null;
  }
  if (input.include.has("rhythm")) {
    const rests = profiles.reduce<RestPool>(
      (merged, profile) => ({
        count: merged.count + profile.pools.rests.count,
        totalQuarter: merged.totalQuarter + profile.pools.rests.totalQuarter,
        longestQuarter:
          profile.pools.rests.longestQuarter === null
            ? merged.longestQuarter
            : Math.max(merged.longestQuarter ?? -Infinity, profile.pools.rests.longestQuarter),
      }),
      { count: 0, totalQuarter: 0, longestQuarter: null }
    );
    group.rhythm =
      pooledDurations.length > 0
        ? {
            minDurationQuarter: pooledDurations[0],
            maxDurationQuarter: pooledDurations[pooledDurations.length - 1],
            medianDurationQuarter: median(pooledDurations),
            sustainCount: pooledDurations.filter((duration) => duration >= 2).length,
            rests,
          }
        : null;
  }
  if (input.include.has("phrases")) {
    const pooledPhrases = profiles.flatMap((profile) => profile.pools.phrases);
    const noteCounts = pooledPhrases.map((phrase) => phrase.noteCount);
    const durations = pooledPhrases
      .map((phrase) => phrase.durationQuarter)
      .sort((left, right) => left - right);
    group.phrases =
      pooledPhrases.length > 0
        ? {
            count: pooledPhrases.length,
            noteCount: { min: Math.min(...noteCounts), max: Math.max(...noteCounts) },
            durationQuarter: {
              min: durations[0],
              max: durations[durations.length - 1],
              median: median(durations),
            },
          }
        : null;
  }
  if (input.include.has("breaths")) {
    group.breaths = {
      count: breathCount,
      totalQuarter: profiles.reduce((sum, profile) => sum + profile.pools.breathTotalQuarter, 0),
    };
  }
  if (input.include.has("languages")) {
    const histogram: Record<string, number> = Object.create(null);
    for (const profile of profiles) {
      for (const [key, value] of Object.entries(profile.pools.languageHistogram)) {
        histogram[key] = (histogram[key] ?? 0) + value;
      }
    }
    const overrides = Object.keys(histogram).filter((key) => key !== "none");
    group.languages = {
      overrideHistogram: histogram,
      distinctOverrides: overrides,
      mixedLanguages: overrides.length >= 2,
    };
  }
  if (input.include.has("parameters")) {
    // 只聚合 captured 的 target；not_captured 不混入（缺数据不能被平均掉）。
    const byParameter = new Map<string, AggregateParameter>();
    let capturedTargets = 0;
    for (const profile of profiles) {
      const section = profile.sections.parameters;
      if (!section || section.status !== "captured") continue;
      capturedTargets += 1;
      for (const curve of section.curves) {
        const entry = byParameter.get(curve.parameter) ?? {
          parameter: curve.parameter,
          pointCount: 0,
          min: null,
          max: null,
          weightedMeanNumerator: 0,
        };
        entry.pointCount += curve.pointCount;
        if (curve.min !== null) entry.min = entry.min === null ? curve.min : Math.min(entry.min, curve.min);
        if (curve.max !== null) entry.max = entry.max === null ? curve.max : Math.max(entry.max, curve.max);
        if (curve.mean !== null) entry.weightedMeanNumerator += curve.mean * curve.pointCount;
        byParameter.set(curve.parameter, entry);
      }
    }
    group.parameters = {
      capturedTargets,
      notCapturedTargets: profiles.length - capturedTargets,
      curves: [...byParameter.values()].map((entry) => ({
        parameter: entry.parameter,
        pointCount: entry.pointCount,
        min: entry.min,
        max: entry.max,
        mean: entry.pointCount > 0 ? entry.weightedMeanNumerator / entry.pointCount : null,
      })),
    };
  }
  if (input.include.has("vocalModes")) {
    const names = new Set<string>();
    let capturedTargets = 0;
    for (const profile of profiles) {
      const section = profile.sections.vocalModes;
      if (!section || section.status !== "captured") continue;
      capturedTargets += 1;
      for (const name of section.vocalModeNames) names.add(name);
    }
    group.vocalModes = {
      capturedTargets,
      notCapturedTargets: profiles.length - capturedTargets,
      vocalModeNames: [...names].sort(),
      singerIdentity: "unobservable",
    };
  }
  return group;
}

// ---------- 响应裁剪 ----------

// 单一响应形状（§4.4 规则 14）：sections 一律返回。它按 include 有界，
// 而"让调用方选形状"会让同一个 operation 有三份契约。
function publicTargetProfile(profile: TargetProfile) {
  const base = {
    index: profile.index,
    label: profile.label,
    contextId: profile.contextId,
    occurrence: profile.occurrence,
    noteCount: profile.noteCount,
    breathCount: profile.breathCount,
  };
  return { ...base, sections: profile.sections };
}

// ---------- 统计小工具 ----------

function median(sortedAscending: readonly number[]): number {
  const n = sortedAscending.length;
  return n % 2 === 1
    ? sortedAscending[(n - 1) / 2]
    : (sortedAscending[n / 2 - 1] + sortedAscending[n / 2]) / 2;
}

// ---------- 请求校验 ----------

function normalizeProfileRequest(request: unknown): ProfileInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  assertKnownKeys(request, ["targets", "include", "phraseGapQuarter"], "request");
  if (
    !Array.isArray(request.targets)
    || request.targets.length < 1
    || request.targets.length > MAX_STYLE_PROFILE_TARGETS
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `targets must be an array of 1-${MAX_STYLE_PROFILE_TARGETS} items`
    );
  }
  const targets: ProfileTargetInput[] = request.targets.map((target, index) => {
    const label = `targets[${index}]`;
    if (!isRecord(target)) throw codedError("INVALID_ARGUMENTS", `${label} must be an object`);
    assertKnownKeys(target, ["contextId", "occurrence", "label"], label);
    if (typeof target.contextId !== "string" || target.contextId.length === 0) {
      throw codedError("INVALID_ARGUMENTS", `${label}.contextId must be a non-empty string`);
    }
    const occurrence = target.occurrence;
    if (
      occurrence !== undefined
      && (typeof occurrence !== "number" || !Number.isSafeInteger(occurrence) || occurrence < 0)
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `${label}.occurrence must be a non-negative occurrence ordinal when provided`
      );
    }
    const targetLabel = target.label;
    if (
      targetLabel !== undefined
      && (
        typeof targetLabel !== "string"
        || targetLabel.length < STYLE_PROFILE_LABEL_POLICY.minLength
        || targetLabel.length > STYLE_PROFILE_LABEL_POLICY.maxLength
      )
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `${label}.label must be a ${STYLE_PROFILE_LABEL_POLICY.minLength}-${STYLE_PROFILE_LABEL_POLICY.maxLength} character string when provided`
      );
    }
    return {
      contextId: target.contextId,
      occurrence,
      label: typeof targetLabel === "string" ? targetLabel : undefined,
    };
  });
  // 重复 target 会让聚合统计重复计数，直接拒绝。
  const seen = new Set<string>();
  for (let index = 0; index < targets.length; index += 1) {
    const key = `${targets[index].contextId}\u0000${targets[index].occurrence ?? ""}`;
    if (seen.has(key)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `targets[${index}] duplicates an earlier target (same contextId and occurrence); duplicates would double-count aggregate statistics`
      );
    }
    seen.add(key);
  }
  let include: Set<StyleInclude>;
  if (request.include === undefined) {
    include = new Set(STYLE_PROFILE_INCLUDES);
  } else {
    if (
      !Array.isArray(request.include)
      || request.include.length === 0
      || !request.include.every(isStyleInclude)
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `include must be a non-empty array from ${STYLE_PROFILE_INCLUDES.join(", ")}`
      );
    }
    include = new Set(request.include);
  }
  // parameters 的乐句分段依赖 phrases 池；单独 include parameters 时静默附带 phrases 计算
  // 会让响应缺 phrases 段还耗算力——只在 include phrases 时才给 perPhrase。
  const phraseGapQuarter = normalizePhraseGapQuarter(request.phraseGapQuarter);
  return { targets, include, phraseGapQuarter };
}

function isStyleInclude(value: unknown): value is StyleInclude {
  return typeof value === "string"
    && STYLE_PROFILE_INCLUDES.some((candidate) => candidate === value);
}
