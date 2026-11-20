type SpecialVocalRole =
  | "syllable_continuation"
  | "phonation_continuation"
  | "breath_event"
  | "glottal_onset";
type VocalRole = SpecialVocalRole | "lexical_head" | "unknown_special";
type VocalNote = Record<string, unknown>;

type VocalEventClassification = {
  rawLyrics: string;
  role: VocalRole;
  confidence: "official" | "heuristic";
  melodicEligibleByDefault: boolean;
  consumesLyricUnit: boolean;
  closesLexicalChain: boolean;
  phonemeFeatures: string[];
  evidenceCode: string;
  warnings: Array<{ code: string; message: string }>;
};

type VocalEvent = {
  note: VocalNote;
  onsetBlick: number;
  endBlick: number;
  semanticRole: VocalRole;
  semanticEvidence: string;
  classification: VocalEventClassification;
  melodicEligible: boolean;
  continuationValid: boolean | null;
  chainHeadNote: VocalNote | null;
  syllableOrdinal: number | null;
};

type VocalSequenceIssue = {
  code: string;
  severity: string;
  notes: VocalNote[];
  semanticRole: VocalRole;
  lyrics: string;
  startBlick: number;
  message: string;
  gapBlick?: number;
  overlapBlick?: number;
};

const OFFICIAL_SPECIAL_EVIDENCE: Readonly<Record<SpecialVocalRole, string>> = Object.freeze({
  syllable_continuation: "official_documented_special_lyric_plus",
  phonation_continuation: "official_documented_special_lyric_minus",
  breath_event: "official_documented_special_lyric_br",
  glottal_onset: "official_documented_apostrophe_prefix_cl",
});

const SUSPICIOUS_VARIANTS = new Set(["＋", "－", "’", "‘"]);

export function classifyVocalEvent(
  input: { lyrics?: unknown; phonemes?: unknown } = {}
): VocalEventClassification {
  const rawLyrics = typeof input.lyrics === "string" ? input.lyrics : "";
  const phonemeFeatures = classifyPhonemeFeatures(input.phonemes);
  const warnings: Array<{ code: string; message: string }> = [];

  let role: VocalRole = "lexical_head";
  let confidence: "official" | "heuristic" = "official";
  let melodicEligibleByDefault = true;
  let consumesLyricUnit = true;
  let closesLexicalChain = false;
  let evidenceCode = "official_documented_lexical_lyric";

  if (rawLyrics === "+") {
    role = "syllable_continuation";
    consumesLyricUnit = false;
    evidenceCode = OFFICIAL_SPECIAL_EVIDENCE[role];
  } else if (rawLyrics === "-") {
    role = "phonation_continuation";
    consumesLyricUnit = false;
    evidenceCode = OFFICIAL_SPECIAL_EVIDENCE[role];
  } else if (rawLyrics === "br") {
    role = "breath_event";
    melodicEligibleByDefault = false;
    consumesLyricUnit = false;
    closesLexicalChain = true;
    evidenceCode = OFFICIAL_SPECIAL_EVIDENCE[role];
  } else if (rawLyrics.length > 1 && rawLyrics.startsWith("'")) {
    role = "glottal_onset";
    evidenceCode = OFFICIAL_SPECIAL_EVIDENCE[role];
  } else if (rawLyrics === "'") {
    role = "unknown_special";
    confidence = "heuristic";
    melodicEligibleByDefault = false;
    consumesLyricUnit = false;
    closesLexicalChain = true;
    evidenceCode = "standalone_apostrophe_pending_host_calibration";
    warnings.push({
      code: "STANDALONE_APOSTROPHE_UNCALIBRATED",
      message:
        "A standalone apostrophe is not covered by the current V2 contract; preserve it and require human review.",
    });
  } else if (isSuspiciousVariant(rawLyrics)) {
    confidence = "heuristic";
    evidenceCode = "similar_to_official_special_lyric_but_not_exact";
    warnings.push({
      code: "SUSPICIOUS_SPECIAL_LYRIC_VARIANT",
      message:
        "The lyric resembles a documented special lyric but is not its exact ASCII spelling; it was preserved as lexical text.",
    });
  }

  return {
    rawLyrics,
    role,
    confidence,
    melodicEligibleByDefault,
    consumesLyricUnit,
    closesLexicalChain,
    phonemeFeatures,
    evidenceCode,
    warnings,
  };
}

export function analyzeVocalEventSequence(notes: VocalNote[] = []): {
  events: VocalEvent[];
  issues: VocalSequenceIssue[];
} {
  const ordered = notes
    .map((note, originalIndex) => ({
      note,
      originalIndex,
      onsetBlick: noteOnset(note, originalIndex),
      durationBlick: noteDuration(note),
    }))
    .sort(
      (left, right) =>
        left.onsetBlick - right.onsetBlick || left.originalIndex - right.originalIndex
    );

  const events: VocalEvent[] = [];
  const issues: VocalSequenceIssue[] = [];
  let activeLexicalHead: VocalEvent | null = null;
  let activePronunciation = false;
  let activeSyllableOrdinal = 0;
  let previousChainEvent: VocalEvent | null = null;

  for (const item of ordered) {
    const classification = classifyVocalEvent({
      lyrics: item.note.lyrics,
      phonemes: item.note.phonemes,
    });
    const event: VocalEvent = {
      note: item.note,
      onsetBlick: item.onsetBlick,
      endBlick: item.onsetBlick + item.durationBlick,
      semanticRole: classification.role,
      semanticEvidence: classification.evidenceCode,
      classification,
      melodicEligible: classification.melodicEligibleByDefault,
      continuationValid: null,
      chainHeadNote: activeLexicalHead?.note ?? null,
      syllableOrdinal: null,
    };

    for (const warning of classification.warnings) {
      issues.push({
        ...warning,
        severity: "warning",
        notes: [event.note],
        semanticRole: classification.role,
        lyrics: classification.rawLyrics,
        startBlick: event.onsetBlick,
      });
    }

    if (classification.role === "lexical_head" || classification.role === "glottal_onset") {
      activeLexicalHead = event;
      activePronunciation = true;
      activeSyllableOrdinal = 1;
      previousChainEvent = event;
      event.chainHeadNote = event.note ?? null;
      event.syllableOrdinal = 1;
    } else if (classification.role === "syllable_continuation") {
      if (!activeLexicalHead) {
        event.melodicEligible = false;
        event.continuationValid = false;
        issues.push(
          sequenceIssue(
            "ORPHAN_PLUS",
            "error",
            event,
            '"+" requires a preceding lexical head in the same NoteGroup.'
          )
        );
      } else {
        event.continuationValid = true;
        event.chainHeadNote = activeLexicalHead.note ?? null;
        activeSyllableOrdinal += 1;
        event.syllableOrdinal = activeSyllableOrdinal;
        appendChainSpacingIssue(issues, previousChainEvent, event);
        activePronunciation = true;
        previousChainEvent = event;
      }
    } else if (classification.role === "phonation_continuation") {
      if (!activePronunciation) {
        event.melodicEligible = false;
        event.continuationValid = false;
        issues.push(
          sequenceIssue(
            "ORPHAN_PHONATION_CONTINUATION",
            "error",
            event,
            '"-" requires a preceding active pronunciation in the same NoteGroup.'
          )
        );
      } else {
        event.continuationValid = true;
        event.chainHeadNote = activeLexicalHead?.note ?? null;
        event.syllableOrdinal = activeSyllableOrdinal;
        previousChainEvent = event;
      }
    } else if (classification.closesLexicalChain) {
      activeLexicalHead = null;
      activePronunciation = false;
      activeSyllableOrdinal = 0;
      previousChainEvent = null;
    }

    events.push(event);
  }

  return { events, issues };
}

export function summarizeExcludedVocalEvents(events: VocalEvent[] = []) {
  const excluded = events.filter((event) => !event.melodicEligible);
  const byRole: Record<string, number> = Object.create(null);
  for (const event of excluded) {
    byRole[event.semanticRole] = (byRole[event.semanticRole] ?? 0) + 1;
  }
  return {
    count: excluded.length,
    byRole,
    items: excluded.map((event) => ({
      lyrics: event.classification.rawLyrics,
      semanticRole: event.semanticRole,
      evidence: event.semanticEvidence,
    })),
  };
}

export function isBreathEventLyrics(lyrics: unknown): boolean {
  return classifyVocalEvent({ lyrics }).role === "breath_event";
}

function appendChainSpacingIssue(
  issues: VocalSequenceIssue[],
  previous: VocalEvent | null,
  current: VocalEvent
): void {
  if (!previous) return;
  const gapBlick = current.onsetBlick - previous.endBlick;
  if (gapBlick > 0) {
    issues.push({
      ...sequenceIssue(
        "SYLLABLE_CHAIN_GAP",
        "warning",
        current,
        'A "+" syllable continuation is separated from the preceding chain event.'
      ),
      gapBlick,
      notes: [previous.note, current.note],
    });
  } else if (gapBlick < 0) {
    issues.push({
      ...sequenceIssue(
        "SYLLABLE_CHAIN_OVERLAP",
        "warning",
        current,
        'A "+" syllable continuation overlaps the preceding chain event.'
      ),
      overlapBlick: -gapBlick,
      notes: [previous.note, current.note],
    });
  }
}

// issue 只携带 `notes`：调用方传入的 note 对象引用，原样回传。
//
// 本模块被 6 个 planner 共用，因此它刻意**不知道**身份长什么样——由调用方决定对外
// 怎么表达（现在统一是组内 index）。曾经并存的 `noteIds` 字符串字段随最后一个
// planner 迁移完成而删除。
function sequenceIssue(
  code: string,
  severity: string,
  event: VocalEvent,
  message: string
): VocalSequenceIssue {
  return {
    code,
    severity,
    notes: [event.note],
    semanticRole: event.semanticRole,
    lyrics: event.classification.rawLyrics,
    startBlick: event.onsetBlick,
    message,
  };
}

function classifyPhonemeFeatures(phonemes: unknown): string[] {
  const tokens = Array.isArray(phonemes)
    ? phonemes.flatMap((item) => (typeof item === "string" ? item.split(/\s+/) : []))
    : typeof phonemes === "string"
      ? phonemes.split(/\s+/)
      : [];
  return tokens.includes("cl") ? ["glottal_phoneme"] : [];
}

function isSuspiciousVariant(rawLyrics: string): boolean {
  if (SUSPICIOUS_VARIANTS.has(rawLyrics)) return true;
  return rawLyrics !== "br" && rawLyrics.trim().toLowerCase() === "br";
}

function noteOnset(note: VocalNote, fallback: number): number {
  for (const value of [note.absOnsetBlick, note.localOnsetBlick, note.onsetBlick]) {
    if (isSafeInteger(value)) return value;
  }
  return fallback;
}

function noteDuration(note: VocalNote): number {
  if (isSafeInteger(note.durationBlick) && note.durationBlick >= 0) {
    return note.durationBlick;
  }
  if (isSafeInteger(note.absEndBlick) && isSafeInteger(note.absOnsetBlick)) {
    return Math.max(0, note.absEndBlick - note.absOnsetBlick);
  }
  if (isSafeInteger(note.localEndBlick) && isSafeInteger(note.localOnsetBlick)) {
    return Math.max(0, note.localEndBlick - note.localOnsetBlick);
  }
  return 0;
}

function isSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value);
}
