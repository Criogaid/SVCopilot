import { isRecord } from "../../contracts/value-shape.js";
import { isDeepStrictEqual } from "node:util";
import { isNonNegativeSafeInteger as isIndex } from "../../domains/notes/note-fields.js";
import {
  computeControlFingerprint, extractOwnedValues, normalizeCurvePoints, OWNERSHIP, PITCH_ABS_EPSILON,
  PITCH_CONTROL_LIMITS, PITCH_REL_EPSILON, PITCH_CONTROL_SCHEMA_VERSION, pitchDefinitionMatches, type PitchDefinition,
} from "../../domains/pitch/pitch-control.js";
import { decodeWireValue } from "../protocol/wire-codec.js";
import { encodeLuaLiteral } from "./lua-literal.js";
import { isPath, isGroupWitness, isOccurrence, type GroupPath, type GroupWitness, type TargetOccurrence } from "./note-edit-programs.js";
import type { ProjectWitness } from "./programs.js";
import { isCaptureError, isNote, type CaptureError, type CapturedNote } from "./read-captures.js";
import { decodeCommitReport, type CommitReport } from "./transactions.js";

type ScriptDataEntry = { key: string; value: unknown };
export type PitchControlFact = PitchDefinition & { scriptData: ScriptDataEntry[] };
export type PitchSampling = { startBlick: number; intervalBlick: number; frames: number };
export type PitchReadInput = { path: GroupPath; expectedUuid: string; indices: number[]; sampling?: PitchSampling; sampleOnly?: true };
export type PitchFacts = {
  group: GroupWitness; occurrences: TargetOccurrence[]; notes: CapturedNote[];
  controls: PitchControlFact[]; onsetBlick: number; endBlick: number;
  sampled?: Array<number | null>;
};
export type PitchCapture = CaptureError | PitchFacts;
export type SelectedPitchCapture = CaptureError | { quarterBlick: number; path: GroupPath; facts: PitchFacts };

export function decodeSelectedPitch(value: unknown): SelectedPitchCapture | null {
  if (isCaptureError(value)) return value;
  if (!isRecord(value) || !isIndex(value.quarterBlick) || value.quarterBlick === 0 || !isPath(value.path)) return null;
  const facts = decodePitchCapture(value.facts);
  if (!facts || isCaptureError(facts) || facts.notes.length === 0) return null;
  return { quarterBlick: value.quarterBlick, path: value.path, facts };
}
export type PitchWrite =
  | { op: "add"; definition: PitchDefinition; scriptData: ScriptDataEntry[] }
  | { op: "delete"; index: number }
  | { op: "update"; index: number; definition: PitchDefinition; setPosition: boolean; setPitch: boolean; setPoints: boolean };
export function newPitchControlWrite(controlId: string, generator: string, definition: PitchDefinition): Extract<PitchWrite, { op: "add" }> {
  const scriptData = [
    { key: OWNERSHIP.ownerKey, value: OWNERSHIP.ownerValue },
    { key: OWNERSHIP.controlIdKey, value: controlId },
    { key: OWNERSHIP.generatorKey, value: generator },
    { key: OWNERSHIP.schemaVersionKey, value: PITCH_CONTROL_SCHEMA_VERSION },
  ].sort((a, b) => a.key < b.key ? -1 : a.key > b.key ? 1 : 0);
  return { op: "add", definition, scriptData };
}

export type PitchCommitInput = Omit<PitchFacts, "sampled"> & {
  path: GroupPath; project: ProjectWitness; allowShared: boolean; writes: PitchWrite[];
  sampleWitness?: PitchSampling & { values: Array<number | null> };
};
export type PitchVerification = { controls: PitchControlFact[]; indices: number[]; addedIndices: number[] };
type PitchRestored = { index: number; controls?: PitchControlFact[] }[];
export type PitchCommitReport = CommitReport<PitchVerification, PitchRestored>;

export const PITCH_LOCALS = "local PITCH_LIMITS = " + encodeLuaLiteral(PITCH_CONTROL_LIMITS)
  + "\nlocal PITCH_POLICY = " + encodeLuaLiteral({ abs: PITCH_ABS_EPSILON, rel: PITCH_REL_EPSILON })
  + "\nlocal PITCH_OWNERSHIP = " + encodeLuaLiteral(OWNERSHIP) + "\n";

function finite(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

export function isPitchReadInput(value: unknown): value is PitchReadInput {
  if (!isRecord(value) || !isPath(value.path) || typeof value.expectedUuid !== "string" || !value.expectedUuid
    || !Array.isArray(value.indices) || !value.indices.every(isIndex)
    || new Set(value.indices).size !== value.indices.length
    || (value.sampleOnly !== undefined && (value.sampleOnly !== true || value.sampling === undefined))) return false;
  return value.sampling === undefined || isPitchSampling(value.sampling);
}

function isPitchSampling<T>(value: T): value is T & PitchSampling {
  return isRecord(value) && isIndex(value.startBlick) && isIndex(value.intervalBlick) && value.intervalBlick > 0
    && isIndex(value.frames) && value.frames > 0;
}

// Lua 的空序列表由 wrapper 以空数组或空对象表示。只有明确的序列字段接受两种空形状。
function list(value: unknown): unknown[] | null {
  if (Array.isArray(value)) return value;
  return isRecord(value) && Object.keys(value).length === 0 ? [] : null;
}

function scriptEntries(value: unknown): ScriptDataEntry[] | null {
  const entries = list(value);
  if (!entries) return null;
  const result: ScriptDataEntry[] = [];
  const keys = new Set<string>();
  for (const entry of entries) {
    if (!isRecord(entry) || typeof entry.key !== "string" || keys.has(entry.key)
      || !Object.hasOwn(entry, "value")) return null;
    keys.add(entry.key);
    result.push({ key: entry.key, value: entry.value });
  }
  return result;
}

function readControls(value: unknown): PitchControlFact[] | null {
  const rows = list(value);
  if (!rows || rows.length > PITCH_CONTROL_LIMITS.controlsPerGroup + PITCH_CONTROL_LIMITS.operationsPerRequest) return null;
  const controls: PitchControlFact[] = [];
  for (const row of rows) {
    if (!isRecord(row) || !Number.isSafeInteger(row.positionBlick) || !finite(row.positionBlick)
      || !finite(row.pitchSemitone)) return null;
    const scriptData = scriptEntries(row.scriptData);
    if (!scriptData) return null;
    const base = { positionBlick: row.positionBlick, pitchSemitone: row.pitchSemitone, scriptData };
    if (row.kind === "point" && row.points === undefined) controls.push({ ...base, kind: "point" });
    else if (row.kind === "curve") {
      const points = list(row.points);
      if (!points || points.length > PITCH_CONTROL_LIMITS.curvePointsPerControl) return null;
      controls.push({ ...base, kind: "curve", points: normalizeCurvePoints(points.map((point) => isRecord(point)
        ? [point.timeFromAnchorBlick, point.pitchFromAnchorSemitone] : point)) });
    } else return null;
  }
  return controls;
}

export function decodePitchCapture(value: unknown): PitchCapture | null {
  if (isCaptureError(value)) return value;
  if (!isRecord(value) || !isGroupWitness(value.group)
    || !finite(value.onsetBlick) || !finite(value.endBlick)) return null;
  const controls = readControls(value.controls);
  const occurrences = list(value.occurrences);
  const notes = list(decodeWireValue(value.notes));
  if (!controls || !occurrences?.every(isOccurrence) || !notes?.every(isNote)) return null;
  const result: PitchFacts = { group: value.group, controls, occurrences, notes, onsetBlick: value.onsetBlick, endBlick: value.endBlick };
  if (value.sampled !== undefined) {
    const samples = decodeWireValue(value.sampled);
    if (!Array.isArray(samples)) return null;
    result.sampled = samples.map((sample: unknown) => finite(sample) ? sample : null);
  }
  return result;
}

export function pitchScriptMap(entries: ScriptDataEntry[]) {
  return Object.fromEntries(entries.map(({ key, value }) => [key, value]));
}

function fingerprint(control: PitchControlFact, uuid: string): string {
  return computeControlFingerprint({ ...control, ownedValues: extractOwnedValues(pitchScriptMap(control.scriptData)) }, uuid);
}

function sameScriptData(left: ScriptDataEntry[], right: ScriptDataEntry[]) {
  return isDeepStrictEqual(left, right);
}

function isDefinition(value: unknown): value is PitchDefinition {
  return isRecord(value) && Number.isSafeInteger(value.positionBlick) && finite(value.pitchSemitone)
    && (value.kind === "point" ? value.points == null : value.kind === "curve" && Array.isArray(value.points)
      && value.points.length <= PITCH_CONTROL_LIMITS.curvePointsPerControl
      && value.points.every((point: unknown) => isRecord(point) && Number.isSafeInteger(point.timeFromAnchorBlick)
        && finite(point.pitchFromAnchorSemitone)));
}

export function isPitchCommitInput(value: unknown): value is PitchCommitInput {
  if (!isRecord(value) || !isPath(value.path) || !isGroupWitness(value.group) || typeof value.allowShared !== "boolean"
    || !isRecord(value.project) || typeof value.project.fileName !== "string" || !Array.isArray(value.project.mainGroups)
    || value.project.mainGroups.length === 0 || !Array.isArray(value.notes) || !value.notes.every(isNote)
    || !Array.isArray(value.occurrences) || !value.occurrences.every(isOccurrence)
    || !finite(value.onsetBlick) || !finite(value.endBlick)
    || !Array.isArray(value.writes) || value.writes.length === 0 || value.writes.length > PITCH_CONTROL_LIMITS.operationsPerRequest
    || !Array.isArray(value.controls) || !value.controls.every((row: unknown) =>
      isRecord(row) && scriptEntries(row.scriptData) !== null && isDefinition(row))) return false;
  const sample = value.sampleWitness;
  if (sample !== undefined && (!isRecord(sample) || !isPitchSampling(sample) || !Array.isArray(sample.values) || sample.values.length !== sample.frames
    || !sample.values.every((entry: unknown) => entry === null || finite(entry)))) return false;
  const seen = new Set<number>();
  const count = value.controls.length;
  return value.writes.every((write: unknown) => {
    if (!isRecord(write)) return false;
    if (write.op === "add") return isDefinition(write.definition) && scriptEntries(write.scriptData) !== null;
    if (!isIndex(write.index) || write.index >= count || seen.has(write.index)) return false;
    seen.add(write.index);
    return write.op === "delete" || (write.op === "update" && isDefinition(write.definition)
      && typeof write.setPosition === "boolean" && typeof write.setPitch === "boolean" && typeof write.setPoints === "boolean"
      && (!write.setPoints || write.definition.kind === "curve"));
  });
}

export function pitchWriteMismatch(input: PitchCommitInput, observed: PitchVerification, index: number): string | null {
  const write = input.writes[index];
  if (write.op === "delete") {
    const uuid = input.group.targetGroupUuid;
    const deleted = fingerprint(input.controls[write.index], uuid);
    return observed.controls.some((control) => fingerprint(control, uuid) === deleted) ? "control still present after delete" : null;
  }
  const control = observed.controls[observed.indices[index] - 1];
  if (!control) return write.op === "add" ? "added control not attached" : "updated control detached";
  if (!pitchDefinitionMatches(write.definition, control)) {
    return write.op === "add" ? "added control fields mismatch" : "updated control fields mismatch";
  }
  if (!sameScriptData(write.op === "add" ? write.scriptData : input.controls[write.index].scriptData, control.scriptData)) {
    return write.op === "add" ? "ownership tag mismatch" : "updated control scriptData mismatch";
  }
  return null;
}

export function expectedPitchControlCount(input: PitchCommitInput): number {
  return input.controls.length + input.writes.reduce((delta, write) => delta + (write.op === "add" ? 1 : write.op === "delete" ? -1 : 0), 0);
}

function pitchVerificationMatches(input: PitchCommitInput, observed: PitchVerification): boolean {
  const bound = observed.indices.filter((index) => index > 0);
  return observed.controls.length === expectedPitchControlCount(input) && new Set(bound).size === bound.length
    && input.writes.every((_, index) => pitchWriteMismatch(input, observed, index) === null);
}

function readVerification(value: unknown, input: PitchCommitInput): PitchVerification | null {
  if (!isRecord(value)) return null;
  const controls = readControls(value.controls);
  const indices = list(value.indices);
  const addedIndices = list(value.addedIndices);
  if (!controls || !indices?.every(isIndex) || indices.length !== input.writes.length
    || !addedIndices?.every((index) => index === -1 || isIndex(index)) || addedIndices.length !== input.writes.length) return null;
  for (const [index, observedIndex] of indices.entries()) {
    const write = input.writes[index];
    if (observedIndex > controls.length || (write.op === "delete" && observedIndex !== 0)
      || (write.op !== "add" && addedIndices[index] !== -1)
      || addedIndices[index] > input.controls.length + index + 1) return null;
  }
  return { controls, indices, addedIndices };
}

function readRestored(value: unknown): PitchRestored | null {
  const rows = list(value);
  if (!rows) return null;
  const result: PitchRestored = [];
  for (const row of rows) {
    if (!isRecord(row) || !isIndex(row.index)) return null;
    const controls = row.controls === undefined ? undefined : readControls(row.controls);
    if (controls === null) return null;
    result.push({ index: row.index, controls });
  }
  return result;
}

export function decodePitchCommit(value: unknown, input: PitchCommitInput): PitchCommitReport | null {
  if (!isRecord(value)) return null;
  const report = decodeCommitReport({ ...value, ...(value.unrestored === undefined ? {} : { unrestored: list(value.unrestored) }) },
    (raw) => readVerification(raw, input), readRestored, input.writes.length, true);
  if (!report || report.status === "rejected") return report;
  if (report.verification && (report.status === "verified") !== pitchVerificationMatches(input, report.verification)) return null;
  if (report.status === "reverted" || report.status === "restore_failed") {
    const restored = new Map(report.restored.map((row) => [row.index, row]));
    if (restored.size !== report.restored.length || (report.status === "reverted" && report.restoreError)) return null;
    for (let index = 0; index < report.attempted; index++) {
      const row = restored.get(index);
      const unrestored = report.unrestored.includes(index);
      if (!row) {
        if (!unrestored || !report.restoreError) return null;
        continue;
      }
      restored.delete(index);
      // 全组读回只执行一次。其余 journal 项仅证明各自的恢复调用已完成。
      if ((index === 0) !== (row.controls !== undefined)) return null;
      if (row.controls !== undefined) {
        const matches = isDeepStrictEqual(row.controls, input.controls);
        if ((!matches && !unrestored) || (matches && unrestored && !report.restoreError)) return null;
      } else if (unrestored && !report.restoreError) return null;
    }
    if (restored.size !== 0) return null;
  }
  return report;
}
