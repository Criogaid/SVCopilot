import { isRecord } from "../../contracts/value-shape.js";
import { FIELD_BY_NAME, fieldMatches, isNonNegativeSafeInteger as isIndex, normalizeAttributes, validateNoteFieldValue } from "../../domains/notes/note-fields.js";
import { decodeWireValue, getWireArrayMetadata } from "../protocol/wire-codec.js";
import { encodeLuaLiteral } from "./lua-literal.js";
import type { ProjectWitness } from "./programs.js";
import { isCaptureError, isNote, type CaptureError, type CapturedNote } from "./read-captures.js";
import { decodeCommitReport, type CommitReport } from "./transactions.js";

export type GroupPath = { trackIndex: number; groupIndex: number };
export type GroupWitness = { targetGroupUuid: string; timeOffsetBlick: number; pitchOffsetSemitone: number; noteCount: number };
export type TargetOccurrence = GroupPath & Pick<GroupWitness, "timeOffsetBlick" | "pitchOffsetSemitone">;
export type EditNote = CapturedNote & { attributes?: unknown };
export type NoteEditFacts = { group: GroupWitness; notes: EditNote[]; occurrences: TargetOccurrence[] };
export type NoteEditCapture = CaptureError | NoteEditFacts;
export type NoteEditInput = { path: GroupPath; expectedUuid: string; indices: number[]; attributes: Record<string, true> };

export type NoteFieldValue = { note: number; field: string; value: unknown };
type VerifiedField = NoteFieldValue & { matches: boolean };
export type NoteCommitInput = NoteEditFacts & {
  path: GroupPath; project: ProjectWitness; atomic: boolean; writes: NoteFieldValue[]; verify: NoteFieldValue[];
};
export type NoteCommitReport = CommitReport<VerifiedField[], NoteFieldValue[]>;

export function isPath(value: unknown): value is GroupPath {
  return isRecord(value) && isIndex(value.trackIndex) && isIndex(value.groupIndex);
}

function isGeometry(value: unknown): boolean {
  return isRecord(value) && Number.isFinite(value.timeOffsetBlick) && Number.isFinite(value.pitchOffsetSemitone);
}

export function isGroupWitness(value: unknown): value is GroupWitness {
  return isRecord(value) && isGeometry(value) && typeof value.targetGroupUuid === "string"
    && value.targetGroupUuid.length > 0 && isIndex(value.noteCount);
}

export function isOccurrence(value: unknown): value is TargetOccurrence {
  return isPath(value) && isGeometry(value);
}

function isFieldValue(value: unknown): value is NoteFieldValue {
  return isRecord(value) && isIndex(value.note) && typeof value.field === "string"
    && FIELD_BY_NAME.has(value.field) && Object.hasOwn(value, "value");
}

export function isNoteEditInput(value: unknown): value is NoteEditInput {
  if (!isRecord(value) || !isPath(value.path) || typeof value.expectedUuid !== "string"
    || value.expectedUuid.length === 0 || !Array.isArray(value.indices) || !value.indices.every(isIndex)
    || !isRecord(value.attributes)) return false;
  const indices = new Set(value.indices);
  return indices.size === value.indices.length
    && Object.entries(value.attributes).every(([key, flag]) => flag === true && indices.has(Number(key)));
}

function isNoteEditFacts<T>(value: T): value is T & NoteEditFacts {
  return isRecord(value) && isGroupWitness(value.group) && Array.isArray(value.notes)
    && value.notes.every(isNote) && Array.isArray(value.occurrences) && value.occurrences.every(isOccurrence);
}

export function decodeNoteEdit(value: unknown): NoteEditCapture | null {
  const decoded = decodeWireValue(value);
  return isCaptureError(decoded) || isNoteEditFacts(decoded) ? decoded : null;
}

export function isNoteCommitInput(value: unknown): value is NoteCommitInput {
  if (!isRecord(value) || !isPath(value.path) || typeof value.atomic !== "boolean"
    || !isRecord(value.project) || typeof value.project.fileName !== "string"
    || !Array.isArray(value.project.mainGroups) || value.project.mainGroups.length === 0
    || !Array.isArray(value.writes) || value.writes.length === 0 || !value.writes.every(isFieldValue)
    || !Array.isArray(value.verify) || !value.verify.every(isFieldValue) || !isNoteEditFacts(value)) return false;
  const notes = new Map(value.notes.map((note) => [note.indexInGroup, note]));
  const verification = new Set(value.verify.map(fieldKey));
  const writes = new Set(value.writes.map(fieldKey));
  return notes.size === value.notes.length && verification.size === value.verify.length
    && writes.size === value.writes.length && value.verify.every((item) => {
      const note = notes.get(item.note);
      return note !== undefined && Object.hasOwn(note, item.field);
    }) && value.writes.every((item) => {
      const spec = FIELD_BY_NAME.get(item.field);
      if (!spec || !verification.has(fieldKey(item))) return false;
      validateNoteFieldValue(spec, item.value, item.field);
      return true;
    });
}

function fieldKey(value: NoteFieldValue): string {
  return value.note + ":" + value.field;
}

// Lua 字面量不接收 wire codec 的非枚举元数据，稀疏序列保留实际出现的索引。
function literalFact(value: unknown): unknown {
  if (Array.isArray(value)) {
    const metadata = getWireArrayMetadata(value);
    if (metadata?.sparse) {
      return { $sv: "sparse-array", entries: metadata.observedIndices.map((index) => [index, literalFact(value[index])]) };
    }
    return value.map(literalFact);
  }
  if (isRecord(value)) return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, literalFact(item)]));
  return value;
}

export function encodeNoteCommitInput(input: NoteCommitInput): string {
  return encodeLuaLiteral({
    ...input,
    verify: input.verify.map((item) => ({ ...item, value: literalFact(item.value) })),
    notes: input.notes.map((note) => note.attributes === undefined ? note : {
      ...note, attributes: note.attributes === null ? null : literalFact(normalizeAttributes(note.attributes)),
    }),
  });
}

function matchesObserved(field: string, expected: unknown, observed: unknown): boolean {
  const spec = FIELD_BY_NAME.get(field);
  if (!spec) return false;
  if (spec.kind === "attributes") {
    if (isRecord(expected)) expected = normalizeAttributes(expected);
    if (isRecord(observed)) observed = normalizeAttributes(observed);
  }
  return fieldMatches(spec, expected, observed);
}

export function decodeNoteCommit(raw: unknown, input: NoteCommitInput): NoteCommitReport | null {
  const report = decodeCommitReport<VerifiedField[], NoteFieldValue[]>(decodeWireValue(raw), (value) => {
    if (!Array.isArray(value) || value.length !== input.verify.length) return null;
    const verified: VerifiedField[] = [];
    for (const [index, item] of value.entries()) {
      const entry: unknown = item;
      const expected = input.verify[index];
      if (!isFieldValue(entry) || !("matches" in entry) || typeof entry.matches !== "boolean"
        || fieldKey(entry) !== fieldKey(expected)
        || entry.matches !== matchesObserved(entry.field, expected.value, entry.value)) return null;
      verified.push({ note: entry.note, field: entry.field, value: entry.value, matches: entry.matches });
    }
    return verified;
  }, (value) => Array.isArray(value) && value.every(isFieldValue) ? value : null, input.writes.length, input.atomic);
  if (!report || report.status === "rejected") return report;
  if (report.verification && (report.status === "verified") !== report.verification.every((item) => item.matches)) return null;
  if (report.status === "reverted" || report.status === "restore_failed") {
    const attempted = input.writes.slice(0, report.attempted);
    const restored = new Map(report.restored.map((item) => [fieldKey(item), item]));
    const baselines = new Map(input.notes.map((note) => [note.indexInGroup, note]));
    const unrestored = new Set(report.unrestored);
    if (restored.size !== report.restored.length || (report.status === "reverted" && report.restoreError)) return null;
    for (const [index, write] of attempted.entries()) {
      const key = fieldKey(write);
      const observed = restored.get(key);
      const baseline = baselines.get(write.note);
      if (!isRecord(baseline) || !Object.hasOwn(baseline, write.field)) return null;
      if (!observed) {
        if (!unrestored.has(index) || !report.restoreError) return null;
        continue;
      }
      restored.delete(key);
      const matched = matchesObserved(write.field, baseline[write.field], observed.value);
      const markedUnrestored = unrestored.has(index);
      if (!matched && !markedUnrestored) return null;
      // 恢复调用抛错时仍可能读回旧值，此时 Lua 保守报告恢复失败。
      if (matched && markedUnrestored && !report.restoreError) return null;
    }
    if (restored.size !== 0) return null;
  }
  return report;
}
