import { codedError } from "./coded-error.js";
import { assertKnownKeys } from "./assert-known-keys.js";
import { NOTE_INDEX_SCHEMA } from "./note-index.js";
import { isRecord } from "./value-shape.js";

export const MAX_EXPECTED_NOTES_PER_TRANSACTION = 256;
const EXPECTED_NOTE_FIELDS = Object.freeze([
  "indexInGroup",
  "onsetBlick",
  "durationBlick",
  "pitch",
  "lyrics",
  "phonemesOverride",
  "languageOverride",
  "detuneCents",
]);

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
    required: EXPECTED_NOTE_FIELDS,
  },
});

// 宿主预检会严格比较八个字段；缺字段若延后处理，会把无效请求误报成宿主状态漂移。
export function normalizeExpectedNotes(value) {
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

  const seenIndexes = new Set();
  return value.map((note, index) => {
    const label = `target.expectedNotes[${index}]`;
    if (!isRecord(note)) {
      throw codedError("INVALID_ARGUMENTS", `${label} must be an object`);
    }
    assertKnownKeys(note, EXPECTED_NOTE_FIELDS, label);
    if (!Number.isSafeInteger(note.indexInGroup) || note.indexInGroup < 0) {
      throw codedError("INVALID_ARGUMENTS", `${label}.indexInGroup must be a non-negative integer`);
    }
    for (const field of ["onsetBlick", "durationBlick"]) {
      if (!Number.isSafeInteger(note[field]) || note[field] < 0) {
        throw codedError(
          "INVALID_ARGUMENTS",
          `${label}.${field} must be a non-negative safe integer (full snapshot fingerprint required)`
        );
      }
    }
    if (!Number.isSafeInteger(note.pitch)) {
      throw codedError("INVALID_ARGUMENTS", `${label}.pitch must be an integer MIDI pitch`);
    }
    if (!Number.isFinite(note.detuneCents)) {
      throw codedError("INVALID_ARGUMENTS", `${label}.detuneCents must be a finite number`);
    }
    for (const field of ["lyrics", "phonemesOverride", "languageOverride"]) {
      if (typeof note[field] !== "string" && note[field] !== null) {
        throw codedError(
          "INVALID_ARGUMENTS",
          `${label}.${field} must be a string or null (full snapshot fingerprint required)`
        );
      }
    }
    if (seenIndexes.has(note.indexInGroup)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `target.expectedNotes contains duplicate indexInGroup ${note.indexInGroup}; each anchored note may appear once`
      );
    }
    seenIndexes.add(note.indexInGroup);
    return {
      indexInGroup: note.indexInGroup,
      onsetBlick: note.onsetBlick,
      durationBlick: note.durationBlick,
      pitch: note.pitch,
      lyrics: note.lyrics,
      phonemesOverride: note.phonemesOverride,
      languageOverride: note.languageOverride,
      detuneCents: note.detuneCents,
    };
  });
}
