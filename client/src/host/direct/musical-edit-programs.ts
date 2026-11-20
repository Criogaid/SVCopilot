import { isRecord } from "../../contracts/value-shape.js";
import { FIELD_BY_NAME, isNonNegativeSafeInteger as isIndex, validateNoteFieldValue } from "../../domains/notes/note-fields.js";
import { decodeWireValue, getWireArrayMetadata } from "../protocol/wire-codec.js";
import { isAutomationCommitInput, type AutomationCommitInput, type AutomationWritePlan } from "./automation-programs.js";
import { encodeLuaLiteral } from "./lua-literal.js";
import { isGroupWitness, isNoteEditInput, isOccurrence, isPath, type EditNote, type GroupPath, type GroupWitness, type NoteEditFacts, type NoteEditInput, type TargetOccurrence } from "./note-edit-programs.js";
import type { ProjectWitness } from "./programs.js";
import { isCaptureError, isNote, type CaptureError } from "./read-captures.js";
import { decodeCommitReport, type CommitReport } from "./transactions.js";

type InsertedNote = Record<string, unknown> & { onsetBlick: number; durationBlick: number; pitch: number };
export type MusicalOperation =
  | { op: "insert"; note: InsertedNote }
  | { op: "delete"; noteIndex: number }
  | { op: "split"; noteIndex: number; atBlick: number; secondLyrics: string }
  | { op: "merge"; notes: number[]; lyricsJoin: "first" | "concat" };

interface MusicalTarget {
  path: GroupPath;
  project: ProjectWitness;
  group: GroupWitness;
  notes: EditNote[];
  occurrences?: TargetOccurrence[];
  allowShared: boolean;
  atomic: boolean;
  operations: MusicalOperation[];
  expectedNoteCount: number;
}

export type NoteStructureCommitInput = MusicalTarget;
export type PhraseReadInput = NoteEditInput & { scan: boolean; voice: boolean };
export type PhraseReadCapture = CaptureError | (NoteEditFacts & { voice?: unknown });
export type PhrasePreviewInput = MusicalTarget & {
  writes: { note: number; field: string; value: unknown; expected: unknown }[];
  plans: AutomationWritePlan[];
  maxPoints: number;
  onsetBlick?: number;
  time?: AutomationCommitInput["time"];
  voice?: { before: unknown; after: unknown };
};
export type PhraseCommitInput = PhrasePreviewInput;

type OperationResult = Record<string, unknown> & { op: MusicalOperation["op"] };
type StructureVerification = { observedNoteCount: number; fieldChecks: number; fieldMismatches: { check: number }[] };
type RestoredOperation = { index: number; verified: boolean };
type Rejected = Extract<CommitReport<never, never>, { status: "rejected" }>;
export type NoteStructureCommitReport = Rejected | (Exclude<CommitReport<StructureVerification, RestoredOperation[]>, Rejected> & {
  operations: OperationResult[];
});
export type PhrasePreview = { cloneUuid?: string; finalNoteCount: number; operations: OperationResult[] };
export type PhrasePreviewCapture = CaptureError | PhrasePreview;
type PhraseStep = { kind: string; verified: boolean };
type PhraseVerification = { steps: PhraseStep[]; observedTargetUuid: string };
export type PhraseCommitReport = Rejected | (Exclude<CommitReport<PhraseVerification, PhraseStep[]>, Rejected> & { preview: PhrasePreview });

export function isPhraseReadInput(value: unknown): value is PhraseReadInput {
  return isRecord(value) && typeof value.scan === "boolean" && typeof value.voice === "boolean" && isNoteEditInput(value);
}

function validField(field: string, value: unknown): boolean {
  const spec = FIELD_BY_NAME.get(field);
  if (!spec) return false;
  try {
    validateNoteFieldValue(spec, value, field);
    return true;
  } catch {
    return false;
  }
}

function isOperation(value: unknown): value is MusicalOperation {
  if (!isRecord(value)) return false;
  if (value.op === "insert") {
    const { note } = value;
    return isRecord(note) && ["onsetBlick", "durationBlick", "pitch"].every((key) => Object.hasOwn(note, key))
      && Object.entries(note).every(([key, field]) => validField(key, field));
  }
  if (value.op === "delete") return isIndex(value.noteIndex);
  if (value.op === "split") return isIndex(value.noteIndex) && isIndex(value.atBlick) && value.atBlick > 0 && typeof value.secondLyrics === "string";
  return value.op === "merge" && Array.isArray(value.notes) && value.notes.length >= 2 && value.notes.every(isIndex)
    && (value.lyricsJoin === "first" || value.lyricsJoin === "concat");
}

function hasNotes<T>(value: T): value is T & Pick<NoteEditFacts, "group" | "notes"> {
  if (!isRecord(value) || !isGroupWitness(value.group) || !Array.isArray(value.notes) || !value.notes.every(isNote)) return false;
  const { noteCount } = value.group;
  return new Set(value.notes.map(({ indexInGroup }) => indexInGroup)).size === value.notes.length
    && value.notes.every((note) => note.indexInGroup < noteCount);
}

function isMusicalTarget(value: unknown): value is MusicalTarget {
  if (!isRecord(value) || !hasNotes(value) || !isPath(value.path) || !isRecord(value.project)
    || typeof value.project.fileName !== "string" || !Array.isArray(value.project.mainGroups)
    || value.project.mainGroups.length === 0 || !value.project.mainGroups.every((group: unknown) =>
      isRecord(group) && isIndex(group.trackIndex) && typeof group.uuid === "string" && group.uuid.length > 0)
    || (value.occurrences !== undefined && (!Array.isArray(value.occurrences) || !value.occurrences.every(isOccurrence)))
    || typeof value.atomic !== "boolean" || typeof value.allowShared !== "boolean"
    || !isIndex(value.expectedNoteCount) || !Array.isArray(value.operations) || !value.operations.every(isOperation)) return false;
  const operations: MusicalOperation[] = value.operations;
  const indices = new Set(value.notes.map(({ indexInGroup }) => indexInGroup));
  const claimed = new Set<number>();
  let count = value.group.noteCount;
  for (const operation of operations) {
    const references = operation.op === "insert" ? [] : operation.op === "merge" ? operation.notes : [operation.noteIndex];
    for (const index of references) {
      if (!indices.has(index) || claimed.has(index)) return false;
      claimed.add(index);
    }
    count += operation.op === "merge" ? 1 - operation.notes.length : operation.op === "delete" ? -1 : 1;
  }
  return count === value.expectedNoteCount;
}

export function isNoteStructureCommitInput(value: unknown): value is NoteStructureCommitInput {
  return isMusicalTarget(value) && value.operations.length > 0;
}

export function isPhrasePreviewInput(value: unknown): value is PhrasePreviewInput {
  if (!isRecord(value) || !isMusicalTarget(value) || !Array.isArray(value.writes) || !Array.isArray(value.plans)
    || !isIndex(value.maxPoints) || value.maxPoints === 0 || (value.voice !== undefined &&
      (!isRecord(value.voice) || !isRecord(value.voice.before) || !isRecord(value.voice.after)))) return false;
  const indices = new Set(value.notes.map(({ indexInGroup }) => indexInGroup));
  if (!value.writes.every((write: unknown) => isRecord(write) && isIndex(write.note) && indices.has(write.note)
    && typeof write.field === "string" && validField(write.field, write.value) && Object.hasOwn(write, "expected"))) return false;
  return value.plans.length === 0 ? value.time === undefined : isAutomationCommitInput({
    ...value, occurrences: value.occurrences ?? [], voice: value.voice !== undefined,
  });
}

export function isPhraseCommitInput(value: unknown): value is PhraseCommitInput {
  return isPhrasePreviewInput(value) && (value.operations.length > 0 || value.writes.length > 0 || value.plans.length > 0 || value.voice !== undefined);
}

// 保留宿主原始稀疏索引，用于 Lua 的观测比较。提交的实际 setAttributes 仍使用用户给的字段。
export function musicalObservationLiteral(value: unknown): unknown {
  if (Array.isArray(value)) {
    const metadata = getWireArrayMetadata(value);
    if (metadata?.sparse) return { $sv: "sparse-array", entries: metadata.observedIndices.map((index) => [index, musicalObservationLiteral(value[index])]) };
    return value.map(musicalObservationLiteral);
  }
  if (isRecord(value)) return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, musicalObservationLiteral(item)]));
  return value;
}

export function encodeMusicalEditInput(input: NoteStructureCommitInput | PhraseCommitInput): string {
  return encodeLuaLiteral(input);
}

export function decodePhraseRead(value: unknown): PhraseReadCapture | null {
  const decoded = decodeWireValue(value);
  if (isCaptureError(decoded)) return decoded;
  if (!isRecord(decoded) || !hasNotes(decoded) || !Array.isArray(decoded.occurrences) || !decoded.occurrences.every(isOccurrence)) return null;
  return { group: decoded.group, notes: decoded.notes, occurrences: decoded.occurrences,
    ...(Object.hasOwn(decoded, "voice") ? { voice: decoded.voice } : {}) };
}

function isOperationResult(value: unknown): value is OperationResult {
  return isRecord(value) && (value.op === "insert" ? isIndex(value.indexInGroup)
    : value.op === "delete" || value.op === "split" ? isIndex(value.noteIndex ?? value.note)
    : value.op === "merge" && Array.isArray(value.notes) && value.notes.length >= 2 && value.notes.every(isIndex));
}

function matchesOperations(results: OperationResult[], expected: MusicalOperation[], phrase: boolean): boolean {
  return results.every((result, index) => {
    const operation = expected[index];
    if (!operation || result.op !== operation.op) return false;
    if (operation.op === "insert") return phrase || result.hostIndex === Number(result.indexInGroup) + 1;
    const notes = result.notes;
    if (operation.op === "merge") return Array.isArray(notes) && notes.length === operation.notes.length
      && operation.notes.every((note, position) => note === notes[position])
      && (phrase ? result.lyricsJoin === operation.lyricsJoin : isIndex(result.mergedDurationBlick));
    if (phrase) return result.noteIndex === operation.noteIndex && (operation.op === "delete" || result.atBlick === operation.atBlick);
    const hostIndex = operation.op === "delete" ? result.removedHostIndex : result.secondHostIndex;
    return result.note === operation.noteIndex && isIndex(hostIndex) && hostIndex > 0;
  });
}

function structureVerification(value: unknown): StructureVerification | null {
  return isRecord(value) && isIndex(value.observedNoteCount) && isIndex(value.fieldChecks)
    && Array.isArray(value.fieldMismatches) && value.fieldMismatches.every((item: unknown) => isRecord(item) && isIndex(item.check))
    ? { observedNoteCount: value.observedNoteCount, fieldChecks: value.fieldChecks, fieldMismatches: value.fieldMismatches } : null;
}

function isRestoredOperation(value: unknown): value is RestoredOperation {
  return isRecord(value) && isIndex(value.index) && typeof value.verified === "boolean";
}

export function decodeNoteStructureCommit(value: unknown, input: NoteStructureCommitInput): NoteStructureCommitReport | null {
  const raw = decodeWireValue(value);
  const report = decodeCommitReport(raw, structureVerification, (data) => Array.isArray(data) && data.every(isRestoredOperation) ? data : null,
    input.operations.length, input.atomic);
  if (!report || report.status === "rejected") return report;
  if (!isRecord(raw) || !Array.isArray(raw.operations) || !raw.operations.every(isOperationResult)
    || raw.operations.length !== report.applied || !matchesOperations(raw.operations, input.operations, false)) return null;
  if (report.verification && (report.status === "verified") !== (report.verification.observedNoteCount === input.expectedNoteCount
    && report.verification.fieldMismatches.length === 0)) return null;
  if (report.status === "reverted" || report.status === "restore_failed") {
    for (let index = 0; index < report.attempted; index++) {
      if (!report.unrestored.includes(index) && !report.restored.some((step) => step.index === index && step.verified)) return null;
    }
  }
  return { ...report, operations: raw.operations };
}

function isPreview(value: unknown): value is PhrasePreview {
  return isRecord(value) && (value.cloneUuid === undefined || (typeof value.cloneUuid === "string" && value.cloneUuid.length > 0))
    && isIndex(value.finalNoteCount) && Array.isArray(value.operations) && value.operations.every(isOperationResult);
}

export function decodePhrasePreview(value: unknown): PhrasePreviewCapture | null {
  const decoded = decodeWireValue(value);
  return isCaptureError(decoded) || isPreview(decoded) ? decoded : null;
}

export function matchesPhrasePreview(preview: PhrasePreview, input: PhrasePreviewInput): boolean {
  const needsClone = input.writes.length > 0 || input.operations.length > 0 || input.plans.some((plan) => plan.simplify !== undefined);
  return (preview.cloneUuid !== undefined) === needsClone && preview.cloneUuid !== input.group.targetGroupUuid
    && preview.finalNoteCount === input.expectedNoteCount && preview.operations.length === input.operations.length
    && matchesOperations(preview.operations, input.operations, true);
}

function isPhraseStep(value: unknown): value is PhraseStep {
  return isRecord(value) && typeof value.kind === "string" && typeof value.verified === "boolean";
}

export function decodePhraseCommit(value: unknown, input: PhraseCommitInput): PhraseCommitReport | null {
  const raw = decodeWireValue(value);
  const kinds = input.plans.map(({ name }) => `curve:${name}`);
  if (input.writes.length > 0 || input.operations.length > 0) kinds.push("notes");
  if (input.voice) kinds.push("voice");
  const report = decodeCommitReport<PhraseVerification, PhraseStep[]>(raw, (data) => {
    if (!isRecord(data) || typeof data.observedTargetUuid !== "string" || !Array.isArray(data.steps)
      || data.steps.length !== kinds.length || !data.steps.every((step, index) => isPhraseStep(step) && step.kind === kinds[index])) return null;
    return { steps: data.steps, observedTargetUuid: data.observedTargetUuid };
  }, (data) => Array.isArray(data) && data.every(isPhraseStep) ? data : null, kinds.length, input.atomic);
  if (!report || report.status === "rejected") return report;
  if (!isRecord(raw) || !isPreview(raw.preview) || !matchesPhrasePreview(raw.preview, input)) return null;
  if (report.verification && (report.status === "verified") !== (report.verification.observedTargetUuid === input.group.targetGroupUuid
    && report.verification.steps.every((step) => step.verified))) return null;
  if (report.status === "reverted" || report.status === "restore_failed") {
    for (let index = 0; index < report.attempted; index++) {
      if (!report.unrestored.includes(index) && !report.restored.some((step) => step.kind === kinds[index] && step.verified)) return null;
    }
  }
  return { ...report, preview: raw.preview };
}

export interface MusicalReadInputs { readPhraseV1: PhraseReadInput; previewPhraseV1: PhrasePreviewInput }
export interface MusicalReadOutputs { readPhraseV1: PhraseReadCapture; previewPhraseV1: PhrasePreviewCapture }
export interface MusicalWriteInputs { commitNoteStructureV1: NoteStructureCommitInput; commitPhraseV1: PhraseCommitInput }
export interface MusicalWriteOutputs { commitNoteStructureV1: NoteStructureCommitReport; commitPhraseV1: PhraseCommitReport }

const TARGET_ASSETS = ["target-v1.lua", "compare-v1.lua", "musical-note-state-v1.lua"];
const STRUCTURE_ASSETS = [...TARGET_ASSETS, "transaction-v1.lua", "musical-structure-v1.lua"];
const PHRASE_ASSETS = [...STRUCTURE_ASSETS, "automation-capture-v1.lua", "automation-mutation-v1.lua", "musical-phrase-v1.lua"];

export function musicalReadPrograms(noteFieldsSource: string) {
  return {
    readPhraseV1: { asset: "read-phrase-v1.lua", dependencies: TARGET_ASSETS, staticLocals: noteFieldsSource,
      version: 1, accepts: isPhraseReadInput, validate: decodePhraseRead },
    previewPhraseV1: { asset: "preview-phrase-v1.lua", dependencies: PHRASE_ASSETS, staticLocals: noteFieldsSource,
      version: 1, accepts: isPhrasePreviewInput, validate: decodePhrasePreview },
  };
}

export function musicalWritePrograms(noteFieldsSource: string) {
  return {
    commitNoteStructureV1: { assets: [...STRUCTURE_ASSETS, "commit-note-structure-v1.lua"], staticLocals: noteFieldsSource,
      version: 1, encode: encodeMusicalEditInput, accepts: isNoteStructureCommitInput, validate: decodeNoteStructureCommit },
    commitPhraseV1: { assets: [...PHRASE_ASSETS, "commit-phrase-v1.lua"], staticLocals: noteFieldsSource,
      version: 1, encode: encodeMusicalEditInput, accepts: isPhraseCommitInput, validate: decodePhraseCommit },
  };
}
