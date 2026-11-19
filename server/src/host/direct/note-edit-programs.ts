import { isRecord } from "../../contracts/value-shape.js";
import { FIELD_BY_NAME, isNonNegativeSafeInteger as isIndex, validateNoteFieldValue } from "../../domains/notes/note-fields.js";
import { decodeWireValue } from "../protocol/wire-codec.js";
import type { ProjectWitness } from "./programs.js";
import { isCaptureError, isNote, type CaptureError, type CapturedNote } from "./read-captures.js";
import { decodeCommitReport, type CommitReport } from "./transactions.js";

export type GroupPath = { trackIndex: number; groupIndex: number };
type GroupWitness = { targetGroupUuid: string; timeOffsetBlick: number; pitchOffsetSemitone: number; noteCount: number };
type TargetOccurrence = GroupPath & Pick<GroupWitness, "timeOffsetBlick" | "pitchOffsetSemitone">;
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

function isPath(value: unknown): value is GroupPath {
  return isRecord(value) && isIndex(value.trackIndex) && isIndex(value.groupIndex);
}

function isGeometry(value: unknown): boolean {
  return isRecord(value) && Number.isFinite(value.timeOffsetBlick) && Number.isFinite(value.pitchOffsetSemitone);
}

function isGroupWitness(value: unknown): value is GroupWitness {
  return isRecord(value) && isGeometry(value) && typeof value.targetGroupUuid === "string"
    && value.targetGroupUuid.length > 0 && isIndex(value.noteCount);
}

function isOccurrence(value: unknown): value is TargetOccurrence {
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
  const notes = new Set(value.notes.map((note) => note.indexInGroup));
  const verification = new Set(value.verify.map(fieldKey));
  return value.verify.every((item) => notes.has(item.note)) && value.writes.every((item) => {
    const spec = FIELD_BY_NAME.get(item.field);
    if (!spec || !verification.has(fieldKey(item))) return false;
    validateNoteFieldValue(spec, item.value, item.field);
    return true;
  });
}

function fieldKey(value: NoteFieldValue): string {
  return value.note + ":" + value.field;
}

export function decodeNoteCommit(raw: unknown, input: NoteCommitInput): NoteCommitReport | null {
  const report = decodeCommitReport<VerifiedField[], NoteFieldValue[]>(decodeWireValue(raw), (value) => {
    if (!Array.isArray(value) || value.length !== input.verify.length) return null;
    const verified: VerifiedField[] = [];
    for (const [index, item] of value.entries()) {
      const entry: unknown = item;
      if (!isFieldValue(entry) || !("matches" in entry) || typeof entry.matches !== "boolean"
        || fieldKey(entry) !== fieldKey(input.verify[index])) return null;
      verified.push({ note: entry.note, field: entry.field, value: entry.value, matches: entry.matches });
    }
    return verified;
  }, (value) => Array.isArray(value) && value.every(isFieldValue) ? value : null, input.writes.length, input.atomic);
  if (!report || report.status === "rejected") return report;
  if (report.verification && (report.status === "verified") !== report.verification.every((item) => item.matches)) return null;
  if (report.status === "reverted" || report.status === "restore_failed") {
    const attempted = new Set(input.writes.slice(0, report.attempted).map(fieldKey));
    if (report.restored.some((item) => !attempted.delete(fieldKey(item))) || (report.status === "reverted" && attempted.size)) return null;
  }
  return report;
}
