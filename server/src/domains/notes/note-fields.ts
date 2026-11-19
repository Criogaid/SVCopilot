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

export function fieldMatches(spec: FieldSpec, requested: unknown, observed: unknown): boolean {
  // 写入的 attributes 已是全量合并对象，读回按完整对象比较（含浮点容差）。
  if (spec.kind === "attributes") return jsonValueCloseEnough(observed, requested);
  // 宿主可能以 float32 存储 detune 等浮点字段，读回带量化误差；精确比较会误触发回滚。
  if (spec.kind === "finiteNumber") return numbersClose(observed, requested);
  return jsonValueEquals(observed, requested);
}

// attributes 的 expected 仍是部分匹配：只要求请求过的 key 与观测值一致。
export function attributeKeysMatch(requested: unknown, observed: unknown): boolean {
  if (!isRecord(requested)) return false;
  if (!isRecord(observed)) return false;
  return Object.entries(requested).every(([key, value]) =>
    jsonValueCloseEnough(observed[key], value)
  );
}

// 浮点相对容差比较：覆盖 float32 量化（相对误差 ~1.2e-7 < 1e-6）。
// 只用于浮点字段；blick/pitch 等整数结构字段必须精确比较。
export function numbersClose(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (typeof a !== "number" || typeof b !== "number") return false;
  if (Number.isNaN(a) && Number.isNaN(b)) return true;
  return Math.abs(a - b) <= Math.max(NOTE_FIELD_FLOAT_TOLERANCE, Math.abs(b) * NOTE_FIELD_FLOAT_TOLERANCE);
}

export function jsonValueCloseEnough(a: unknown, b: unknown): boolean {
  if (typeof a === "number" || typeof b === "number") return numbersClose(a, b);
  if (a === b) return true;
  if (Array.isArray(a) && Array.isArray(b)) {
    return a.length === b.length && a.every((item, index) => jsonValueCloseEnough(item, b[index]));
  }
  if (isRecord(a) && isRecord(b)) {
    const keysA = Object.keys(a);
    const keysB = Object.keys(b);
    if (keysA.length !== keysB.length) return false;
    return keysA.every((key) => Object.hasOwn(b, key) && jsonValueCloseEnough(a[key], b[key]));
  }
  return false;
}

// 管道解码出的嵌套对象是 null-prototype；比较必须按 JSON 值结构进行，
// 不能用 isDeepStrictEqual（它区分 prototype，会把合法读回判为不等）。
export function jsonValueEquals(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (typeof a === "number" && typeof b === "number") {
    return Number.isNaN(a) && Number.isNaN(b);
  }
  if (Array.isArray(a) && Array.isArray(b)) {
    return a.length === b.length && a.every((item, index) => jsonValueEquals(item, b[index]));
  }
  if (isRecord(a) && isRecord(b)) {
    const keysA = Object.keys(a);
    const keysB = Object.keys(b);
    if (keysA.length !== keysB.length) return false;
    return keysA.every((key) => Object.hasOwn(b, key) && jsonValueEquals(a[key], b[key]));
  }
  return false;
}

export function normalizeAttributes(value: unknown): Record<string, unknown> {
  if (
    isRecord(value) &&
    value.$sv === "table" &&
    value.shape === "unknown" &&
    Array.isArray(value.entries) &&
    value.entries.length === 0
  ) {
    return {};
  }
  return isRecord(value) ? value : {};
}
