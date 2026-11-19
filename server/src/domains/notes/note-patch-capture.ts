import { isDeepStrictEqual } from "node:util";
import {
  contextGroupNoteCount, requireGroupContext, resolveRangeTargetScope, selectRangeFingerprints,
  type ContextSource,
} from "../../context/context-target.js";
import type { NoteFingerprint, ScopeSource } from "../../context/scope-source.js";
import { codedError } from "../../foundation/coded-error.js";
import type { OperationDiagnostics } from "../../execution/operation-diagnostics.js";
import type { DirectLease } from "../../host/direct/direct-session.js";
import { isCaptureError } from "../../host/direct/read-captures.js";
import { projectNoteFingerprint } from "./note-fingerprint-reader.js";
import type { PatchInput, PatchTargetFacts } from "./note-patch.js";

export async function capturePatchTarget(
  lease: DirectLease, source: ContextSource, input: PatchInput, diagnostics: OperationDiagnostics | null,
) {
  const epoch = lease.epoch();
  let expected: NoteFingerprint[];
  let groupNoteCount: number | undefined;
  let contextKind: string;
  let occurrence: PatchTargetFacts["occurrence"];
  let contextPositionByIndexInGroup = new Map<number, number>();
  let trackIndex: unknown, groupIndex: unknown, expectedUuid: unknown;
  let timeOffset: unknown, pitchOffset: unknown;
  if (source.kind === "plan_capsule" || source.stored.context.kind === "range") {
    const scope = resolveRangeTargetScope(source as ScopeSource, input.occurrence, epoch, false);
    occurrence = scope.occurrence;
    expected = selectRangeFingerprints(scope, {
      noteIndicesInGroup: input.lyrics ? undefined : input.patches.map((patch) => patch.note),
    });
    ({ trackIndex, groupIndex, targetGroupUuid: expectedUuid, timeOffsetBlick: timeOffset, pitchOffsetSemitone: pitchOffset } = occurrence);
    groupNoteCount = scope.groupNoteCount;
    contextPositionByIndexInGroup = new Map(occurrence.noteFingerprints?.map((note, i) => [note.indexInGroup, i]));
    contextKind = "range";
  } else {
    const stored = requireGroupContext(source, input.occurrence);
    ({ trackIndex, groupIndex, kind: contextKind, fingerprints: expected } = stored.context);
    const summary = stored.baseData.group ?? stored.baseData.tracks?.[0]?.groups?.[0];
    expectedUuid = summary?.uuid;
    timeOffset = summary?.timeOffsetBlick;
    pitchOffset = summary?.pitchOffsetSemitone;
    groupNoteCount = contextGroupNoteCount(stored, expected.length) ?? undefined;
  }
  if (typeof trackIndex !== "number" || typeof groupIndex !== "number" || typeof expectedUuid !== "string") {
    throw codedError("INVALID_CONTEXT", "context has no stable vocal target locator");
  }
  const path = { trackIndex, groupIndex };
  const indices = expected.map(({ indexInGroup }) => indexInGroup);
  const captured = new Set(indices);
  const attributes = Object.fromEntries(input.patches.filter((item) => captured.has(item.note)
    && (Object.hasOwn(item.set, "attributes") || Object.hasOwn(item.expected ?? {}, "attributes")))
    .map(({ note }) => [String(note), true] as const));
  const read = () => lease.read("readNoteEditV1", { path, expectedUuid, indices, attributes });
  const { data, project, epoch: observedEpoch } = diagnostics
    ? await diagnostics.measure("preflightReadMs", () => diagnostics.recordProgramCall("readNoteEditV1", read))
    : await read();
  if (isCaptureError(data)) throw codedError(data.error.code, data.error.message);
  if (epoch !== observedEpoch || data.group.targetGroupUuid !== expectedUuid
    || (typeof timeOffset === "number" && data.group.timeOffsetBlick !== timeOffset)
    || (typeof pitchOffset === "number" && data.group.pitchOffsetSemitone !== pitchOffset)
    || data.notes.length !== indices.length
    || !data.notes.every((note, index) => isDeepStrictEqual(projectNoteFingerprint(note), projectNoteFingerprint(expected[index]))
      && Object.hasOwn(note, "attributes") === Object.hasOwn(attributes, String(note.indexInGroup)))
    || (input.lyrics && contextKind === "group" && indices.length === groupNoteCount && data.group.noteCount !== groupNoteCount)) {
    throw codedError("STALE_CONTEXT", "the target or notes changed after snapshot capture");
  }
  const resolved: PatchTargetFacts = {
    notes: data.notes, fingerprints: data.notes.map((note) => projectNoteFingerprint({ ...note })), occurrence, contextKind, contextPositionByIndexInGroup,
    groupNoteCount, targetNoteCount: data.group.noteCount,
  };
  return { data, project, path, resolved, epoch };
}
