import { codedError } from "../../foundation/coded-error.js";
import { assertKnownKeys } from "../../contracts/assert-known-keys.js";
import { NOTE_INDEX_SCHEMA } from "./note-index.js";
import {
  NOTE_FINGERPRINT_FIELDS,
  projectNoteFingerprint,
  type NoteFingerprintRecord,
} from "./note-fingerprint-reader.js";
import { isRecord } from "../../contracts/value-shape.js";

export const MAX_EXPECTED_NOTES_PER_TRANSACTION = 256;

export const EXPECTED_NOTES_SCHEMA = Object.freeze({
  type: "array",
  minItems: 1,
  maxItems: MAX_EXPECTED_NOTES_PER_TRANSACTION,
  description:
    "Optional note-anchor drift guard: full snapshot fingerprints of the notes this mutation is anchored to. Each entry is compared field-by-field against the live host before any write; a moved or edited note fails STALE_CONTEXT with effects none. Planning tools seal this guard automatically when applicable.",
  items: {
    type: "object",
    additionalProperties: false,
    properties: {
      indexInGroup: NOTE_INDEX_SCHEMA,
      onsetBlick: { type: "integer", minimum: 0 },
      durationBlick: { type: "integer", minimum: 0 },
      pitch: { type: "integer" },
      lyrics: { type: ["string", "null"] },
      phonemesOverride: { type: ["string", "null"] },
      languageOverride: { type: ["string", "null"] },
      detuneCents: { type: "number" },
    },
    required: NOTE_FINGERPRINT_FIELDS,
  },
});

// 宿主预检会严格比较八个字段；缺字段若延后处理，会把无效请求误报成宿主状态漂移。
export function normalizeExpectedNotes(
  value: unknown
): NoteFingerprintRecord[] | undefined {
  if (value === undefined) return undefined;
  if (!Array.isArray(value) || value.length === 0) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "target.expectedNotes must be a non-empty array when provided"
    );
  }
  if (value.length > MAX_EXPECTED_NOTES_PER_TRANSACTION) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `target.expectedNotes must contain at most ${MAX_EXPECTED_NOTES_PER_TRANSACTION} items`
    );
  }

  const seenIndexes = new Set<number>();
  return value.map((note, index) => {
    const label = `target.expectedNotes[${index}]`;
    if (!isRecord(note)) {
      throw codedError("INVALID_ARGUMENTS", `${label} must be an object`);
    }
    assertKnownKeys(note, NOTE_FINGERPRINT_FIELDS, label);

    const indexInGroup = note.indexInGroup;
    if (!isSafeInteger(indexInGroup) || indexInGroup < 0) {
      throw codedError("INVALID_ARGUMENTS", `${label}.indexInGroup must be a non-negative integer`);
    }
    const onsetBlick = requireNonNegativeInteger(note.onsetBlick, `${label}.onsetBlick`);
    const durationBlick = requireNonNegativeInteger(note.durationBlick, `${label}.durationBlick`);

    const pitch = note.pitch;
    if (!isSafeInteger(pitch)) {
      throw codedError("INVALID_ARGUMENTS", `${label}.pitch must be an integer MIDI pitch`);
    }
    const detuneCents = note.detuneCents;
    if (typeof detuneCents !== "number" || !Number.isFinite(detuneCents)) {
      throw codedError("INVALID_ARGUMENTS", `${label}.detuneCents must be a finite number`);
    }

    const lyrics = requireNullableString(note.lyrics, `${label}.lyrics`);
    const phonemesOverride = requireNullableString(
      note.phonemesOverride,
      `${label}.phonemesOverride`
    );
    const languageOverride = requireNullableString(
      note.languageOverride,
      `${label}.languageOverride`
    );

    if (seenIndexes.has(indexInGroup)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `target.expectedNotes contains duplicate indexInGroup ${indexInGroup}; each anchored note may appear once`
      );
    }
    seenIndexes.add(indexInGroup);
    return projectNoteFingerprint({
      indexInGroup,
      onsetBlick,
      durationBlick,
      pitch,
      lyrics,
      phonemesOverride,
      languageOverride,
      detuneCents,
    });
  });
}

function requireNonNegativeInteger(value: unknown, label: string): number {
  if (!isSafeInteger(value) || value < 0) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${label} must be a non-negative safe integer (full snapshot fingerprint required)`
    );
  }
  return value;
}

function requireNullableString(value: unknown, label: string): string | null {
  if (typeof value !== "string" && value !== null) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${label} must be a string or null (full snapshot fingerprint required)`
    );
  }
  return value;
}

function isSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value);
}
