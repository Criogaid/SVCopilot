import { isRecord } from "../../contracts/value-shape.js";
import { codedError } from "../../foundation/coded-error.js";

type FieldKind =
  | "nonNegativeInteger"
  | "positiveInteger"
  | "midiPitch"
  | "string"
  | "finiteNumber"
  | "attributes";
export interface FieldSpec {
  field: string;
  getter: string;
  setter: string;
  kind: FieldKind;
}

// 字段表同时决定确定性写入顺序：先时间/音高结构，再文本，再表达属性。
export const NOTE_FIELD_SPECS = [
  { field: "onsetBlick", getter: "getOnset", setter: "setOnset", kind: "nonNegativeInteger" },
  { field: "durationBlick", getter: "getDuration", setter: "setDuration", kind: "positiveInteger" },
  { field: "pitch", getter: "getPitch", setter: "setPitch", kind: "midiPitch" },
  { field: "lyrics", getter: "getLyrics", setter: "setLyrics", kind: "string" },
  { field: "phonemesOverride", getter: "getPhonemes", setter: "setPhonemes", kind: "string" },
  {
    field: "languageOverride",
    getter: "getLanguageOverride",
    setter: "setLanguageOverride",
    kind: "string",
  },
  { field: "detuneCents", getter: "getDetune", setter: "setDetune", kind: "finiteNumber" },
  { field: "attributes", getter: "getAttributes", setter: "setAttributes", kind: "attributes" },
] as const satisfies readonly FieldSpec[];
export const FIELD_BY_NAME: ReadonlyMap<string, FieldSpec> = new Map(
  NOTE_FIELD_SPECS.map((spec) => [spec.field, spec])
);
export const FIELD_ORDER: ReadonlyMap<string, number> = new Map(
  NOTE_FIELD_SPECS.map((spec, index) => [spec.field, index])
);

export const NOTE_FIELD_FLOAT_TOLERANCE = 1e-6;

export function isNonNegativeSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function isPositiveSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 1;
}

function isMidiPitch(value: unknown): value is number {
  return isNonNegativeSafeInteger(value) && value <= 127;
}

export function validateNoteFieldValue(spec: FieldSpec, value: unknown, label: string): void {
  switch (spec.kind) {
    case "string":
      if (typeof value !== "string") throw codedError("INVALID_ARGUMENTS", `${label} must be a string`);
      return;
    case "nonNegativeInteger":
      if (!isNonNegativeSafeInteger(value)) {
        throw codedError("INVALID_ARGUMENTS", `${label} must be a non-negative integer (blick)`);
      }
      return;
    case "positiveInteger":
      if (!isPositiveSafeInteger(value)) {
        throw codedError("INVALID_ARGUMENTS", `${label} must be a positive integer (blick)`);
      }
      return;
    case "midiPitch":
      if (!isMidiPitch(value)) {
        throw codedError("INVALID_ARGUMENTS", `${label} must be an integer MIDI pitch 0-127`);
      }
      return;
    case "finiteNumber":
      if (typeof value !== "number" || !Number.isFinite(value)) {
        throw codedError("INVALID_ARGUMENTS", `${label} must be a finite number (cents)`);
      }
      return;
    case "attributes":
      if (!isRecord(value) || Object.keys(value).length === 0) {
        throw codedError("INVALID_ARGUMENTS", `${label} must be a non-empty plain object`);
      }
      return;
    default:
      throw codedError("INVALID_ARGUMENTS", `${label} has an unsupported field kind`);
  }
}
