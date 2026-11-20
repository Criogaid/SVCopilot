import { isRecord } from "../../contracts/value-shape.js";
import { decodeWireValue } from "../protocol/wire-codec.js";

export interface CapturedTrack {
  index: number;
  name: string;
  groupCount: number;
  groups?: CapturedGroup[];
}

export interface CapturedGroup {
  index: number;
  instrumental: boolean;
  isMain: boolean;
  onsetBlick: number;
  timeOffsetBlick: number;
  pitchOffsetSemitone: number;
  noteCount: number;
  name?: string;
  uuid?: string;
  voiceRaw?: unknown;
  phonemesRaw?: unknown;
}

export interface CapturedNote {
  indexInGroup: number;
  onsetBlick: number;
  durationBlick: number;
  pitch: number;
  lyrics: string;
  phonemesOverride: string | null;
  languageOverride: string | null;
  detuneCents: number;
  trackIndex?: number;
  groupIndex?: number;
}

export interface PagePosition {
  trackIndex: number;
  groupIndex: number;
  noteIndex: number;
}

export interface SnapshotInput {
  scope: { kind: "selection" | "group" | "project"; trackIndex?: number; groupIndex?: number };
  include: readonly string[];
  limit: number;
  position?: PagePosition;
  trackCount?: number;
  trackSummary?: Pick<CapturedTrack, "index" | "name" | "groupCount">;
}

export type CaptureError = { error: { code: string; message: string } };
export type SnapshotCapture = CaptureError | {
  kind: "selection" | "group";
  trackCount: number;
  track: CapturedTrack;
  group: CapturedGroup;
  notes: CapturedNote[];
} | {
  kind: "project";
  trackCount: number;
  tracks: CapturedTrack[];
  notes: CapturedNote[];
  position: PagePosition;
  emitted: number;
};

export interface ProcessingInput {
  trackIndex: number;
  groupIndex: number;
  expectedGroupUuid?: string;
  kind: "phonemes" | "computedAttributes" | "computedPitch";
  expectedNotes?: number;
  startBlick?: number;
  intervalBlick?: number;
  frames?: number;
}

export type ProcessingCapture = CaptureError | {
  groupUuid: string;
  noteCount: number;
  values: unknown[] | null;
};

function isIndex(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function isNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function isNullableString(value: unknown): value is string | null {
  return value === null || typeof value === "string";
}

function isGroup(value: unknown): value is CapturedGroup {
  return isRecord(value) && isIndex(value.index) && isIndex(value.noteCount)
    && typeof value.instrumental === "boolean" && typeof value.isMain === "boolean"
    && isNumber(value.onsetBlick) && isNumber(value.timeOffsetBlick) && isNumber(value.pitchOffsetSemitone)
    && (value.instrumental || (typeof value.name === "string" && typeof value.uuid === "string"));
}

function isTrack(value: unknown): value is CapturedTrack {
  return isRecord(value) && isIndex(value.index) && typeof value.name === "string" && isIndex(value.groupCount)
    && (value.groups === undefined || (Array.isArray(value.groups) && value.groups.every(isGroup)));
}

export function isNote(value: unknown): value is CapturedNote {
  return isRecord(value) && isIndex(value.indexInGroup) && isNumber(value.onsetBlick)
    && isNumber(value.durationBlick) && isNumber(value.pitch) && isNumber(value.detuneCents)
    && typeof value.lyrics === "string" && isNullableString(value.phonemesOverride)
    && isNullableString(value.languageOverride)
    && (value.trackIndex === undefined || isIndex(value.trackIndex))
    && (value.groupIndex === undefined || isIndex(value.groupIndex));
}

function isPosition(value: unknown): value is PagePosition {
  return isRecord(value) && isIndex(value.trackIndex) && isIndex(value.groupIndex) && isIndex(value.noteIndex);
}

export function isCaptureError(value: unknown): value is CaptureError {
  return isRecord(value) && isRecord(value.error)
    && typeof value.error.code === "string" && typeof value.error.message === "string";
}

function isSnapshot(value: unknown): value is SnapshotCapture {
  if (isCaptureError(value)) return true;
  if (!isRecord(value) || !isIndex(value.trackCount) || !Array.isArray(value.notes) || !value.notes.every(isNote)) return false;
  if (value.kind === "project") {
    return Array.isArray(value.tracks) && value.tracks.every(isTrack) && isPosition(value.position) && isIndex(value.emitted);
  }
  return (value.kind === "selection" || value.kind === "group") && isTrack(value.track) && isGroup(value.group);
}

function isProcessing(value: unknown): value is ProcessingCapture {
  return isCaptureError(value) || (isRecord(value) && typeof value.groupUuid === "string"
    && isIndex(value.noteCount) && (value.values === null || Array.isArray(value.values)));
}

export function decodeCapture<T>(value: unknown, check: (decoded: unknown) => decoded is T): T | null {
  const decoded = decodeWireValue(value);
  return check(decoded) ? decoded : null;
}

export const decodeSnapshot = (value: unknown) => decodeCapture(value, isSnapshot);
export const decodeProcessing = (value: unknown) => decodeCapture(value, isProcessing);

export function isSnapshotInput(value: unknown): value is SnapshotInput {
  return isRecord(value) && isRecord(value.scope) && isIndex(value.limit) && value.limit > 0
    && (value.scope.kind === "project" || value.scope.kind === "selection"
      || (value.scope.kind === "group" && isIndex(value.scope.trackIndex) && isIndex(value.scope.groupIndex)))
    && Array.isArray(value.include) && value.include.every((item: unknown) => typeof item === "string")
    && (value.position === undefined || isPosition(value.position))
    && (value.trackCount === undefined || isIndex(value.trackCount))
    && (value.trackSummary === undefined || isTrack(value.trackSummary));
}

export function isProcessingInput(value: unknown): value is ProcessingInput {
  return isRecord(value) && isIndex(value.trackIndex) && isIndex(value.groupIndex)
    && (value.expectedNotes === undefined || isIndex(value.expectedNotes))
    && (value.expectedGroupUuid === undefined || typeof value.expectedGroupUuid === "string")
    && (value.kind === "phonemes" || value.kind === "computedAttributes"
      || (value.kind === "computedPitch" && isIndex(value.startBlick)
        && isIndex(value.intervalBlick) && value.intervalBlick > 0 && isIndex(value.frames) && value.frames > 0));
}

export interface RangeInput {
  from: { bar: number; beatNumerator: number; beatDenominator: number };
  to: RangeInput["from"];
  trackIndices?: readonly number[];
  include: readonly string[];
  sampling: { frames: number; startBlick?: number; intervalBlick?: number };
  limits: { notes: number; automationPoints: number; pitchControls: number; pitchControlCurvePoints: number; computedPitchFrames: number };
  automationParameters: readonly string[];
  builtinParameters: readonly string[];
  ownedKeys: readonly string[];
}

type Facts = Record<string, unknown>;
interface RangeTarget extends Facts {
  getName: string;
  getUUID: string;
  getNumNotes: number;
  notes?: Facts[];
  controls?: Facts[];
  automation?: Record<string, Facts>;
}

interface RangeReference extends Facts {
  getOnset: number;
  getEnd: number;
  target?: RangeTarget;
}

interface RangeTrack extends Facts {
  index: number;
  getName: string;
  getNumGroups: number;
  groups: RangeReference[];
  mixer?: Facts;
}

export type RangeCapture = CaptureError | {
  quarter: number;
  trackCount: number;
  meters: unknown[];
  tempos: unknown[];
  fromBlick?: number;
  toBlick?: number;
  tracks: RangeTrack[];
};

function isControl(value: unknown): value is Facts {
  return isRecord(value) && isNumber(value.getPosition) && isNumber(value.getPitch)
    && Array.isArray(value.getScriptDataKeys)
    && (value.getPoints === undefined || Array.isArray(value.getPoints))
    && (value.scriptData === undefined || isRecord(value.scriptData));
}

function isRangeTarget(value: unknown): value is RangeTarget {
  return isRecord(value) && typeof value.getName === "string" && typeof value.getUUID === "string"
    && isIndex(value.getNumNotes)
    && (value.notes === undefined || (Array.isArray(value.notes) && value.notes.every((item: unknown) =>
      isRecord(item) && isNumber(item.getOnset) && isNumber(item.getDuration))))
    && (value.controls === undefined || (Array.isArray(value.controls) && value.controls.every(isControl)))
    && (value.automation === undefined || (isRecord(value.automation) && Object.values(value.automation).every((item) =>
      isRecord(item) && Array.isArray(item.getAllPoints) && typeof item.getType === "string")));
}

function isRangeReference(value: unknown): value is RangeReference {
  return isRecord(value) && isNumber(value.getOnset) && isNumber(value.getEnd)
    && (value.isInstrumental === undefined || (typeof value.isInstrumental === "boolean"
      && typeof value.isMain === "boolean" && isNumber(value.getTimeOffset) && isNumber(value.getPitchOffset)))
    && (value.target === undefined || isRangeTarget(value.target));
}

function isRangeTrack(value: unknown): value is RangeTrack {
  return isRecord(value) && isIndex(value.index) && typeof value.getName === "string" && isIndex(value.getNumGroups)
    && Array.isArray(value.groups) && value.groups.length === value.getNumGroups && value.groups.every(isRangeReference)
    && (value.mixer === undefined || (isRecord(value.mixer) && isNumber(value.mixer.getGainDecibel)
      && isNumber(value.mixer.getPan) && typeof value.mixer.isMuted === "boolean" && typeof value.mixer.isSolo === "boolean"));
}

function isRange(value: unknown): value is RangeCapture {
  return isCaptureError(value) || (isRecord(value) && isNumber(value.quarter) && isIndex(value.trackCount)
    && Array.isArray(value.meters) && Array.isArray(value.tempos) && Array.isArray(value.tracks) && value.tracks.every(isRangeTrack)
    && (value.fromBlick === undefined || isNumber(value.fromBlick)) && (value.toBlick === undefined || isNumber(value.toBlick)));
}

export const decodeRange = (value: unknown) => decodeCapture(value, isRange);

function isMusicalInput(value: unknown): boolean {
  return isRecord(value) && isIndex(value.bar) && value.bar > 0 && isIndex(value.beatNumerator)
    && isIndex(value.beatDenominator) && value.beatDenominator > 0 && value.beatNumerator >= value.beatDenominator;
}

function isStringList(value: unknown): boolean {
  return Array.isArray(value) && value.every((item: unknown) => typeof item === "string");
}

export function isRangeInput(value: unknown): value is RangeInput {
  return isRecord(value) && isMusicalInput(value.from) && isMusicalInput(value.to)
    && (value.trackIndices === undefined || (Array.isArray(value.trackIndices) && value.trackIndices.every(isIndex)))
    && [value.include, value.automationParameters, value.builtinParameters, value.ownedKeys].every(isStringList)
    && isRecord(value.sampling) && isIndex(value.sampling.frames) && value.sampling.frames > 0
    && (value.sampling.startBlick === undefined || isIndex(value.sampling.startBlick))
    && (value.sampling.intervalBlick === undefined || (isIndex(value.sampling.intervalBlick) && value.sampling.intervalBlick > 0))
    && isRecord(value.limits) && isIndex(value.limits.notes) && isIndex(value.limits.automationPoints)
    && isIndex(value.limits.pitchControls) && isIndex(value.limits.pitchControlCurvePoints) && isIndex(value.limits.computedPitchFrames);
}
