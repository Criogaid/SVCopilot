import { codedError } from "../../foundation/coded-error.js";
import type { DirectLease } from "../../host/direct/direct-session.js";
import { isCaptureError } from "../../host/direct/read-captures.js";
import type { PitchReadInput } from "../../host/direct/pitch-control-programs.js";
import { NOTE_FINGERPRINT_FIELDS, type ProjectedNoteFingerprint, type NoteFingerprintRecord } from "../notes/note-fingerprint-reader.js";
import type { RangeOccurrence } from "../../context/scope-source.js";

export function requirePitchOccurrence(occurrence: RangeOccurrence) {
  const { trackIndex, groupIndex, targetGroupUuid } = occurrence;
  if (typeof targetGroupUuid !== "string" || targetGroupUuid.length === 0) {
    throw codedError("INVALID_TARGET", "instrumental occurrences have no pitch controls to edit");
  }
  if (typeof trackIndex !== "number" || !Number.isSafeInteger(trackIndex) || trackIndex < 0
    || typeof groupIndex !== "number" || !Number.isSafeInteger(groupIndex) || groupIndex < 0) {
    throw codedError("INVALID_CONTEXT", "captured occurrence is missing track/group indices");
  }
  return { ...occurrence, trackIndex, groupIndex, targetGroupUuid };
}

export async function capturePitchEdit(lease: DirectLease, epoch: number, input: PitchReadInput) {
  const observed = await lease.read("readPitchControlsV1", input);
  if (epoch !== observed.epoch) throw codedError("STALE_CONTEXT", "the project changed after snapshot capture");
  if (isCaptureError(observed.data)) throw codedError(observed.data.error.code, observed.data.error.message);
  const { data } = observed;
  if (data.group.targetGroupUuid !== input.expectedUuid
    || data.notes.length !== input.indices.length
    || data.notes.some((note, index) => note.indexInGroup !== input.indices[index])
    || (input.sampling ? data.sampled?.length !== input.sampling.frames : data.sampled !== undefined)
    || (!input.sampleOnly && !data.occurrences.some((occurrence) =>
      occurrence.trackIndex === input.path.trackIndex && occurrence.groupIndex === input.path.groupIndex
      && occurrence.timeOffsetBlick === data.group.timeOffsetBlick
      && occurrence.pitchOffsetSemitone === data.group.pitchOffsetSemitone))) {
    throw codedError("HOST_DATA_INVALID", "pitch-control capture does not match its requested target and sampling");
  }
  return { epoch, path: input.path, project: observed.project, data, sampling: input.sampling };
}

export type CapturedPitchEdit = Awaited<ReturnType<typeof capturePitchEdit>>;

export function assertPitchOffsets(
  expected: { expectedTimeOffsetBlick?: number; expectedPitchOffsetSemitone?: number },
  observed: { timeOffsetBlick: number; pitchOffsetSemitone: number },
): void {
  if (expected.expectedTimeOffsetBlick !== undefined && expected.expectedTimeOffsetBlick !== observed.timeOffsetBlick) {
    throw codedError("STALE_CONTEXT",
      `the group reference moved after snapshot: expected timeOffsetBlick ${expected.expectedTimeOffsetBlick}, observed ${observed.timeOffsetBlick}; re-snapshot and re-plan`);
  }
  if (expected.expectedPitchOffsetSemitone !== undefined && expected.expectedPitchOffsetSemitone !== observed.pitchOffsetSemitone) {
    throw codedError("STALE_CONTEXT",
      `the group reference pitch offset changed after snapshot: expected ${expected.expectedPitchOffsetSemitone}, observed ${observed.pitchOffsetSemitone}; re-snapshot and re-plan`);
  }
}

export function assertAnchoredPitchNote(expected: NoteFingerprintRecord, observed: ProjectedNoteFingerprint): void {
  const compare = (note: ProjectedNoteFingerprint) =>
    Object.fromEntries(NOTE_FINGERPRINT_FIELDS.map((field) => [field, note[field]]));
  if (JSON.stringify(compare(expected)) !== JSON.stringify(compare(observed))) {
    throw Object.assign(codedError("STALE_CONTEXT", `anchored note ${expected.indexInGroup} changed after snapshot`), {
      expectedFingerprint: compare(expected), observedFingerprint: compare(observed),
    });
  }
}
