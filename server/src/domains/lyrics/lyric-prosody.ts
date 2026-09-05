import { artifactReference, type ArtifactStore } from "../../artifacts/artifact-store.js";
import {
  classifyCharacter,
  countEnglishSyllables,
  isJapaneseSmallKana,
  splitKanaMorae,
} from "./lyric-align.js";
import {
  isMandarinReadingCandidate,
  lookupMandarinReading,
  MANDARIN_READING_DATA,
} from "./mandarin-reading-data.js";
import { blickToMusical, type MeterMark } from "../../foundation/musical-time.js";
import { REPRESENTATIVE_LIST_MAX_ITEMS } from "../../foundation/response-budget.js";
import { ServiceTiming } from "../../foundation/service-timing.js";
import {
  analyzeVocalEventSequence,
  isBreathEventLyrics as isBreathLyrics,
} from "../../contracts/vocal-event-semantics.js";
import {
  unknownContextError,
  type SnapshotEntry,
  type SnapshotStore,
} from "../../context/snapshot.js";
import {
  selectOccurrenceByOrdinal,
  type RangeOccurrence,
} from "../../context/scope-source.js";
import { codedError } from "../../foundation/coded-error.js";
import { assertKnownKeys } from "../../contracts/assert-known-keys.js";
import { isRecord } from "../../contracts/value-shape.js";
import { appendWarningOnce } from "../../foundation/warning-list.js";

// sv_validate_lyrics_prosody：咬字/韵律校验器（黑盒审计 M-02 / 研究提示 Layer C）。
//
// 关键契约：
// - 纯内存只读：只读取 range context 已存的音符指纹、meterMarks 和 processing 摘要，
//   不进 ExecutionCoordinator、不访问宿主。
// - 只报告不修改：定位是校验器——issues 携带建议（suggestion）指向 sv_patch_notes /
//   sv_align_lyrics / sv_restructure_notes，本工具绝不生成 patch，更不写宿主。
// - 分档诚实置信：mora 切分是确定性规则；英语音节数是启发式（文献 ~85-90%）；
//   重读位置是"首音节重读"近似（无词典），只发 info 级、confidence:"low"，绝不报 error。
// - 音素覆盖率遵守 §5.4 两维度语义：br/延音（"-"/"+"）的空音素合法，只报旋律词音符的
//   空音素；普通话读音只反查宿主 G2P 的无调拼音，未知格式和声调差异绝不猜测。
export const PROSODY_CHECKS = Object.freeze([
  "breath",
  "specialLyricChains",
  "japaneseMora",
  "englishSyllables",
  "languageConsistency",
  "stressAlignment",
  "mandarinReading",
  "phonemeCoverage",
] as const);

const LONG_BREATH_QUARTERS = 2;

const PROVENANCE = Object.freeze({
  validator: "deterministic_and_heuristic_checks",
  japaneseMora: "deterministic_mora_rules",
  englishSyllables: "heuristic_vowel_groups_85_90_percent_literature_range",
  stressModel: "first_syllable_heuristic_no_dictionary",
  strongBeatModel: "downbeat_and_midbar_from_meter_marks",
  breathDetection: "official_documented_special_lyric_br",
  specialLyricRoles: "official_v2_manual_enter_notes",
  specialLyricChainSpacing: "host_observed_requires_profile_calibration",
  mandarinReading: "host_g2p_readback_toneless_pinyin_lookup",
  mandarinReadingLimit: "tone_only_differences_not_distinguishable",
  phonemeCoverage: "snapshot_time_processing_state_not_live",
  basis: "derived_not_host_fact",
  perception: "human_only",
});

type ProsodyCheck = (typeof PROSODY_CHECKS)[number];
type Severity = "error" | "warning" | "info";
type Warning = { code: string; message: string; [key: string]: unknown };

interface ProsodyFingerprint extends Record<string, unknown> {
  indexInGroup: number;
  lyrics: string | null;
  phonemesOverride?: string | null;
  languageOverride?: string | null;
  pitch: number;
  onsetBlick: number;
  durationBlick: number;
}

interface ProsodyOccurrence extends RangeOccurrence {
  noteFingerprints: ProsodyFingerprint[];
  processing?: unknown;
  timeOffsetBlick?: number;
}

interface ProsodyContext extends Record<string, unknown> {
  kind: "range";
  occurrences: unknown[];
  quarterBlick: number;
  meterMarks?: unknown;
}

type ProsodyStored = SnapshotEntry & { context: ProsodyContext };

interface ProsodyNote extends Record<string, unknown> {
  indexInGroup: number;
  lyrics: string | null;
  phonemesOverride: string;
  languageOverride: string;
  pitch: number;
  absOnsetBlick: number;
  durationBlick: number;
}

interface ProsodyLoaded {
  stored: ProsodyStored;
  occurrence: ProsodyOccurrence;
  ordinal: number;
  notes: ProsodyNote[];
  quarterBlick: number;
  meterMarks: MeterMark[] | null;
}

interface ValidateInput {
  contextId: string;
  occurrence?: number;
  checks: Set<ProsodyCheck>;
}

interface ProsodyIssueDraft extends Record<string, unknown> {
  kind: string;
  severity: Severity;
  confidence: string;
  message: string;
  suggestion: string;
  notes?: Array<number | ProsodyNote>;
  lyrics?: unknown;
}

interface ProsodyIssue extends ProsodyIssueDraft {
  notes: number[];
  lyrics: unknown;
  startBlick: number;
}

type Coverage = Record<string, unknown>;
type ProsodyTimings = ReturnType<ServiceTiming["finish"]>;

interface ProsodyServiceOptions {
  store?: SnapshotStore;
  now?: () => number;
  artifactStore?: ArtifactStore | null;
  sessionId?: string | null;
}

export class LyricProsodyService {
  readonly store: SnapshotStore;
  readonly now: () => number;

  readonly artifactStore: ArtifactStore | null;
  readonly sessionId: string | null;
  constructor({ store, now = () => Date.now(), artifactStore = null, sessionId = null }: ProsodyServiceOptions = {}) {
    if (!store) throw new Error("LyricProsodyService requires the shared SnapshotStore");
    this.store = store;
    this.now = now;
    this.artifactStore = artifactStore;
    this.sessionId = sessionId;
  }

  async validate(request: unknown = {}) {
    const timer = new ServiceTiming({ now: this.now, phaseNames: ["loadMs", "checkMs"] });
    const input = normalizeValidateRequest(request);
    // 纯内存服务：不进入协调器；coordinatorQueueMs/operationMs 恒 0，如实报告。
    timer.requestCoordinator();
    const warnings: Warning[] = [];
    const loaded = await timer.measure("loadMs", async () =>
      resolveValidateSource(this.store, input)
    );
    const { issues, coverage } = await timer.measure("checkMs", async () =>
      runChecks(loaded, input, warnings)
    );
    const response = buildValidateResponse(loaded, input, issues, coverage, warnings, timer.finish());
    let artifactRef;
    if (issues.length > REPRESENTATIVE_LIST_MAX_ITEMS) {
      try {
        if (!this.artifactStore || !this.sessionId) throw new Error("Analysis detail storage is not configured");
        artifactRef = artifactReference(this.artifactStore.seal({
          kind: "lyric-prosody", schemaVersion: "1", sessionId: this.sessionId,
          payload: { ...response, issues, issuesTruncated: false, warnings: warnings.filter((warning) => warning.code !== "ISSUES_TRUNCATED") },
        }));
      } catch {
        warnings.push({ code: "ANALYSIS_DETAIL_UNAVAILABLE", message: "Full prosody issues could not be retained; only representative items are available. Narrow the captured range for complete evidence." });
      }
    }
    return { ...response, ...(artifactRef ? { artifactRef } : {}) };
  }
}

// ---------- 上下文解析（与 phrase-analysis 同模式） ----------

function isProsodyFingerprint(value: unknown): value is ProsodyFingerprint {
  return isRecord(value)
    && typeof value.indexInGroup === "number"
    && (typeof value.lyrics === "string" || value.lyrics === null)
    && (
      value.phonemesOverride === undefined
      || value.phonemesOverride === null
      || typeof value.phonemesOverride === "string"
    )
    && (
      value.languageOverride === undefined
      || value.languageOverride === null
      || typeof value.languageOverride === "string"
    )
    && typeof value.pitch === "number"
    && typeof value.onsetBlick === "number"
    && typeof value.durationBlick === "number";
}

function isProsodyOccurrence(value: unknown): value is ProsodyOccurrence {
  return isRecord(value)
    && Array.isArray(value.noteFingerprints)
    && value.noteFingerprints.every(isProsodyFingerprint)
    && (value.timeOffsetBlick === undefined || typeof value.timeOffsetBlick === "number");
}

function hasCapturedFingerprints(value: unknown): boolean {
  return isRecord(value)
    && Array.isArray(value.noteFingerprints)
    && value.noteFingerprints.length > 0;
}

function isProsodyContext(value: unknown): value is ProsodyContext {
  return isRecord(value)
    && value.kind === "range"
    && Array.isArray(value.occurrences)
    && typeof value.quarterBlick === "number";
}

function isMeterMark(value: unknown): value is MeterMark {
  return isRecord(value)
    && typeof value.position === "number"
    && typeof value.positionBlick === "number"
    && typeof value.numerator === "number"
    && typeof value.denominator === "number";
}

function resolveValidateSource(
  store: SnapshotStore,
  input: ValidateInput
): ProsodyLoaded {
  const stored = store.get(input.contextId);
  if (!stored) {
    throw unknownContextError(store, input.contextId);
  }
  const context: unknown = stored.context;
  if (!isProsodyContext(context)) {
    throw codedError(
      "INVALID_CONTEXT",
      'sv_validate_lyrics_prosody needs a range context from sv_snapshot_range with include ["notes"]'
    );
  }
  const prosodyStored: ProsodyStored = { ...stored, context };
  const { occurrence: selectedOccurrence, ordinal } = selectOccurrenceByOrdinal(
    context.occurrences,
    input.occurrence,
    {
      eligible: hasCapturedFingerprints,
      noneCode: "NOTES_NOT_CAPTURED",
      noneMessage:
        'sv_validate_lyrics_prosody needs note fingerprints; re-run sv_snapshot_range with include ["notes"]',
      ambiguousMessage:
        "range context has multiple occurrences with notes; pass one occurrence ordinal",
    }
  );
  if (!isProsodyOccurrence(selectedOccurrence)) {
    throw codedError("INVALID_CONTEXT", "selected occurrence has malformed note fingerprints");
  }
  const occurrence = selectedOccurrence;
  const quarterBlick = context.quarterBlick;
  if (!Number.isSafeInteger(quarterBlick) || quarterBlick <= 0) {
    throw codedError("INVALID_CONTEXT", "context is missing a usable SV.QUARTER timebase");
  }
  const timeOffset = occurrence.timeOffsetBlick ?? 0;
  const notes = [...(occurrence.noteFingerprints ?? [])]
    .map((fingerprint) => ({
      indexInGroup: fingerprint.indexInGroup,
      lyrics: fingerprint.lyrics,
      phonemesOverride: fingerprint.phonemesOverride ?? "",
      languageOverride: fingerprint.languageOverride ?? "",
      pitch: fingerprint.pitch,
      absOnsetBlick: timeOffset + fingerprint.onsetBlick,
      durationBlick: fingerprint.durationBlick,
    }))
    .sort((left, right) => left.absOnsetBlick - right.absOnsetBlick);
  if (notes.length === 0) {
    throw codedError(
      "NOTES_NOT_CAPTURED",
      'the selected occurrence has no note fingerprints; re-run sv_snapshot_range with include ["notes"]'
    );
  }
  return {
    stored: prosodyStored,
    occurrence,
    ordinal,
    notes,
    quarterBlick,
    meterMarks: Array.isArray(context.meterMarks) && context.meterMarks.every(isMeterMark)
      ? context.meterMarks
      : null,
  };
}

// ---------- 检查执行 ----------

function runChecks(
  loaded: ProsodyLoaded,
  input: ValidateInput,
  warnings: Warning[]
): { issues: ProsodyIssue[]; coverage: Coverage } {
  const issues: ProsodyIssue[] = [];
  const coverage: Coverage = {};
  if (input.checks.has("breath")) checkBreath(loaded, issues);
  if (input.checks.has("specialLyricChains")) checkSpecialLyricChains(loaded, issues);
  if (input.checks.has("japaneseMora")) checkJapaneseMora(loaded, issues);
  if (input.checks.has("englishSyllables")) checkEnglishSyllables(loaded, issues);
  if (input.checks.has("languageConsistency")) checkLanguageConsistency(loaded, issues);
  if (input.checks.has("stressAlignment")) {
    coverage.stressAlignment = checkStressAlignment(loaded, issues, warnings);
  }
  if (input.checks.has("mandarinReading")) {
    coverage.mandarinReading = checkMandarinReading(loaded, issues, warnings);
  }
  if (input.checks.has("phonemeCoverage")) {
    coverage.phonemeCoverage = checkPhonemeCoverage(loaded, issues, warnings);
  }
  // 稳定输出顺序：severity（error > warning > info）内按乐谱时间序。
  const severityRank: Record<Severity, number> = { error: 0, warning: 1, info: 2 };
  issues.sort(
    (left, right) =>
      severityRank[left.severity] - severityRank[right.severity] ||
      left.startBlick - right.startBlick
  );
  return { issues, coverage };
}

function pushIssue(
  issues: ProsodyIssue[],
  note: ProsodyNote,
  issue: ProsodyIssueDraft
): void {
  issues.push({
    ...issue,
    notes: (issue.notes ?? [note]).map((item) =>
      typeof item === "number" ? item : item.indexInGroup
    ),
    lyrics: issue.lyrics ?? note.lyrics,
    startBlick: note.absOnsetBlick,
  });
}

function checkSpecialLyricChains(loaded: ProsodyLoaded, issues: ProsodyIssue[]): void {
  const sequence = analyzeVocalEventSequence(
    loaded.notes.map((note) => ({ ...note, phonemes: note.phonemesOverride }))
  );
  for (const issue of sequence.issues) {
    const severity: Severity = issue.severity === "error" || issue.severity === "info"
      ? issue.severity
      : "warning";
    issues.push({
      ...issue,
      severity,
      // 共享模块回传的是本模块传入的 note 对象；对外身份是组内 index（§3.1）。
      notes: (issue.notes ?? []).flatMap((item) =>
        typeof item.indexInGroup === "number" ? [item.indexInGroup] : []
      ),
      kind: issue.code.toLowerCase(),
      confidence: specialLyricIssueConfidence(issue.code),
      suggestion: specialLyricIssueSuggestion(issue.code),
    });
  }
}

function specialLyricIssueConfidence(code: string): string {
  if (code === "SYLLABLE_CHAIN_GAP") return "host_observed";
  return code === "STANDALONE_APOSTROPHE_UNCALIBRATED" ||
    code === "SUSPICIOUS_SPECIAL_LYRIC_VARIANT" ||
    code === "SYLLABLE_CHAIN_OVERLAP"
    ? "heuristic"
    : "official_contract";
}

function specialLyricIssueSuggestion(code: string): string {
  if (code === "ORPHAN_PLUS" || code === "ORPHAN_PHONATION_CONTINUATION") {
    return "repair the continuation chain with sv_patch_notes or sv_restructure_notes.";
  }
  if (code === "SYLLABLE_CHAIN_GAP" || code === "SYLLABLE_CHAIN_OVERLAP") {
    return "review the two note boundaries, then adjust onset/duration with sv_patch_notes.";
  }
  return "review the special lyric spelling and preserve it unless the intended host semantics are known.";
}

// 1. breath：官方 br 事件不应带 language/phonemes override（override 是可疑残留）；
//    异常长换气只提示不判错。
function checkBreath(loaded: ProsodyLoaded, issues: ProsodyIssue[]): void {
  for (const note of loaded.notes) {
    if (!isBreathLyrics(note.lyrics)) continue;
    if (note.languageOverride !== "" || note.phonemesOverride !== "") {
      pushIssue(issues, note, {
        kind: "breath_with_overrides",
        severity: "warning",
        confidence: "deterministic_rule",
        message: `breath note carries ${[
          note.languageOverride !== "" ? `languageOverride "${note.languageOverride}"` : null,
          note.phonemesOverride !== "" ? `phonemesOverride "${note.phonemesOverride}"` : null,
        ]
          .filter(Boolean)
          .join(" and ")}; "br" is an official breath event and overrides are likely leftovers.`,
        suggestion: "clear the override(s) via sv_patch_notes (set languageOverride/phonemesOverride to \"\").",
      });
    }
    if (note.durationBlick >= LONG_BREATH_QUARTERS * loaded.quarterBlick) {
      pushIssue(issues, note, {
        kind: "breath_unusually_long",
        severity: "info",
        confidence: "heuristic_estimate",
        message: `breath note lasts ${(note.durationBlick / loaded.quarterBlick).toFixed(2)} quarters (>= ${LONG_BREATH_QUARTERS}); confirm it is intentional.`,
        suggestion: "shorten the note with sv_patch_notes if the long breath is unintended.",
      });
    }
  }
}

// 2. japaneseMora：一个音符的歌词切出多个 mora → 需要拆分（唱歌中一 mora 一音符）；
//    小假名起头的歌词无法独立发音。
function checkJapaneseMora(loaded: ProsodyLoaded, issues: ProsodyIssue[]): void {
  for (const note of loaded.notes) {
    const rawLyrics = typeof note.lyrics === "string" ? note.lyrics : "";
    const lyrics = rawLyrics.trim();
    if (
      lyrics.length === 0 ||
      isBreathLyrics(rawLyrics) ||
      rawLyrics === "+" ||
      rawLyrics === "-"
    ) {
      continue;
    }
    const characters = [...lyrics];
    if (!characters.every((character) => classifyCharacter(character) === "kana")) continue;
    if (isJapaneseSmallKana(characters[0])) {
      pushIssue(issues, note, {
        kind: "isolated_small_kana",
        severity: "error",
        confidence: "deterministic_rule",
        message: `lyric "${lyrics}" starts with a small kana, which cannot form a mora on its own.`,
        suggestion: "merge the small kana into the preceding note's lyric via sv_patch_notes.",
      });
      continue;
    }
    const morae = splitKanaMorae(lyrics);
    if (morae.length > 1) {
      pushIssue(issues, note, {
        kind: "note_overfilled_morae",
        severity: "warning",
        confidence: "deterministic_rule",
        message: `lyric "${lyrics}" contains ${morae.length} morae (${morae.join("/")}) on a single note; sung Japanese places one mora per note.`,
        suggestion:
          "split the note with sv_restructure_notes and redistribute the morae, or re-plan the passage with sv_align_lyrics.",
      });
    }
  }
}

// 3. englishSyllables：词的启发式音节数 n 应跟随 n-1 个 "+" 续拍音符。
//    计数本身 ~85-90% 准确（provenance 已声明），偏差只报 warning。
function checkEnglishSyllables(loaded: ProsodyLoaded, issues: ProsodyIssue[]): void {
  for (let index = 0; index < loaded.notes.length; index += 1) {
    const note = loaded.notes[index];
    const rawLyrics = typeof note.lyrics === "string" ? note.lyrics : "";
    const lyrics = rawLyrics.trim();
    if (!/^[A-Za-z][A-Za-z']*$/.test(lyrics) || isBreathLyrics(rawLyrics)) continue;
    // 只在语言可判定为英语时检查：显式 english override，或无 override 且词形是纯拉丁多字母。
    if (note.languageOverride !== "" && note.languageOverride !== "english") continue;
    const syllables = countEnglishSyllables(lyrics);
    let continuations = 0;
    for (let next = index + 1; next < loaded.notes.length; next += 1) {
      if (loaded.notes[next].lyrics === "+") continuations += 1;
      else break;
    }
    if (continuations === syllables - 1) continue;
    const involved = loaded.notes
      .slice(index, index + 1 + Math.max(continuations, 0))
      .map((item) => item.indexInGroup);
    pushIssue(issues, note, {
      kind: continuations < syllables - 1 ? "word_underfilled_syllables" : "word_overfilled_syllables",
      severity: "warning",
      confidence: "heuristic_estimate",
      notes: involved,
      message: `"${lyrics}" is estimated at ${syllables} syllable(s) (heuristic, ~85-90% accurate) but is followed by ${continuations} "+" note(s); expected ${syllables - 1}.`,
      suggestion:
        continuations < syllables - 1
          ? 'add "+" continuation notes (sv_restructure_notes split + sv_patch_notes) or verify the syllable count manually.'
          : 'remove or repurpose the extra "+" note(s), or verify the syllable count manually.',
    });
  }
}

// 4. languageConsistency：歌词字符类别与 languageOverride 冲突。
function checkLanguageConsistency(loaded: ProsodyLoaded, issues: ProsodyIssue[]): void {
  for (const note of loaded.notes) {
    const rawLyrics = typeof note.lyrics === "string" ? note.lyrics : "";
    const lyrics = rawLyrics.trim();
    const override = note.languageOverride;
    if (lyrics.length === 0 || override === "" || isBreathLyrics(rawLyrics)) continue;
    if (rawLyrics === "+" || rawLyrics === "-") {
      // 续拍/延音不承载语言，带 override 属于可疑残留。
      pushIssue(issues, note, {
        kind: "continuation_with_language_override",
        severity: "info",
        confidence: "deterministic_rule",
        message: `continuation note "${lyrics}" carries languageOverride "${override}", which has no effect on a continuation.`,
        suggestion: 'clear the languageOverride via sv_patch_notes if it is a leftover.',
      });
      continue;
    }
    const kinds = new Set([...lyrics].map(classifyCharacter));
    const conflict =
      (kinds.has("kana") && !["japanese"].includes(override)) ||
      (kinds.has("latin") && !kinds.has("kana") && !kinds.has("cjk") && override === "japanese") ||
      (kinds.has("cjk") && override === "english");
    if (conflict) {
      pushIssue(issues, note, {
        kind: "language_override_conflict",
        severity: "warning",
        confidence: "deterministic_rule",
        message: `lyric "${lyrics}" (${[...kinds].filter((kind) => kind !== "separator").join("/")}) conflicts with languageOverride "${override}".`,
        suggestion: "fix the languageOverride via sv_patch_notes, or re-plan with sv_align_lyrics.",
      });
    }
  }
}

// 5. stressAlignment：多音节英语词首音节假设重读（无词典），与拍强比对。
//    强拍=每小节第 1 拍；次强=中拍（4/4 的第 3 拍、6/8 的第 4 拍）。只发 info。
function checkStressAlignment(
  loaded: ProsodyLoaded,
  issues: ProsodyIssue[],
  warnings: Warning[]
): Record<string, unknown> {
  if (!Array.isArray(loaded.meterMarks) || loaded.meterMarks.length === 0) {
    warnings.push({
      code: "METER_NOT_CAPTURED",
      message: "the range context has no meter marks; stressAlignment was skipped.",
    });
    return { status: "not_captured" };
  }
  let checkedWords = 0;
  for (const note of loaded.notes) {
    const rawLyrics = typeof note.lyrics === "string" ? note.lyrics : "";
    const lyrics = rawLyrics.trim();
    if (!/^[A-Za-z][A-Za-z']*$/.test(lyrics) || isBreathLyrics(rawLyrics)) continue;
    if (note.languageOverride !== "" && note.languageOverride !== "english") continue;
    if (countEnglishSyllables(lyrics) < 2) continue;
    checkedWords += 1;
    const musical = blickToMusical(note.absOnsetBlick, loaded.meterMarks, loaded.quarterBlick);
    const strongBeats = strongBeatsFor(musical.numerator);
    const onDownbeatTick = musical.tickInBeatBlick === 0;
    if (!(onDownbeatTick && strongBeats.has(musical.beat))) {
      pushIssue(issues, note, {
        kind: "stressed_syllable_on_weak_beat",
        severity: "info",
        confidence: "low",
        message: `multi-syllable word "${lyrics}" (first-syllable-stress heuristic, no dictionary) starts at bar ${musical.bar} beat ${musical.beat}${musical.tickInBeatBlick > 0 ? "+" : ""}, which is not a strong beat in ${musical.numerator}/${musical.denominator}.`,
        suggestion:
          "if the word's real stress is on the first syllable, consider shifting the onset (sv_patch_notes) or re-syllabifying; ignore if stress falls elsewhere.",
      });
    }
  }
  return { status: "checked", checkedWords };
}

function strongBeatsFor(numerator: number): Set<number> {
  // 每小节第 1 拍恒强；偶数拍号加中拍（4/4→3，6/8→4）。奇数拍号只认 downbeat，不猜分组。
  const strong = new Set<number>([1]);
  if (numerator >= 4 && numerator % 2 === 0) strong.add(numerator / 2 + 1);
  return strong;
}

// 6. mandarinReading：读回宿主 G2P，只把精确命中的 X-SAMPA 转成无调拼音供人工确认。
function checkMandarinReading(
  loaded: ProsodyLoaded,
  issues: ProsodyIssue[],
  warnings: Warning[]
): Record<string, unknown> {
  const candidates = loaded.notes.filter((note) => isMandarinReadingCandidate(note.lyrics));
  const baseCoverage = {
    candidateNotes: candidates.length,
    resolvedReadings: 0,
    unknownPhonemeFormats: 0,
    mappingEntries: MANDARIN_READING_DATA.mappingCount,
    pinyinStyle: MANDARIN_READING_DATA.pinyinStyle,
    toneOnlyDistinctions: "not_distinguishable",
  };
  if (candidates.length === 0) {
    return { status: "checked_no_candidates", ...baseCoverage, hitRate: null };
  }

  const processing = loaded.occurrence.processing;
  if (!isRecord(processing)) {
    appendWarningOnce(warnings, {
      code: "PROCESSING_NOT_CAPTURED",
      message:
        'the range context was captured without include ["processing"]; mandarinReading was skipped — re-snapshot with processing included.',
    });
    return { status: "not_captured", ...baseCoverage, hitRate: null };
  }
  if (!Array.isArray(processing.phonemes)) {
    appendWarningOnce(warnings, {
      code: "PHONEME_STRINGS_NOT_CAPTURED",
      message:
        "the range context has a processing summary without host phoneme strings; re-run sv_snapshot_range before checking mandarinReading.",
    });
    return { status: "not_captured", ...baseCoverage, hitRate: null };
  }
  if (processing.state === "pending") {
    appendWarningOnce(warnings, {
      code: "MANDARIN_READING_PENDING",
      message:
        "host phoneme processing was pending at snapshot time; wait for processing and capture a fresh range context before checking mandarinReading.",
    });
    return {
      status: "captured_pending",
      ...baseCoverage,
      hitRate: null,
      processingState: processing.state,
    };
  }

  let resolvedReadings = 0;
  let unknownPhonemeFormats = 0;
  for (const note of candidates) {
    const hostPhonemes = processing.phonemes[note.indexInGroup];
    const hostReading = lookupMandarinReading(hostPhonemes);
    if (hostReading !== null) {
      resolvedReadings += 1;
      pushIssue(issues, note, {
        code: "MANDARIN_READING_REQUIRES_CONFIRMATION",
        kind: "mandarin_reading",
        severity: "info",
        confidence: "host_g2p_readback",
        hostReading,
        hostPhonemes,
        readingSystem: MANDARIN_READING_DATA.pinyinStyle,
        toneOnlyDistinctions: "not_distinguishable",
        message: `host G2P reads "${note.lyrics}" as toneless pinyin "${hostReading}" (${hostPhonemes}); confirm that reading manually.`,
        suggestion:
          "confirm the intended consonant/final reading by ear; this lookup cannot distinguish readings that differ only by tone.",
      });
      continue;
    }

    unknownPhonemeFormats += 1;
    pushIssue(issues, note, {
      code: "MANDARIN_READING_UNKNOWN_PHONEME_FORMAT",
      kind: "unknown_phoneme_format",
      severity: "warning",
      confidence: "unknown",
      hostReading: null,
      hostPhonemes: typeof hostPhonemes === "string" ? hostPhonemes : null,
      readingSystem: MANDARIN_READING_DATA.pinyinStyle,
      toneOnlyDistinctions: "not_distinguishable",
      message: `host G2P phonemes for "${note.lyrics}" do not match the configured lookup format; no pinyin reading was guessed.`,
      suggestion:
        "inspect the returned hostPhonemes and refresh the lookup only after confirming the host format.",
    });
  }

  const hitRate = resolvedReadings / candidates.length;
  if (resolvedReadings === 0) {
    warnings.push({
      code: "MANDARIN_READING_ZERO_HIT_RATE",
      message: `none of ${candidates.length} polyphonic-character phoneme strings matched the lookup; treat the host format as unverified rather than accepting unknown readings.`,
    });
  }
  return {
    status:
      resolvedReadings === 0
        ? "unknown_phoneme_format"
        : unknownPhonemeFormats > 0
          ? "checked_with_unknown_phoneme_format"
          : "checked",
    ...baseCoverage,
    processingState: processing.state,
    resolvedReadings,
    unknownPhonemeFormats,
    hitRate,
  };
}

// 7. phonemeCoverage：只报旋律词音符的空音素；br 与 "-"/"+" 的空音素合法（§5.4）。
//    processing 是快照时状态，可能滞后于当前宿主，provenance 已声明。
function checkPhonemeCoverage(
  loaded: ProsodyLoaded,
  issues: ProsodyIssue[],
  warnings: Warning[]
): Record<string, unknown> {
  const processing = loaded.occurrence.processing;
  if (!isRecord(processing) || !isRecord(processing.phonemeCoverage)) {
    appendWarningOnce(warnings, {
      code: "PROCESSING_NOT_CAPTURED",
      message:
        'the range context was captured without include ["processing"]; phonemeCoverage was skipped — re-snapshot with processing included.',
    });
    return { status: "not_captured" };
  }
  const rawEmptyNoteIndices = processing.phonemeCoverage.emptyNoteIndices;
  const emptyNoteIndices = Array.isArray(rawEmptyNoteIndices)
    ? rawEmptyNoteIndices.filter(
        (item): item is number => typeof item === "number" && Number.isSafeInteger(item)
      )
    : [];
  const emptyIndices = new Set<number>(emptyNoteIndices);
  const flagged: ProsodyNote[] = [];
  for (const note of loaded.notes) {
    if (!emptyIndices.has(note.indexInGroup)) continue;
    const rawLyrics = typeof note.lyrics === "string" ? note.lyrics : "";
    // 合法空音素：呼吸、延音、续拍。
    if (isBreathLyrics(rawLyrics) || rawLyrics === "-" || rawLyrics === "+") continue;
    flagged.push(note);
  }
  for (const note of flagged) {
    pushIssue(issues, note, {
      kind: "melodic_note_empty_phonemes",
      severity: "warning",
      confidence: "deterministic_rule",
      message: `lyric "${note.lyrics}" produced no phonemes at snapshot time; the host G2P may not recognize the token under the effective language.`,
      suggestion:
        "check the lyric/language with sv_align_lyrics or set an explicit phonemesOverride via sv_patch_notes, then verify with sv_wait_for_processing.",
    });
  }
  return {
    status: processing.state === "pending" ? "captured_pending" : "captured",
    processingState: processing.state,
    flaggedNotes: flagged.length,
    legitimatelyEmpty: emptyNoteIndices.length - flagged.length,
  };
}

// ---------- 响应组装 ----------

function buildValidateResponse(
  loaded: ProsodyLoaded,
  input: ValidateInput,
  issues: ProsodyIssue[],
  coverage: Coverage,
  warnings: Warning[],
  timings: ProsodyTimings
) {
  const counts: Record<Severity, number> = { error: 0, warning: 0, info: 0 };
  const byKind: Record<string, number> = Object.create(null);
  for (const issue of issues) {
    counts[issue.severity] += 1;
    byKind[issue.kind] = (byKind[issue.kind] ?? 0) + 1;
  }
  const cap = REPRESENTATIVE_LIST_MAX_ITEMS;
  if (issues.length > cap) {
    warnings.push({
      code: "ISSUES_TRUNCATED",
      message: `issues reports the first ${cap} of ${issues.length} findings (sorted by severity, then start time); full items require artifactRef.`,
    });
  }
  return {
    ok: true,
    status: "succeeded",
    contextId: loaded.stored.contextId,
    occurrence: {
      occurrence: loaded.ordinal,
      trackIndex: loaded.occurrence.trackIndex,
      groupIndex: loaded.occurrence.groupIndex,
      targetGroupUuid: loaded.occurrence.targetGroupUuid,
    },
    noteCount: loaded.notes.length,
    checks: [...input.checks],
    summary: {
      issueCount: issues.length,
      bySeverity: counts,
      byKind,
      clean: issues.length === 0,
    },
    issues: issues.slice(0, cap),
    issuesTruncated: issues.length > cap,
    coverage,
    provenance: PROVENANCE,
    warnings,
    timings,
  };
}

// ---------- 请求校验 ----------

function isProsodyCheck(value: unknown): value is ProsodyCheck {
  return PROSODY_CHECKS.some((candidate) => candidate === value);
}

function normalizeValidateRequest(request: unknown): ValidateInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  assertKnownKeys(request, ["contextId", "occurrence", "checks"], "request");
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
  let checks: Set<ProsodyCheck>;
  if (request.checks === undefined) {
    checks = new Set(PROSODY_CHECKS);
  } else {
    if (
      !Array.isArray(request.checks) ||
      request.checks.length === 0 ||
      !request.checks.every(isProsodyCheck)
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `checks must be a non-empty array from ${PROSODY_CHECKS.join(", ")}`
      );
    }
    checks = new Set(request.checks);
  }
  return {
    contextId: request.contextId,
    occurrence,
    checks,
  };
}
