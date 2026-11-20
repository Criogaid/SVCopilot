import { isRecord } from "../../contracts/value-shape.js";
import { codedError } from "../../foundation/coded-error.js";
import { decodeCapture, isCaptureError, type CaptureError } from "./read-captures.js";
import { encodeLuaLiteral } from "./lua-literal.js";
import type { ProjectWitness } from "./programs.js";

export type UiRejection = CaptureError & { status: "rejected"; reason?: "project_changed" };

export interface SelectionCommitInput {
  project: ProjectWitness;
  operation: "clear" | "select" | "add" | "remove";
  positions: number[];
  expectedGroupUuid?: string;
}
export type SelectionReadback = {
  before: number[];
  after: number[];
  notes: { indexInGroup: number; lyrics: string; pitch: number; onsetBlick: number; durationBlick: number }[];
  hostResults: { action: "clearNotes" | "selectNote" | "unselectNote"; indexInGroup?: number; hostReturn: boolean | null }[];
};
export type SelectionCommit = UiRejection & { expectedGroupUuid?: string; observedGroupUuid?: string }
  | SelectionReadback & { status: "verified" };

export type VoiceReadInput = { trackIndex: number } & (
  { mode: "profile"; groupIndex?: number } | { mode: "template" }
);
export interface VoiceTemplate {
  name: string;
  groupCount: number;
  trackCount: number;
  groupUuids: (string | false)[];
}
export type VoiceGroup = { index: number } & (
  { instrumental: true } | { instrumental: false; isMain: boolean; voice: unknown }
);
export type VoiceRead = CaptureError | { kind: "template"; template: VoiceTemplate }
  | { kind: "profile"; name: string; groupCount: number; groups: VoiceGroup[] };
export interface CloneTrackInput { project: ProjectWitness; trackIndex: number; name?: string; template: VoiceTemplate }
export interface CloneSharedGroup {
  groupIndex: number;
  targetGroupUuid: string;
  projectOccurrenceCount: number;
  sharedOutsideClone: boolean;
}
export type CloneTrackReport = UiRejection | {
  status: "verified" | "verification_failed";
  boundaries: 1 | 2;
  closeError?: string;
  newTrackIndex: number;
  trackCountAfter: number;
  observedName: string;
  observedGroupCount: number;
  sharedTargetGroups?: CloneSharedGroup[];
  scanError?: string;
} | (CaptureError & { status: "partial"; boundaries: 1 | 2; closeError?: string; newTrackIndex?: number });

export const AUDITION_PLAYBACK_STATUSES = Object.freeze(["stopped", "playing", "looping"] as const);
export const PLAYHEAD_EPSILON_SECONDS = 1e-6;
export type PlaybackStatus = (typeof AUDITION_PLAYBACK_STATUSES)[number];
export interface MixerChange {
  trackIndex: number;
  field: "solo";
  previousValue: boolean;
  setValue: boolean;
}
export interface PlaybackObservation { playheadSeconds: number; playbackStatus: PlaybackStatus }
export interface AuditionRange { fromBlick: number; toBlick: number; soloTrackIndices: number[] }
export type AuditionReadInput = { mode: "playback" } | (AuditionRange & { mode: "start" });
export interface AuditionPreparation extends PlaybackObservation {
  fromSeconds: number;
  toSeconds: number;
  mixerChanges: MixerChange[];
}
export type AuditionRead = CaptureError | (PlaybackObservation & { kind: "playback" })
  | (AuditionPreparation & { kind: "start" });
export interface DirectAuditionRecovery {
  version: 1;
  savedPlayheadSeconds: number;
  savedStatus: PlaybackStatus;
  mixerChanges: MixerChange[];
  project: ProjectWitness;
}
export interface AuditionCommitInput extends AuditionRange {
  project: ProjectWitness;
  loop: boolean;
  expected: AuditionPreparation;
}
export type AuditionCommitReport = UiRejection | {
  status: "verified";
  playbackStatus: PlaybackStatus;
  recovery: DirectAuditionRecovery;
} | (CaptureError & {
  status: "reverted" | "restore_failed";
  recovery: DirectAuditionRecovery;
  restoration: CompensationEntry[];
});
interface CompensationEntry {
  field: "solo" | "playback" | "playhead" | "playbackState";
  trackIndex?: number;
  restored: boolean;
  expected?: boolean | number | PlaybackStatus;
  observed?: boolean | number | PlaybackStatus;
  error?: string;
}
export interface AuditionRestoreInput extends DirectAuditionRecovery {
  restoreState: boolean;
  preserveObservedStop: boolean;
}
interface SoloRestoration {
  trackIndex: number;
  field: "solo";
  auditionValue: boolean;
  previousValue: boolean;
  observedBeforeRestore: boolean;
  observedAfterRestore: boolean;
  restored: boolean;
  reason?: "user_modified";
}
export type AuditionRestoreReport = UiRejection | (CaptureError & { status: "partial" }) | {
  status: "verified";
  observedBeforeStop: PlaybackObservation;
  stoppedStatus: PlaybackStatus;
  restored?: {
    playheadSeconds: number;
    playbackStatus: PlaybackStatus;
    restoration: SoloRestoration[];
  };
};

export interface UiReadInputs { readVoiceV1: VoiceReadInput; readAuditionV1: AuditionReadInput }
export interface UiReadOutputs { readVoiceV1: VoiceRead; readAuditionV1: AuditionRead }
export interface UiWriteInputs {
  applySelectionV1: SelectionCommitInput;
  commitCloneTrackV1: CloneTrackInput;
  commitAuditionV1: AuditionCommitInput;
  restoreAuditionV1: AuditionRestoreInput;
}
export interface UiWriteOutputs {
  applySelectionV1: SelectionCommit;
  commitCloneTrackV1: CloneTrackReport;
  commitAuditionV1: AuditionCommitReport;
  restoreAuditionV1: AuditionRestoreReport;
}


export function requireUiCapture<T>(value: T | CaptureError): T {
  if (isCaptureError(value)) throw codedError(value.error.code, value.error.message);
  return value;
}

export const isUiIndex = (value: unknown): value is number => typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
const isFiniteNumber = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
const isSeconds = (value: unknown): value is number => isFiniteNumber(value) && value >= 0;
const isNonempty = (value: unknown): value is string => typeof value === "string" && value.length > 0;
const isList = <T>(value: unknown, accept: (item: unknown) => item is T): value is T[] =>
  Array.isArray(value) && Array.from(value).every(accept);
const isIndexList = (value: unknown): value is number[] => isList(value, isUiIndex);
const hasKeys = (value: Record<string, unknown>, ...keys: string[]) => Object.keys(value).every((key) => keys.includes(key));

export function isUiProjectWitness(value: unknown): value is ProjectWitness {
  if (!isRecord(value) || !hasKeys(value, "fileName", "mainGroups") || typeof value.fileName !== "string"
    || !Array.isArray(value.mainGroups)) return false;
  let previous = -1;
  for (const entry of value.mainGroups) {
    if (!isRecord(entry) || !hasKeys(entry, "trackIndex", "uuid") || !isUiIndex(entry.trackIndex)
      || entry.trackIndex <= previous || !isNonempty(entry.uuid)) return false;
    previous = entry.trackIndex;
  }
  return true;
}

function isRejection(value: unknown): value is UiRejection {
  return isRecord(value) && value.status === "rejected"
    && (value.reason === undefined || value.reason === "project_changed") && isCaptureError(value);
}

function isSelectionInput(value: unknown): value is SelectionCommitInput {
  if (!isRecord(value) || !hasKeys(value, "project", "operation", "positions", "expectedGroupUuid")
    || !isUiProjectWitness(value.project) || !isIndexList(value.positions)) return false;
  const { positions } = value;
  return (value.operation === "clear" ? positions.length === 0 && value.expectedGroupUuid === undefined
      : (value.operation === "select" || value.operation === "add" || value.operation === "remove")
        && positions.length > 0 && positions.every((index, i) => i === 0 || index > positions[i - 1])
        && (value.expectedGroupUuid === undefined || isNonempty(value.expectedGroupUuid)));
}
function isSelectionCommit(value: unknown): value is SelectionCommit {
  if (!isRecord(value)) return false;
  if (value.status === "rejected") return (value.expectedGroupUuid === undefined || typeof value.expectedGroupUuid === "string")
    && (value.observedGroupUuid === undefined || typeof value.observedGroupUuid === "string") && isRejection(value);
  return value.status === "verified" && isIndexList(value.before) && isIndexList(value.after)
    && Array.isArray(value.notes) && value.notes.length === value.after.length
    && value.notes.every((note: unknown) => isRecord(note) && isUiIndex(note.indexInGroup) && typeof note.lyrics === "string"
      && isFiniteNumber(note.pitch) && isUiIndex(note.onsetBlick) && isUiIndex(note.durationBlick))
    && Array.isArray(value.hostResults) && value.hostResults.every((row: unknown) => isRecord(row)
      && (row.action === "clearNotes" || ((row.action === "selectNote" || row.action === "unselectNote") && isUiIndex(row.indexInGroup)))
      && (typeof row.hostReturn === "boolean" || row.hostReturn === null));
}
function isVoiceInput(value: unknown): value is VoiceReadInput {
  return isRecord(value) && isUiIndex(value.trackIndex)
    && (value.mode === "template" ? hasKeys(value, "trackIndex", "mode")
      : value.mode === "profile" && hasKeys(value, "trackIndex", "mode", "groupIndex")
        && (value.groupIndex === undefined || isUiIndex(value.groupIndex)));
}
function isTemplate(value: unknown): value is VoiceTemplate {
  return isRecord(value) && hasKeys(value, "name", "groupCount", "trackCount", "groupUuids") && typeof value.name === "string"
    && isUiIndex(value.groupCount) && isUiIndex(value.trackCount) && Array.isArray(value.groupUuids)
    && value.groupUuids.length === value.groupCount && value.groupUuids.every((uuid: unknown) => uuid === false || isNonempty(uuid));
}
function isVoiceRead(value: unknown): value is VoiceRead {
  return isCaptureError(value) || (isRecord(value) && (value.kind === "template" ? isTemplate(value.template)
    : value.kind === "profile" && typeof value.name === "string" && isUiIndex(value.groupCount) && Array.isArray(value.groups)
      && value.groups.every((group: unknown) => isRecord(group) && isUiIndex(group.index)
        && (group.instrumental === true || (group.instrumental === false && typeof group.isMain === "boolean" && Object.hasOwn(group, "voice"))))));
}
function isCloneInput(value: unknown): value is CloneTrackInput {
  return isRecord(value) && hasKeys(value, "project", "trackIndex", "name", "template") && isUiProjectWitness(value.project)
    && isUiIndex(value.trackIndex) && (value.name === undefined || isNonempty(value.name)) && isTemplate(value.template);
}
function isCloneReport(value: unknown): value is CloneTrackReport {
  if (isRejection(value)) return true;
  if (!isRecord(value) || (value.boundaries !== 1 && value.boundaries !== 2)
    || (value.closeError !== undefined && typeof value.closeError !== "string")) return false;
  if (value.status === "partial") return (value.newTrackIndex === undefined || isUiIndex(value.newTrackIndex))
    && isCaptureError(value);
  return (value.status === "verified" || value.status === "verification_failed") && isUiIndex(value.newTrackIndex)
    && isUiIndex(value.trackCountAfter) && typeof value.observedName === "string" && isUiIndex(value.observedGroupCount)
    && (value.scanError === undefined || typeof value.scanError === "string")
    && (value.sharedTargetGroups === undefined || (Array.isArray(value.sharedTargetGroups) && value.sharedTargetGroups.every((row: unknown) =>
      isRecord(row) && isUiIndex(row.groupIndex) && isNonempty(row.targetGroupUuid) && isUiIndex(row.projectOccurrenceCount)
        && typeof row.sharedOutsideClone === "boolean")));
}

export const isPlaybackStatus = (value: unknown): value is PlaybackStatus => AUDITION_PLAYBACK_STATUSES.some((status) => status === value);
const isPlayback = (value: unknown): value is PlaybackObservation =>
  isRecord(value) && isSeconds(value.playheadSeconds) && isPlaybackStatus(value.playbackStatus);
export function isMixerChange(value: unknown): value is MixerChange {
  return isRecord(value) && hasKeys(value, "trackIndex", "field", "previousValue", "setValue") && isUiIndex(value.trackIndex)
    && value.field === "solo" && typeof value.previousValue === "boolean" && value.setValue === true;
}
function isMixerPlan(value: unknown): value is MixerChange[] {
  return isList(value, isMixerChange) && new Set(value.map(({ trackIndex }) => trackIndex)).size === value.length;
}
export function isDirectAuditionRecovery(value: unknown): value is DirectAuditionRecovery {
  return isRecord(value) && hasKeys(value, "version", "savedPlayheadSeconds", "savedStatus", "mixerChanges", "project")
    && isRecoveryFields(value);
}
function isRecoveryFields(value: Record<string, unknown>) {
  return value.version === 1 && isSeconds(value.savedPlayheadSeconds) && isPlaybackStatus(value.savedStatus)
    && isMixerPlan(value.mixerChanges) && isUiProjectWitness(value.project);
}
function isAuditionRange(value: Record<string, unknown>) {
  return isUiIndex(value.fromBlick) && isUiIndex(value.toBlick) && value.fromBlick < value.toBlick
    && isIndexList(value.soloTrackIndices) && new Set(value.soloTrackIndices).size === value.soloTrackIndices.length;
}
function isAuditionReadInput(value: unknown): value is AuditionReadInput {
  return isRecord(value) && (value.mode === "playback" ? hasKeys(value, "mode") : value.mode === "start"
    && hasKeys(value, "mode", "fromBlick", "toBlick", "soloTrackIndices") && isAuditionRange(value));
}
function isPreparation(value: unknown): value is AuditionPreparation {
  return isRecord(value) && isPlayback(value) && isSeconds(value.fromSeconds) && isSeconds(value.toSeconds)
    && value.fromSeconds < value.toSeconds && isMixerPlan(value.mixerChanges);
}
function isAuditionRead(value: unknown): value is AuditionRead {
  return isCaptureError(value) || (isRecord(value) && (value.kind === "start" ? isPreparation(value)
    : value.kind === "playback" && isPlayback(value)));
}
function isAuditionCommitInput(value: unknown): value is AuditionCommitInput {
  return isRecord(value) && hasKeys(value, "project", "fromBlick", "toBlick", "soloTrackIndices", "loop", "expected")
    && isUiProjectWitness(value.project) && isAuditionRange(value) && typeof value.loop === "boolean" && isPreparation(value.expected);
}
function isCompensation(row: unknown): row is CompensationEntry {
  return isRecord(row) && (row.field === "solo" ? isUiIndex(row.trackIndex)
    : row.field === "playback" || row.field === "playhead" || row.field === "playbackState")
    && typeof row.restored === "boolean" && (row.error === undefined || typeof row.error === "string")
    && [row.expected, row.observed].every((value) => value === undefined || typeof value === "boolean" || isSeconds(value) || isPlaybackStatus(value));
}
function isAuditionCommit(value: unknown): value is AuditionCommitReport {
  return isRejection(value) || (isRecord(value) && isDirectAuditionRecovery(value.recovery) && (value.status === "verified"
    ? isPlaybackStatus(value.playbackStatus) : (value.status === "reverted" || value.status === "restore_failed")
      && isList(value.restoration, isCompensation) && isCaptureError(value)));
}
function isRestoreInput(value: unknown): value is AuditionRestoreInput {
  return isRecord(value) && hasKeys(value, "version", "savedPlayheadSeconds", "savedStatus", "mixerChanges", "project", "restoreState", "preserveObservedStop")
    && isRecoveryFields(value) && typeof value.restoreState === "boolean" && typeof value.preserveObservedStop === "boolean";
}
function isSoloRestoration(value: unknown): value is SoloRestoration {
  return isRecord(value) && value.field === "solo" && isUiIndex(value.trackIndex)
    && (value.reason === undefined || value.reason === "user_modified")
    && [value.auditionValue, value.previousValue, value.observedBeforeRestore, value.observedAfterRestore, value.restored]
      .every((observed) => typeof observed === "boolean");
}
function isAuditionRestore(value: unknown): value is AuditionRestoreReport {
  if (!isRecord(value)) return false;
  const { status, restored, observedBeforeStop, stoppedStatus } = value;
  if (status === "rejected") return isRejection(value);
  if (status === "partial") return isCaptureError(value);
  return status === "verified" && isPlayback(observedBeforeStop) && isPlaybackStatus(stoppedStatus)
    && (restored === undefined || (isRecord(restored) && isList(restored.restoration, isSoloRestoration) && isPlayback(restored)));
}

const COMPARE = "compare-v1.lua";
const GUARD = "ui-project-guard-v1.lua";
const AUDITION = "audition-state-v1.lua";
const playbackLocals = `local PLAYHEAD_EPSILON_SECONDS = ${encodeLuaLiteral(PLAYHEAD_EPSILON_SECONDS)}\n`;

export const uiReadPrograms = {
  readVoiceV1: { asset: "read-voice-profile-v1.lua", dependencies: ["voice-track-facts-v1.lua"], version: 1,
    accepts: isVoiceInput, validate: (raw: unknown) => decodeCapture(raw, isVoiceRead) },
  readAuditionV1: { asset: "read-audition-state-v1.lua", dependencies: [AUDITION], staticLocals: playbackLocals, version: 1,
    accepts: isAuditionReadInput, validate: (raw: unknown) => decodeCapture(raw, isAuditionRead) },
} as const;

export const uiWritePrograms = {
  applySelectionV1: { assets: [COMPARE, GUARD, "apply-editor-selection-v1.lua"], staticLocals: "", version: 1,
    accepts: isSelectionInput, encode: encodeLuaLiteral, validate: (raw: unknown) => decodeCapture(raw, isSelectionCommit) },
  commitCloneTrackV1: { assets: [COMPARE, GUARD, "voice-track-facts-v1.lua", "commit-clone-voice-track-v1.lua"], staticLocals: "", version: 1,
    accepts: isCloneInput, encode: (input: CloneTrackInput) => encodeLuaLiteral({
      ...input, template: { ...input.template, groupUuids: input.template.groupUuids.slice() },
    }), validate: (raw: unknown) => decodeCapture(raw, isCloneReport) },
  commitAuditionV1: { assets: [COMPARE, GUARD, AUDITION, "commit-audition-state-v1.lua"], staticLocals: playbackLocals, version: 1,
    accepts: isAuditionCommitInput, encode: (input: AuditionCommitInput) => encodeLuaLiteral({
      ...input, expected: { ...input.expected, mixerChanges: input.expected.mixerChanges.slice() },
    }), validate: (raw: unknown) => decodeCapture(raw, isAuditionCommit) },
  restoreAuditionV1: { assets: [COMPARE, GUARD, AUDITION, "restore-audition-state-v1.lua"], staticLocals: playbackLocals, version: 1,
    accepts: isRestoreInput, encode: (input: AuditionRestoreInput) => encodeLuaLiteral({
      ...input, project: { ...input.project, mainGroups: input.project.mainGroups.slice() },
      mixerChanges: input.mixerChanges.slice(),
    }),
    validate: (raw: unknown, input: AuditionRestoreInput) => {
      const report = decodeCapture(raw, isAuditionRestore);
      return report?.status === "verified"
        && !!report.restored !== (input.restoreState && report.stoppedStatus === "stopped") ? null : report;
    } },
} as const;
